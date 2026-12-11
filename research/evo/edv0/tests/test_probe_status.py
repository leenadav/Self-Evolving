"""PR A: the per-input probe status (hit / no-hit / TIMEOUT) and the configurable per-input timeout. A timed-out replay used to
return empty stderr, indistinguishable from a no-hit. No Go build is run: subprocess.run is replaced."""
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from adapter.protocol import frames as FR, observe as OB   # noqa: E402
from run import threshold as TS   # noqa: E402


class FakeAd(object):
    def _input_bytes(self, iid):
        return b"x"


class ReplayStatus(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.mkdtemp()
        self.pack = os.path.join(self.tmp, "pack")
        open(self.pack, "wb").write(b"{}")
        self.saved = (subprocess.run, OB.content_for, FR.to_session_case)
        OB.content_for = lambda artifact: self.pack
        FR.to_session_case = lambda iid, data, label=None: {"id": iid}
        self.timeouts = []

        def run(cmd, capture_output, text, timeout, check):
            self.timeouts.append(timeout)
            with open(cmd[cmd.index("--cases") + 1]) as fh:
                cases = __import__("json").load(fh)["cases"]
            iid = cases[0]["id"]
            if iid == "slow":
                raise subprocess.TimeoutExpired(cmd, timeout)
            if iid == "crash":
                return subprocess.CompletedProcess(cmd, 2, stdout="", stderr="panic: boom\n")
            if iid == "crashhit":
                return subprocess.CompletedProcess(cmd, 2, stdout="", stderr="EVOPROBEa_1_0 36\npanic: later\n")
            return subprocess.CompletedProcess(cmd, 0, stdout="", stderr="EVOPROBEa_1_0 36\n" if iid == "hit" else "noise\n")
        subprocess.run = run

    def tearDown(self):
        subprocess.run, OB.content_for, FR.to_session_case = self.saved

    def test_forced_timeout_is_told_from_no_hit(self):
        st = {}
        out = TS.replay_stderr(FakeAd(), "art", ["hit", "slow", "none"], status=st)
        self.assertEqual(st, {"hit": "hit", "slow": "TIMEOUT", "none": "no-hit"})
        self.assertEqual(TS.status_counts(st), {"hit": 1, "no-hit": 1, "TIMEOUT": 1, "CRASH": 0})
        self.assertEqual(out["slow"], "", "the returned stderr of a timeout is unchanged: empty")

    def test_forced_crash_is_told_from_no_hit(self):
        st = {}
        out = TS.replay_stderr(FakeAd(), "art", ["crash", "crashhit", "none"], status=st)
        self.assertEqual(st, {"crash": "CRASH", "crashhit": "hit", "none": "no-hit"})
        self.assertEqual(out["crash"], "panic: boom\n", "the returned stderr is unchanged")
        self.assertEqual(TS.status_counts(st), {"hit": 1, "no-hit": 1, "TIMEOUT": 0, "CRASH": 1})

    def test_result_is_identical_with_and_without_status(self):
        self.assertEqual(TS.replay_stderr(FakeAd(), "art", ["hit", "slow", "none"]),
                         TS.replay_stderr(FakeAd(), "art", ["hit", "slow", "none"], status={}))

    def test_default_timeout_is_60_and_configurable(self):
        TS.replay_stderr(FakeAd(), "art", ["hit"])
        TS.replay_stderr(FakeAd(), "art", ["hit"], timeout=7)
        self.assertEqual(self.timeouts, [60, 7])
        self.assertEqual(TS.DEFAULT_TIMEOUT, 60)


class SearchInfo(unittest.TestCase):
    """search(): the ledger info is unchanged unless probe_status is on."""
    SRC = "package f\n\nfunc g(data []byte) error {\n\tif len(data) < 37 {\n\t\treturn parsing.Malformed(\"short\")\n\t}\n\treturn nil\n}\n"

    class Ad(object):
        meta = [{"input_id": "g1", "label": "identified x"}]
        by_id = {"g1": meta[0]}

        def _gap_ids(self, m1):
            return ["g1"]

        def build(self, diff):
            return {"ok": True, "artifact": "art", "artifact_sha256": "0" * 64}

    def go(self, **kw):
        import difflib

        def unified(p, a, b):
            return "".join(difflib.unified_diff(a.splitlines(True), b.splitlines(True), "a/" + p, "b/" + p))
        site = {"path": "f.go", "start_line": 1, "end_line": 8}
        saved = TS.replay_stderr

        def fake(ad, artifact, ids, timeout=60, status=None):
            if status is not None:
                status.update({i: "TIMEOUT" for i in ids})
            self.seen = timeout
            return {i: "" for i in ids}
        TS.replay_stderr = fake
        try:
            return TS.search(self.Ad(), [site], {}, {}, lambda p: self.SRC, unified, **kw)
        finally:
            TS.replay_stderr = saved

    def test_off_adds_no_key(self):
        _, info = self.go()
        self.assertNotIn("probe_status", info)
        self.assertNotIn("probe_reach", info)
        self.assertNotIn("_probe_status", info)
        self.assertEqual(self.seen, 60)

    def test_on_records_counts_and_timeout(self):
        _, info = self.go(probe_status=True, timeout=9)
        self.assertEqual(info["probe_status"], {"hit": 0, "no-hit": 0, "TIMEOUT": 1, "CRASH": 0})
        self.assertEqual(info["probe_timeout_s"], 9)
        self.assertEqual(info["probe_reach"]["guards"], 1)
        self.assertEqual((info["probe_reach"]["reached"], info["probe_reach"]["unresolved"], info["probe_reach"]["labels"]), (0, 1, "supplied"))
        self.assertEqual(self.seen, 9)


class ReachCounts(unittest.TestCase):
    """REACH_RULE.md: reached / term-true / reached-never-term-true / never-reached, per term, aggregate only."""
    G = [{"path": "f.go", "line": 4, "term": 0, "op": "<", "k": 37, "lhs": "len(data)", "terms": ["len(data) < 37"]},
         {"path": "f.go", "line": 9, "term": 0, "op": ">", "k": 64, "lhs": "n", "terms": ["n > 64"]},
         {"path": "f.go", "line": 12, "term": 0, "op": "!=", "k": 2, "lhs": "v", "terms": ["v != 2"]}]

    def test_counts_and_invariants(self):
        pid = [TS.probe_id(g) for g in self.G]
        per = {"a": {pid[0]: [36, 50], pid[1]: [10]}, "b": {pid[0]: [40]}, "c": {}}
        st = {"a": "hit", "b": "hit", "c": "no-hit"}
        r = TS.reach_counts(self.G, per, st, "gap positives", "supplied")
        self.assertEqual((r["guards"], r["reached"], r["term_true"], r["reached_never_term_true"], r["never_reached"]), (3, 2, 1, 1, 1))
        self.assertEqual(r["guards"], r["reached"] + r["never_reached"])
        self.assertEqual(r["reached"], r["term_true"] + r["reached_never_term_true"])
        self.assertEqual((r["inputs"], r["unresolved"], r["timeout"], r["crash"]), (3, 0, 0, 0))
        self.assertEqual((r["input_set"], r["labels"]), ("gap positives", "supplied"))

    def test_unresolved_inputs_are_counted(self):
        per = {"a": {}, "b": {}, "c": {}}
        r = TS.reach_counts(self.G, per, {"a": "TIMEOUT", "b": "CRASH", "c": "no-hit"}, "all dev inputs", "n/a")
        self.assertEqual((r["never_reached"], r["unresolved"], r["timeout"], r["crash"]), (3, 2, 1, 1))


if __name__ == "__main__":
    unittest.main()
