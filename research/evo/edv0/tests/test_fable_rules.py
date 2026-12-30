import os
import random
import unittest

from core.engine import Config, LearnerSpec, UnifiedEngine
from core.questions import Checker
from learners.fable.rules_plugin import FableRulesLearner

FD = os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "fable_dev")


def rows():
    r = random.Random(7); out = []
    for t, hd in (("fa", 1), ("fb", 2), ("fc", 3)):
        for i in range(8):
            out.append((t, "tcp", bytes([hd]) + bytes(r.randrange(40, 120) for _ in range(8 + i))))
    return out


class Oracle(object):
    def answer(self, items): return [True for _ in items]
    def close(self): pass


class T(unittest.TestCase):
    def test_rule_candidate_evaluator_selftest_and_no_questions(self):
        rs = rows(); ck = Checker(Oracle(), 100)
        spec = LearnerSpec("fable", lambda c, s, rng, say: FableRulesLearner(FD, rs, "fa", lambda x: x))
        eng = UnifiedEngine([spec], Config({"fable": True}, K=0, N_max=None), ck).run([], random.Random(0))
        try:
            ln = eng.learners[0]
            self.assertEqual(ln.info["selftest_mismatches"], 0); self.assertEqual(ck.used, 0)       # asks the checker nothing
            self.assertGreater(len(ln.emitted()), 0)
            if ln.text:
                self.assertEqual(len(eng.closed), 1)
                own = ("tcp", rs[0][2]); self.assertFalse(eng.verdict(own).why)     # an own-family training row is accepted by its rule
                self.assertEqual(sorted(ln.view(own)), [ln.text])
        finally:
            for ln in eng.learners:
                ln.close()


if __name__ == "__main__":
    unittest.main()
