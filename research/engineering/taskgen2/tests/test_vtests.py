import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import unittest
import errors as E
import pool as PL, spec as S, vocab as V, vtests as VT

VOC = V.make_dev(64)
SPEC = S.load(mode="test", seed="test-seed-vtests-not-a-dev-draw")


class VT_(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.plan, cls.train = PL.build(SPEC, VOC, "0")
        cls.test = PL.build(SPEC, VOC, "1")[1] + PL.build(SPEC, VOC, "2")[1]   # fresh task seeds, same declared sets: 256 tasks

    def test_leak_test_passes_on_taskgen2_dev_vocabulary(self):
        r = VT.leak_test(self.train, self.test, 64)
        self.assertFalse(r["fails"], r)
        self.assertAlmostEqual(r["best_constant_share"], 11 / 128, places=3)

    def test_leak_test_has_power_a_planted_marker_is_detected(self):
        def leaky(r):
            return ["marker:" + r["pids"][0]] * 60 + VT.tokens(r, VT._load(VT.MF9_PATH, VT.MF9_SHA, "m"))
        r = VT._leak_test(self.train, self.test, 64, leaky)
        self.assertTrue(r["fails"], r)

    def test_mf4_id_kinds_are_disjoint_across_the_chain(self):
        r = VT.mf4_check(self.train)
        self.assertTrue(r["disjoint"], r)
        self.assertEqual(r["kinds"], ["eng", "gap", "hid", "site"])

    def test_production_entry_has_no_tokenizer_parameter_and_names_it(self):
        import inspect
        self.assertNotIn("tok_fn", inspect.signature(VT.leak_test).parameters)
        self.assertEqual(VT.leak_test(self.train, self.test, 64)["tokenizer"], "mf9-form-tokens.v1")

    def test_needs_200_tasks(self):
        with self.assertRaises(E.Refusal):
            VT.leak_test(self.train, self.train, 64)


if __name__ == "__main__":
    unittest.main()
