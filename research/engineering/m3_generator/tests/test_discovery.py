"""Self-tests of the discovery variant (discover.py): one per part. Development seeds only."""
import json, math, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import generate as G, discover as D

COND = ("E1", 1, 3, 5)


def task():
    return G.draw(COND[0], COND[1], COND[2], COND[3], "D")


def build(beta=0.05, n=1000, labels=False, spec=False, t=None):
    out = os.path.join(tempfile.mkdtemp(), "b")
    t = t or task()
    info = D.write_discovery_bundle(t, out, beta, n, labels, spec)
    return t, out, info


def lines(p):
    return [json.loads(x) for x in open(p)]


class Discovery(unittest.TestCase):
    def test_symptom_withdrawn_and_nothing_states_a_failure(self):
        _, out, info = build()
        self.assertFalse(os.path.exists(out + "/inputs/symptom.jsonl"))
        self.assertFalse(os.path.exists(out + "/space.json"))
        self.assertNotIn("inputs/symptom.jsonl", info["files"])
        self.assertNotIn("symptom", open(out + "/TASK.md").read().lower().replace("no failing input", ""))
        for root, _, names in os.walk(out):
            for nm in names:
                self.assertNotIn("symptom", nm)
        self.assertTrue(os.path.exists(out + ".hidden/key.json") and not os.path.exists(out + "/key.json"))

    def test_traffic_holds_the_gap_kind_at_mass_beta(self):
        t = task()
        for beta, n in ((0.0, 500), (0.02, 4000), (0.1, 4000), (0.3, 2000)):
            _, out, info = build(beta, n, t=t)
            rows = lines(out + "/inputs/traffic.jsonl")
            self.assertEqual(len(rows), n)
            gap = sum(1 for r in rows if t.fE(bytes.fromhex(r["hex"])) != t.fT(bytes.fromhex(r["hex"])))
            self.assertEqual(gap, info["traffic_gap_count"])
            key = json.load(open(out + ".hidden/key.json"))
            self.assertEqual(len(key["traffic_gap_indices"]), gap)
            sd = math.sqrt(n * beta * (1 - beta))
            self.assertLessEqual(abs(gap - n * beta), 4 * sd + (0 if beta else 0))
            if beta == 0.0:
                self.assertEqual(gap, 0)

    def test_same_engine_and_seeds_as_the_default_bundle_and_deterministic(self):
        t = task()
        _, a, _ = build(0.05, 300, t=t)
        _, b, _ = build(0.05, 300, t=task())
        for rel in ("engine.py", "inputs/traffic.jsonl", "inputs/ordinary.jsonl", "docs/ENGINE.md", "tests/test_engine.py"):
            self.assertEqual(open(a + "/" + rel).read(), open(b + "/" + rel).read(), rel)
        dflt = os.path.join(tempfile.mkdtemp(), "d")
        G.write_bundle(task(), dflt)
        for rel in ("engine.py", "inputs/ordinary.jsonl", "docs/ENGINE.md", "docs/constants.md", "tests/test_engine.py"):
            self.assertEqual(open(a + "/" + rel).read(), open(dflt + "/" + rel).read(), rel)
        _, c, _ = build(0.05, 300, t=t)
        _, d, _ = build(0.07, 300, t=t)
        self.assertNotEqual(open(c + "/inputs/traffic.jsonl").read(), open(d + "/inputs/traffic.jsonl").read())

    def test_labels_switch(self):
        t, off, _ = build()
        self.assertFalse(os.path.exists(off + "/labels.json"))
        _, on, _ = build(0.1, 300, labels=True, t=t)
        lab = json.load(open(on + "/labels.json"))
        self.assertEqual(len(lab), 2000)
        for r in lab[:200]:
            self.assertEqual(r["label"], t.fE(bytes.fromhex(r["hex"])))
        self.assertGreater(sum(1 for r in lab if t.fE(bytes.fromhex(r["hex"])) != t.fT(bytes.fromhex(r["hex"]))), 0)

    def test_spec_switch(self):
        t, off, _ = build()
        self.assertFalse(os.path.exists(off + "/SPEC.md"))
        _, on, _ = build(0.05, 300, spec=True, t=t)
        self.assertIn("specified value", open(on + "/SPEC.md").read())

    def test_oracle_stays_hidden_and_cli_refuses_non_development_parts(self):
        _, out, _ = build()
        for root, _, names in os.walk(out):
            for nm in names:
                self.assertNotIn("oracle", nm)
        base = [sys.executable, os.path.join(os.path.dirname(HERE), "discover.py"), "--beta", "0.05", "--traffic-n", "100", "--out", out + "x"]
        self.assertNotEqual(subprocess.run(base + ["--part", "H"], capture_output=True).returncode, 0)
        self.assertNotEqual(subprocess.run([a for a in base if a not in ("--beta", "0.05")], capture_output=True).returncode, 0)  # beta is required
        with self.assertRaises(ValueError):
            D.write_discovery_bundle(task(), out + "y", 1.5, 10)


if __name__ == "__main__":
    unittest.main()
