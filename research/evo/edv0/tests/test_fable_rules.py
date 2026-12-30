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
        spec = LearnerSpec("fable", lambda c, s, rng, say: FableRulesLearner(FD, rs, "fa", lambda x: x, targets=["fa", "fb", "fc"]))
        eng = UnifiedEngine([spec], Config({"fable": True}, K=0, N_max=None), ck).run([], random.Random(0))
        try:
            ln = eng.learners[0]
            self.assertEqual(ln.info["selftest_mismatches"], 0); self.assertEqual(ck.used, 0)       # asks the checker nothing
            self.assertGreater(len(ln.emitted()), 0)
            self.assertGreater(len(ln.emitted()), 100)     # the inner-family cross-validation ran (with no other target it would emit only the final fits: the bug the KH's counts-only record showed)
            if ln.text:
                self.assertEqual(len(eng.closed), 1)
                own = ("tcp", rs[0][2]); self.assertFalse(eng.verdict(own).why)     # an own-family training row is accepted by its rule
                self.assertEqual(sorted(ln.view(own)), [ln.text])
        finally:
            for ln in eng.learners:
                ln.close()

    def test_state_is_the_same_under_two_hash_seeds(self):
        """The rule text and the emitted texts must not depend on PYTHONHASHSEED (the smallest family had a different rule text in every process: repr of a frozenset of strings)."""
        r = random.Random(11); rs = []
        for t, word in (("fa", b"GET /a?x="), ("fb", b"POST /b HTTP/1.1 q="), ("fc", b"HEAD /cc ")):
            for i in range(9):
                rs.append((t, "tcp", word + bytes(r.choice(b"abcdefgh=<>?:") for _ in range(10 + i))))
        out = []
        old = os.environ.get("PYTHONHASHSEED")
        try:
            for seed in ("1", "2"):
                os.environ["PYTHONHASHSEED"] = seed
                ck = Checker(Oracle(), 100)
                spec = LearnerSpec("fable", lambda c, s, rng, say: FableRulesLearner(FD, rs, "fa", lambda x: x, targets=["fa", "fb", "fc"]))
                eng = UnifiedEngine([spec], Config({"fable": True}, K=0, N_max=None), ck).run([], random.Random(0))
                try:
                    out.append((eng.learners[0].text, sorted(eng.learners[0].emitted()), eng.list_hash()))
                finally:
                    for ln in eng.learners:
                        ln.close()
        finally:
            if old is None:
                os.environ.pop("PYTHONHASHSEED", None)
            else:
                os.environ["PYTHONHASHSEED"] = old
        self.assertEqual(out[0], out[1])

    def test_server_emitted_count_equals_the_dry_run_bound_for_the_same_rows(self):
        """The counts-only bound (learners/fable/bound.py via combined_counts.fable_counts) and the scored plug-in must count the same texts: same rows, same targets."""
        import sys, tempfile
        sys.path[:0] = [os.path.join(os.path.dirname(FD), "unified", "dryrun")]
        import combined_counts as CC
        its = {t: [("tcp", b) for b in [r[2] for r in rows() if r[0] == t]] for t in ("fa", "fb", "fc")}
        with tempfile.TemporaryDirectory() as d:
            bound, _ = CC.fable_counts(its, ["fa", "fb"], d)
        rs = [(t, tr, b) for t in sorted(its) for tr, b in its[t]]
        ln = FableRulesLearner(FD, rs, "fa", lambda x: x, targets=["fa", "fb"]).fit()
        try:
            self.assertEqual(len(ln.emitted()), bound["fa"]["distinct_texts_with_final"])
        finally:
            ln.close()


if __name__ == "__main__":
    unittest.main()
