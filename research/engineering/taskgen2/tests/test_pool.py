import os, sys, tempfile, json
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import unittest
import errors as E
import pool as PL, spec as S, vocab as V, chain as C


class Pool(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.vocab = V.make_dev(64)
        cls.spec = S.load(mode="test", seed="test-seed-not-a-dev-draw")
        cls.plan, cls.tasks = PL.build(cls.spec, cls.vocab)

    def test_redraw_count_is_reported_per_task_and_small(self):
        self.assertTrue(all(0 <= r["redraws"] < 50 for r in self.tasks))
        self.assertLess(sum(r["redraws"] for r in self.tasks), 20)

    def test_diagnostics_run_and_report_no_extras_on_a_small_sample(self):
        import diagnostics as D
        d = D.per_kind(self.vocab, 30)
        self.assertEqual(sorted(d), sorted(list(V.ATOM_KINDS) + ["primitive_free"]))
        self.assertEqual(sum(v["extras_total"] for v in d.values()), 0)

    def test_refuses_without_a_plan_seed(self):
        with self.assertRaises(E.SpecRefusal):
            S.load()
        with self.assertRaises(E.SpecRefusal):
            S.load(mode="frozen", seed="taskgen2-dev-public-1")     # the key holder's seed may not equal the public dev seed
        with self.assertRaises(E.SpecRefusal):
            S.load(mode="dev", seed="x")
        self.assertEqual(S.load(mode="dev")["plan_seed"], "taskgen2-dev-public-1")

    def test_refusals_survive_python_dash_O(self):
        import subprocess
        code = "import sys; sys.path.insert(0, %r); import spec, vocab, vtests, chain, errors as E\n" % os.path.dirname(HERE)
        code += "def refused(f):\n    try:\n        f()\n    except E.Refusal:\n        return True\n    return False\n"
        code += "ok = refused(spec.load) and refused(lambda: vocab.check([])) and refused(lambda: vtests.leak_test([], [], 64)) and refused(lambda: chain.plan_a(['a'] * 64, 1, 16, 8))\n"
        code += "sys.exit(0 if ok else 1)"
        r = subprocess.run([sys.executable, "-O", "-B", "-c", code], capture_output=True, text=True)
        self.assertEqual(r.returncode, 0, r.stderr)

    def test_conformance_rules_sources_and_probe_labels_agree(self):
        self.assertEqual(PL.conformance(self.tasks), 0)

    def test_counts_and_roles(self):
        self.assertEqual(len(self.tasks), 128)
        roles = [r["role"] for r in self.tasks]
        self.assertEqual(roles.count("decoy"), 8)
        self.assertTrue(all(r["cycle"] == 1 for r in self.tasks if r["role"] == "decoy"))
        self.assertEqual(len({r["id"] for r in self.tasks}), 128)

    def test_every_part_has_disagreements_and_engines_are_distinct(self):
        for r in self.tasks:
            from engine_model import compile_src
            eng, ora = compile_src(r["task"]["engine_src"]), compile_src(r["task"]["oracle_src"])
            for rows in r["parts"].values():
                self.assertGreaterEqual(sum(eng(m) != ora(m) for m, _, _ in rows), 6)
        self.assertEqual(len({r["task"]["engine_src"] for r in self.tasks}), 128)

    def test_probe_tag_mix_is_independent_of_role(self):
        import collections
        def mix(role):
            c = collections.Counter(t.split(":")[0] for r in self.tasks if r["role"] == role for p in r["parts"].values() for _, _, t in p)
            n = sum(c.values()); return {k: v / n for k, v in c.items()}
        a, b = mix("hub"), mix("decoy")
        for k in a:
            self.assertAlmostEqual(a[k], b.get(k, 0), delta=0.06)

    def test_write_layout_keeps_claims_outside_task_dirs(self):
        with tempfile.TemporaryDirectory() as d:
            PL.write(self.plan, self.tasks[:3], d)
            tid = self.tasks[0]["id"]
            self.assertEqual(sorted(os.listdir(os.path.join(d, "pool", tid))), ["engine.py", "oracle.py", "probes_holdout.jsonl", "probes_train.jsonl", "task.json"])
            self.assertTrue(os.path.exists(os.path.join(d, "keyholder", tid, "claims.json")))


if __name__ == "__main__":
    unittest.main()
