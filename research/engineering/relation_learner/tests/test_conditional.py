import os, sys, unittest
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import relation_learner as R
import conditional as C
import synth


class Conditional(unittest.TestCase):
    def setUp(self):
        C.set_posthoc(True)

    def admitted(self, kind, seed, **kw):
        v, i, tr, cd = synth.plant_conditional(kind, seed, **kw)
        return [r for r in C.mine_conditional(v, i) if r["status"] == "admitted"], tr, cd

    def test_planted_condition_is_recovered_with_selector_and_values(self):
        for kind, seed in (("affine", 800), ("xor", 800)):
            rel, tr, cd = self.admitted(kind, seed)
            self.assertTrue(any(synth.matches_conditional(r, tr, cd) for r in rel), kind)
            for r in rel:
                self.assertTrue(r["conditional"])
                self.assertEqual(r["provenance"]["acquired_from"], "observation")
                self.assertFalse(r["provenance"]["host_extracted"])
                self.assertLess(r["condition"]["outside_support"], 0.5)
                self.assertGreaterEqual(r["condition"]["inside_support"], 0.9)

    def test_relation_on_all_views_is_unconditional_not_conditional(self):
        v, i, tr, cd = synth.plant_conditional("affine", 900, whole=True)
        self.assertEqual([r for r in C.mine_conditional(v, i) if r["status"] == "admitted"], [])
        self.assertTrue(any(synth.matches(r, tr) for r in R.mine(v, i, types=C.COND_TYPES)))

    def test_nothing_on_random_bytes(self):
        for kind in ("affine", "xor"):
            rel, _, _ = self.admitted(kind, 1000, null=True)
            self.assertEqual(rel, [])

    def test_condition_in_one_lineage_is_not_admitted(self):
        rel, _, _ = self.admitted("affine", 1100, one_lineage=True)
        self.assertEqual(rel, [])

    def test_selector_may_not_read_the_target_field(self):
        # a length field whose high bytes are zero exactly where the relation holds must not serve as its own selector
        v, i, tr, cd = synth.plant_conditional("length", 802)
        C.set_posthoc(True)
        for r in C.mine_conditional(v, i):
            if r["status"] == "admitted":
                self.assertEqual(r["condition"]["selector_offset"], cd["selector_offset"])


if __name__ == "__main__":
    unittest.main()
