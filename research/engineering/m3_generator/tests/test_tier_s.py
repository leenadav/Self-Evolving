import os, sys, math, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(HERE)), "taskgen2", "tier_s"))
import tier_s as TS
import m3_task as T, m3_bundle as B, generate as G
from m3_common import parity_combos, parity_modulus
import delta_struct as DA, delta_struct_check as DB


def draws(kind, seeds):
    out = []
    for s in seeds:
        out.append(TS.draw_tier_s(s, kind))
    return out


class TierS(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.chain = draws("chain", range(1, 9))
        cls.placebo = draws("placebo", range(1, 5))

    def test_keys_and_determinism(self):
        self.assertTrue(all(t.key in TS.CHAIN_KEYS for t in self.chain))
        self.assertEqual({t.key for t in self.placebo}, {15})
        a, b = TS.draw_tier_s(3, "chain"), TS.draw_tier_s(3, "chain")
        self.assertEqual((a.srcE, a.srcT, a.symptom[:5]), (b.srcE, b.srcT, b.symptom[:5]))

    def test_recipe_table_carries_no_information_about_the_key(self):
        self.assertAlmostEqual(TS.recipe_information("chain"), 0.0, places=12)
        self.assertAlmostEqual(TS.recipe_information("placebo"), 0.0, places=12)
        self.assertEqual(sorted({k for k, _ in TS.recipe_table("chain")}), [13, 14])
        self.assertAlmostEqual(sum(TS.recipe_table("chain").values()), 1.0, places=12)

    def test_true_fix_passes_both_gates_and_only_the_truth_value_passes_submit(self):
        for t in self.chain + self.placebo:
            self.assertTrue(t.check(t.true_fix())); self.assertTrue(t.submit(t.true_fix(), {}))
            tpl = [x for x in t.space()["templates"] if x["id"].startswith("s%d." % t.key)][0]
            M, star = parity_modulus(t.key), t.info["c"]
            for s in tpl["slots"]["site"]:
                if s["v"] != t.site["id"]:
                    continue
                for vr in tpl["slots"]["vrule"]:
                    for off in tpl["slots"]["off"]:
                        txt = "%s %s %s %s" % (s["v"], "add-parity-clause", vr["v"], off)
                        if t.submit(txt, {}):
                            vals = T.rule_values(t.mT, t.site, t.spec_table, t.symptom_fields)
                            self.assertEqual((vals[vr["v"]] + int(off)) % M, star)    # whatever passes the sealed gate sets exactly the true (fields, c)

    def test_exactly_one_value_rule_proposes_the_truth(self):
        for t in self.chain + self.placebo:
            vals = T.rule_values(t.mT, t.site, t.spec_table, t.symptom_fields)
            self.assertEqual([r for r, v in vals.items() if v == t.info["c"]], [t.recipe[1]])

    def test_exact_delta_struct_meets_the_design_targets_and_the_placebo_is_zero(self):
        for t in self.chain:
            sp = TS.statistics_spec(t)
            a, b = DA.information(sp), DB.information(sp)
            for k in ("H_Y", "max_I_single", "delta_struct"):
                self.assertAlmostEqual(a[k], b[k], delta=1e-9)
            self.assertGreaterEqual(a["delta_struct"], 0.9 * a["H_Y"]); self.assertLessEqual(a["max_I_single"], 0.05)
        for t in self.placebo:
            self.assertAlmostEqual(DA.information(TS.statistics_spec(t))["delta_struct"], 0.0, places=12)

    def test_parity_fields_are_flat_and_independent_in_the_sampler(self):
        t = self.chain[0]
        kd = t.mE["kinds"][t.site["kind_i"]]
        import random
        rng = random.Random(7)
        N = 6000
        rows = []
        for _ in range(N):
            x = t._encode(kd["types"][0], kd, rng)
            r = B._parse(t.L, x)
            if r is None:
                continue
            _, v, f, n, b = r
            rows.append((v & 1, f & 1, n & 1, (b[0] & 1) if b else 0))
        m = len(rows); tol = 4 * math.sqrt(0.25 / m)
        for j in range(4):
            self.assertAlmostEqual(sum(r[j] for r in rows) / m, 0.5, delta=tol)
        for a in range(4):
            for c in range(a + 1, 4):
                self.assertAlmostEqual(sum(r[a] ^ r[c] for r in rows) / m, 0.5, delta=tol)
        self.assertAlmostEqual(sum(r[0] ^ r[1] ^ r[2] for r in rows) / m, 0.5, delta=tol)

    def test_bundle_text_and_doc_render_for_parity_tasks(self):
        for t in self.chain[:2] + self.placebo[:1]:
            self.assertIn("bit 0", G._doc(t))
            self.assertIn("| %s |" % t.site["id"], G._spec(t))


if __name__ == "__main__":
    unittest.main()
