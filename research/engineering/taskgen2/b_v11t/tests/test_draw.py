import json, os, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import bv11t_draw as D, b_v11t as B


class T(unittest.TestCase):
    def test_draw_is_reproducible_and_runs_through_scorer(self):
        a, b = tempfile.mkdtemp(), tempfile.mkdtemp()
        # test seeds only (not a registered B-V11T seed)
        self.assertEqual(D.draw(a, 7001, 7006, 6)[0], 6)
        D.draw(b, 7001, 7006, 6)
        self.assertEqual([json.loads(x)["engine_sha256"] for x in open(a + "/manifest.jsonl")], [json.loads(x)["engine_sha256"] for x in open(b + "/manifest.jsonl")])
        rows = [json.loads(x) for x in open(a + "/rows.jsonl")]
        self.assertEqual(len(rows), 6)
        for r in rows:
            self.assertEqual(len(r["tags"]), sum(1 for _ in open(r["task_dir"] + "/probes_train.jsonl")))
            self.assertNotIn("claims.json", os.listdir(r["task_dir"]))
        self.assertEqual(json.load(open(a + "/refused.json"))["vocab_sha256"], D.REGISTERED_VOCAB_SHA)
        self.assertEqual(len(D.dir_hash(a)), 64)
        self.assertEqual(D.dir_hash(a), D.dir_hash(b))
        c = {"baseline": {"SALT": "x"}, "statistic": {"bootstrap": {"resamples": 50, "seed": 1}}}
        res = B.run_pool(rows, c)
        self.assertIn("asc/top1", res)


if __name__ == "__main__":
    unittest.main()
