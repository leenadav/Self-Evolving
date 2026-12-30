"""Self-test of the D2 bars as coded in unified/replay/d2_dry.py judge() (synthetic counts only). python3 -B tests/test_d2_judge.py"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "unified", "replay")]
import d2_dry as D  # noqa: E402


def b(kind, seed, a_k, b_k, odd=10, hold=0, capA=False, capB=False, same=True):
    return dict(kind=kind, seed=seed, arms=dict(
        A=dict(admitted_kinds=a_k, work_capped=capA, composition_admitted_sha="x"),
        B=dict(admitted_kinds=b_k, work_capped=capB, composition_admitted_sha="x" if same else "y", fill=dict(accepted_odd=odd), holdout_fires=hold)))


class Judge(unittest.TestCase):
    def test_pass(self):
        J = D.judge([b("r", 1, 100, 10), b("r", 2, 100, 10)])
        self.assertEqual(J["verdict"], "PASS", J)

    def test_vacuous_2b_is_said(self):
        J = D.judge([b("r", 1, 100, 0), b("r", 2, 100, 0)])
        self.assertEqual(J["verdict"], "PASS"); self.assertIn("2b vacuous, B admitted 0", J["why"])

    def test_capped_in_b_only_is_not_counted(self):   # CF point 1: no vacuous pass from B capping
        J = D.judge([b("r", 1, 100, 0, capB=True), b("r", 2, 100, 10), b("r", 3, 100, 10)])
        self.assertEqual(J["counted"], ["r_2", "r_3"]); self.assertEqual(J["capped_in_one_arm_only"], ["r_1"])

    def test_not_exercised(self):
        self.assertEqual(D.judge([b("r", 1, 500, 1)])["verdict"], "NOT EXERCISED")              # fewer than 2 builds
        self.assertEqual(D.judge([b("r", 1, 40, 0), b("r", 2, 40, 0)])["verdict"], "NOT EXERCISED")   # floor N0
        self.assertEqual(D.judge([b("r", 1, 100, 1, odd=5), b("r", 2, 100, 1, odd=5)])["verdict"], "NOT EXERCISED")  # 2b minimum

    def test_misses(self):
        self.assertEqual(D.judge([b("r", 1, 100, 30), b("r", 2, 100, 30)])["verdict"], "MISS")            # bar 2
        self.assertEqual(D.judge([b("r", 1, 100, 20, hold=3), b("r", 2, 100, 20, hold=3)])["verdict"], "MISS")   # bar 2b
        self.assertEqual(D.judge([b("r", 1, 100, 10, same=False), b("r", 2, 100, 10)])["verdict"], "MISS")  # bar 3


if __name__ == "__main__":
    unittest.main()
