import json, os, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(HERE, "..", "..", "m1_pipeline"))
import toy_engine as T

SPEC = {"seed": 3, "n_caps": 8, "n_knock": 2, "per_cap": 12, "background": 80}


class Args:
    pass


class TestToy(unittest.TestCase):
    def test_deterministic_and_key(self):
        a, b = tempfile.mkdtemp(), tempfile.mkdtemp()
        ra, rb = T.instantiate(SPEC, a), T.instantiate(SPEC, b)
        self.assertEqual(ra["task_sha256"], rb["task_sha256"])
        k = json.load(open(a + "/keys/key.json"))
        self.assertTrue(k["key_cluster"])
        self.assertEqual(len(k["knocked"]), 2)
        for d in (a, b): shutil.rmtree(d)

    def test_key_not_in_interface(self):
        d = tempfile.mkdtemp(); T.instantiate(SPEC, d)
        iface = open(d + "/interface.json").read().replace(d, "<TMP>")   # the random temp dir name can hold "d0" (CI 14 Dec)
        self.assertNotIn("keys", iface); self.assertNotIn("d0", iface)
        self.assertEqual(sum(1 for a in json.load(open(d + "/interface.json"))["executor"] if a == "{input}"), 1)
        shutil.rmtree(d)

    def test_stride_gives_regular_first_bytes(self):
        caps = T.make_capabilities(1, 6, stride=5)
        self.assertEqual([c["first"] for c in caps], [(0x20 + i * 5) % 0xE0 + 0x10 for i in range(6)])

    def test_m1_label_arm_finds_a_knockout(self):
        import m1
        d = tempfile.mkdtemp(); T.instantiate(SPEC, d)
        a = Args(); a.interface, a.out, a.run_id, a.system_id, a.arm, a.seed, a.llm = d + "/interface.json", d + "/out", "t", "m1-det", "R-label", 0, "off"
        rep = m1.run(a)
        k = json.load(open(d + "/keys/key.json"))
        hit = False
        for g in rep["gaps"]:
            s = set(g["input_cluster"]["input_ids"])
            for ids in k["per_knocked"].values():
                ids = set(ids)
                if ids and len(s & ids) / float(len(s | ids)) >= 0.5:
                    hit = True
        self.assertTrue(hit, "no reported gap matched a knocked-out capability (jaccard >= 0.5)")
        shutil.rmtree(d)


if __name__ == "__main__":
    unittest.main()
