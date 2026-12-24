"""PRE-2 driver (pre2_run.py) on the synthetic fixture of test_pre1_run only: no project traffic file is read."""
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(HERE, ".."))
import test_pre1_run as T1  # noqa: E402
import pre1_run as P  # noqa: E402
import pre2_run as Q  # noqa: E402

R = P.R
POS = T1.MenuTest.POS


def model_by_option(vals):
    orig = Q.predict

    def pred(m, x):
        if m.get("by_option"):
            opt = P.OPTIONS[[i for i in range(len(P.OPTIONS)) if x[i] == 1.0][0]]
            return m["by_option"].get(opt, -1.0) + m.get("bump", {}).get(x[len(P.OPTIONS) + len(P.KINDS) + 1], 0.0)
        return orig(m, x)
    return pred


class RidgeTest(unittest.TestCase):
    def test_recovers_a_linear_target_and_is_deterministic(self):
        X = [tuple([0.0] * 10 + [1.0, float(d), 3.0] + [0.0] * 9) for d in range(12)]
        y = [2.0 * x[11] - 5.0 for x in X]
        m = Q.fit_ridge(X, y)
        pred = [Q.predict(m, x) for x in X]
        self.assertTrue(all(abs(p - t) < 1.0 for p, t in zip(pred, y)))           # shrinkage only
        self.assertLess(pred[0], pred[-1])
        self.assertEqual(P.coef_sha(m), P.coef_sha(Q.fit_ridge(X, y)))

    def test_alpha_shrinks_toward_the_mean(self):
        X = [(float(d),) for d in range(4)]
        y = [0.0, 0.0, 0.0, 4.0]
        m = Q.fit_ridge(X, y)
        self.assertAlmostEqual(m["coef"][0], 1.0)                                  # intercept = mean, unpenalised
        sd = (sum((d - 1.5) ** 2 for d in range(4)) / 4) ** 0.5
        zz = sum(((d - 1.5) / sd) ** 2 for d in range(4))
        zy = sum((d - 1.5) / sd * t for d, t in zip(range(4), y))
        self.assertAlmostEqual(m["coef"][1], zy / (zz + Q.ALPHA))

    def test_no_tuples_never_widens(self):
        m = Q.fit_ridge([], [])
        rule = [(("b", 1, frozenset({1, 4})),)]
        self.assertEqual(Q.decide_net(m, rule, POS), {})


class DecideTest(unittest.TestCase):
    def setUp(self):
        self.orig = Q.predict

    def tearDown(self):
        Q.predict = self.orig

    def test_tie_order_is_accepted_width_then_table(self):
        conj = (("b", 1, frozenset({1, 4})), ("b", 2, frozenset({0x10, 0x11, 0x12})))
        keys = {o: Q.option_key(conj, 0, o, POS) for o in ("W1", "W2", "W3", "W4")}
        self.assertEqual(keys["W1"][0], 4 / 256)                                  # {1..4}
        self.assertEqual(keys["W2"][0], 4 / 256)                                  # {0, 1, 4, 5}: same width
        self.assertEqual(keys["W3"][0], (0x0412 - 0x0110 + 1) / 65536)
        self.assertEqual(keys["W4"][0], 1.0)
        self.assertEqual(sorted(keys, key=keys.get), ["W3", "W1", "W2", "W4"])

    def test_positive_only_best_option_narrower_on_ties(self):
        Q.predict = model_by_option(None)
        rule = [(("b", 1, frozenset({1, 4})),)]
        self.assertEqual(Q.decide_net({"by_option": {"W1": 0.5, "W2": 0.5}}, rule, POS), {(0, 0): "W1"})
        self.assertEqual(Q.decide_net({"by_option": {"W4": 0.5, "W2": 0.5}}, rule, POS), {(0, 0): "W2"})
        self.assertEqual(Q.decide_net({"by_option": {"W1": 0.2, "W2": 0.7}}, rule, POS), {(0, 0): "W2"})
        self.assertEqual(Q.decide_net({"by_option": {"W1": 0.0, "W2": -1.0, "W4": 0.0}}, rule, POS), {})   # > 0 only

    def test_cap_three_ranked_by_prediction_w3_one_slot(self):
        Q.predict = model_by_option(None)
        rule = [tuple(("b", j, frozenset({j, j + 3})) for j in range(1, 4)) + (("e", 0, frozenset({3, 6})),
                                                                             ("e", 1, frozenset({2, 9})))]
        pos = [(0, bytes([0xAA, 1, 2, 3, 5])), (1, bytes([0xAA, 4, 5, 6, 7]))]
        ch = Q.decide_net({"by_option": {"W1": 1.0}}, rule, pos)
        self.assertEqual(len(ch), Q.CAP)
        order = [(ci, ai) for ci, ai, _ in P.slots(rule, pos)]                    # offset, then kind b, e, tlv
        self.assertEqual(sorted(ch), sorted(order[:3]))                           # ties: fixed slot order
        ch = Q.decide_net({"by_option": {"W3": 2.0, "W1": 1.0}}, rule, pos)
        self.assertEqual(ch[(0, 0)], "W3")
        self.assertNotIn((0, 1), ch)                                              # the partner byte is not a slot
        self.assertEqual(len(ch), Q.CAP)
        new, done = P.apply(rule, ch, pos)
        self.assertEqual(done, ch)


class NetExamplesTest(T1.Fixture):
    def test_target_is_recovery_minus_twice_fp_over_all_negatives(self):
        F, G = self.F["syn-a"], self.F["syn-b"]
        rem = P.removed_for(self.B, F)
        rules = P.fold_rules(self.B, self.nested, G, self.cfg, rem, (F, G))
        X, y, st = Q.net_examples(self.B, G, rules, rem)
        posm = self.B.label_mask[G]
        negs = self.B.U.all & ~rem & ~posm
        n = 0
        for rule, pos, idx, test, train in rules:
            if not rule:
                continue
            for ci, ai, ops in P.slots(rule, pos):
                for o in ops:
                    new, _ = P.apply(rule, {(ci, ai): o}, pos)
                    rec = self.B.U.rule_mask(new, test & posm) & ~self.B.U.rule_mask(rule, test & posm)
                    fp = self.B.U.rule_mask(new, negs) & ~self.B.U.rule_mask(rule, negs)
                    self.assertEqual(y[n], rec.bit_count() - 2 * fp.bit_count())
                    n += 1
        self.assertEqual((n, st["tuples"], st["net_positive"]), (len(y), len(y), sum(1 for v in y if v > 0)))
        self.assertEqual(st["net_zero"] + st["net_negative"] + st["net_positive"], len(y))
        self.assertEqual(st["R"] - 2 * st["B"] - 2 * st["O"], sum(y))

    def test_test_fold_rows_never_reach_features(self):
        F, G = self.F["syn-a"], self.F["syn-b"]
        rem = P.removed_for(self.B, F)
        rule, pos, idx, test, train = P.fold_rules(self.B, self.nested, G, self.cfg, rem, (F, G))[0]
        with self.assertRaises(AssertionError):
            Q.net_examples(self.B, G, [(rule, pos, idx, test | (1 << idx[0]), train)], rem)

    def test_policy_job_never_sees_removed_rows(self):
        P._W.update(B=self.B, nested=self.nested)
        F = self.F["syn-a"]
        ft = R.tok(F)
        rem = P.removed_for(self.B, F)
        seen = []
        orig_pick, orig_ex = P.pick_without, Q.net_examples

        def ex(B, g, rules, removed):
            self.assertEqual(rem & ~removed, 0)
            for rule, pos, idx, test, train in rules:
                self.assertEqual((test | train) & rem, 0)
                self.assertFalse(any(rem >> i & 1 for i in idx))
            seen.append(g)
            return orig_ex(B, g, rules, removed)
        P.pick_without = lambda B, nested, g, F_, removed: self.assertEqual(rem & ~removed, 0) or self.cfg
        Q.net_examples = ex
        try:
            _, pol = Q.policy_job((self.B.targets.index(F), ft))
        finally:
            P.pick_without, Q.net_examples = orig_pick, orig_ex
        self.assertEqual(len(seen), 2)
        self.assertNotIn(F, seen)
        self.assertEqual(len(pol["g_picks"]), 2)
        self.assertEqual(pol["net_positive"] + pol["net_zero"] + pol["net_negative"], pol["tuples"])
        self.assertIn("fitted_net_positive", pol)

    def test_arms_and_controls(self):
        P._W.update(B=self.B, nested=self.nested)
        F = self.F["syn-a"]
        ft = R.tok(F)
        m = {"degenerate": True, "constant": 1.0}                                   # widens up to CAP per fold
        _, arms = Q.arms_job((self.B.targets.index(F), ft, list(self.cfg), m))
        self.assertEqual(len(arms["a1"]), 5)
        self.assertTrue(all(len(o) <= Q.CAP for o in arms["a2_options"]))
        ctl, short = Q.control_masks(self.B, self.nested, [ft], {ft: arms}, {ft: list(self.cfg)}, "r" * 64)
        ctl2, _ = Q.control_masks(self.B, self.nested, [ft], {ft: arms}, {ft: list(self.cfg)}, "r" * 64)
        self.assertEqual(ctl, ctl2)
        self.assertEqual(len(short), P.K)
        p1, _ = P.control_masks(self.B, self.nested, [ft], {ft: arms}, {ft: list(self.cfg)}, "r" * 64)
        self.assertEqual(len(p1), len(ctl))                                        # same shape; PRE-2 seeds its own


class OutcomeAndRefusalTest(unittest.TestCase):
    def test_step0_must_reproduce_pre1(self):
        self.assertEqual(Q.step0_outcome(["D01"], Q.STEP0_EXPECT), "VOID")
        self.assertEqual(Q.step0_outcome([], Q.STEP0_EXPECT + 1), "VOID")
        self.assertIsNone(Q.step0_outcome([], Q.STEP0_EXPECT))

    def test_refusals(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x")
            open(p, "w").close()
            with self.assertRaises(SystemExit):
                Q.main(["count", "--fable-dev", T1.FABLE_DEV, "--design-traffic", p, "--b0-result", p, "--rule", p,
                        "--errata", p, "--pre2-errata", p, "--extra-bang", p, "--out", os.path.join(d, "o")])
            with self.assertRaises(SystemExit):
                Q.main(["count", "--fable-dev", T1.FABLE_DEV, "--design-traffic", p, "--b0-result", p, "--rule", p,
                        "--errata", p, "--pre2-errata", p, "--extra-bang", p, "--out", d])                            # out exists

    def test_pre1_untouched(self):
        self.assertIs(Q.P, P)
        self.assertEqual(P.RULE_SHA[:8], "c4a0a00a")
        self.assertEqual(Q.RULE_SHA[:8], "f70eff49")
        self.assertEqual(Q.PRE2_ERRATA_SHA[:8], "9b02091e")


if __name__ == "__main__":
    unittest.main()
