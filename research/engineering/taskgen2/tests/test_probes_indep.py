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
        return PR.make_part(self.task, random.Random("t"), 180, self.eng, self.ora, indep_share=share, part_seed="ps")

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

    def test_indep_probes_do_not_depend_on_the_task(self):
        a = PR.indep_probes("seed-x", 20)
        self.assertEqual(a, PR.indep_probes("seed-x", 20))
        self.assertNotEqual(a, PR.indep_probes("seed-y", 20))
        # same part seed, two tasks with different gaps: the independent probes inside make_part are byte-identical
        spec = S.load(mode="test", seed="test-seed-not-a-dev-draw")
        _, tasks = PL.build(spec, V.make_dev(64))
        t2 = tasks[7]["task"]
        e2, o2 = staticmethod(EM.compile_src(t2["engine_src"])), staticmethod(EM.compile_src(t2["oracle_src"]))
        p1 = PR.make_part(self.task, random.Random("a"), 180, self.eng, self.ora, indep_share=0.125, part_seed="same")
        p2 = PR.make_part(t2, random.Random("b"), 180, e2.__func__, o2.__func__, indep_share=0.125, part_seed="same")
        i1 = [(m, t) for m, _, t in p1 if t.startswith("indep")]
        i2 = [(m, t) for m, _, t in p2 if t.startswith("indep")]
        self.assertEqual(i1, i2)
        self.assertEqual(len(i1), round(0.125 * 168))
        self.assertTrue(any(len(set(m)) < len(m) - 1 for m, t in i1 if t == "indep:extreme"))


class TagsCarryNoLabelInfo(unittest.TestCase):
    def test_site_witnesses_have_a_label_free_tag_and_c_L_does_not_point_at_the_gap(self):
        import statistics as st
        spec = S.load(mode="test", seed="test-seed-not-a-dev-draw")
        _, tasks = PL.build(spec, V.make_dev(64))
        diffs = []
        for t in tasks:
            tr = t["parts"]["train"]
            self.assertEqual(sum(1 for _, _, g in tr if g == "site"), PR.N_SITE)
            c = {l: 0 for l in t["task"]["labels"] if l != "unknown"}
            for _, _, g in tr:
                if g[:4] in ("pos:", "mut:"):
                    c[g[4:]] += 1
            gl = {x["label"] for x in t["task"]["sites"]}
            diffs.append(st.mean(c[g] for g in gl) - st.mean(c.values()))
        self.assertLess(abs(st.mean(diffs)), 3 * st.stdev(diffs) / len(diffs) ** 0.5)


if __name__ == "__main__":
    unittest.main()
