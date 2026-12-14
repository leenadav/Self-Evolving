"""dev_gaps/ledger_norm.py: only the listed timing keys are dropped (14 Dec, CF note on #463: the old ^time regex also dropped the
tally key timeout_budget, so a b6-style identity could not see a change in it)."""
import io
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
EDV0 = os.path.dirname(HERE)
sys.path.insert(0, EDV0)
from dev_gaps import ledger_norm as LN   # noqa: E402

WORK = "/scratch/w1"


def ledger(over=None):
    """A small ledger: run_start, a charge, an attempt with its tally, a build with a duration, a replay timeout."""
    recs = [
        {"kind": "verification", "payload": {"stage": "run_start", "tree": "abc", "wall_t": 1.0, "adapter_meta": {"work": WORK + "/adapter"}},
         "entry_sha256": "e1", "prev": None},
        {"kind": "verification", "payload": {"stage": "charge", "gap": "G1", "check_n": 1, "cpu_s": 0.4}, "entry_sha256": "e2", "prev": "e1"},
        {"kind": "verification", "payload": {"stage": "build", "seconds": 12.5, "artifact": WORK + "/cand/00001/artifact"},
         "entry_sha256": "e3", "prev": "e2"},
        {"kind": "verification", "payload": {"stage": "replay_timeout", "gap": "G1", "candidate_id": "o1",
                                             "replay_timeout": {"seconds": 300, "artifact_sha256": "aa"}}, "entry_sha256": "e4", "prev": "e3"},
        {"kind": "verification", "payload": {"stage": "attempt", "gap": "G1", "outcome": "timeout_budget",
                                             "tally": {"built": 1, "replay_timeout": 1, "timeout_budget": True}, "started": "10:00:00Z",
                                             "ended": "10:05:00Z"}, "entry_sha256": "e5", "prev": "e4"},
    ]
    for (i, path), v in (over or {}).items():
        cur = recs[i]["payload"]
        for k in path[:-1]:
            cur = cur[k]
        cur[path[-1]] = v
    return recs


def normed(recs, work=WORK):
    return [LN.norm({k: v for k, v in r.items() if k not in ("entry_sha256", "prev")}, work) for r in recs]


def identical(a, b):
    return json.dumps(normed(a), sort_keys=True) == json.dumps(normed(b), sort_keys=True)


class Identity(unittest.TestCase):
    def test_differ_only_in_timeout_budget_fails(self):
        self.assertFalse(identical(ledger(), ledger({(4, ("tally", "timeout_budget")): False})))

    def test_differ_only_in_timestamps_and_timings_passes(self):
        other = ledger({(0, ("wall_t",)): 99.0, (1, ("cpu_s",)): 7.7, (2, ("seconds",)): 3.1,
                          (4, ("started",)): "11:00:00Z", (4, ("ended",)): "11:09:00Z"})
        self.assertTrue(identical(ledger(), other))

    def test_differ_only_in_work_dir_passes(self):
        other = json.loads(json.dumps(ledger()).replace(WORK, "/scratch/w2"))
        self.assertEqual(json.dumps(normed(ledger()), sort_keys=True), json.dumps(normed(other, "/scratch/w2"), sort_keys=True))

    def test_configured_replay_cap_is_compared(self):
        self.assertFalse(identical(ledger(), ledger({(3, ("replay_timeout", "seconds")): 120})))

    def test_measured_seconds_elsewhere_is_dropped(self):
        self.assertNotIn("seconds", normed(ledger())[2]["payload"])

    def test_timing_like_counts_and_flags_are_kept(self):
        for k in ("timeout_budget", "timeout", "timed_out", "timeout_seconds", "timeout_s", "replay_timeouts", "edit_site"):
            self.assertFalse(LN.is_timing(k), k)

    def test_new_rule_drops_a_subset_of_the_old(self):
        self.assertEqual([k for k in sorted(LN.TIMING_KEYS - LN.ADDED_TIMING_KEYS) if not LN.OLD_TIMING.search(k)], [])
        self.assertLessEqual(LN.ADDED_TIMING_KEYS, LN.TIMING_KEYS)

    def test_old_rule_would_have_hidden_timeout_budget(self):
        self.assertTrue(LN.OLD_TIMING.search("timeout_budget"))


class Cli(unittest.TestCase):
    def test_cli_reports_kept_timing_like_keys(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "run.jsonl")
            with open(p, "w") as f:
                for r in ledger():
                    f.write(json.dumps(r) + "\n")
            r = subprocess.run([sys.executable, "-B", os.path.join(EDV0, "dev_gaps", "ledger_norm.py"), p, WORK], capture_output=True,
                               text=True, check=True)
            info = json.loads(r.stderr.strip().splitlines()[-1])
            self.assertEqual(info["records"], 5)
            self.assertEqual(info["kept_timing_like"].get("timeout_budget"), 1)
            self.assertEqual(info["dropped_keys"].get("seconds"), 1)   # the build's; the replay cap is kept
            self.assertEqual(info["kept_timing_like"].get("seconds"), 1)
            self.assertEqual(info["unlisted_timing_like"], [])   # timeout_budget and the replay cap are listed as kept
            self.assertEqual(info["wall_seconds_not_configured"], [])
            out = [json.loads(x) for x in io.StringIO(r.stdout)]
            self.assertTrue(out[4]["payload"]["tally"]["timeout_budget"])
            self.assertIn("<WORK>", out[2]["payload"]["artifact"])


if __name__ == "__main__":
    unittest.main()
