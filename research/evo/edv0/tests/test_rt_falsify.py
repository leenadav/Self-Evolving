"""Unit tests for redteam/rt_falsify.py on made-up rows (no real traffic)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from redteam import rt_falsify as R  # noqa: E402


class RtFalsifyTest(unittest.TestCase):
    def test_self_test(self):
        self.assertEqual(R.self_test(), 0)

    def test_generator_confound_detected(self):
        sd = R.source_disjoint(R._synthetic(), "PX", "generator")
        hit, tot = sd["pooled_recall"]
        self.assertLess(hit, tot)
        self.assertEqual(sd["bonferroni_alpha"], R.ALPHA / 2)

    def test_group_names_are_hashed(self):
        sd = R.source_disjoint(R._synthetic(), "PX", "stem")
        for g in sd["per_group"]:
            self.assertEqual(len(g["group"]), 10)
            self.assertNotIn("px", g["group"])

    def test_cp_lower_bounds(self):
        self.assertEqual(R.cp_lower(0, 5, 0.05), 0.0)
        self.assertLess(R.cp_lower(5, 10, 0.05), 0.5)
        self.assertGreater(R.cp_lower(9, 10, 0.05), 0.5)

    def test_variants_keep_length_and_read_bytes(self):
        rows = [r for r in R._synthetic() if r["label"] == "PX"]
        conj = [{"pred": "const", "offset": 2, "values": [1, 2]}, {"pred": "length_field", "offset": 3, "width": 2,
                                                                   "order": "big", "adjust": 0}]
        for v in R.ignored_byte_variants(rows, conj, per_row=2):
            parent = next(r for r in rows if r["input_id"] == v["rt_parent"])
            a, b = bytes.fromhex(parent["hex"]), bytes.fromhex(v["hex"])
            self.assertEqual(len(a), len(b))
            self.assertEqual(a[2:5], b[2:5])

    def test_refuses_target_off_list(self):
        import json
        import tempfile
        with tempfile.TemporaryDirectory() as d:
            t = os.path.join(d, "burned.json")
            with open(t, "w") as f:
                json.dump(["PY"], f)
            tr = os.path.join(d, "dev.jsonl")
            if hasattr(R.S, "_TEST_ALLOW"):
                R.S._TEST_ALLOW.add(tr)
            with open(tr, "w") as f:
                for r in R._synthetic():
                    f.write(json.dumps(r) + "\n")
            self.assertEqual(R.main(["source-disjoint", "--traffic", tr, "--targets", t, "--target", "PX"]), 2)


if __name__ == "__main__":
    unittest.main()
