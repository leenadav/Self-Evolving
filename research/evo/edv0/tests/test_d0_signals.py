"""Opt-in --d0-signal-record (record-only, dev): the adapter's label-free signal flags (FIXED_RULES_ADDENDUM1 (a), (c1), (c2))
on planted raw replay results, chunk isolation, the cache that never touches the projection cache, and the loop's record that
is never charged."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from adapter.protocol import adapter as A  # noqa: E402
from adapter.protocol import build as B  # noqa: E402
from adapter.protocol import frames as FR  # noqa: E402
from core import store as S  # noqa: E402
from run import edv0 as E  # noqa: E402


def rec(st, c="", s="", reasons=()):
    return {"engine_status": st, "client_protocol": c, "server_protocol": s, "reasons": list(reasons)}


class Flags(unittest.TestCase):
    def test_planted_results(self):
        F = A._signal_flags
        self.assertEqual(F(None), {"a"})
        self.assertEqual(F({"error": "replay exit 2"}), {"a"})
        self.assertEqual(F({"timeout": True}), {"a"})
        self.assertEqual(F({"records": [rec("identified", "p")]}), set())
        self.assertEqual(F({"records": [rec("identified")]}), {"c1"})                 # a match with no protocol
        self.assertEqual(F({"records": [rec("unknown", s="q")]}), {"c1"})            # no-match with a protocol
        self.assertEqual(F({"records": [{"client_protocol": "p"}]}), {"c1"})         # missing status with a protocol
        self.assertEqual(F({"records": [rec("incomplete", "p")]}), set())            # not none/no-match: not (c)
        self.assertEqual(F({"records": [rec("identified", "p", reasons=["r"])]}), {"c2"})
        self.assertEqual(F({"records": [rec("unknown", reasons=["r"])]}), set())
        self.assertEqual(F({"records": [rec("identified", "p"), rec("identified", reasons=["r"])]}), {"c1", "c2"})
        self.assertEqual(F({"unsupported": "x"}), set())
        self.assertEqual(F({"records": []}), set())


class Replay(unittest.TestCase):
    def setUp(self):
        self.real = A.OB.run_cases
        self.calls = []

    def tearDown(self):
        A.OB.run_cases = self.real

    def plant(self, bad=(), hang=()):
        def run_cases(art, cases, timeout=300):
            self.calls.append(([c["id"] for c in cases], timeout))
            if any(c["id"] in hang for c in cases):
                raise subprocess.TimeoutExpired("artifact", timeout)
            if any(c["id"] in bad for c in cases):     # a non-zero exit: every case of the call errors (observe.run_cases)
                return dict((c["id"], {"error": "replay exit 2"}) for c in cases)
            return dict((c["id"], {"records": [rec("identified", "p")]}) for c in cases)
        A.OB.run_cases = run_cases

    def test_a_crash_is_isolated_to_the_failing_input(self):
        self.plant(bad={"i2"})
        raw, iso, un = A._signal_replay("art", [{"id": "i%d" % k} for k in range(3)], 300)
        self.assertEqual(un, [])
        self.assertEqual(iso, 3)
        self.assertEqual({k: A._signal_flags(v) for k, v in raw.items()}, {"i0": set(), "i1": set(), "i2": {"a"}})
        self.assertEqual([t for _, t in self.calls[1:]], [60, 60, 60])

    def test_a_timeout_is_isolated_and_marked(self):
        self.plant(hang={"i1"})
        raw, iso, un = A._signal_replay("art", [{"id": "i0"}, {"id": "i1"}], 300)
        self.assertEqual(raw["i1"], {"timeout": True})
        self.assertEqual(A._signal_flags(raw["i0"]), set())

    def test_isolation_stops_at_the_cap_and_the_rest_is_unresolved(self):
        self.plant(bad={"i0"})
        raw, iso, un = A._signal_replay("art", [{"id": "i%d" % k} for k in range(4)], 300, cap_s=0)
        self.assertEqual((iso, un), (0, ["i0", "i1", "i2", "i3"]))
        self.assertEqual(A._signal_flags(raw["i0"]), {"u"})       # neither (a) nor clean
        self.assertEqual(A.SIGNAL_ISOLATION_CAP_S, 900)

    def test_clean_chunk_has_no_isolation(self):
        self.plant()
        _, iso, _ = A._signal_replay("art", [{"id": "i0"}, {"id": "i1"}], 300)
        self.assertEqual((iso, len(self.calls)), (0, 1))

    def test_signal_flags_cache_never_touches_the_projection_cache(self):
        self.plant(bad={"i1"})
        with tempfile.TemporaryDirectory() as d:
            ad = A.ProtocolAdapter.__new__(A.ProtocolAdapter)
            ad.workdir, ad.costs, ad.replay_timeout_s = d, [], 300
            os.makedirs(os.path.join(d, "obs"))
            ad.meta = [{"input_id": "i0"}, {"input_id": "i1"}, {"input_id": "bad"}]
            ad._input_bytes = lambda iid: b"" if iid == "bad" else FR.encode("tcp", [("C", b"x")])
            art = os.path.join(d, "art")
            with open(art, "w") as f:
                f.write("x")
            proj = os.path.join(d, "obs", B.sha_file(art) + ".json")
            with open(proj, "w") as f:
                f.write('{"i0": "!unknown"}')
            flags, cost = ad.signal_flags(art)
            self.assertEqual(flags, {"i0": [], "i1": ["a"]})          # "bad" forms no session: left out
            self.assertEqual((cost["replays"], cost["isolation_replays"], cost["cached"], cost["n_unresolved"]), (2, 2, False, 0))
            self.assertEqual(cost["rules"], "FIXED_RULES_ADDENDUM1 5417fbca")
            self.assertEqual([c["stage"] for c in ad.costs], ["replay_raw_signals"])
            flags2, cost2 = ad.signal_flags(art)
            self.assertEqual((flags2, cost2["replays"], cost2["cached"]), (flags, 0, True))
            with open(proj) as f:
                self.assertEqual(f.read(), '{"i0": "!unknown"}')      # the projection cache is untouched
            sp = os.path.join(d, "obs", B.sha_file(art) + ".signals.json")
            with open(sp) as f:
                d0 = json.load(f)
            d0["key"]["reader"] = "otherver"                           # a file from another reader version is not reused
            d0["flags"] = {"i0": ["c2"]}
            with open(sp, "w") as f:
                json.dump(d0, f)
            flags3, cost3 = ad.signal_flags(art)
            self.assertEqual((flags3, cost3["cached"]), (flags, False))


def norm_hash(recs):
    import hashlib
    import re
    from dev_gaps import ledger_norm as LN   # its timing-key list, so this check follows the b6 identity's rule

    def clean(v, parent=None):
        if isinstance(v, dict):
            return {k: clean(x, k) for k, x in v.items() if not LN.is_timing(k, parent) and k != "d0_signal_record"}
        if isinstance(v, list):
            return [clean(x, parent) for x in v]
        return re.sub(r"/tmp/[^\s\"]*", "<TMP>", v) if isinstance(v, str) else v
    keep = [clean(p) for p in recs if p.get("stage") != "d0_signals"]
    return hashlib.sha256(json.dumps(keep, sort_keys=True).encode()).hexdigest()


class LoopRecord(unittest.TestCase):
    def _run(self, on):
        import test_edv0_run as T
        work = tempfile.mkdtemp()
        t = T.EDv0Toy("test_two_dev_gaps_close_in_a_row_and_replay")
        t.setUp()
        calls = []

        def signal_flags(art):
            calls.append(art)
            return {i: (["c2"] if k % 2 else []) for k, i in enumerate("i%d" % j for j in range(len(t.ad.dev)))}, \
                {"replays": len(t.ad.dev), "isolation_replays": 0, "cached": False}
        t.ad.signal_flags = signal_flags
        t.ad.current_build = lambda: "toy-artifact"
        log = os.path.join(work, "run.jsonl")
        s = E.Run(t.ad, t.gate, log, cand_cap=40, seed=0, d0_signal_record=on).run(max_rounds=10)
        return [r["payload"] for r in S.read_records(log)], s, calls

    def test_record_is_written_once_per_tree_and_never_charged(self):
        on, s_on, calls = self._run(True)
        off, s_off, calls_off = self._run(False)
        self.assertEqual(calls_off, [])
        self.assertFalse([p for p in off if p.get("stage") == "d0_signals"])
        self.assertNotIn("d0_signal_record", [p for p in off if p.get("stage") == "run_start"][0])
        sig = [p for p in on if p.get("stage") == "d0_signals"]
        self.assertTrue(sig)
        self.assertEqual(len(sig), len(set(p["tree"] for p in sig)))     # once per tree
        self.assertEqual(sig[0]["meters"]["charged"], False)
        self.assertEqual(sig[0]["set"]["n"], sig[0]["set"]["c2"] + sig[0]["set"]["none"])
        ch = lambda recs: [(p.get("gap"), p.get("kind", p.get("charge")), p.get("check_n")) for p in recs if p.get("stage") == "charge"]
        self.assertEqual(ch(on), ch(off))                                 # charges and check_n identical
        att = lambda recs: [(p["gap"], p["outcome"], p["admitted"]) for p in recs if p.get("stage") == "attempt"]
        self.assertEqual(att(on), att(off))                               # outcomes identical
        self.assertEqual(s_on["by_stage"], s_off["by_stage"])
        self.assertEqual(norm_hash(on), norm_hash(off))                  # the whole ledger, d0_signals and its run_start key dropped

    def test_adapter_without_signal_flags_writes_nothing(self):
        import test_edv0_run as T
        t = T.EDv0Toy("test_two_dev_gaps_close_in_a_row_and_replay")
        t.setUp()
        E.Run(t.ad, t.gate, t.log, cand_cap=40, d0_signal_record=True).run(max_rounds=10)
        self.assertFalse([r for r in S.read_records(t.log) if r["payload"].get("stage") == "d0_signals"])


if __name__ == "__main__":
    unittest.main()
