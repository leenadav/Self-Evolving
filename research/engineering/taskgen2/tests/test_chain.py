import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import unittest
import errors as E
import chain as C, vocab as V

PIDS = [e["pid"] for e in V.make_dev(64)]


class Chain(unittest.TestCase):
    def test_constraints_hold_over_many_plan_seeds(self):
        for s in range(300):
            for h, d in ((12, 8), (16, 0), (8, 16)):
                p = C.plan_a(PIDS, s, h, d)
                self.assertTrue(C.check(p))
                st = C.statistic(p)
                self.assertGreaterEqual(st["min_earlier"], 2)
                self.assertEqual(st["tasks_with_less_than_2"], 0)
                self.assertEqual(st["plantings"], 128)

    def test_decoys_only_in_cycle_one_and_once(self):
        p = C.plan_a(PIDS, 5, 12, 8)
        flat = [x for cyc in p["cycles"] for t in cyc for x in t]
        for dcy in p["decoys"]:
            self.assertEqual(flat.count(dcy), 1)
            self.assertIn([dcy], p["cycles"][0])
        for h in p["hubs"]:
            self.assertEqual(sum(t == [h] for t in p["cycles"][0]), 2)

    def test_statistic_matches_the_counts_in_the_design_note(self):
        st = C.statistic(C.plan_a(PIDS, 1, 12, 8))
        self.assertEqual(st["min_earlier"], 2)
        self.assertGreaterEqual(st["median_earlier"], 4.0)
        self.assertAlmostEqual(st["best_constant_share"], (128 - 8) / 12 / 128, delta=0.02)

    def test_plan_b_two_primitives_per_task(self):
        for s in range(200):
            p = C.plan_b(PIDS, s, 16, 32)
            self.assertTrue(C.check(p))
            st = C.statistic(p)
            self.assertGreaterEqual(st["min_earlier"], 2)
            self.assertEqual(st["plantings"], 256)
            self.assertTrue(all(len(t) == 2 for cyc in p["cycles"] for t in cyc))
        self.assertEqual(C.statistic(C.plan_b(PIDS, 1, 16, 32))["distinct_planted"], 48)

    def test_bad_parameters_are_refused(self):
        with self.assertRaises(E.Refusal):
            C.plan_a(PIDS, 1, 16, 8)     # 2h + d = 40, not 32
        with self.assertRaises(E.Refusal):
            C.plan_a(PIDS[:10], 1, 12, 8)

    def test_deterministic(self):
        self.assertEqual(C.plan_a(PIDS, 9), C.plan_a(PIDS, 9))


if __name__ == "__main__":
    unittest.main()
