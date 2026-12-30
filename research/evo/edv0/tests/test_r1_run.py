"""CF conditions on the R1 runner's ReserveChecker (unified/replay/r1_run.py): it only restricts the non-confirm roles to budget - K, never adds
a question or changes an answer; the confirm role still gets its K; counts, roles and ledger are the core's.
python3 -B tests/test_r1_run.py   (no invent.py, no oracle)"""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, os.path.join(ROOT, "unified", "replay")]

import r1_run as R  # noqa: E402
from core.questions import Checker  # noqa: E402


class Raw:
    def __init__(self): self.calls = 0
    def answer(self, xs): self.calls += len(xs); return [len(x) % 2 == 0 for x in xs]
    def close(self): pass


class Reserve(unittest.TestCase):
    def items(self, n, start=0): return [bytes([i % 256, i // 256]) + b"x" * (i % 3) for i in range(start, start + n)]

    def test_learner_cap_raises_on_first_ask_over_budget_minus_k(self):
        raw = Raw(); c = R.ReserveChecker(raw, 10, 3)
        self.assertEqual(c.left(), 7)
        c.many(self.items(7)); self.assertEqual((c.used, c.left()), (7, 0))
        with self.assertRaises(RuntimeError):
            c.many(self.items(1, 7))
        self.assertEqual((c.used, raw.calls), (7, 7))   # the refused ask added no question
        for role in ("propose", "repair"):
            with c.as_role(role), self.assertRaises(RuntimeError):
                c.many(self.items(1, 50))

    def test_confirm_still_gets_k(self):
        c = R.ReserveChecker(Raw(), 10, 3); c.many(self.items(7))
        with c.as_role("confirm"):
            self.assertEqual(c.left(), 3); c.many(self.items(3, 20))
            with self.assertRaises(RuntimeError):
                c.many(self.items(1, 30))
        self.assertEqual(c.used, 10)
        self.assertEqual(c.ledger.by_role()["confirm"]["questions"], 3)

    def test_answers_cache_and_ledger_equal_the_core_checker(self):
        xs = self.items(6)
        a, b = R.ReserveChecker(Raw(), 100, 10), Checker(Raw(), 100)
        self.assertEqual(a.many(xs + xs[:2]), b.many(xs + xs[:2]))
        self.assertEqual((a.used, a.ledger.digest(), a.ledger.by_role()), (b.used, b.ledger.digest(), b.ledger.by_role()))

    def test_k_formula(self):
        self.assertEqual((R.k_for(5000), R.k_for(50000), R.k_for(500000)), (225, 270, 315))


if __name__ == "__main__":
    res = unittest.main(exit=False, verbosity=1).result
    print("OK" if res.wasSuccessful() else "FAIL")
