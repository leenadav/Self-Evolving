"""The llm_proposer plug-in (POC). python3 -B tests/test_llm_proposer.py   (no model needed)"""
import hashlib
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from adapter.format.adapter import mutate
from core.questions import Checker
from learners.llm_proposer.language import Bound, Refused, Template
from learners.llm_proposer.proposer import ProposerLearner
from learners.llm_proposer.writers import lines
from unified.poc_llm import invent as I

KEY = lambda x: hashlib.sha256(x).hexdigest()[:16]


class Fixed:
    def __init__(self, L): self.L = L
    def write(self, files, info, n, r): return self.L


def learn(f, L):
    r = random.Random(1); o = Checker(I.Raw(f), 5000, KEY)
    return ProposerLearner(o, [f.make(r) for _ in range(5)], random.Random(2), lambda *a: None, Fixed(L), mutate, (.4, .7)).fit(), o


class T(unittest.TestCase):
    def test_language_refuses(self):
        for bad in ("b.__class__", "__import__('os')", "open('x')", "b ** 9 == 1", "(lambda: b)()", "b[0] == 'a'", "1 == 1", "b == [0] * 99999999", "exec(b)"):
            with self.assertRaises(Refused, msg=bad):
                Template(bad)

    def test_solver_finds_the_numbers(self):
        f = I.Format("a", ("T2", "T3")); r = random.Random(0); S = [f.make(r) for _ in range(5)]
        F, tried = Template("b[-1] == (sum(b[P:-1]) * A + C) % 256").fits(S, 60); self.assertTrue(F); self.assertEqual(tried, 32 * 65536)
        k = Bound(Template("b[-1] == (sum(b[P:-1]) * A + C) % 256").bind(F[0])); self.assertTrue(all(k.holds(f.make(r)) for _ in range(50))); self.assertFalse(any(k.holds(f.make(r, 1)) for _ in range(50)))

    def test_right_shape_learned_wrong_shape_not(self):
        f = I.Format("a", ("T2", "T3")); r = random.Random(9)
        good, o = learn(f, ["b[P] == (C - b[Q]) % 256"]); self.assertTrue(good.rules)
        self.assertTrue(all(not k.viol(f.make(r), None) for k in good.rules for _ in range(50))); self.assertTrue(all(any(k.viol(f.make(r, 0), None) for k in good.rules) for _ in range(50)))
        bad, _ = learn(f, ["b[P] == max(b)", "b[P] < 200", "b[0] == b[0]", "nonsense(", "b[P] == C"]); self.assertEqual(bad.rules, [])
        self.assertEqual(set(o.ledger.by_role()), {"propose"}); self.assertGreater(o.used, 0)

    def test_makers(self):
        r = random.Random(3)
        for f in I.test_formats(0, 2):
            self.assertTrue(all(f.ok(f.make(r)) for _ in range(10))); self.assertFalse(any(f.ok(f.make(r, i)) for i in (0, 1) for _ in range(10)))

    def test_lines(self):
        self.assertEqual(lines("<think>x == y</think>1. b[0] == 1\n- `b[1] == 2`\nhello"), ["b[0] == 1", "b[1] == 2"])


if __name__ == "__main__":
    unittest.main()
