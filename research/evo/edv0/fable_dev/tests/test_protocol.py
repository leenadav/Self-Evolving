#!/usr/bin/env python3
"""Tests of the evaluation protocol (grouping, folds, nesting, controls) on a SYNTHETIC traffic file.

The file is generated here from invented layouts (no real traffic, no real protocol): six invented families with a constant
first byte, a length byte and a pseudo-random body, near-duplicates, near-miss '!' siblings and unrelated rows.
"""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

import fdata  # noqa: E402
import nested  # noqa: E402
import run  # noqa: E402
from core import bits  # noqa: E402
from fdata import tok  # noqa: E402
from harness import Bench  # noqa: E402
from learn import Engine, build  # noqa: E402
from mine import mine  # noqa: E402

FAMS = ["fam%d" % f for f in range(6)]
_SAVED = {}
_TMP = None


def noise(seed, n):
    out = bytearray()
    x = seed * 2654435761 % (1 << 32)
    for _ in range(n):
        x = (x * 1103515245 + 12345) % (1 << 31)
        out.append((x >> 16) & 0xFF)
    return bytes(out)


def synth_rows(mutate=None):
    """mutate: a family whose rows (and their near-miss siblings) get entirely different payloads."""
    rows = []

    def add(label, msg, transport, src):
        rows.append({"hex": msg.hex(), "transport": transport, "label": label, "source": src})
    for f, lab in enumerate(FAMS):
        for u in range(5 + f % 2):
            body = noise(100 * f + u, 6 + (u % 3) * 3)
            msg = bytes([0xA0 + f, 0x01, len(body)]) + body + bytes([0x0D + f])
            if lab == mutate:
                body = noise(5000 + 100 * f + u, 9 + (u % 4) * 2)
                msg = bytes([0x30 + u, len(body), 0x02]) + body
            add(lab, msg, "tcp", "case id=%s-%d/v0" % (lab, u))
            if u % 2 == 0:                       # a near-duplicate: same unit by edit distance
                m2 = bytearray(msg)
                m2[5] ^= 0x55
                add(lab, bytes(m2), "tcp", "case id=%s-%d/v1" % (lab, u))
            m3 = bytearray(msg)                  # a near-miss sibling: same unit by case stem, labelled '!'
            m3[2] = (m3[2] + 7) % 256
            add("!" + lab + "-bad", bytes(m3), "tcp", "case id=%s-%d/bad" % (lab, u))
    for j in range(10):
        add("!junk", noise(900 + j, 12 + j), "tcp", "junk id=%d/v0" % j)
        add("other%d" % (j % 3), bytes([0x10 + j % 3]) + noise(950 + j, 9 + j), "udp", "oth id=%d/v0" % j)
    return rows


def write(rows, name):
    path = os.path.join(_TMP.name, name)
    with open(path, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    return path


def setUpModule():
    global _TMP
    _TMP = tempfile.TemporaryDirectory()
    _SAVED["targets"] = list(fdata.TARGET_TOKENS)
    _SAVED["taus"], _SAVED["covers"], _SAVED["engines"] = nested.TAUS, nested.COVERS, dict(nested.ENGINES)
    fdata.TARGET_TOKENS[:] = sorted(tok(l) for l in FAMS)       # the same list object is used by harness
    nested.TAUS = (0.02, 0.1, 0.3, 1.0)
    nested.ENGINES["t-base"] = ("gt", (("mine", "mine"),))
    nested.ENGINES["t-own"] = ("own", (("mine", "mine"),), {"w_own": 16.0})


def tearDownModule():
    fdata.TARGET_TOKENS[:] = _SAVED["targets"]
    nested.TAUS, nested.COVERS = _SAVED["taus"], _SAVED["covers"]
    nested.ENGINES.clear()
    nested.ENGINES.update(_SAVED["engines"])
    nested._W["B"], nested._W["E"] = None, {}
    _TMP.cleanup()


class Grouping(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.B = Bench(write(synth_rows(), "a.jsonl"), check_sha=False)

    def test_targets(self):
        self.assertEqual(sorted(tok(l) for l in self.B.targets), sorted(tok(l) for l in FAMS))

    def test_near_duplicates_and_stems_share_a_unit(self):
        B = self.B
        rows = B.data.rows
        by_src = {}
        for r in rows:
            by_src.setdefault(r["unit"], []).append(r)
        for lab in FAMS:
            for i in bits(B.label_mask[lab]):
                mates = by_src[rows[i]["unit"]]
                self.assertTrue(any(m["bang"] for m in mates), "the near-miss sibling shares the unit of its positive")

    def test_a_unit_never_spans_train_and_test(self):
        B = self.B
        for lab in B.targets:
            fm = B.fold_masks(lab)
            self.assertEqual(sum(m.bit_count() for m in fm), B.n)
            for u, um in enumerate(B.unit_mask):
                self.assertEqual(sum(1 for m in fm if m & um), 1, "all rows of a unit are in one fold")
            for k in range(fdata.FOLDS):
                task, test = B.task(lab, k)
                self.assertEqual(task.train & test, 0)
                self.assertEqual(task.pos & task.neg, 0)
                self.assertEqual(task.pos | task.neg, task.train)
                tu = {B.unit[i] for i in bits(task.train)}
                self.assertFalse(tu & {B.unit[i] for i in bits(test)})

    def test_removed_rows_are_in_no_task(self):
        B = self.B
        fo, g = B.targets[0], B.targets[1]
        removed = B.related(fo)
        self.assertEqual(removed & B.label_mask[fo], B.label_mask[fo])
        for i in bits(B.label_mask[fo]):
            self.assertEqual(B.unit_mask[B.unit[i]] & ~removed, 0, "unit mates of the outer family are removed too")
        for k in range(fdata.FOLDS):
            task, test = B.task(g, k, removed)
            self.assertEqual((task.train | test) & removed, 0)

    def test_memorise_exact_has_zero_recall(self):
        import base
        for lab in self.B.targets:
            r = self.B.cv(lab, base.memorise_exact)
            self.assertEqual(r["tp"], 0)          # identical payloads are always in one unit, hence in one fold
            self.assertEqual(r["fpb"] + r["fpo"], 0)

    def test_permuted_labels_keep_rows_and_units(self):
        path = write(synth_rows(), "p.jsonl")
        a = fdata.Data(path, check_sha=False)
        p1 = fdata.Data(path, check_sha=False, permute_seed=7)
        p2 = fdata.Data(path, check_sha=False, permute_seed=7)
        self.assertEqual(sorted(r["label"] for r in a.rows), sorted(r["label"] for r in p1.rows))
        self.assertEqual([r["unit"] for r in a.rows], [r["unit"] for r in p1.rows])
        self.assertEqual([r["label"] for r in p1.rows], [r["label"] for r in p2.rows])
        self.assertNotEqual([r["label"] for r in a.rows], [r["label"] for r in p1.rows])


class Prior(unittest.TestCase):
    def test_prior_never_reads_an_excluded_family_or_a_removed_row(self):
        B = Bench(write(synth_rows(), "b.jsonl"), check_sha=False)
        E = Engine(B, (mine,), prior_kind="gt")
        fo, g = B.targets[0], B.targets[1]
        removed = B.related(fo) | B.related(g)
        seen = []
        orig = E._build_table

        def spy(label, pos):
            seen.append((label, pos))
            return orig(label, pos)
        E._build_table = spy
        E.prior(exclude=(fo, g), removed=removed)
        self.assertTrue(seen)
        for label, pos in seen:
            self.assertNotIn(label, (fo, g))
            self.assertEqual(pos & removed, 0)
            self.assertEqual(pos & ~B.label_mask[label], 0)

    def test_cover_modes(self):
        B = Bench(write(synth_rows(), "c.jsonl"), check_sha=False)
        E = Engine(B, (mine,), prior_kind="gt")
        g = B.targets[2]
        prior = E.prior(exclude=(g,), removed=B.related(g))
        task, _ = B.task(g, 0, 0, prior)
        atoms = E.mined(task.pos)
        core0, m0 = build(atoms, prior, 0.02, task.neg, E.U, 0, 1.0)
        self.assertEqual(set(core0), {a[0] for a in atoms if prior.q(a[1]) <= 0.02})
        for mode in (1, 2):
            conj, m = build(atoms, prior, 0.02, task.neg, E.U, mode, 1.0)
            self.assertTrue(set(core0) <= set(conj))
            self.assertEqual(m & task.pos, task.pos, "every atom is an invariant of the training positives")
            surv = m & task.neg
            for a in atoms:                       # nothing mined could reject a surviving training negative
                self.assertEqual(surv & ~a[2], 0)
        for cover in (0, 1, 2):
            rule = nested.make_learner(E, 0.02, cover)(task)
            self.assertEqual(len(rule), 1)
            self.assertEqual(set(rule[0]), set(build(atoms, prior, 0.02, task.neg, E.U, cover, 1.0)[0]))


class Pick(unittest.TestCase):
    def test_pick_rule(self):
        cfgs = [("e", 0, 0.1), ("e", 1, 0.1), ("e", 1, 0.3), ("e", 2, 0.3)]
        tab = {("e", 0, 0.1, "g1"): (9, 3, 0, 10), ("e", 0, 0.1, "g2"): (9, 3, 0, 10),      # 18 TP, 6 '!' FP
               ("e", 1, 0.1, "g1"): (7, 1, 0, 10), ("e", 1, 0.1, "g2"): (7, 1, 0, 10),      # 14 TP, 2
               ("e", 1, 0.3, "g1"): (7, 2, 0, 10), ("e", 1, 0.3, "g2"): (7, 0, 0, 10),      # 14 TP, 2 (tie: earlier wins)
               ("e", 2, 0.3, "g1"): (5, 0, 1, 10), ("e", 2, 0.3, "g2"): (5, 0, 1, 10)}      # 10 TP, 0 '!' but 2 other
        self.assertEqual(nested.pick(tab, cfgs, 6, 1)[0], ("e", 0, 0.1))
        self.assertEqual(nested.pick(tab, cfgs, 5, 1), (("e", 1, 0.1), (14, 2, 0, 20)))
        self.assertEqual(nested.pick(tab, cfgs, 2, 0)[0], ("e", 1, 0.1))
        # nothing qualifies: fewest false positives, then more TP
        self.assertEqual(nested.pick(tab, cfgs, 1, 0)[0], ("e", 1, 0.1))
        self.assertEqual(nested.pick(tab, cfgs[3:], 0, 0)[0], ("e", 2, 0.3))


class Nesting(unittest.TestCase):
    def test_outer_family_is_invisible_to_its_own_pick(self):
        """Replacing every payload of one family (and of its near-miss siblings) must not change what is picked for it."""
        fam = FAMS[3]
        a = nested.run(write(synth_rows(), "n1.jsonl"), ("t-base",), 1, inner_only=True, check_sha=False, log=lambda s: None)
        b = nested.run(write(synth_rows(mutate=fam), "n2.jsonl"), ("t-base",), 1, inner_only=True, check_sha=False, log=lambda s: None)
        t = tok(fam)
        for name, _, _ in nested.BUDGETS:
            self.assertEqual(a["picks"][name][t], b["picks"][name][t])
            self.assertEqual(a["inner"][name][t], b["inner"][name][t])

    def test_two_stage_pick_and_late_engine_keep_the_nesting(self):
        """Stage 1 picks the base configuration (late engine allowed), stage 2 only a gate on top of it; the reference
        points never see the late engine. The outer family stays invisible to its own picks and the run is deterministic."""
        fam = FAMS[2]
        kw = dict(inner_only=True, check_sha=False, log=lambda s: None, late=("t-own",))
        a = nested.run(write(synth_rows(), "l1.jsonl"), ("t-base",), 1, **kw)
        b = nested.run(write(synth_rows(mutate=fam), "l2.jsonl"), ("t-base",), 1, **kw)
        c = nested.run(write(synth_rows(), "l3.jsonl"), ("t-base",), 1, **kw)
        self.assertEqual(json.dumps(a, sort_keys=True), json.dumps(c, sort_keys=True))
        self.assertEqual(a["late_engines"], ["t-own"])
        t = tok(fam)
        names = [n for n, _, _ in nested.BUDGETS]
        self.assertEqual(a["points"], names + [n + nested.REF for n in names])
        bud = {n: b for n, b, _ in nested.BUDGETS}
        for point in a["points"]:
            self.assertEqual(a["picks"][point][t], b["picks"][point][t])
            self.assertEqual(a["inner"][point][t], b["inner"][point][t])
            for fo, cfg in a["picks"][point].items():
                if point.endswith(nested.REF):
                    self.assertEqual((cfg[0], cfg[3]), ("t-base", 0))
                elif bud[point] > bud[nested.BASE_POINT]:
                    self.assertEqual(cfg[3], 0)
                else:
                    self.assertEqual(cfg[:3], a["picks"][nested.BASE_POINT][fo][:3])
                    self.assertIn(cfg[3], nested.GATES)
        self.assertEqual({cfg[3] for cfg in a["picks"][nested.BASE_POINT].values()}, {0})
        # without the late engine the reference points pick exactly the same configurations
        d = nested.run(write(synth_rows(), "l4.jsonl"), ("t-base",), 1, inner_only=True, check_sha=False, log=lambda s: None)
        for point in a["points"]:
            if point.endswith(nested.REF):
                self.assertEqual(a["picks"][point], d["picks"][point])

    def test_gate_abstains_below_its_number_of_training_groups(self):
        B = Bench(write(synth_rows(), "g1.jsonl"), check_sha=False)
        nested._W["B"], nested._W["E"] = B, {}
        E = nested.engine("t-base")
        g = B.targets[0]
        seen = set()
        for k in range(5):
            task, _ = B.task(g, k)
            if not task.pos:
                continue
            task.ctx = E.prior(exclude=(g,), removed=B.related(g))
            n = len({B.unit[i] for i in bits(task.pos)})
            seen.add(n)
            plain = nested.make_learner(E, 0.3, 2)(task)
            self.assertTrue(plain)
            self.assertEqual(nested.make_learner(E, 0.3, 2, n)(task), plain)
            self.assertEqual(nested.make_learner(E, 0.3, 2, n + 1)(task), [])
        self.assertTrue(seen)

    def test_own_engine_reads_training_units_only(self):
        """The own table of an "own" engine is mined from subsets of the task's TRAINING positives: no mask handed to the
        miners while the task prior is built holds a row outside them, and none of their units reaches into the test fold."""
        from xc_prior import XEngine
        import mine as base_miner
        B = Bench(write(synth_rows(), "o1.jsonl"), check_sha=False)
        g = B.targets[1]
        built = 0
        for k in range(5):
            task, test = B.task(g, k)
            if len({B.unit[i] for i in bits(task.pos)}) < 2 or not test & B.label_mask[g]:
                continue                                              # one training unit: no own table; nothing held out
            built += 1
            E = XEngine(B, [base_miner.mine], w_own=16.0)
            base = E.prior(exclude=(g,), removed=B.related(g))        # the cross-family pool is complete after this call
            atoms = E.mined(task.pos)
            seen, real = [], E.mined

            def spy(pos, real=real, seen=seen):
                seen.append(pos)
                return real(pos)
            E.mined = spy
            prior = E.task_prior(base, task.pos)
            changed = sum(1 for x in atoms if abs(prior.q(x[1]) - base.q(x[1])) > 1e-12)
            self.assertTrue(seen, "the own table was built")
            self.assertTrue(changed, "the own table moves some estimate")
            for m in seen:
                self.assertEqual(m & ~task.pos, 0)
                for i in bits(m):
                    self.assertEqual(B.unit_mask[B.unit[i]] & test, 0)
        self.assertTrue(built)

    def test_full_run_is_deterministic_and_complete(self):
        path = write(synth_rows(), "d.jsonl")
        r1 = nested.run(path, ("t-base",), 1, check_sha=False, log=lambda s: None)
        r2 = nested.run(path, ("t-base",), 1, check_sha=False, log=lambda s: None)
        self.assertEqual(json.dumps(r1, sort_keys=True, default=str), json.dumps(r2, sort_keys=True, default=str))
        toks = sorted(tok(l) for l in FAMS)
        for name, _, _ in nested.BUDGETS:
            self.assertEqual(sorted(r1["outer"][name]), toks)
            for g in nested.SIZES:
                self.assertEqual(sorted(r1["curve"][name][str(g)]), toks)
            for t in toks:
                o = r1["outer"][name][t]
                self.assertEqual(o["n"], r1["n_pos"][t])
                self.assertLessEqual(o["tp"], o["n"])
                self.assertLessEqual(r1["curve"][name]["1"][t]["n"], o["n"])
                oc = r1["outer_clean"][name][t]          # fold-clean sensitivity series: same rows scored
                self.assertEqual((oc["n"], oc["nb"], oc["no"]), (o["n"], o["nb"], o["no"]))
            sc = nested.pooled(r1["outer_clean"][name])
            self.assertGreaterEqual(sc["tp"], 0.6 * sc["n"])
        self.assertEqual(sum(v["tp"] for v in r1["memorise"].values()), 0)
        # positive control: the invented families are easy, the pipeline must learn them without false positives
        for name, _, _ in nested.BUDGETS:
            s = nested.pooled(r1["outer"][name])
            self.assertGreaterEqual(s["tp"], 0.8 * s["n"])
            self.assertEqual(s["fpb"] + s["fpo"], 0)
            c = {g: nested.pooled(r1["curve"][name][str(g)])["tp"] for g in nested.SIZES}
            self.assertLess(c[1], c[3])
            self.assertLessEqual(c[3], s["tp"])

    def test_shuffled_labels_collapse(self):
        path = write(synth_rows(), "s.jsonl")
        r = nested.run(path, ("t-base",), 1, check_sha=False, permute_seed=7, with_curve=False, log=lambda s: None)
        for name, _, _ in nested.BUDGETS:
            s = nested.pooled(r["outer"][name])
            self.assertEqual(s["n"], 51)
            self.assertLessEqual(s["tp"], 5)

    def test_keep_first_keeps_g_units(self):
        B = Bench(write(synth_rows(), "k.jsonl"), check_sha=False)
        g = B.targets[1]
        task, _ = B.task(g, 0)
        units = {B.unit[i] for i in bits(task.pos)}
        for size in (1, 2, 3, 99):
            m1 = nested.keep_first(size)(B, task, 0)
            m2 = nested.keep_first(size)(B, task, 0)
            self.assertEqual(m1, m2)
            self.assertEqual(m1 & ~task.pos, 0)
            self.assertEqual(len({B.unit[i] for i in bits(m1)}), min(size, len(units)))
            t2, _ = B.task(g, 0, keep_units=m1)
            self.assertEqual(t2.pos, m1)
            for u in units - {B.unit[i] for i in bits(m1)}:
                self.assertEqual(t2.train & B.unit_mask[u], 0, "a dropped unit leaves training with its siblings")


class Leak(unittest.TestCase):
    """Rows that may not influence a rule are overwritten IN MEMORY (payload and transport; groups, folds and labels stay);
    with fresh caches the rule must come out identical. Read guards: a miner cannot read a row outside the set it mines."""

    @staticmethod
    def _bench(name):
        B = Bench(write(synth_rows(), name), check_sha=False)
        for lab in B.targets:
            B.fold_masks(lab)                  # folds are a function of the payloads: freeze them before any overwrite
        return B

    @staticmethod
    def _poison(B, mask):
        for i in bits(mask):
            m = noise(7000 + i, 5 + i % 9)
            B.U.msgs[i] = m
            B.data.rows[i]["msg"] = m
            B.U.trs[i] = "udp" if B.U.trs[i] == "tcp" else "tcp"
        B.U._cache.clear()
        B.U._eq.clear()

    @staticmethod
    def _rules(B, fo, g, engine, k):
        nested._W["B"], nested._W["E"] = B, {}
        E = nested.engine(engine)
        removed = B.related(fo)
        prior = E.prior(exclude=(fo, g), removed=removed | B.related(g))
        task, test = B.task(g, k, removed, prior)
        return [nested.make_learner(E, t, c)(task) if task.pos else [] for t in nested.TAUS for c in (0, 1, 2)], task, test

    def test_held_out_fold_and_outer_family_do_not_reach_the_rule(self):
        """Overwritten: the rows of the held-out fold that are labelled like the scored family or '!', and every row
        related to the outer family. (The held-out rows of OTHER families feed the cross-family prior by design.)"""
        checked = 0
        for engine in ("t-base", "t-own"):
            for k in range(fdata.FOLDS):
                A = self._bench("x1.jsonl")
                fo, g = A.targets[0], A.targets[1]
                ref, task, test = self._rules(A, fo, g, engine, k)
                if not task.pos:
                    continue
                P = self._bench("x2.jsonl")
                self._poison(P, (test & (P.label_mask[g] | P.bang)) | P.related(fo))
                got, task2, test2 = self._rules(P, fo, g, engine, k)
                self.assertEqual((task2.pos, task2.neg, test2), (task.pos, task.neg, test))
                self.assertEqual(got, ref)
                self.assertTrue(any(r and r[0] for r in ref))
                checked += 1
        self.assertGreaterEqual(checked, 6)

    def test_fold_clean_learner_reads_nothing_of_the_held_out_fold(self):
        """Sensitivity variant of the outer pass: with the prior fitted on the training folds only, EVERY row of the held-out
        fold can be overwritten (whatever its label) without changing the rule."""
        checked = 0
        for engine in ("t-base", "t-own"):
            for k in range(fdata.FOLDS):
                rules = []
                for name in ("c1.jsonl", "c2.jsonl"):
                    B = self._bench(name)
                    fo = B.targets[1]
                    task, test = B.task(fo, k)
                    if name == "c2.jsonl":
                        self._poison(B, test)
                    nested._W["B"], nested._W["E"] = B, {}
                    E = nested.engine(engine)
                    task, test = B.task(fo, k)
                    rules.append([nested.make_learner(E, t, c, clean=(fo,))(task) if task.pos else []
                                  for t in (0.05, 0.3) for c in (0, 1, 2)])
                self.assertEqual(rules[0], rules[1])
                checked += any(r and r[0] for r in rules[0])
        self.assertGreaterEqual(checked, 6)

    def test_outer_family_rows_do_not_reach_any_inner_score(self):
        cfgs = tuple(nested.grid(("t-base", "t-own"))) + tuple(("t-own", 2, t, u) for t in nested.TAUS for u in (2, 3))
        A = self._bench("y1.jsonl")
        nested._W["B"], nested._W["E"] = A, {}
        ref = nested._inner_fo((2, cfgs))
        P = self._bench("y2.jsonl")
        self._poison(P, P.related(P.targets[2]))
        nested._W["B"], nested._W["E"] = P, {}
        self.assertEqual(nested._inner_fo((2, cfgs)), ref)

    def test_every_scored_family_is_excluded_from_its_prior(self):
        """Call-site invariant of the inner AND the outer pass (full run on invented data): whenever a family is scored, the
        prior in use was fitted without it and without the rows related to it; an inner score is taken in a universe from
        which exactly one other family (also excluded from the prior) and its related rows are removed."""
        import harness
        import learn
        import xc_prior
        tags, calls = {}, []
        real_prior = {c: c.prior for c in (learn.Engine, xc_prior.XEngine)}
        real_cv = harness.Bench.cv

        def spy_prior(cls):
            def prior(self, exclude=(), removed=0):
                p = real_prior[cls](self, exclude, removed)
                tags[id(p)] = (frozenset(exclude), removed, p)
                return p
            return prior

        def spy_cv(self, label, learner, removed=0, ctx=None, **kw):
            calls.append((self, label, removed, ctx))
            return real_cv(self, label, learner, removed, ctx, **kw)
        for c in real_prior:
            c.prior = spy_prior(c)
        harness.Bench.cv = spy_cv
        try:
            nested.run(write(synth_rows(), "e1.jsonl"), ("t-base",), 1, check_sha=False, log=lambda s: None, late=("t-own",))
        finally:
            for c, f in real_prior.items():
                c.prior = f
            harness.Bench.cv = real_cv
        inner = outer = 0
        for B, label, removed, ctx in calls:
            if ctx is None:                      # the memorise-exact control uses no prior
                self.assertEqual(removed, 0)
                continue
            exclude, prem, _ = tags[id(ctx)]
            self.assertIn(label, exclude)
            self.assertEqual(B.related(label) & ~prem, 0)
            if removed:
                fo = [x for x in exclude if x != label]
                self.assertEqual(len(fo), 1)
                self.assertEqual(removed, B.related(fo[0]))
                self.assertEqual(prem, removed | B.related(label))
                inner += 1
            else:
                self.assertEqual(exclude, frozenset((label,)))
                self.assertEqual(prem, B.related(label))
                outer += 1
        self.assertTrue(inner and outer)

    def test_read_guards(self):
        from harness import Guard
        B = self._bench("z1.jsonl")
        g = B.targets[0]
        task, test = B.task(g, 0)
        held_out = next(bits(test))
        self.assertEqual(task.bang & test, 0)
        for guarded in (task.unit, task.cls):
            self.assertIsInstance(guarded, Guard)
            guarded[next(bits(task.train))]
            with self.assertRaises(LookupError):
                guarded[held_out]
        seen = []

        def nosy(view):
            seen.append(1)
            i = next(bits(view.pos))
            view.U.msgs[i], view.U.trs[i], view.unit[i]
            for bad in (lambda: view.U.msgs[held_out], lambda: view.U.trs[held_out], lambda: view.unit[held_out],
                        lambda: list(view.U.msgs), lambda: view.U.rows, lambda: view.U.mask):
                with self.assertRaises((LookupError, AttributeError)):
                    bad()
            self.assertEqual((view.neg, view.bang, view.cls, view.unit_mask), (0, 0, None, None))
            return []
        Engine(B, (nosy,)).mined(task.pos)
        self.assertTrue(seen)
        self.assertFalse(hasattr(B.U, "rows"), "the universe does not keep the row dicts (they hold the label strings)")


class Report(unittest.TestCase):
    def test_markdown_tables_from_the_result_json(self):
        import contextlib
        import io
        import report_md
        path = write(synth_rows(), "r.jsonl")
        res = nested.run(path, ("t-base",), 1, check_sha=False, log=lambda s: None, late=("t-own",))
        ctl = nested.run(path, ("t-base",), 1, check_sha=False, permute_seed=7, with_curve=False, log=lambda s: None, late=("t-own",))
        inner = nested.run(path, ("t-base",), 1, check_sha=False, inner_only=True, log=lambda s: None)
        for name, dump in (("full.json", {"m": {"result": run.jsonable(res), "shuffled": run.jsonable(ctl)}}),
                           ("inner.json", {"m": {"result": run.jsonable(inner), "shuffled": None}})):
            f = os.path.join(_TMP.name, name)
            with open(f, "w") as h:
                json.dump(dump, h)
            buf = io.StringIO()
            with contextlib.redirect_stdout(buf):
                self.assertEqual(report_md.main([f]), 0)
            text = buf.getvalue()
            for point in res["points"]:
                self.assertIn("| %s |" % point, text)
            for t in res["families"]:
                self.assertIn("| %s |" % t, text)
            self.assertEqual("memorise-exact" in text, name == "full.json")
            self.assertEqual("shuffled labels" in text, name == "full.json")
            self.assertEqual("Data-efficiency curve" in text, name == "full.json")
            for lab in FAMS:
                self.assertNotIn(lab, text)


class Guard(unittest.TestCase):
    def test_outer_pass_on_the_registered_file_needs_an_explicit_ok(self):
        path = write(synth_rows(), "ok.jsonl")
        import hashlib
        real = fdata.TRAFFIC_SHA_PREFIX
        fdata.TRAFFIC_SHA_PREFIX = hashlib.sha256(open(path, "rb").read()).hexdigest()[:12]   # pretend it is the registered file
        try:
            with self.assertRaises(SystemExit):
                nested.run(path, ("t-base",), 1, log=lambda s: None)
            self.assertIn("predicted", nested.run(path, ("t-base",), 1, inner_only=True, log=lambda s: None))
            self.assertIn("outer", nested.run(path, ("t-base",), 1, log=lambda s: None, outer_ok=True, with_curve=False))
        finally:
            fdata.TRAFFIC_SHA_PREFIX = real

    def test_outer_pass_needs_rule_md(self):
        real = run.os.path.exists
        run.os.path.exists = lambda p: False if p.endswith("RULE.md") else real(p)
        try:
            self.assertEqual(run.main(["--traffic", "/nonexistent/file.jsonl"]), 2)
        finally:
            run.os.path.exists = real


class LabelStrings(unittest.TestCase):
    def test_no_learner_module_looks_inside_a_label_string(self):
        """The '!' flag of a row is set once by the data layer (fdata.py); the harness only groups rows by label. No module
        of the learner may read a label, and no module of the pipeline may test the '!' prefix."""
        import re
        here = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
        learner = ("core", "mine", "m_rel", "m_tlv", "m_text", "plain", "learn", "xc_prior")
        for name in learner + ("harness", "nested"):
            src = open(os.path.join(here, name + ".py")).read()
            self.assertTrue(re.search(r"startswith\(\s*b?[\"']!", src) is None, name + ".py tests the '!' prefix")
            if name in learner:                # (family names are used as opaque dictionary keys only)
                self.assertTrue('["label"]' not in src, name + ".py reads a label")

    def test_prior_families_are_the_classes_without_flagged_rows(self):
        B = Bench(write(synth_rows(), "lab.jsonl"), check_sha=False)
        E = Engine(B, (mine,))
        self.assertTrue(E.prior_labels)
        for lab, m in B.label_mask.items():
            self.assertEqual(lab in E.prior_labels, not m & B.bang)


if __name__ == "__main__":
    unittest.main()
