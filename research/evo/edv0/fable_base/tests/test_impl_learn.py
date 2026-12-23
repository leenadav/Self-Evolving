"""IMPL-LEARN-1 driver (impl_learn.py) on a synthetic fixture only: no traffic file of the project, no NXS-1 row."""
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
import impl_learn as IL  # noqa: E402
import lsk_run as R  # noqa: E402

LABELS = ("syn-a", "syn-b", "syn-c")
TARGETS = tuple(R.tok(lab) for lab in LABELS)
CFGS = [("gt-plain", 0, 0.1, 0), ("bucket-plain", 1, 0.2, 0)]
MAGIC = {"syn-a": b"\xaa\x01", "syn-b": b"\xbb\x02", "syn-c": b"\xcc\x03"}


def synthetic_traffic(path, rnd):
    rows = []
    for lab in LABELS:
        for i in range(8):
            body = MAGIC[lab] + bytes(rnd.randrange(256) for _ in range(6))
            rows.append({"hex": body.hex(), "label": lab, "source": "x id=fam/%s-%d/base" % (lab, i), "transport": "tcp"})
            if i % 3 == 0:          # a '!' mate sharing the case-id stem (so it is in related(lab))
                bad = body[:2] + b"\x00" + body[3:]
                rows.append({"hex": bad.hex(), "label": "!unknown", "source": "x id=fam/%s-%d/mut" % (lab, i),
                             "transport": "tcp"})
    for i in range(10):
        rows.append({"hex": bytes(rnd.randrange(256) for _ in range(9)).hex(), "label": "other",
                     "source": "x id=oth/o-%d/base" % i, "transport": "udp"})
    rows.append({"hex": "aa01000000000000", "label": "!unknown", "source": "x id=orphan/o/mut", "transport": "tcp"})
    for i, r in enumerate(rows):
        r["input_id"] = "syn-%03d" % i
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    return rows


def synthetic_impl(rnd, real_a):
    """Impl rows per target token; family a also gets a 1-edit copy of a real row (a near copy) and a 3-edit one."""
    impl = {}
    for lab in LABELS:
        t = R.tok(lab)
        impl[t] = [("g%d" % g, "tcp", MAGIC[lab] + bytes(rnd.randrange(256) for _ in range(6))) for g in range(4)]
    one = bytearray(real_a)
    one[-1] ^= 0xFF
    three = bytearray(real_a)
    for j in (-1, -2, -3):
        three[j] ^= 0xFF
    impl[TARGETS[0]] += [("near1", "tcp", bytes(one)), ("near3", "tcp", bytes(three))]
    return impl


class Fixture(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        rnd = random.Random(5)
        cls.traffic = os.path.join(cls.tmp.name, "traffic.jsonl")
        cls.rows = synthetic_traffic(cls.traffic, rnd)
        cls.real_a = bytes.fromhex(cls.rows[0]["hex"])
        cls.impl = synthetic_impl(rnd, cls.real_a)
        cls.B, cls.nested, cls.n0, cls.imasks = IL.build_bench(FABLE_DEV, cls.traffic, cls.impl, targets=TARGETS)
        cls.F = {lab: IL.label_of(cls.B, R.tok(lab)) for lab in LABELS}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()


class BenchTest(Fixture):
    def test_design_rows_keep_b0_units_folds_and_masks(self):
        import harness
        plain = harness.Bench(self.traffic, check_sha=False)
        D = IL.design_mask(self.n0)
        self.assertEqual(self.n0, plain.n)
        self.assertEqual(self.B.unit[:self.n0], plain.unit)
        for lab in LABELS:
            self.assertEqual([m & D for m in self.B.fold_masks(lab)], plain.fold_masks(lab))
            self.assertEqual(self.B.label_mask[lab], plain.label_mask[lab])
            self.assertEqual(self.B.related(lab), plain.related(lab))
        self.assertEqual(self.B.bang & D, plain.bang)

    def test_impl_rows_are_appended_labelled_and_never_bang(self):
        D = IL.design_mask(self.n0)
        for t, m in self.imasks.items():
            self.assertEqual(m & D, 0)
            self.assertEqual(m.bit_count(), len(self.impl[t]))
            self.assertEqual(m & self.B.bang, 0)
        self.assertEqual(len(IL.impl_labels(self.B)), 3)
        self.assertEqual(sorted(R.tok(lab) for lab in self.B.targets), sorted(TARGETS))


class KnockoutTest(Fixture):
    """CF 7: F's rows of every label (and G's in arm 4) are absent from training in every fold; impl rows are never
    scored; the positives are exactly the given implementation rows."""

    def check(self, knock, P):
        seen = []
        ko = IL.knock_mask(self.B, knock)
        F = knock[0]

        def spy(task, test):
            self.assertEqual(task.train & ko, 0)
            self.assertEqual(task.pos, P)
            self.assertEqual(test & IL.all_impl(self.B), 0)
            self.assertEqual(task.train & test, 0)
            self.assertEqual(task.train & IL.all_impl(self.B) & ~P, 0)
            seen.append(test)
        r = IL.arm_cv(self.B, self.nested, F, CFGS[0], P, knock, self.n0, spy=spy)
        self.assertEqual(len(seen), 5)
        tot = 0
        for t in seen:
            self.assertEqual(tot & t, 0)
            tot |= t
        self.assertEqual(tot & self.B.label_mask[F], self.B.label_mask[F])    # every real F row scored exactly once
        self.assertEqual(r["n"], self.B.label_mask[F].bit_count())
        return r

    def test_arm2(self):
        F = self.F["syn-a"]
        self.check((F,), self.imasks[TARGETS[0]])

    def test_ledgered_extra_bang_rows_are_knocked_out_too(self):
        orphan = self.rows[-1]["input_id"]
        extra = IL.extra_bang_masks(self.B, self.traffic, {TARGETS[0]: [orphan], TARGETS[1]: []}, self.n0)
        self.assertEqual(extra[TARGETS[0]].bit_count(), 1)
        self.assertEqual(extra[TARGETS[0]] & self.B.related(self.F["syn-a"]), 0)
        IL._W["extra"] = extra
        try:
            self.assertEqual(IL.knock_mask(self.B, (self.F["syn-a"],)), self.B.related(self.F["syn-a"]) | extra[TARGETS[0]])
            self.check((self.F["syn-a"],), self.imasks[TARGETS[0]])
        finally:
            IL._W.pop("extra")
        for bad in ({TARGETS[0]: ["syn-000"]}, {TARGETS[0]: ["nope"]}):          # a positive row, an unknown id
            with self.assertRaises(SystemExit):
                IL.extra_bang_masks(self.B, self.traffic, bad, self.n0)

    def test_arm4_trains_g_rows_as_f_with_both_out(self):
        F, G = self.F["syn-a"], self.F["syn-b"]
        self.check((F, G), self.imasks[TARGETS[1]])

    def test_arm4_pick_skips_g(self):
        F, G = self.F["syn-a"], self.F["syn-b"]
        tab = IL.inner_table(self.B, self.nested, F, self.B.related(F) | self.B.related(G), {F, G}, CFGS)
        self.assertEqual({k[-1] for k in tab}, {R.tok("syn-c")})
        tab1 = IL.inner_table(self.B, self.nested, F, self.B.related(F), {F}, CFGS)
        self.assertEqual({k[-1] for k in tab1}, {R.tok("syn-b"), R.tok("syn-c")})

    def test_positives_absent_mean_no_rule(self):
        r = IL.arm_cv(self.B, self.nested, self.F["syn-a"], CFGS[0], 0, (self.F["syn-a"],), self.n0)
        self.assertEqual((r["tp"], r["fpb"], r["fpo"], r["abst"]), (0, 0, 0, 5))


class PickAndVoidTest(Fixture):
    """Errata rev 2: a2-a3 use the recomputed pick (a difference from b0's is descriptive); a5a/a5b use b0's pick and an
    a5a count differing from b0's published one VOIDs the run (CF item 4)."""

    def job(self, pick, outer, recomputed=None):
        IL._W.update(B=self.B, nested=self.nested, n0=self.n0, imasks=self.imasks)
        orig_c, orig_p = IL.cfgs_all, IL.p4_pick
        IL.cfgs_all = lambda nested: CFGS
        if recomputed is not None:
            IL.p4_pick = lambda B, nested, F, G=None, cfgs=None: recomputed
        try:
            return IL.family_job((TARGETS[0], pick, outer))[1]
        finally:
            IL.cfgs_all, IL.p4_pick = orig_c, orig_p

    def test_pick_difference_is_descriptive_and_a5a_mismatch_voids(self):
        F = self.F["syn-a"]
        right = list(IL.p4_pick(self.B, self.nested, F, cfgs=CFGS))
        outer = {k: IL.arm5a(self.B, self.nested, F, right)[k] for k in R.KEYS}
        r = self.job(right, outer)
        self.assertEqual((r["void"], r["pick_differs"]), ([], False))
        other = [c for c in CFGS if list(c) != right][0]
        r = self.job(right, outer, recomputed=other)
        self.assertEqual((r["void"], r["pick_differs"], r["pick"], r["pick_b0"]), ([], True, list(other), right))
        a2 = IL.arm_cv(self.B, self.nested, F, other, self.imasks[TARGETS[0]], (F,), self.n0)
        self.assertEqual(r["a2"], IL.slim(a2))                         # a2 ran on the recomputed pick
        self.assertIn("arm 5a does not reproduce b0's published outer numbers",
                      self.job(right, dict(outer, tp=outer["tp"] + 1))["void"])


class ReferenceTest(Fixture):
    def test_arm5a_equals_bench_cv(self):
        F = self.F["syn-b"]
        for cfg in CFGS:
            e, c, t, u = cfg
            E = self.nested.engine(e)
            prior = E.prior(exclude=(F,) + IL.impl_labels(self.B), removed=self.B.related(F))
            ref = self.B.cv(F, self.nested.make_learner(E, t, c, u), removed=IL.all_impl(self.B), ctx=prior)
            got = IL.arm5a(self.B, self.nested, F, cfg)
            for k in R.KEYS:
                self.assertEqual(got[k], ref[k], k)

    def test_arm5b_is_in_sample(self):
        F = self.F["syn-c"]
        r = IL.arm5b(self.B, self.nested, F, CFGS[0], self.n0)
        self.assertEqual(r["n"], self.B.label_mask[F].bit_count())
        self.assertEqual(r["nb"], (self.B.bang & IL.design_mask(self.n0)).bit_count())


class NearCopyTest(Fixture):
    def test_only_edit_distance_two_or_less_is_removed(self):
        F = self.F["syn-a"]
        P = self.imasks[TARGETS[0]]
        nc = IL.near_copies(self.B, F, P)
        msgs = [self.B.U.msgs[i] for i in range(self.B.n) if nc >> i & 1]
        one = bytearray(self.real_a)
        one[-1] ^= 0xFF
        self.assertIn(bytes(one), msgs)
        self.assertEqual(nc & ~P, 0)
        self.assertTrue(all(IL.lev_capped(m, self.real_a, 3) <= 2 or any(
            IL.lev_capped(m, self.B.U.msgs[i], 3) <= 2 for i in range(self.n0) if self.B.related(F) >> i & 1)
            for m in msgs))

    def test_lev_capped(self):
        self.assertEqual(IL.lev_capped(b"abc", b"abc", 10), 0)
        self.assertEqual(IL.lev_capped(b"abc", b"abd", 10), 1)
        self.assertEqual(IL.lev_capped(b"abc", b"", 10), 3)
        self.assertEqual(IL.lev_capped(b"a" * 20, b"b" * 20, 10), 10)


class StatsAndBarsTest(unittest.TestCase):
    def test_cp_lower(self):
        self.assertEqual(IL.cp_lower(0, 9), 0.0)
        self.assertAlmostEqual(IL.cp_lower(1, 1), 0.05, places=6)
        self.assertAlmostEqual(IL.cp_lower(5, 10), 0.2224, places=4)

    @staticmethod
    def fam(tp2, tp3, tp5b, tp5a=0, fpb2=0, fpo2=0, fpb5a=1, fpb5b=1, groups_hit=1):
        def arm(tp, fpb=0, fpo=0, gh=0):
            return {"tp": tp, "fpb": fpb, "fpo": fpo, "cp_lower": 0.1 if gh else 0.0}
        return {"a2": arm(tp2, fpb2, fpo2, groups_hit if tp2 else 0), "a3": arm(tp3, fpb2, fpo2, groups_hit if tp3 else 0),
                "a5b": arm(tp5b, fpb5b), "a5a": arm(tp5a, fpb5a)}

    def ctl(self, toks, tp=0):
        return {(f, g): {"tp": tp} for f in toks for g in toks if f != g}

    def test_outcomes(self):
        elig = [("x", "D1"), ("y", "D2"), ("z", "D3")]
        toks = [t for t, _ in elig]
        shifts = [1, 2]
        good = {t: self.fam(6, 6, 10) for t in toks}
        self.assertEqual(IL.bars(good, elig, self.ctl(toks), shifts)[0], "learned from implementation traffic in 3 families")
        self.assertEqual(IL.bars(good, elig[:1], {}, [])[0], "not exercised")
        low = {t: self.fam(4, 4, 10) for t in toks}
        self.assertEqual(IL.bars(low, elig, self.ctl(toks), shifts)[0], "no effect")
        self.assertEqual(IL.bars(good, elig, self.ctl(toks, 6), shifts)[0], "no effect")       # no family beats its controls
        ctl = self.ctl(toks)
        ctl[("z", "x")] = ctl[("z", "y")] = {"tp": 20}             # z does not beat its controls; x and y do
        mixed = {t: self.fam(6, 6, 10) for t in toks}
        self.assertEqual(IL.bars(mixed, elig, ctl, shifts)[0], "effect not attributable")
        cost = {t: self.fam(6, 6, 10, fpb2=2) for t in toks}
        self.assertEqual(IL.bars(cost, elig, self.ctl(toks), shifts)[0], "effect at a precision cost")
        small5b = {t: self.fam(6, 6, 10, fpb2=1, fpb5a=1, fpb5b=0) for t in toks}   # E2: allowance = min(a5a, a5b)
        self.assertEqual(IL.bars(small5b, elig, self.ctl(toks), shifts)[0], "effect at a precision cost")
        ok1 = {t: self.fam(6, 6, 10, fpb2=1, fpb5a=1, fpb5b=2) for t in toks}
        self.assertTrue(IL.bars(ok1, elig, self.ctl(toks), shifts)[0].startswith("learned"))
        # per-family min, summed (errata rev 1): pooled 5a = 5b = 3 but the per-family mins sum to 0
        cross = {"x": self.fam(6, 6, 10, fpb5a=3, fpb5b=0), "y": self.fam(6, 6, 10, fpb5a=0, fpb5b=3),
                 "z": self.fam(6, 6, 10, fpb2=1, fpb5a=0, fpb5b=0)}
        out, det = IL.bars(cross, elig, self.ctl(toks), shifts)
        self.assertEqual(det["bars"]["a2"]["B2"]["fpb_allowance"], 0)
        self.assertEqual(out, "effect at a precision cost")
        other = {t: self.fam(6, 6, 10, fpo2=1) for t in toks}
        self.assertEqual(IL.bars(other, elig, self.ctl(toks), shifts)[0], "effect at a precision cost")
        near = {t: self.fam(6, 1, 10) for t in toks}
        self.assertEqual(IL.bars(near, elig, self.ctl(toks), shifts)[0], "effect only with near-copies")


class RefusalTest(unittest.TestCase):
    def write(self, d, name, text):
        p = os.path.join(d, name)
        with open(p, "w") as f:
            f.write(text)
        return p

    def test_impl_rows(self):
        with tempfile.TemporaryDirectory() as d:
            ok = {"family": R.SEL_DESIGN[0], "group": "g", "transport": "tcp", "hex": "0102"}
            self.assertEqual(len(IL.load_impl(self.write(d, "a", json.dumps(ok) + "\n"))[R.SEL_DESIGN[0]]), 1)
            for bad in (dict(ok, family=R.SEL_FINAL[0]), dict(ok, extra=1), dict(ok, transport="sctp"), dict(ok, group="")):
                with self.assertRaises(SystemExit):
                    IL.load_impl(self.write(d, "b", json.dumps(bad) + "\n"))

    def test_ledger(self):
        impl = {R.SEL_DESIGN[0]: [1], R.SEL_DESIGN[1]: [1]}
        led = {"rule_sha256": "r", "impl_rows_sha256": "i", "extras": [], "control_shifts": [1],
               "extra_bang": {R.SEL_DESIGN[0]: [], R.SEL_DESIGN[1]: []},
               "eligible": [{"token": R.SEL_DESIGN[0], "alias": "D1"}, {"token": R.SEL_DESIGN[1], "alias": "D2"}]}
        self.assertEqual(len(IL.check_ledger(led, "r", "i", impl)[0]), 2)
        bads = [dict(led, rule_sha256="x"), dict(led, impl_rows_sha256="x"), dict(led, control_shifts=[]),
                {k: v for k, v in led.items() if k != "extras"}, dict(led, extra_bang={R.SEL_DESIGN[0]: []}),
                dict(led, eligible=led["eligible"] + [{"token": R.SEL_FINAL[0], "alias": "D9"}]),
                dict(led, eligible=led["eligible"] + [{"token": R.SEL_DESIGN[2], "alias": "D3"}])]
        for bad in bads:
            with self.assertRaises(SystemExit):
                IL.check_ledger(bad, "r", "i", impl)

    def test_main_refuses_unpinned_inputs(self):
        with tempfile.TemporaryDirectory() as d:
            p = self.write(d, "t", "x\n")
            with self.assertRaises(SystemExit):
                IL.main(["--fable-dev", FABLE_DEV, "--design-traffic", p, "--b0-result", p, "--impl-rows", p,
                         "--ledger", p, "--rule", p, "--errata", p, "--out", os.path.join(d, "out")])
            with self.assertRaises(SystemExit):
                IL.main(["--fable-dev", FABLE_DEV, "--design-traffic", p, "--b0-result", p, "--impl-rows", p,
                         "--ledger", p, "--rule", p, "--errata", p, "--out", d])




if __name__ == "__main__":
    unittest.main()
