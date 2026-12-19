#!/usr/bin/env python3
"""SCOUT-AFD-1 tests (invented data only)."""
import argparse
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import afd1  # noqa: E402
import selb_data  # noqa: E402
sys.path.insert(0, os.path.join(afd1.selb_run.FABLE, "tests"))
import test_protocol as tp  # noqa: E402
from fdata import tok  # noqa: E402


class T(unittest.TestCase):
    def test_scout_toy(self):
        s, k, kind = afd1.afd_score(["k1", "k1", "k2", "k2"], ["a", "a", "b", "b"])
        self.assertAlmostEqual(s, 2 / 3)
        self.assertEqual((k, kind), (4, "exact"))

    def test_unique_key_scores_zero(self):
        s, _, _ = afd1.afd_score([1, 2, 3, 4, 5], ["a", "b", "a", "b", "c"])
        self.assertLessEqual(abs(s), afd1.ZERO_TOL)

    def test_constant_output_not_scored(self):
        self.assertIsNone(afd1.afd_score([1, 2, 3], [7, 7, 7]))

    def test_sampled_null_deterministic(self):
        xs, ys = [i % 3 for i in range(9)], [i % 3 for i in range(9)]
        a = afd1.afd_score(xs, ys, "s")
        self.assertEqual(a, afd1.afd_score(xs, ys, "s"))
        self.assertEqual(a[2], "sampled")
        self.assertGreater(a[0], 0.5)

    def test_mappings_eligibility(self):
        L = ("lset", frozenset((10,)))
        conj = [("kif", ("kb", 0, 1), ("lset", frozenset((10,)))), ("kif", ("kb", 0, 2), ("lset", frozenset((12,)))),
                ("kif", ("kb", 1, 1), L), ("kif", ("kb", 2, 1), ("b", 5, frozenset((3,)))),
                ("kif", ("kb", 2, 2), ("b", 5, frozenset((3,)))), ("kif", ("ktr", "udp"), L), ("b", 0, frozenset((1, 2)))]
        m = afd1.mappings(conj)
        self.assertEqual(list(m), [(0, "len")])     # one-way implication, constant output and transport key skipped

    def test_verdict_one_family_gain_fails(self):
        base = {"0a12656f": {"tp": 31, "fpb": 1, "fpo": 0}, "x": {"tp": 1, "fpb": 0, "fpo": 0}, "y": {"tp": 0, "fpb": 0, "fpo": 0}}
        afd = {"0a12656f": {"tp": 38, "fpb": 1, "fpo": 0}, "x": {"tp": 2, "fpb": 0, "fpo": 0}, "y": {"tp": 0, "fpb": 0, "fpo": 0}}
        pb = {"tp": 32, "fpb": 1, "fpo": 0}
        pa = {"tp": 40, "fpb": 1, "fpo": 0}
        self.assertFalse(afd1.verdict(pb, pa, base, afd)[0])        # +8, 2 families, but only +1 outside 0a12656f
        afd["x"]["tp"], afd["0a12656f"]["tp"], pa["tp"] = 5, 35, 40
        self.assertTrue(afd1.verdict(pb, pa, base, afd)[0])

    def test_run_synthetic(self):
        tmp = tempfile.mkdtemp()
        path = os.path.join(tmp, "t.jsonl")
        with open(path, "w") as fh:
            for r in tp.synth_rows():
                fh.write(json.dumps(r) + "\n")
        selb_data.FINAL, selb_data.DESIGN, selb_data.EXPECT_REFUSED = (tok("fam5"),), tuple(tok(f) for f in tp.FAMS[:5]), None
        a = argparse.Namespace(traffic=path, out=os.path.join(tmp, "o"), procs=2, no_sha_check=True)
        afd1.run(a)
        o = json.load(open(os.path.join(tmp, "o", "afd1.json")))
        self.assertEqual(len(o["fams"]), 5)
        for f in o["fams"]:
            for p, r in f["points"].items():
                self.assertEqual(len(r["diag"]), 5)
                self.assertEqual(len(r["afd_folds"]), 5)
                if all(d["status"] != "pruned" for d in r["diag"]):
                    self.assertEqual(r["base"], r["afd"])
        with self.assertRaises(SystemExit):            # runs once
            afd1.run(a)


if __name__ == "__main__":
    unittest.main()
