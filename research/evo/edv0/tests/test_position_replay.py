"""position_replay.py (build sprint 1, PR C): ledger reading and the target id. The replay itself needs a clone and a build; it is
validated on a recorded dev run (PR body), not here."""
import hashlib
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from run import position_replay as PR   # noqa: E402


def rec(payload, kind="verification"):
    return json.dumps({"kind": kind, "payload": payload}) + "\n"


class Ledger(unittest.TestCase):
    def write(self, lines):
        fd, p = tempfile.mkstemp(suffix=".jsonl")
        with os.fdopen(fd, "w") as f:
            f.writelines(lines)
        self.addCleanup(os.remove, p)
        return p

    def test_reads_attempts_before_gap_and_matches_admissions(self):
        p = self.write([
            rec({"stage": "run_start", "tree": "t0", "cand_cap": 64}),
            rec({"artifact": {"payload": {"diff": "D1"}}}, kind="knowledge"),
            rec({"stage": "attempt", "gap": "Ga", "admitted": True, "label": "missing_capability", "tree_after": "t1"}),
            rec({"stage": "attempt", "gap": "Gb", "admitted": False, "label": "missing_capability"}),
            rec({"stage": "knowledge_hash", "gap": "Gc", "knowledge_sha256": "kh"}),
            rec({"stage": "order", "gap": "Gc", "order": [["o1", "t", {}], ["o2", "t", {}], ["o1", "t", {}]]}),
            rec({"stage": "attempt", "gap": "Gc", "admitted": False, "label": "missing_capability"}),
        ])
        start, before, kh, order = PR.read_ledger(p, "Gc")
        self.assertEqual(start["tree"], "t0")
        self.assertEqual([a["gap"] for a in before], ["Ga", "Gb"])
        self.assertEqual(before[0]["_diff"], "D1")
        self.assertNotIn("_diff", before[1])
        self.assertEqual(kh, "kh")
        self.assertEqual(order, ["o1", "o2", "o1"])

    def test_missing_gap_refused(self):
        p = self.write([rec({"stage": "run_start", "tree": "t0"}), rec({"stage": "attempt", "gap": "Ga", "admitted": False})])
        with self.assertRaises(SystemExit):
            PR.read_ledger(p, "Gz")

    def test_admission_count_mismatch_refused(self):
        p = self.write([rec({"stage": "run_start"}), rec({"stage": "attempt", "gap": "Ga", "admitted": True}),
                        rec({"stage": "attempt", "gap": "Gb", "admitted": False})])
        with self.assertRaises(SystemExit):
            PR.read_ledger(p, "Gb")

    def test_target_id_is_the_loop_id(self):
        d = "--- a/x.go\n+++ b/x.go\n@@ -1 +1 @@\n-a\n+b\n"
        self.assertEqual(PR.target_id(d), "o" + hashlib.sha256(d.encode()).hexdigest()[:16])


if __name__ == "__main__":
    unittest.main()
