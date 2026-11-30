import os, sys, unittest, random
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import delta_struct as A, delta_struct_check as B


def spec(levels, y):
    return {"levels": levels, "y": y}


class T(unittest.TestCase):
    def test_known_values(self):
        a = A.information(spec([2, 2], {"type": "and"}))        # why AND is rejected: Δ far above 0.05 per single feature
        self.assertAlmostEqual(a["H_Y"], 0.8112781244591328, places=12)
        self.assertAlmostEqual(a["max_I_single"], 0.31127812445913283, places=12)
        self.assertAlmostEqual(a["delta_struct"], 0.5, places=12)
        p2 = A.information(spec([2, 2], {"type": "parity"}))
        self.assertAlmostEqual(p2["H_Y"], 1.0, places=12); self.assertAlmostEqual(p2["max_I_single"], 0.0, places=12); self.assertAlmostEqual(p2["delta_struct"], 1.0, places=12)
        p3 = A.information(spec([2, 2, 2], {"type": "parity", "c": 1}))
        self.assertAlmostEqual(p3["delta_struct"], 1.0, places=12); self.assertAlmostEqual(p3["max_I_single"], 0.0, places=12)
        s = A.information(spec([2, 2, 2], {"type": "single", "i": 1}))   # placebo: Δ_struct = 0 exactly
        self.assertAlmostEqual(s["delta_struct"], 0.0, places=12); self.assertAlmostEqual(s["I_single"][1], 1.0, places=12)

    def test_implementations_agree_to_1e9_on_many_specs(self):
        rng = random.Random(3); n = 0
        for _ in range(120):
            k = rng.choice([1, 2, 3])
            levels = [rng.choice([2, 2, 3, 4, 6, 8]) for _ in range(k)]
            t = rng.choice([{"type": "parity", "c": rng.randrange(2)}, {"type": "single", "i": rng.randrange(k)}, {"type": "and"}])
            a, b = A.information(spec(levels, t)), B.information(spec(levels, t))
            for key in ("H_Y", "I_joint", "max_I_single", "delta_struct"):
                self.assertAlmostEqual(a[key], b[key], delta=1e-9)
            for u, v in zip(a["I_single"], b["I_single"]):
                self.assertAlmostEqual(u, v, delta=1e-9)
            n += 1
        self.assertEqual(n, 120)

    def test_design_targets_for_k2_and_k3_parity(self):
        for levels in ([2, 2], [4, 4], [2, 2, 2], [2, 4, 8]):
            a = A.information(spec(levels, {"type": "parity", "c": 0}))
            self.assertGreaterEqual(a["delta_struct"], 0.9 * a["H_Y"])
            self.assertLessEqual(a["max_I_single"], 0.05)

    def test_refuses_huge_spaces(self):
        with self.assertRaises(ValueError):
            A.information(spec([256, 256, 256], {"type": "parity"}))


if __name__ == "__main__":
    unittest.main()
