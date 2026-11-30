"""Conformance (CF requirement 6): for every task the generator emits, the label in the probe files equals the label function of the SPEC. The spec's label function is the rule objects (engine_model.classify_rules, evaluated
directly on forms, no source text); the executed oracle.py and engine.py sources must agree with it on every probe and on random messages, for every atom kind and for primitive-free tasks, and a corrupted probe label must be caught.
Dev vocabulary and a test plan seed only."""
import os, random, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import unittest
import engine_model as EM, errors as E, plant as P, pool as PL, spec as S, vocab as V

VOC = V.make_dev(64)


class Conformance(unittest.TestCase):
    def test_every_probe_label_of_a_whole_chain_equals_the_rule_object_label(self):
        plan, tasks = PL.build(S.load(mode="test", seed="test-seed-conformance-not-a-dev-draw"), VOC)
        self.assertEqual(PL.conformance(tasks), 0)
        self.assertEqual(len(tasks), 128)

    def test_sources_agree_with_rule_objects_on_random_messages_for_every_atom_kind_and_primitive_free_tasks(self):
        rng = random.Random("conformance-random")
        for kind in V.ATOM_KINDS + (None,):
            pids = [] if kind is None else [next(e["pid"] for e in VOC if e["atom_kind"] == kind)]
            for seed in range(25):
                t = P.make_task("c%d" % seed, VOC, pids)
                ora, eng = EM.compile_src(t["oracle_src"]), EM.compile_src(t["engine_src"])
                for _ in range(400):
                    m = bytes(rng.randrange(256) for _ in range(rng.randrange(0, t["L"] + 8)))
                    self.assertEqual(ora(m), EM.classify_rules(t["rules_oracle"], m), (kind, seed))
                    self.assertEqual(eng(m), EM.classify_rules(t["rules_engine"], m), (kind, seed))
                for i in range(len(t["labels"])):
                    for _ in range(50):
                        m = EM.build_witness(t["rules_oracle"][i][1], t["L"], rng)
                        self.assertEqual(ora(m), EM.classify_rules(t["rules_oracle"], m))

    def test_a_corrupted_probe_label_is_caught(self):
        plan, tasks = PL.build(S.load(mode="test", seed="test-seed-conformance-neg-not-a-dev-draw"), VOC)
        r = tasks[5]
        m, lab, tag = r["parts"]["train"][0]
        r["parts"]["train"][0] = (m, "not-a-label", tag)
        self.assertGreater(PL.conformance([r]), 0)

    def test_a_wrong_rule_object_is_caught(self):
        plan, tasks = PL.build(S.load(mode="test", seed="test-seed-conformance-neg2-not-a-dev-draw"), VOC)
        r = tasks[7]
        lab, forms = r["task"]["rules_oracle"][0]
        forms = [dict(f) for f in forms]
        next(f for f in forms if "k" in f)["k"] ^= 1                                    # the rule objects now disagree with the executed oracle on every witness of that label
        r["task"]["rules_oracle"][0] = (lab, forms)
        self.assertGreater(PL.conformance([r]), 0)


if __name__ == "__main__":
    unittest.main()
