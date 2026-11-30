import json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "make_record.py")


def fake_work(match, before_after_equal=True, with_check=True):
    w = tempfile.mkdtemp()
    rd = os.path.join(w, "tree_01", "harness1", "runs", "e1-tree_01-A0-R-label.A0.R-label.s0-abc")
    os.makedirs(os.path.join(rd, "out", "m1"))
    json.dump({"config": "/x/tree_01.A0.R-label.s0.harness1.json"}, open(os.path.join(rd, "run.json"), "w"))
    json.dump({}, open(os.path.join(rd, "summary.json"), "w"))
    json.dump({"run": {"pipeline_sha256": "4d17", "seed": 7, "system_id": "A0"}}, open(os.path.join(rd, "out", "m1", "report.json"), "w"))
    got = {"labels/labels.jsonl": "aa"}
    if with_check: json.dump({"reference_arm": "R-label", "pins": {"labels/labels.jsonl": "aa"}, "received_sha256_before": got,
               "received_sha256_after": got if before_after_equal else {"labels/labels.jsonl": "bb"}, "match": match, "problems": []}, open(os.path.join(rd, "reference_check.json"), "w"))
    base = os.path.join(w, "base.json"); json.dump({}, open(base, "w"))
    seeds = os.path.join(w, "seeds.json"); json.dump({"seeds": [7, 8, 9]}, open(seeds, "w"))
    return w, base, seeds


class MakeRecord(unittest.TestCase):
    def build(self, match, eq=True, with_check=True, config=True, arm="R-label"):
        w, base, seeds = fake_work(match, eq, with_check)
        out = tempfile.mkdtemp()
        args = [sys.executable, "-I", SCRIPT, out, "--work", w, "--base-record", base, "--seeds-file", seeds, "--reference-arm", arm]
        if config:
            cfg = os.path.join(w, "cfg.json")
            json.dump({"reference_arms": {"R-label": {"files": {"labels/labels.jsonl": "aa"}}, "R-spec": {"files": {"spec/a": "11"}}, "R-2nd": {"files": {"second_implementation.jsonl": "22"}}}}, open(cfg, "w"))
            args += ["--config", cfg]
        subprocess.run(args, check=True, capture_output=True)
        return json.load(open(os.path.join(out, "RECORD.json")))

    def test_sha_stored_and_verified(self):
        r = self.build(True)
        x = [y for y in r["runs"] if y["kind"] == "arm run"][0]
        self.assertEqual(len(x["reference_check_sha256"]), 64)
        self.assertTrue(x["reference_check_ok"])
        self.assertEqual(r["cell_table"]["tree_01|A0|0"]["counted_dir"] != "missing", True)

    def test_mismatch_never_counts(self):
        for match, eq in ((False, True), (True, False)):
            r = self.build(match, eq)
            x = [y for y in r["runs"] if y["kind"] == "arm run"][0]
            self.assertFalse(x["reference_check_ok"])
            self.assertEqual(r["cell_table"]["tree_01|A0|0"]["counted_dir"], "missing")

    def test_missing_reference_check_never_counts(self):
        r = self.build(True, with_check=False)
        x = [y for y in r["runs"] if y["kind"] == "arm run"][0]
        self.assertEqual(x["reference_check_problems"], ["reference_check.json missing"])
        self.assertEqual(r["cell_table"]["tree_01|A0|0"]["counted_dir"], "missing")

    def test_config_is_required_for_reference_arms(self):
        w, base, seeds = fake_work(True)
        p = subprocess.run([sys.executable, "-I", SCRIPT, tempfile.mkdtemp(), "--work", w, "--base-record", base, "--seeds-file", seeds, "--reference-arm", "R-label"], capture_output=True)
        self.assertNotEqual(p.returncode, 0)
        self.assertIn(b"--config is required", p.stderr)

    def test_pins_are_compared_with_the_config_and_the_arm(self):
        w, base, seeds = fake_work(True)
        cfg = os.path.join(w, "cfg.json")
        json.dump({"reference_arms": {"R-label": {"files": {"labels/labels.jsonl": "DIFFERENT"}}, "R-spec": {"files": {"spec/a": "1"}}, "R-2nd": {"files": {"x": "2"}}}}, open(cfg, "w"))
        out = tempfile.mkdtemp()
        subprocess.run([sys.executable, "-I", SCRIPT, out, "--work", w, "--base-record", base, "--seeds-file", seeds, "--reference-arm", "R-label", "--config", cfg], check=True, capture_output=True)
        r = json.load(open(os.path.join(out, "RECORD.json")))
        x = [y for y in r["runs"] if y["kind"] == "arm run"][0]
        self.assertIn("pins differ from the config's pins", x["reference_check_problems"])
        self.assertEqual(r["cell_table"]["tree_01|A0|0"]["counted_dir"], "missing")


if __name__ == "__main__":
    unittest.main()
