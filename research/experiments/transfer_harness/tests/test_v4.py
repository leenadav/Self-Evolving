import os
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from transferx import kb as K, learner  # noqa: E402


class V4(unittest.TestCase):
    def setUp(self):
        learner.SET_RULE = "v2c"
        learner.set_variant("v2c")

    def tearDown(self):
        learner.set_variant("v2c")

    def test_range_of_margin_and_clipping(self):
        self.assertEqual(learner.range_of([10, 20], 3), (5, 25))      # spread 10, n=3 -> m=5
        self.assertEqual(learner.range_of([1, 2], 2), (0, 3))          # clipped at 0
        self.assertEqual(learner.range_of([250, 254], 2), (246, 255))  # clipped at 255
        self.assertEqual(learner.range_of([7, 7], 4), (7, 7))

    def test_v4a_run_evidence(self):
        cols = [(1, 1), (2, 2), (9, 8)]
        kb = K.KB()
        out, _ = learner._decide(cols, 2, kb, set())
        self.assertEqual(out[0][0], "C")                                 # v2c: n=2 constants allowed
        learner.set_variant("v4a")
        out, _ = learner._decide(cols, 2, kb, set())
        self.assertEqual([k for k, _ in out[:2]], ["C", "C"])           # run of 2 keeps constants
        out, _ = learner._decide([(1, 1), (9, 8)], 2, kb, set())
        self.assertEqual(out[0][0], "V")                                 # isolated constant at n=2 -> VAR
        out, _ = learner._decide([(1, 1, 1, 1), (9, 8, 7, 6)], 4, kb, set())
        self.assertEqual(out[0][0], "C")                                 # n>=4 keeps it

    def test_v4b_range_and_bits(self):
        learner.set_variant("v4b")
        out, _ = learner._decide([(60, 64, 62, 61, 63, 62)], 6, K.KB(), set())
        self.assertEqual(out[0][0], "R")
        lo, hi = out[0][1]
        self.assertLessEqual(lo, 60)
        self.assertGreaterEqual(hi, 64)
        mod = {"ell": 1, "segs": [("R", lo, hi)]}
        self.assertAlmostEqual(learner.uniform_bits(mod), 8 - __import__("math").log2(hi - lo + 1))
        self.assertTrue(learner.accepts(mod, bytes([lo])) and learner.accepts(mod, bytes([hi])))
        self.assertFalse(learner.accepts({"ell": 1, "segs": [("R", 5, 9)]}, bytes([10])))

    def test_v2c_never_emits_range(self):
        out, _ = learner._decide([(60, 64, 62)], 3, K.KB(), set())
        self.assertEqual(out[0][0], "V")


if __name__ == "__main__":
    unittest.main()
