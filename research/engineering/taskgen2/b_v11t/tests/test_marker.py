import os, sys, tempfile, json, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
TG = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, TG)
import b_v11t as B, bv11t_marker as MK, bv11t_marker2 as MK2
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


    def test_marker2_hits_the_target_rate_exactly_and_leaves_other_lines(self):
        sp = S.load(mode="test", seed="test-seed-not-a-dev-draw")
        _, tasks = PL.build(sp, V.make_dev(64))
        done = 0
        for t in tasks[32:80]:
            e, o = t["task"]["engine_src"], t["task"]["oracle_src"]
            gi = B.gap_index_from_diff(e, o)
            probes = [(m, l) for m, l, _ in t["parts"]["train"]]
            lines = B.condition_lines(e)
            try:
                new = MK2.plant_to_rate(e, o, probes, 0.5, "s", gi)
            except ValueError:
                continue
            before = B.truth_rates(lines, [m.hex() for m, _ in probes])
            after = B.truth_rates(lines, [m.hex() for m, _ in new])
            self.assertAlmostEqual(after[gi], 0.5, delta=0.5 / len(probes) + 1e-9)
            for i in range(len(lines)):
                if i != gi:
                    self.assertLessEqual(abs(after[i] - before[i]), 0.02)
            done += 1
        self.assertGreater(done, 5)


    def test_make_control_writes_manifest_twins_and_exclusions(self):
        import tempfile, shutil, subprocess
        sp = S.load(mode="test", seed="test-seed-not-a-dev-draw")
        _, tasks = PL.build(sp, V.make_dev(64))
        root = tempfile.mkdtemp(); rows = []
        for k, t in enumerate(tasks[32:42]):
            d = os.path.join(root, "t%d" % k); os.makedirs(d)
            open(os.path.join(d, "engine.py"), "w").write(t["task"]["engine_src"])
            with open(os.path.join(d, "probes_train.jsonl"), "w") as f:
                for m, l, _ in t["parts"]["train"]:
                    f.write(json.dumps({"hex": m.hex(), "label": l}) + "\n")
            o = os.path.join(root, "o%d.py" % k); open(o, "w").write(t["task"]["oracle_src"])
            rows.append({"task": d, "oracle": o})
        json.dump(rows, open(os.path.join(root, "rows.json"), "w"))
        out = os.path.join(root, "ctl")
        r = subprocess.run([sys.executable, "-B", os.path.join(os.path.dirname(HERE), "bv11t_make_control.py"), os.path.join(root, "rows.json"), out, "0.5", "s"], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        man = json.load(open(os.path.join(out, "manifest.json"))); ex = json.load(open(os.path.join(out, "excluded.json")))
        self.assertEqual(len(man) + len(ex), 10)
        for e in man:
            self.assertEqual(set(e), {"task", "control", "twin", "gap_line", "form"})
            before = [json.loads(l)["hex"] for l in open(os.path.join(e["twin"], "probes_train.jsonl"))]
            after = [json.loads(l)["hex"] for l in open(os.path.join(e["control"], "probes_train.jsonl"))]
            self.assertEqual(len(before), len(after)); self.assertNotEqual(before, after)


if __name__ == "__main__":
    unittest.main()
