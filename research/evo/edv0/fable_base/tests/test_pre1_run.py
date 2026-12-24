"""PRE-1 driver (pre1_run.py) on a synthetic fixture only: no project traffic file is read."""
import json
import os
import random
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
FABLE_DEV = os.path.abspath(os.path.join(HERE, "..", "..", "fable_dev"))
sys.path.insert(0, os.path.join(HERE, ".."))
sys.path.insert(0, FABLE_DEV)
import pre1_run as P  # noqa: E402
import lsk_run as R  # noqa: E402

LABELS = ("syn-a", "syn-b", "syn-c")
TARGETS = tuple(R.tok(lab) for lab in LABELS)
MAGIC = {"syn-a": (0xAA, (1, 2, 4)), "syn-b": (0xBB, (10, 11, 12, 14)), "syn-c": (0xCC, (3, 5))}


def synthetic_traffic(path, rnd):
    rows = []
    for lab in LABELS:
        m0, vals = MAGIC[lab]
        for i in range(10):
            body = bytes([m0, vals[i % len(vals)]]) + bytes(rnd.randrange(256) for _ in range(6))
            rows.append({"hex": body.hex(), "label": lab, "source": "x id=fam/%s-%d/base" % (lab, i), "transport": "tcp"})
            if i % 3 == 0:
                rows.append({"hex": (bytes([m0, 0xFF]) + body[2:]).hex(), "label": "!unknown",
                             "source": "x id=fam/%s-%d/mut" % (lab, i), "transport": "tcp"})
    for i in range(10):
        rows.append({"hex": bytes(rnd.randrange(256) for _ in range(9)).hex(), "label": "other",
                     "source": "x id=oth/o-%d/base" % i, "transport": "udp"})
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import core
        import fdata
        import harness
        import m_text
        import nested
        P.H.register(core, m_text)
        cls.tmp = tempfile.TemporaryDirectory()
        cls.traffic = os.path.join(cls.tmp.name, "t.jsonl")
        synthetic_traffic(cls.traffic, random.Random(3))
        fdata.TARGET_TOKENS = list(TARGETS)
        harness.TARGET_TOKENS = list(TARGETS)
        cls.B = harness.Bench(cls.traffic, check_sha=False)
        nested._W["B"], nested._W["E"] = cls.B, {}
        cls.nested = nested
        cls.F = {lab: next(t for t in cls.B.targets if t == lab) for lab in LABELS}
        cls.cfg = ("gt-plain", 0, 0.1, 0)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()


class MenuTest(unittest.TestCase):
    POS = [(0, bytes([0xAA, 1, 0x10, 5])), (1, bytes([0xAA, 4, 0x11, 9])), (2, bytes([0xAA, 4, 0x12]))]

    def test_options(self):
        conj = (("b", 1, frozenset({1, 4})), ("b", 2, frozenset({0x10, 0x11, 0x12})), ("e", 0, frozenset({7})),
                ("tlvB", "gs", (1,), 0, frozenset({2, 5})), ("lmin", 3))
        oa = lambda ai, o: P.option_atom(conj, ai, o, self.POS)          # noqa: E731
        self.assertEqual(oa(0, "W1")[0], ("b", 1, frozenset({1, 2, 3, 4})))
        self.assertEqual(oa(0, "W2")[0], ("b", 1, frozenset({0, 1, 4, 5})))
        self.assertEqual(oa(0, "W4"), (None, None))
        w3 = oa(0, "W3")
        self.assertEqual(w3[1], 1)
        self.assertEqual(w3[0][:4], ("lsk.u", 1, 2, "big"))
        self.assertEqual(w3[0][4], ((min(0x0110, 0x0411, 0x0412), max(0x0110, 0x0411, 0x0412)),))
        self.assertIs(oa(2, "W1"), False)                                # one value: W1 changes nothing
        self.assertIs(oa(2, "W3"), False)                                # e atoms take no W3
        self.assertEqual(oa(3, "W5")[0][4], frozenset({2, 3, 4, 5}))
        self.assertIs(oa(3, "W1"), False)
        self.assertIs(oa(4, "W4"), False)                                # not a slot kind

    def test_slots_order_and_w3_consumes_its_partner(self):
        rule = [(("b", 2, frozenset({0x10, 0x11, 0x12})), ("b", 1, frozenset({1, 4})), ("lmin", 3))]
        sl = P.slots(rule, self.POS)
        self.assertEqual([ai for _, ai, _ in sl], [1, 0])               # offset order
        new, done = P.apply(rule, {(0, 1): "W3", (0, 0): "W1"}, self.POS)
        self.assertEqual(done, {(0, 1): "W3"})
        self.assertEqual(len(new[0]), 2)
        self.assertEqual(new[0][0][0], "lsk.u")

    def test_features_use_only_the_given_positives(self):
        conj = (("b", 1, frozenset({1, 4})),)
        f = dict(zip(P.FEATURES, P.features(conj, 0, "W2", self.POS)))
        self.assertEqual((f["opt_W2"], f["kind_b"], f["n_distinct"], f["n_groups"], f["or_pop"], f["and_pop"]),
                         (1.0, 1.0, 2.0, 3.0, 2.0, 0.0))
        self.assertAlmostEqual(f["even_frac"], 2 / 3)
        self.assertAlmostEqual(f["log2_size"], 2.0)
        kif = (("b", 1, frozenset({1, 4})), ("kif", ("kb", 1, 4), ("b", 3, frozenset({9}))))   # slot is the key byte
        self.assertEqual(dict(zip(P.FEATURES, P.features(kif, 0, "W1", self.POS)))["kif_key"], 0.0)
        gov = (("b", 1, frozenset({1, 4})), ("kif", ("kb", 0, 0xAA), ("b", 1, frozenset({4}))))  # slot is a consequent byte
        self.assertEqual(dict(zip(P.FEATURES, P.features(gov, 0, "W1", self.POS)))["kif_key"], 1.0)
        self.assertEqual(P.cons_bytes(("z", 2, 5)), {2, 3, 4})
        self.assertEqual(P.cons_bytes(("lset", frozenset({4}))), set())

    def test_ceiling_never_frees_and_3b_frees_be_slots(self):
        rule = [(("b", 1, frozenset({1, 4})), ("b", 2, frozenset({0x10, 0x11})), ("e", 0, frozenset({3, 6})))]
        self.assertEqual(P.ceiling(rule, self.POS), {(0, 0): "W3", (0, 1): "W2", (0, 2): "W2"})
        self.assertEqual(set(P.ceiling(rule, self.POS, free=True).values()), {"W4"})


class ControlDrawTest(unittest.TestCase):
    def test_w3_replaces_a_drawn_partner_and_keeps_the_count(self):
        pos = MenuTest.POS
        rule = [(("b", 1, frozenset({1, 4})), ("b", 2, frozenset({0x10, 0x11, 0x12})), ("e", 0, frozenset({3, 6})))]
        elig = P.slots(rule, pos)
        seen_w3 = 0
        for seed in range(200):
            ch = P.control_draw(random.Random(seed), rule, ["W3", "W1"], elig, pos)
            if ch.get((0, 0)) == "W3":
                seen_w3 += 1
                self.assertNotIn((0, 1), ch)              # the partner byte is never a second widened slot
                self.assertEqual(len(ch), 2)              # it was replaced by the e slot
                self.assertIn((0, 2), ch)
                self.assertEqual(sorted(ch.values()), ["W1", "W3"])   # arm 2's option multiset is kept
            else:
                self.assertEqual(len(ch), 2)
        self.assertGreater(seen_w3, 0)

    def test_partner_drawn_first_then_replaced_returns_its_option(self):
        pos = MenuTest.POS
        rule = [(("b", 1, frozenset({1, 4})), ("b", 2, frozenset({0x10, 0x11, 0x12})), ("e", 0, frozenset({3, 6})))]
        elig = P.slots(rule, pos)
        hit = 0
        for seed in range(500):
            rng = random.Random(seed)
            probe = random.Random(seed)
            stream = probe.sample(elig, len(elig))
            if [x[1] for x in stream[:2]] != [1, 0]:
                continue
            ch = P.control_draw(rng, rule, ["W1", "W3"], elig, pos)
            if ch.get((0, 0)) == "W3":
                hit += 1
                self.assertEqual(ch, {(0, 0): "W3", (0, 2): ch[(0, 2)]})
                self.assertEqual(sorted(ch.values()), ["W1", "W3"])   # j+1's W1 went back and landed on the e slot
        self.assertGreater(hit, 0)

    def test_shortfall_when_no_slot_remains(self):
        pos = MenuTest.POS
        rule = [(("b", 1, frozenset({1, 4})), ("b", 2, frozenset({0x10, 0x11, 0x12})))]
        elig = [(0, 0, ["W3"])] + [x for x in P.slots(rule, pos) if x[1] == 1]
        for seed in range(50):
            ch = P.control_draw(random.Random(seed), rule, ["W3", "W1"], elig, pos)
            self.assertLessEqual(len(ch), 2)
            if ch.get((0, 0)) == "W3":
                self.assertEqual(len(ch), 1)              # one slot fewer; the caller prints the shortfall


class ModelTest(unittest.TestCase):
    def data(self):
        X = [tuple([0.0] * 10 + [1.0, float(d), 3.0] + [0.0] * 9) for d in range(12)]
        y = [int(x[11] >= 6) for x in X]
        return X, y

    def test_irls_logistic_separates_and_is_deterministic(self):
        X, y = self.data()
        pol = P.fit(X, y)
        self.assertEqual([int(P.prob(pol, x) >= 0.5) for x in X], y)
        self.assertEqual(P.coef_sha(pol), P.coef_sha(P.fit(X, y)))

    def test_one_class_is_degenerate_never_widen(self):
        X, _ = self.data()
        pol = P.fit(X, [0] * len(X))
        self.assertTrue(pol["degenerate"])
        self.assertFalse(any(P.prob(pol, x) >= 0.5 for x in X))

    def test_decide_takes_highest_p_and_narrower_on_ties(self):
        rule = [(("b", 1, frozenset({1, 4})),)]
        always = {"degenerate": True, "constant": 1}
        self.assertEqual(P.decide(always, rule, MenuTest.POS), {(0, 0): "W1"})      # all p = 1: tie -> narrowest


class NoHeldOutRowsTest(Fixture):
    """No row of the held-out family F (related(F), every label) enters an inner universe, prior, pick or rule."""

    def test_inner_rules_and_pick_never_see_f(self):
        F, G = self.F["syn-a"], self.F["syn-b"]
        orphan = max(i for i in range(self.B.n) if self.B.bang >> i & 1 and not self.B.related(F) >> i & 1
                     and not self.B.related(G) >> i & 1)
        P._W["extra"] = {R.tok(F): 1 << orphan}           # a ledgered extra '!' row of F, outside related(F)
        rel = P.removed_for(self.B, F)                    # the full removed set: related(F) + extras, unit-closed
        P._W.pop("extra")
        self.assertTrue(rel >> orphan & 1)
        self.assertNotEqual(rel, self.B.related(F))
        for i in range(self.B.n):                         # unit closure
            if rel >> i & 1:
                for j in range(self.B.n):
                    if self.B.unit[j] == self.B.unit[i]:
                        self.assertTrue(rel >> j & 1)
        seen = {"task": 0, "cv": 0, "prior": 0}
        orig_task, orig_cv = self.B.task, self.B.cv

        def task(label, k, removed=0, ctx=None, keep_units=None):
            self.assertEqual(rel & ~removed, 0)
            self.assertNotEqual(label, F)
            seen["task"] += 1
            return orig_task(label, k, removed, ctx, keep_units)

        def cv(label, learner, removed=0, ctx=None, detail=False, keep=None):
            self.assertEqual(rel & ~removed, 0)
            self.assertNotEqual(label, F)
            seen["cv"] += 1
            return orig_cv(label, learner, removed, ctx, detail, keep)
        E = self.nested.engine("gt-plain")
        orig_prior = type(E).prior

        def prior(slf, exclude=(), removed=0):
            self.assertIn(F, exclude)
            self.assertEqual(rel & ~removed, 0)
            seen["prior"] += 1
            return orig_prior(slf, exclude, removed)
        self.B.task, self.B.cv = task, cv
        type(E).prior = prior
        try:
            rem = rel
            cfg = P.pick_without(self.B, self.nested, G, F, rem)
            rules = P.fold_rules(self.B, self.nested, G, cfg, rem, (F, G))
        finally:
            del self.B.task, self.B.cv
            type(E).prior = orig_prior
        self.assertEqual(len(rules), 5)
        self.assertTrue(seen["task"] and seen["cv"] and seen["prior"])
        for rule, pos, idx, test, train in rules:
            self.assertEqual((test | train) & rel, 0)

    def test_fold_check_runs_on_inner_rules(self):
        F, G = self.F["syn-a"], self.F["syn-c"]
        calls = []
        orig = R.check_fold
        R.check_fold = lambda task, test: calls.append(1) or orig(task, test)
        try:
            P.fold_rules(self.B, self.nested, G, self.cfg, P.removed_for(self.B, F), (F, G))
        finally:
            R.check_fold = orig
        self.assertEqual(len(calls), 5)


class ExamplesAndJobTest(Fixture):
    def test_examples_sole_slot_credit_and_all_negatives(self):
        F, G = self.F["syn-a"], self.F["syn-b"]
        rem = P.removed_for(self.B, F)
        rules = P.fold_rules(self.B, self.nested, G, self.cfg, rem, (F, G))
        X, y, st = P.examples(self.B, G, rules, rem)
        self.assertEqual((st["tuples"], st["positive"]), (len(y), sum(y)))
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
                    conj = rule[ci]
                    partner = P.option_atom(conj, ai, o, pos)[1]
                    slot_atoms = {ai} | ({partner} if partner is not None else set())
                    others = [a for x, a in enumerate(conj) if x not in slot_atoms]
                    for i in range(self.B.n):              # RULE rev 0.2.1 credit, literally
                        if rec >> i & 1:
                            self.assertTrue(self.B.U.conj_mask(others, 1 << i))
                            self.assertFalse(self.B.U.conj_mask(conj, 1 << i))
                    fp = self.B.U.rule_mask(new, negs) & ~self.B.U.rule_mask(rule, negs)
                    self.assertEqual(y[n], int(bool(rec) and not fp))
                    n += 1
        self.assertEqual(n, len(y))

    def test_test_fold_rows_never_reach_features(self):
        F, G = self.F["syn-a"], self.F["syn-b"]
        rem = P.removed_for(self.B, F)
        rule, pos, idx, test, train = P.fold_rules(self.B, self.nested, G, self.cfg, rem, (F, G))[0]
        with self.assertRaises(AssertionError):
            P.examples(self.B, G, [(rule, pos, idx, test | (1 << idx[0]), train)], rem)

    def test_extra_bang_rows_widen_the_removed_set(self):
        F = self.F["syn-a"]
        orphan = max(i for i in range(self.B.n) if self.B.bang >> i & 1 and not self.B.related(F) >> i & 1)
        P._W["extra"] = {R.tok(F): 1 << orphan}
        try:
            self.assertTrue(P.removed_for(self.B, F) >> orphan & 1)
        finally:
            P._W.pop("extra")

    def test_jobs_and_controls(self):
        P._W.update(B=self.B, nested=self.nested)
        F = self.F["syn-a"]
        ft = R.tok(F)
        fi = self.B.targets.index(F)
        orig = P.pick_without
        P.pick_without = lambda B, nested, g, F, removed: self.cfg
        try:
            _, pol = P.policy_job((fi, ft))
        finally:
            P.pick_without = orig
        self.assertEqual(len(pol["g_picks"]), 2)
        always = {"degenerate": True, "constant": 1}
        _, arms = P.arms_job((fi, ft, list(self.cfg), always))
        self.assertEqual(len(arms["a1"]), 5)
        ctl, short = P.control_masks(self.B, self.nested, [ft], {ft: arms}, {ft: list(self.cfg)}, "r" * 64)
        self.assertEqual(len(short), P.K)
        self.assertEqual(len(ctl), P.K)
        for k in range(P.K):                                  # same number of widened slots per fold as arm 2
            self.assertEqual(len(ctl[k][ft]), 5)
        ctl2, _ = P.control_masks(self.B, self.nested, [ft], {ft: arms}, {ft: list(self.cfg)}, "r" * 64)
        self.assertEqual(ctl, ctl2)                           # seeded
        _, c = P.count_job((fi, ft, list(self.cfg)))
        self.assertEqual(set(c), {"a3", "a3b", "a1_score"})
        self.assertEqual(c["a1_score"], P.score(self.B, ft, arms["a1"], arms["tests"]))


class BarsTest(unittest.TestCase):
    @staticmethod
    def per(gains, fpb2=0, fpo2=0):
        out = {}
        for i, g in enumerate(gains):
            a1 = {"tp": 10, "fpb": 2, "fpo": 0, "groups_hit": 5}
            a2 = {"tp": 10 + g, "fpb": 2 + (fpb2 if i == 0 else 0), "fpo": fpo2 if i == 0 else 0, "groups_hit": 5 + (g > 0)}
            out["f%d" % i] = {"a1": a1, "a2": a2}
        return out

    def test_outcomes(self):
        ctl = [{"tp": 100, "fpb": 30, "fpo": 0}] * P.K
        base = self.per([0] * 9 + [4, 4])                     # a1 pooled 110 TP, 22 '!'; a2 118 TP over 2 families
        self.assertTrue(P.bars(base, ctl, 3)[0].startswith("pre-trained widening improves"))
        self.assertEqual(P.bars(base, ctl, 2)[0], "degenerate policy")
        self.assertEqual(P.bars(self.per([0] * 10 + [8]), ctl, 3)[0], "no effect")           # one family only
        self.assertEqual(P.bars(self.per([0] * 9 + [4, 4], fpb2=1), ctl, 3)[0], "effect at a precision cost")
        self.assertEqual(P.bars(self.per([0] * 9 + [4, 4], fpo2=1), ctl, 3)[0], "effect at a precision cost")
        bad = ctl[:-1] + [{"tp": 119, "fpb": 40, "fpo": 0}]                                   # more TP and more '!'
        self.assertEqual(P.bars(base, bad, 3)[0], "effect not attributable to the policy")


class OutcomeOrderTest(unittest.TestCase):
    def test_void_comes_first(self):
        self.assertEqual(P.early_outcome(["D01"], 0), "VOID")                     # a1 differs and pooled count < 6
        self.assertEqual(P.early_outcome([], P.POLICY_MIN - 1), "NOT EXERCISED (policy)")
        self.assertIsNone(P.early_outcome([], P.POLICY_MIN))
        self.assertEqual(P.step0_outcome(["D01"], 0), "VOID")
        self.assertEqual(P.step0_outcome(["D01"], 100), "VOID")
        self.assertEqual(P.step0_outcome([], P.STEP0_MIN - 1), "NOT EXERCISED")
        self.assertIsNone(P.step0_outcome([], P.STEP0_MIN))

    def test_b0_void_compares_tp_n_fpb_fpo(self):
        ft = sorted(P.DIDS)[0]
        pub = {"outer": {P.R.POINT: {ft: {"tp": 3, "n": 5, "fpb": 1, "fpo": 0}}}}
        same = {ft: {"tp": 3, "n": 5, "fpb": 1, "fpo": 0, "groups": 2, "groups_hit": 1}}
        self.assertEqual(P.b0_void([ft], same, pub), [])
        self.assertEqual(P.b0_void([ft], {ft: dict(same[ft], fpb=2)}, pub), [P.DIDS[ft]])


class RefusalTest(unittest.TestCase):
    def test_main_refusals(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "x")
            with open(p, "w") as f:
                f.write("x\n")
            with self.assertRaises(SystemExit):
                P.main(["count", "--fable-dev", FABLE_DEV, "--design-traffic", p, "--b0-result", p, "--rule", p,
                        "--errata", p, "--extra-bang", p, "--out", d])
            with self.assertRaises(SystemExit):
                P.main(["count", "--fable-dev", FABLE_DEV, "--design-traffic", p, "--b0-result", p, "--rule", p,
                        "--errata", p, "--extra-bang", p, "--out", os.path.join(d, "o")])


if __name__ == "__main__":
    unittest.main()
