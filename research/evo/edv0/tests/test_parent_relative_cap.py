"""--parent-relative-cap / --chunk-walls (HANG-3, step12/HANG3_PLAN.md rev 1 a7142949; SELECTED-ON: K = 20 and FLOOR = 10 s were
chosen after the DK5 chunk walls and the g05 census; dev, R). Fake-clock tests pin the K and FLOOR boundaries and the 300 s ceiling;
spy tests show which projection gets which timeout; run tests show flag off writes nothing new and the flags are exclusive."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from adapter.protocol import adapter as A   # noqa: E402
from adapter.protocol import observe as OB   # noqa: E402
from core import store as S   # noqa: E402
from run import edv0 as E   # noqa: E402
import test_edv0_run as TR   # noqa: E402
import test_replay_timeout as RT   # noqa: E402

P = A.ProtocolAdapter


class FakeReplay(object):
    """Stands in for subprocess.run in observe: each replay call 'takes' the next duration; over its timeout it raises
    TimeoutExpired, as the real call would; otherwise it writes a results file for the chunk's cases."""

    def __init__(self, durations):
        self.durations, self.timeouts = list(durations), []

    def __call__(self, cmd, stdin=None, capture_output=True, timeout=None):
        took = self.durations.pop(0)
        self.timeouts.append(timeout)
        if took > timeout:
            raise subprocess.TimeoutExpired(cmd, timeout)
        with open(cmd[cmd.index("--cases") + 1]) as f:
            cases = json.load(f)["cases"]
        with open(cmd[cmd.index("--out") + 1], "w") as f:
            json.dump({"results": {c["id"]: {"ok": True} for c in cases}}, f)
        return subprocess.CompletedProcess(cmd, 0, b"", b"")


def binary(d):
    b = os.path.join(d, "bin")
    for path, text in ((b, "x"), (OB.content_for(b), "{}")):
        with open(path, "w") as f:
            f.write(text)
    return b


def cases(n):
    return [{"id": "c%d" % i} for i in range(n)]


class Boundaries(unittest.TestCase):
    def run_chunks(self, durations, caps):
        real = OB.subprocess.run
        fake = FakeReplay(durations)
        OB.subprocess.run = fake
        try:
            with tempfile.TemporaryDirectory() as d:
                OB.run_cases(binary(d), cases(OB.CHUNK * len(durations)), chunk_caps=caps)
        finally:
            OB.subprocess.run = real
        return fake.timeouts

    def test_k_boundary_19x_passes_21x_is_killed(self):
        parent = 1.0
        cap = P.prc_cap(parent)
        self.assertEqual(cap, 20.0)
        self.assertEqual(self.run_chunks([19 * parent], [cap]), [20.0])
        with self.assertRaises(subprocess.TimeoutExpired):
            self.run_chunks([21 * parent], [cap])

    def test_floor_boundary(self):
        self.assertEqual(P.prc_cap(0.1), 10)            # 20 x 0.1 = 2 s < FLOOR
        self.run_chunks([9.9], [P.prc_cap(0.1)])
        with self.assertRaises(subprocess.TimeoutExpired):
            self.run_chunks([10.1], [P.prc_cap(0.1)])

    def test_cap_never_exceeds_300(self):
        for parent in (14.9, 15.0, 15.1, 100.0, 1e6):
            self.assertLessEqual(P.prc_cap(parent), 300)
        self.assertEqual(P.prc_cap(1e6), 300)

    def test_each_call_gets_its_own_cap_and_a_missing_entry_keeps_the_timeout(self):
        self.assertEqual(self.run_chunks([1, 1, 1], [20, 12]), [20, 12, 300])

    def test_walls_are_recorded_per_completed_call(self):
        real, walls = OB.subprocess.run, []
        OB.subprocess.run = FakeReplay([0, 0])
        try:
            with tempfile.TemporaryDirectory() as d:
                OB.run_cases(binary(d), cases(OB.CHUNK + 1), chunk_walls=walls)
        finally:
            OB.subprocess.run = real
        self.assertEqual(len(walls), 2)

    def test_constants_fixed_by_the_plan(self):
        self.assertEqual((P.PRC_K, P.PRC_FLOOR, P.PRC_MAX), (20, 10, 300))
        self.assertIs(P.parent_relative_cap, False)
        self.assertIs(P.chunk_walls, False)


class DevVerifySpy(unittest.TestCase):
    """Which projection gets which keyword: a spy on observe.project_bytes inside the adapter."""

    def _spy(self, ad, art, flags):
        seen = []
        real = A.OB.project_bytes

        def spy(artifact, items, timeout=300, raw=None, **kw):
            seen.append((os.path.basename(artifact), timeout, sorted(kw)))
            if "chunk_walls" in kw:
                kw["chunk_walls"].append(0.5)
            return {i: "!unknown" for i, _ in items}
        A.OB.project_bytes = spy
        try:
            ad.go_packages, ad.go_subset, ad.clone_dir = [], None, ad.workdir   # bare planted adapter: no Go packages, no local go test
            for k, v in flags.items():
                setattr(ad, k, v)
            gap = {"gap_id": "g", "input_cluster": {"input_ids": ["i1"]}}
            dv1 = ad.dev_verify(art, gap, run_go_test=False)
            os.remove(os.path.join(ad.workdir, "obs", A.B.sha_file(art) + ".json"))   # a second candidate replay
            dv2 = ad.dev_verify(art, gap, run_go_test=False)
        finally:
            A.OB.project_bytes = real
        return seen, dv1, dv2

    def test_flag_off_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            ad, hang = RT.planted_adapter(d)
            del ad.replay_timeout_s
            seen, dv1, _ = self._spy(ad, hang, {})
            self.assertEqual(seen, [("hanging_artifact", 300, []), ("hanging_artifact", 300, [])])
            self.assertNotIn("chunk_wall_s", dv1["trace"])
            self.assertEqual(ad.take_parent_timings(), [])

    def test_chunk_walls_only_records(self):
        with tempfile.TemporaryDirectory() as d:
            ad, hang = RT.planted_adapter(d)
            del ad.replay_timeout_s
            seen, dv1, _ = self._spy(ad, hang, {"chunk_walls": True})
            self.assertEqual(seen[0], ("hanging_artifact", 300, ["chunk_walls"]))
            self.assertEqual(dv1["trace"]["chunk_wall_s"], [0.5])
            self.assertEqual(ad.take_parent_timings(), [])

    def test_flag_on_parent_measured_once_candidate_capped_anchor_not(self):
        with tempfile.TemporaryDirectory() as d:
            ad, hang = RT.planted_adapter(d)
            del ad.replay_timeout_s
            seen, dv1, dv2 = self._spy(ad, hang, {"parent_relative_cap": True})
            anchor = [s for s in seen if s[0] == "anchor"]
            self.assertEqual(anchor, [("anchor", 300, ["chunk_walls"])] * 3)          # 3 parent passes, once; the cached anchor projection is not replayed
            cand = [s for s in seen if s[0] == "hanging_artifact"]
            self.assertEqual(cand, [("hanging_artifact", 300, ["chunk_caps", "chunk_walls"])] * 2)
            pts = ad.take_parent_timings()                                            # queued once, never in a trace
            self.assertEqual([(pt["parent_c_s"], pt["chunk_cap_s"]) for pt in pts], [([0.5], [10])])
            self.assertEqual(ad.take_parent_timings(), [])                            # drained; not re-measured for the same anchor
            self.assertNotIn("parent_chunk_timing", dv1["trace"])
            self.assertNotIn("parent_chunk_timing", dv2["trace"])

    def test_timeout_record_carries_completed_walls(self):
        with tempfile.TemporaryDirectory() as d:
            ad, hang = RT.planted_adapter(d)
            ad.chunk_walls = True
            dv = ad.dev_verify(hang, {"gap_id": "g", "input_cluster": {"input_ids": ["i1"]}}, run_go_test=False)
            self.assertEqual(dv["trace"]["replay_timeout"]["seconds"], 1)
            self.assertEqual(dv["trace"]["replay_timeout"]["chunk_wall_s"], [])


class InTheRun(unittest.TestCase):
    setUp = TR.EDv0Toy.setUp
    _hang_on = TR.EDv0Toy._hang_on

    def _ledger(self, **kw):
        self.setUp()
        real = self.ad.dev_verify
        self._queue, self._measured = [], False
        self.ad.take_parent_timings = lambda: [self._queue.pop(0) for _ in list(self._queue)]

        def dev(artifact, gap, **k):
            dv = real(artifact, gap, **k)
            if getattr(self.ad, "chunk_walls", False) or getattr(self.ad, "parent_relative_cap", False):
                dv["trace"]["chunk_wall_s"] = [0.1]
            if getattr(self.ad, "parent_relative_cap", False) and not self._measured:
                self._measured = True   # like the adapter: the first dev_verify of an anchor queues one measurement
                self._queue.append({"anchor_sha256": "a" * 64, "parent_c_s": [0.1], "chunk_cap_s": [10]})
            return dv
        self.ad.dev_verify = dev
        self.ad.PRC_K, self.ad.PRC_FLOOR, self.ad.PRC_MAX = A.ProtocolAdapter.PRC_K, A.ProtocolAdapter.PRC_FLOOR, A.ProtocolAdapter.PRC_MAX
        E.Run(self.ad, self.gate, self.log, cand_cap=40, **kw).run(max_rounds=10, need=99)
        return [r["payload"] for r in S.read_records(self.log)]

    def test_flag_off_writes_nothing_new(self):
        recs = self._ledger()
        self.assertFalse([p for p in recs if p.get("stage") == "parent_chunk_timing"])
        self.assertFalse([p for p in recs if "chunk_wall_s" in p])
        rs = [p for p in recs if p.get("stage") == "run_start"][0]
        self.assertNotIn("parent_relative_cap", rs)
        self.assertNotIn("chunk_walls", rs)

    def test_flag_on_records(self):
        recs = self._ledger(parent_relative_cap=True)
        rs = [p for p in recs if p.get("stage") == "run_start"][0]
        self.assertEqual(rs["parent_relative_cap"], {"k": 20, "floor_s": 10, "max_s": 300})
        self.assertEqual(len([p for p in recs if p.get("stage") == "parent_chunk_timing"]), 1)
        self.assertTrue([p for p in recs if p.get("kind") == "candidate_verified" and p.get("chunk_wall_s") == [0.1]])

    def test_record_only_timing_keeps_artifact_evidence_ids(self):
        # The b6 --chunk-walls check (14 Dec) found evidence.dev = sha(dev trace) moved with the wall times; the timing keys are
        # record-only, so an admitted artifact's evidence id must not depend on them.
        def ev(recs):
            return sorted(json.dumps(p["artifact"]["evidence"], sort_keys=True) for p in recs if isinstance(p.get("artifact"), dict))
        off = ev(self._ledger())
        self.assertTrue(off)
        self.assertEqual(ev(self._ledger(chunk_walls=True)), off)
        self.assertEqual(ev(self._ledger(parent_relative_cap=True)), off)

    def test_measurement_in_dev_checks_first_call_is_logged(self):
        # CF 13:08Z: a fresh measurement can happen on a dev_verify call whose trace the main loop never sees (dev_check's first,
        # replay-only call of a dev-passer; the typed-term builds). Every call goes through Run._dev_verify, which drains the queue.
        self.setUp()
        self.ad.PRC_K, self.ad.PRC_FLOOR, self.ad.PRC_MAX = A.ProtocolAdapter.PRC_K, A.ProtocolAdapter.PRC_FLOOR, A.ProtocolAdapter.PRC_MAX
        r = E.Run(self.ad, self.gate, self.log, cand_cap=40, parent_relative_cap=True)
        q, calls = [], []
        self.ad.take_parent_timings = lambda: [q.pop()] if q else []

        def dev(artifact, m1, run_go_test=True, **k):
            calls.append(run_go_test)
            if len(calls) == 1:          # the first, replay-only call measures; its trace never reaches the main loop
                q.append({"anchor_sha256": "b" * 64})
            return {"verdict": "VALID", "trace": {}}
        self.ad.dev_verify = dev
        r._dev_gap = "G1"
        r.dev_check("art", {"gap_id": "g", "input_cluster": {"input_ids": ["i1"]}})
        self.assertEqual(calls, [False, True])
        recs = [x["payload"] for x in S.read_records(self.log) if x["payload"].get("stage") == "parent_chunk_timing"]
        self.assertEqual([(p["gap"], p["anchor_sha256"]) for p in recs], [("G1", "b" * 64)])

    def test_driver_calls_dev_verify_only_through_the_drain(self):
        with open(os.path.join(os.path.dirname(E.__file__), "edv0.py")) as f:
            src = f.read()
        self.assertEqual(src.count("self.ad.dev_verify("), 1)
        self.assertIn("dv = self.ad.dev_verify(artifact, m1, **kw)\n        take = getattr(self.ad, \"take_parent_timings\"", src)

    def test_no_row_but_the_event_carries_parent_timing(self):
        recs = self._ledger(parent_relative_cap=True)
        carriers = [p.get("stage") or p.get("kind") for p in recs if "parent_chunk_timing" in json.dumps(p)
                    and p.get("stage") != "parent_chunk_timing"]
        self.assertEqual(carriers, [])

    def test_run_start_reports_the_adapter_constants(self):
        self.setUp()
        self.ad.PRC_K, self.ad.PRC_FLOOR, self.ad.PRC_MAX = 7, 3, 99    # a changed constant shows in run_start (KH, 14 Dec)
        E.Run(self.ad, self.gate, self.log, cand_cap=40, parent_relative_cap=True).run(max_rounds=1, need=99)
        rs = [r["payload"] for r in S.read_records(self.log) if r["payload"].get("stage") == "run_start"][0]
        self.assertEqual(rs["parent_relative_cap"], {"k": 7, "floor_s": 3, "max_s": 99})

    def test_refuses_an_adapter_without_the_constants(self):
        self.setUp()
        for k in ("PRC_K", "PRC_FLOOR", "PRC_MAX"):
            self.ad.__dict__.pop(k, None)
        with self.assertRaises(ValueError):
            E.Run(self.ad, self.gate, self.log, cand_cap=40, parent_relative_cap=True)

    def test_exclusive_with_replay_call_cap(self):
        with self.assertRaises(ValueError):
            E.Run(self.ad, self.gate, self.log, cand_cap=40, parent_relative_cap=True, replay_call_cap=20)


if __name__ == "__main__":
    unittest.main()
