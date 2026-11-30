import os, sys, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import unittest
import pool as PL, spec as S, vocab as V, probes as PR, engine_model as EM


class Indep(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        spec = S.load(mode="test", seed="test-seed-not-a-dev-draw")
        _, tasks = PL.build(spec, V.make_dev(64))
        cls.task = tasks[0]["task"]
        cls.eng = staticmethod(EM.compile_src(cls.task["engine_src"])); cls.ora = staticmethod(EM.compile_src(cls.task["oracle_src"]))

    def part(self, share):
        return PR.make_part(self.task, random.Random("t"), 180, self.eng, self.ora, indep_share=share)

    def test_default_has_no_indep_probes_and_is_unchanged(self):
        a = self.part(0.0)
        b = PR.make_part(self.task, random.Random("t"), 180, self.eng, self.ora)
        self.assertEqual(a, b)
        self.assertFalse(any(t.startswith("indep") for _, _, t in a))

    def test_share_gives_tagged_rule_free_probes_with_labels_and_extremes(self):
        p = self.part(0.25)
        ind = [(m, t) for m, _, t in p if t.startswith("indep")]
        self.assertEqual(len(p), 180)
        self.assertEqual(len(ind), round(0.25 * (180 - PR.N_SITE)))
        self.assertEqual({t for _, t in ind}, {"indep:extreme", "indep:uniform"})
        self.assertTrue(any(b in PR.BOUNDARY for m, t in ind if t == "indep:extreme" for b in m))
        self.assertTrue(all(l == self.ora(m) for m, l, _ in p))


if __name__ == "__main__":
    unittest.main()
