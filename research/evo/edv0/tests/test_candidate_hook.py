"""VS-1 opt-in loop support: --gap-kind (record-only) and --candidate-hook (externally supplied candidates, a synthesis stub or
manual hook until SYNTH-1). Toy run tests: flag off writes nothing new and the ledger equals a run without the arguments;
a hook diff goes first through the same build, dev check and gate, is recorded as supplied, and a wrong hook diff is
charged and rejected like any candidate while the loop's own candidates still close the gap."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from core import store as S   # noqa: E402
from run import edv0 as E, dev_run as DR   # noqa: E402
import test_edv0_run as TR   # noqa: E402

TOY_FIX = json.dumps({"path": "detect.go", "old": "b[1] == 0x02", "new": "b[1] == 0x01"}, sort_keys=True)
WRONG = json.dumps({"path": "detect.go", "old": "b[1] == 0x02", "new": "b[1] == 0x07"}, sort_keys=True)
TIMING = ("wall_t", "cpu_s", "acquisition_cpu_s", "discovery_cpu_s", "acquisition_cost", "dataplane_perf")


def strip(v, work):
    """Drop timing keys and the per-run temp work dir, as ledger_norm does for real runs."""
    if isinstance(v, dict):
        return {k: strip(x, work) for k, x in v.items() if k not in TIMING}
    if isinstance(v, list):
        return [strip(x, work) for x in v]
    return v.replace(work, "<WORK>") if isinstance(v, str) else v


class CandidateHook(unittest.TestCase):
    setUp = TR.EDv0Toy.setUp

    def _run(self, **kw):
        self.setUp()
        s = E.Run(self.ad, self.gate, self.log, cand_cap=40, **kw).run(max_rounds=10, need=99)
        return s, strip([r["payload"] for r in S.read_records(self.log)], self.work)

    def test_flag_off_is_identical_to_no_arguments(self):
        _, plain = self._run()
        _, off = self._run(gap_kind="none", candidate_hook=None)
        self.assertEqual(plain, off)
        rs = [p for p in off if p.get("stage") == "run_start"][0]
        self.assertNotIn("gap_kind", rs)
        self.assertNotIn("candidate_hook", rs)
        self.assertFalse([p for p in off if p.get("stage") == "hook_in"])

    def test_gap_kind_is_recorded_only(self):
        _, plain = self._run()
        _, on = self._run(gap_kind="whole_family")
        rs = [p for p in on if p.get("stage") == "run_start"][0]
        self.assertEqual(rs.pop("gap_kind"), "whole_family")
        self.assertEqual(plain, on)   # nothing but the run_start key differs
        with self.assertRaises(ValueError):
            E.Run(self.ad, self.gate, self.log, cand_cap=40, gap_kind="family")

    def test_hook_goes_first_and_is_admitted_as_supplied(self):
        s, recs = self._run(candidate_hook=[{"source": "manual", "diff": TOY_FIX}])
        hid = "h" + E.sha(TOY_FIX)[:16]
        rs = [p for p in recs if p.get("stage") == "run_start"][0]
        self.assertEqual(rs["candidate_hook"], [{"source": "manual", "diff_sha256": E.sha(TOY_FIX)}])
        orders = [p for p in recs if p.get("stage") == "order"]
        self.assertTrue(all(o["order"][0][0] == hid for o in orders if o["n_candidates"]), orders)
        att = [p for p in recs if p.get("stage") == "attempt" and p.get("admitted")]
        hook = [a for a in att if a["candidate"]["template"] == "hook"]
        self.assertEqual(len(hook), 1)
        self.assertEqual(hook[0]["candidate"]["meta"]["inputs"], {"value": "supplied"})
        self.assertEqual(hook[0]["candidate"]["meta"]["hook_source"], "manual")
        self.assertEqual(len(s["admitted"]), 2)   # the other gap still closes with the loop's own candidate
        self.assertTrue([p for p in recs if p.get("stage") == "hook_in" and p["n"] == 1])
        S.verify_chain(self.log)

    def test_wrong_hook_is_charged_and_rejected_like_any_candidate(self):
        s, recs = self._run(candidate_hook=[{"source": "stub", "diff": WRONG}])
        hid = "h" + E.sha(WRONG)[:16]
        ver = [p for p in recs if p.get("kind") == "candidate_verified" and p.get("candidate_id") == hid]
        self.assertTrue(ver and all(v["verdict"] == "INVALID" for v in ver), ver)
        self.assertEqual(len(s["admitted"]), 2)   # the loop's own candidates still close both gaps
        self.assertFalse([p for p in recs if p.get("stage") == "attempt" and p.get("admitted") and p["candidate"]["template"] == "hook"])


    def test_hook_charges_the_same_cap_as_loop_candidates(self):
        _, plain = self._run()
        _, on = self._run(candidate_hook=[{"source": "stub", "diff": WRONG}])
        hid = "h" + E.sha(WRONG)[:16]
        ch = [p for p in on if p.get("stage") == "charge" and p.get("candidate_id")]
        hook = [c for c in ch if c["candidate_id"] == hid]
        self.assertTrue(hook)
        for c in hook:   # the first candidate check of its gap, on the same cap as every loop candidate
            self.assertEqual(c["check_n"], min(x["check_n"] for x in ch if x["gap"] == c["gap"]))
            self.assertEqual(c["cap"], 40)
        for gap in {c["gap"] for c in hook}:
            n_on = sum(1 for c in ch if c["gap"] == gap)
            n_plain = sum(1 for p in plain if p.get("stage") == "charge" and p.get("candidate_id") and p["gap"] == gap)
            self.assertEqual(n_on, n_plain + 1)   # the hook costs exactly one more charged check on its gap


class LoadHook(unittest.TestCase):
    def test_reads_candidates_and_refuses_bad_files(self):
        d = tempfile.mkdtemp()
        good = os.path.join(d, "named_after_something.json")
        with open(good, "w") as f:
            json.dump({"candidates": [{"source": "struct0 some-family", "diff": "--- a/x\n+++ b/x\n"}]}, f)
        with open(good, "rb") as f:
            label = "hook-" + E.hashlib.sha256(f.read()).hexdigest()[:8]
        got = DR.load_hook(good)
        self.assertEqual(got, [{"source": label + "#0", "diff": "--- a/x\n+++ b/x\n"}])   # opaque: no file name, no given text
        for bad in ({}, {"candidates": []}, {"candidates": [{"diff": "not a diff"}]}, [],
                    {"candidates": [{"diff": "--- a/x\n"}] * (DR.HOOK_CAP + 1)}):
            p = os.path.join(d, "b.json")
            with open(p, "w") as f:
                json.dump(bad, f)
            with self.assertRaises(SystemExit):
                DR.load_hook(p)
        p = os.path.join(d, "six.json")
        with open(p, "w") as f:
            json.dump({"candidates": [{"diff": "--- a/x%d\n" % i} for i in range(DR.HOOK_CAP)]}, f)
        self.assertEqual(len(DR.load_hook(p)), DR.HOOK_CAP)


if __name__ == "__main__":
    unittest.main()
