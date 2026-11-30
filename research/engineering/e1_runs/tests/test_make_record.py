import json, os, subprocess, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
SCRIPT = os.path.join(os.path.dirname(HERE), "make_record.py")


def fake_work(match, before_after_equal=True):
    w = tempfile.mkdtemp()
    rd = os.path.join(w, "tree_01", "harness1", "runs", "e1-tree_01-A0-R-label.A0.R-label.s0-abc")
    os.makedirs(os.path.join(rd, "out", "m1"))
    json.dump({"config": "/x/tree_01.A0.R-label.s0.harness1.json"}, open(os.path.join(rd, "run.json"), "w"))
    json.dump({}, open(os.path.join(rd, "summary.json"), "w"))
    json.dump({"run": {"pipeline_sha256": "4d17", "seed": 7, "system_id": "A0"}}, open(os.path.join(rd, "out", "m1", "report.json"), "w"))
    got = {"labels/labels.jsonl": "aa"}
    json.dump({"reference_arm": "R-label", "pins": {"labels/labels.jsonl": "aa"}, "received_sha256_before": got,
               "received_sha256_after": got if before_after_equal else {"labels/labels.jsonl": "bb"}, "match": match, "problems": []}, open(os.path.join(rd, "reference_check.json"), "w"))
    base = os.path.join(w, "base.json"); json.dump({}, open(base, "w"))
    seeds = os.path.join(w, "seeds.json"); json.dump({"seeds": [7, 8, 9]}, open(seeds, "w"))
    return w, base, seeds


class MakeRecord(unittest.TestCase):
    def build(self, match, eq=True):
        w, base, seeds = fake_work(match, eq)
        out = tempfile.mkdtemp()
        subprocess.run([sys.executable, "-I", SCRIPT, out, "--work", w, "--base-record", base, "--seeds-file", seeds, "--reference-arm", "R-label"], check=True, capture_output=True)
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


if __name__ == "__main__":
    unittest.main()
