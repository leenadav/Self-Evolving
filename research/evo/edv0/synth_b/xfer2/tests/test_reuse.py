"""NEXTSRC-XFER: fixed-seed tests of the XFER-2 reuse harness (synthetic data only; no project data, no fable run)."""
import hashlib
import json
import os
import random
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import arm  # noqa: E402
import reuse  # noqa: E402


def _sha(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


class Golden(unittest.TestCase):
    def test_golden_counts(self):
        for kw, gold in reuse.GOLDEN:
            r = arm.count(*arm.synthetic(**kw))
            for k, v in gold.items():
                if isinstance(v, float):
                    self.assertAlmostEqual(r[k], v, places=12, msg="%r %s" % (kw, k))
                else:
                    self.assertEqual(r[k], v, "%r %s" % (kw, k))

    def test_deterministic(self):
        a = arm.count(*arm.synthetic(seed=11, nfam=6, noise=0.3))
        b = arm.count(*arm.synthetic(seed=11, nfam=6, noise=0.3))
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(b, sort_keys=True))

    def test_s0_stop_fires_on_label_noise(self):
        r = arm.count(*arm.synthetic(seed=3, nfam=6, noise=0.5))
        self.assertTrue(r["decision"].startswith("NOT EXERCISED"))

    def test_vetoes_by_family_sum(self):
        r = arm.count(*arm.synthetic(seed=11, nfam=6, noise=0.3))
        self.assertEqual(sum(r["vetoes_by_family"].values()), r["opportunity_vetoes_any_label"])


class Refusals(unittest.TestCase):
    def setUp(self):
        self.fams, self.clusters, self.items, self.hits = arm.synthetic()

    def test_outer_fold(self):
        F = self.fams[0]
        tr = arm.fold_train(F, self.items, self.fams, self.clusters)[1]
        self.assertFalse(any(it.fam == F or F in it.near for it in tr))
        mate = self.fams[-1]
        tr4 = arm.fold_train(self.fams[-2], self.items, self.fams, self.clusters)[1]
        self.assertFalse(any(it.fam == mate for it in tr4), "cluster mate kept")
        for bad in (arm.Item(b"x", F, "z", "mut", 1),):
            with self.assertRaises(SystemExit):
                arm.check_fold(F, tr + [bad], self.clusters)
        near = arm.Item(b"x", self.fams[1], "z", "mut", 1)
        near.near.add(F)
        with self.assertRaises(SystemExit):
            arm.check_fold(F, tr + [near], self.clusters)

    def test_inner_fold(self):
        F, h = self.fams[0], self.fams[1]
        tr = arm.fold_train(F, self.items, self.fams, self.clusters)[1]
        trh = arm.inner_train(h, tr, self.clusters)
        for bad in (arm.Item(b"y", h, "z", "mut", 1),):
            with self.assertRaises(SystemExit):
                arm.check_inner(F, h, trh + [bad], self.clusters)

    def test_clusters(self):
        ok = "## Clusters (3 clusters)\n- pair 1: 14df4932, 31e14d41\n- singletons: 0a12656f, 0fb4af4a\n"
        self.assertEqual(len(set(reuse.parse_clusters(ok).values())), 3)
        for bad in (ok.replace("(3", "(2"), ok.replace(" (3 clusters)", ""), ok + "- pair 2: 14df4932, 12345678\n"):
            with self.assertRaises(SystemExit):
                reuse.parse_clusters(bad)

    def test_seeds(self):
        good = "# c\n" + "\n".join(str(20261221 + i) for i in range(20)) + "\n# n\n777001\n"
        self.assertEqual(reuse.parse_seeds(good), (list(range(20261221, 20261241)), 777001))
        with self.assertRaises(SystemExit):
            reuse.parse_seeds("1\n2\n")


class SourceAndConfig(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()

    def _write(self, name, text):
        p = os.path.join(self.d, name)
        with open(p, "w") as f:
            f.write(text)
        return p

    def _src(self, rows):
        return self._write("src.jsonl", "".join(json.dumps(r) + "\n" for r in rows))

    def test_source_classes_and_k8(self):
        rows = [{"mutant_id": "m1", "seed_label": "a/1", "hex": "0102", "data3_class": "kept-!", "ref_family": "a/1",
                 "parent_id": "p1"},
                {"mutant_id": "m2", "seed_label": "a/1", "hex": "0103", "data3_class": "kept-valid", "parent_id": "p1"},
                {"mutant_id": "m3", "seed_label": "a/1", "hex": "0104", "data3_class": "unused-other"}]
        got, counts = reuse.source_rows(self._src(rows), set(reuse.SEL_FINAL_FLOOR))
        self.assertEqual([r["y"] for r in got], [1, 0])
        self.assertEqual(counts[arm.tok("a/1")], {"kept-!": 1, "kept-valid": 1, "other": 1})
        rows[0]["ref_family"] = "b/2"
        with self.assertRaises(SystemExit):
            reuse.source_rows(self._src(rows), set(reuse.SEL_FINAL_FLOOR))

    def test_source_refuses_sel_final(self):
        final = {arm.tok("fin/1")}
        rows = [{"id": "x", "family": "fin/1", "hex": "01", "class": "kept-valid", "unit": "u"}]
        with self.assertRaises(SystemExit):
            reuse.source_rows(self._src(rows), final)
        rows = [{"id": "x", "family": "a/1", "hex": "01", "class": "kept-!", "unit": "u", "ref_candidates": ["fin/1"]}]
        with self.assertRaises(SystemExit):
            reuse.source_rows(self._src(rows), final)

    def _cfg(self, **over):
        files = {k: self._write(k + ".txt", k) for k in reuse.INPUTS}
        cfg = {k: {"path": p, "sha256": _sha(p)[:8]} for k, p in files.items()}
        cfg.update({"fable_dev": self.d, "rule_sha": "r", "sel_design": ["0a12656f"]})
        self._write("tree_marker.py", "# fable_dev stand-in\n")
        cfg.update(over)
        return self._write("cfg.json", json.dumps(cfg)), cfg

    def test_config_ok_and_sha_mismatch(self):
        p, cfg = self._cfg()
        self.assertIn("0fb4af4a", reuse.load_config(p)["_final"])
        cfg["source"]["sha256"] = "00000000"
        p2 = self._write("cfg2.json", json.dumps(cfg))
        with self.assertRaises(SystemExit):
            reuse.load_config(p2)

    def test_config_records_config_and_tree_shas(self):
        p, _ = self._cfg()
        c = reuse.load_config(p)
        self.assertEqual(c["_config_sha256"], _sha(p))
        t1 = c["_fable_dev_tree"]
        self._write("extra.py", "x = 1\n")
        self.assertNotEqual(reuse.tree_hash(self.d), t1)

    def test_gate_bars_only_tighten(self):
        for good in ({"tp_min": 110}, {"bang_max": 10, "null_share_max": 0.01}, {"other_max": 0}):
            p, _ = self._cfg(gate=good)
            reuse.load_config(p)
        for bad in ({"tp_min": 100}, {"bang_max": 17}, {"other_max": 1}, {"tpcell_removals_min": 5},
                    {"null_share_max": 0.1}, {"new_bar": 1}, {"tp_min": "x"}):
            p, _ = self._cfg(gate=bad)
            with self.assertRaises(SystemExit):
                reuse.load_config(p)

    def test_run_refuses_changed_config_or_tree(self):
        p, _ = self._cfg()
        c = reuse.load_config(p)
        cnt = {"decision": "RUN", "arm_sha256": _sha(os.path.join(HERE, "arm.py")),
               "inputs": {k: _sha(c[k]["path"]) for k in reuse.INPUTS}, "config_sha256": c["_config_sha256"],
               "fable_dev_tree_sha256": c["_fable_dev_tree"]}
        reuse.check_count(cnt, c)
        for k, v in (("decision", "NOT EXERCISED"), ("arm_sha256", "0"), ("config_sha256", "0"),
                     ("fable_dev_tree_sha256", "0"), ("inputs", {})):
            with self.assertRaises(SystemExit):
                reuse.check_count(dict(cnt, **{k: v}), c)

    def test_config_refuses_final_family_as_design(self):
        p, _ = self._cfg(sel_design=["0a12656f", "0fb4af4a"])
        with self.assertRaises(SystemExit):
            reuse.load_config(p)

    def test_cli_refusals(self):
        p, _ = self._cfg()
        with self.assertRaises(SystemExit):
            reuse.main(["count", "--config", p, "--out", self.d])          # existing --out
        with self.assertRaises(SystemExit):
            reuse.main(["count", "--config", p, "--out", os.path.join(self.d, "o"), "--final-pass", "x"])
        with self.assertRaises(SystemExit):
            reuse.main(["run", "--config", p, "--out", os.path.join(self.d, "o2")])   # no count / OK times


class RunHelpers(unittest.TestCase):
    def test_null_draws_deterministic_and_rate_preserving(self):
        rng = random.Random(1)
        hits = [{"F": "f%d" % (i % 3), "k": i % 2} for i in range(30)]
        vet = set(rng.sample(range(30), 7))
        a = reuse.null_draws(hits, vet, 777001, n=50)
        b = reuse.null_draws(hits, vet, 777001, n=50)
        self.assertEqual(a, b)
        self.assertTrue(all(len(x) == 7 for x in a))

    def test_gate_ties_count_against_the_arm(self):
        s = {"tp": 104, "bang": 16, "other": 0, "bang_removed_tp_cells": 6}
        g = reuse.gate(s, [{"bang_removed_tp_cells": 6}], 0.05)
        self.assertFalse(g["beats_every_control"])
        self.assertTrue(g["null_share_le_max"] and g["tp_ge_min"] and g["bang_le_max"])
        self.assertFalse(reuse.gate(s, [{"bang_removed_tp_cells": 5}], 0.051)["null_share_le_max"])
        self.assertFalse(reuse.gate(s, [], 0.0, {"tp_min": 105})["tp_ge_min"])

    def test_score_cells(self):
        class FakeB:
            label_mask = {"a/1": 0b0011, "b/2": 0b0100}
            bang = 0b1000
            unit = ["u0", "u1", "u2", "u3"]
        hits = [{"F": "a/1", "k": 0, "i": 0}, {"F": "a/1", "k": 0, "i": 3}, {"F": "b/2", "k": 1, "i": 3},
                {"F": "b/2", "k": 1, "i": 2}, {"F": "a/1", "k": 1, "i": 1}]
        r = reuse.score(FakeB, hits, {1, 4})
        self.assertEqual((r["tp"], r["bang"], r["other"], r["tp_lost"], r["bang_removed"]), (2, 1, 0, 1, 1))
        self.assertEqual((r["bang_removed_tp_cells"], r["bang_removed_free_cells"], r["groups_lost"]), (1, 0, 1))

if __name__ == "__main__":
    unittest.main()
