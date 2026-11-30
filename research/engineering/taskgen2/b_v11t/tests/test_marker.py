import os, sys, tempfile, json, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
TG = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, TG)
import b_v11t as B, bv11t_marker as MK
import pool as PL, spec as S, vocab as V


class M(unittest.TestCase):
    def test_marker_sets_gap_rate_and_leaves_other_lines(self):
        sp = S.load(mode="test", seed="test-seed-not-a-dev-draw")
        _, tasks = PL.build(sp, V.make_dev(64))
        done = 0
        for t in tasks[32:80]:
            e, o = t["task"]["engine_src"], t["task"]["oracle_src"]
            gi = B.gap_index_from_diff(e, o)
            try:
                probes = [(m, l) for m, l, _ in t["parts"]["train"]]
                lines = B.condition_lines(e)
                new = MK.plant(e, o, probes, 0.5, "s", gi)
            except ValueError:
                continue   # gap line is a primitive-site form the marker does not cover; counted, not hidden
            before = B.truth_rates(lines, [m.hex() for m, _ in probes])
            after = B.truth_rates(lines, [m.hex() for m, _ in new])
            self.assertAlmostEqual(after[gi], 0.5, delta=0.06 + before[gi] * 0.5)
            self.assertGreaterEqual(after[gi], 0.5 - 0.01)
            for i in range(len(lines)):
                if i != gi:
                    self.assertLessEqual(abs(after[i] - before[i]), 0.06)
            self.assertEqual(len(new), len(probes)); done += 1
        self.assertGreater(done, 5)


if __name__ == "__main__":
    unittest.main()
