#!/usr/bin/env python3
"""Structure-aware reliability priors: a task-dependent POOL for the Good-Turing estimate (wrapper of learn.Engine).

The stock prior (learn.PriorGT) estimates the chance q that an invariant mined from the training units is violated by a
held-out unit as q = (n1 + a) / (u + b), with (a, b) fitted per atom class on the simulated few-unit splits of ALL other
families, every family counting the same for every target. Families differ in structure, and the violation rate of an atom
class differs between families far more than a pooled table can express. This module keeps the estimator, the (a, b) grid
and the class -> kind -> all back-off of PriorGT, and makes the pool depend on the task in two generic ways:

  OWN TABLE    the training positives of the task are themselves split into few-unit subsets, exactly as Engine does for
               another family (same split sizes, same repetitions), and the violations that the task's OWN remaining
               training units cause are counted. This table enters the pool with weight w_own (other families: weight 1):
               the family's own class-level reliability, as far as its training units reveal it, shrunk toward the
               cross-family estimate. Only training rows are used; no row of a held-out fold.
  SIMILARITY   another family's table is weighted by sim ** gamma (rescaled to mean 1 over the pool), sim = Bhattacharyya
               coefficient between two PROFILES: the shares of mined invariants per atom kind (or atom class) of that
               family and of the task's training positives. A family whose invariants are of the same kinds as the
               task's counts more.

Two further options were built for the same question and are kept for the record (both measured as NOT helpful):
  JACKKNIFE    (loo=1) the single-unit count n1 that the Good-Turing estimate uses is recomputed the same way for every atom
               kind: the number of training units that violate the invariant's slot re-fitted without that unit.
  COUNT TABLES (kind="bucket") the own table added to the pooled count tables of learn.Prior instead.

All of it is estimated from mined atoms and counts only. No protocol knowledge: there is no constant about any format here,
no branching on a label, and the parameters (w_own, gamma, profile level, loo) are generic numbers enumerated by the
configuration grid. With w_own = 0, gamma = 0 and loo = 0 the prior reproduces learn.PriorGT.

Exclusion semantics are those of Engine.prior(exclude, removed): the pool for a target G inside the universe without the
outer family F is built from tables computed without the rows related to F or G, and the own table is built from the
training positives handed to the learner (which never contain a held-out fold).

Measured (inner numbers only, nested leave-one-family-out prediction, 22 targets, 266 positives; 2026-12-18):
  own table, w_own 8 / 16 / 32 / 64, engine alone, all miners: balanced point 119-123 TP at 20-22 '!' FP against 105 at 23
  for the stock Good-Turing engine alone; with the conservative miner set, w_own 16: 120 at 20 against 109 at 26. The gain
  is confined to inner budgets of about 15 '!' FP and more; the tight, strict and mid points do not move beyond their pick
  noise, and with the conservative miners the strict pick became less stable (predicted '!' FP 23 against 10). Similarity
  weighting, the jackknife count and the count-table variant bring no consistent gain. Ranking quality of q against
  held-out violations (AUC over about 14,000 mined invariants of the development folds): stock 0.796, own table
  0.800-0.803, jackknife 0.808; no estimator tested exceeds 0.81.

Use: xc_prior.install(nested, {"xc-own16": (nested.MINERS_ALL, {"w_own": 16.0})}) registers the engine and routes
nested.engine / nested.make_learner through it (stock engines keep working unchanged).
"""
import math

from core import bits
from learn import Engine, GT_A, GT_B, build, gt_q

GRID = tuple((a, b) for a in GT_A for b in GT_B)      # same order as learn.gt_fit: a outer, b inner
NG = len(GRID)
_LQ = {}


def _lq(n1, u):
    e = _LQ.get((n1, u))
    if e is None:
        qs = [gt_q(n1, u, a, b) for a, b in GRID]
        e = _LQ[(n1, u)] = ([math.log(q) for q in qs], [math.log(1.0 - q) for q in qs])
    return e


class TabStat:
    """Sufficient statistics of one reliability table for the grid fit: per class / kind / all atoms a vector with the
    log-likelihood of every (a, b) of the grid and, last, the total weight. `profile`: {level: {key: share}}."""
    __slots__ = ("cls", "kind", "all", "profile")

    def __init__(self, gt_cells, profile=None):
        self.cls, self.kind, self.all = {}, {}, [0.0] * (NG + 1)
        self.profile = profile or {}
        for key in sorted(gt_cells, key=repr):
            e = gt_cells[key]
            cls, kind, n1, u = key[0], key[1], key[2], key[3]
            lq, l1 = _lq(n1, u)
            v, t = e[0], e[1]
            c = [v * lq[i] + (t - v) * l1[i] for i in range(NG)]
            c.append(t)
            for d, k in ((self.cls, cls), (self.kind, kind)):
                g = d.get(k)
                if g is None:
                    d[k] = list(c)
                else:
                    for i in range(NG + 1):
                        g[i] += c[i]
            g = self.all
            for i in range(NG + 1):
                g[i] += c[i]


def profile_of(atoms):
    """Shares of mined invariants per atom kind and per atom class. atoms: Engine.mined(...) entries."""
    out = {"kind": {}, "cls": {}}
    n = len(atoms)
    for x in atoms:
        keys = x[1]
        out["cls"][keys[1]] = out["cls"].get(keys[1], 0.0) + 1.0 / n
        out["kind"][keys[2]] = out["kind"].get(keys[2], 0.0) + 1.0 / n
    return out


def bhattacharyya(p, q):
    if len(p) > len(q):
        p, q = q, p
    return sum(math.sqrt(v * q[k]) for k, v in p.items() if k in q)


def _argmax(vec):
    best, bi = None, 0
    for i in range(NG):
        if best is None or vec[i] > best + 1e-12:
            best, bi = vec[i], i
    return GRID[bi]


class PriorX:
    """Good-Turing prior over a WEIGHTED pool of table statistics. parts: [(TabStat, weight)]."""

    def __init__(self, parts, min_weight, uid=0):
        self.uid, self.parts, self.min_weight = uid, [(s, w) for s, w in parts if w > 0.0], min_weight
        self._fit, self._memo = {}, {}

    def _vec(self, level, key):
        acc = [0.0] * (NG + 1)
        for s, w in self.parts:
            g = s.all if level == 2 else (s.cls if level == 0 else s.kind).get(key)
            if g is not None:
                for i in range(NG + 1):
                    acc[i] += w * g[i]
        return acc

    def _params(self, level, key):
        k = (level, key)
        p = self._fit.get(k)
        if p is None:
            vec = self._vec(level, key)
            if level < 2 and vec[NG] < self.min_weight:
                p = False
            else:
                p = _argmax(vec) if vec[NG] > 0.0 else (1.0, 1.0)
            self._fit[k] = p
        return p or None

    def q(self, keys):
        r = self._memo.get(keys)
        if r is None:
            cls, kind, n1, u = keys[1], keys[2], keys[3], keys[4]
            p = self._params(0, cls) or self._params(1, kind) or self._params(2, None)
            r = self._memo[keys] = gt_q(n1, u, p[0], p[1])
        return r


class PriorBOwn:
    """The count-table prior (learn.Prior) with the task's own table added to the pooled counts with weight w."""

    def __init__(self, base, own_tab, w, uid=0):
        self.uid, self.base, self.own, self.w, self.shrink = uid, base, own_tab, w, base.shrink
        g, o = base.tot.get((), (0.5, 1.0)), own_tab.get((), (0.0, 0.0))
        den = g[1] + w * o[1]
        self.q0 = (g[0] + w * o[0]) / den if den else 0.5
        self._memo = {}

    def q(self, keys):
        r = self._memo.get(keys)
        if r is None:
            r = self.q0
            for k in keys[0]:
                e, o = self.base.tot.get(k), self.own.get(k)
                if e is None and o is None:
                    continue
                v = (e[0] if e else 0.0) + (self.w * o[0] if o else 0.0)
                n = (e[1] if e else 0.0) + (self.w * o[1] if o else 0.0)
                r = (v + self.shrink * r) / (n + self.shrink)
            self._memo[keys] = r
        return r


class Pool(PriorX):
    """The cross-family pool for one (exclude, removed): usable as a plain prior (every family weight 1) and as the base
    of task priors."""


class XEngine(Engine):
    """Engine whose learners use a task-dependent pool. w_own: weight of the task's own table (0: off). gamma: exponent of
    the profile similarity (0: off). level: "kind" or "cls", the profile used for the similarity. own_min: the own table is
    used only when the task has at least this many training units."""

    def __init__(self, bench, miners, w_own=0.0, gamma=0.0, level="kind", own_min=2, loo=0, kind="gt", **kw):
        kw["prior_kind"] = kind                      # "gt": Good-Turing pool (PriorX); "bucket": count tables (learn.Prior)
        Engine.__init__(self, bench, miners, **kw)
        self.w_own, self.gamma, self.level, self.own_min, self.loo = float(w_own), float(gamma), level, int(own_min), int(loo)
        self.kind = kind
        self._stats, self._own, self._task, self._loo, self._own_tabs = {}, {}, {}, {}, {}

    def mined(self, pos):
        """With loo: the single-unit count n1 of every invariant is replaced by a JACKKNIFE count that means the same for
        every atom kind: the number of training units that violate the invariant's slot when it is re-fitted without that
        unit. Where some leave-one-out fit does not produce the slot at all, the miner's own n1 is kept as a floor."""
        if not self.loo:
            return Engine.mined(self, pos)
        r = self._loo.get(pos)
        if r is None:
            raw = Engine.mined(self, pos)
            um = {}
            for i in bits(pos):
                um[self.B.unit[i]] = um.get(self.B.unit[i], 0) | (1 << i)
            if len(um) < 2:
                r = raw
            else:
                viol, gone = {}, set()
                slots = {x[4] for x in raw}
                for u in sorted(um):
                    sub = {}
                    for x in Engine.mined(self, pos & ~um[u]):
                        sub[x[4]] = sub.get(x[4], self.U.all) & x[2]
                    for slot in slots:
                        ms = sub.get(slot)
                        if ms is None:
                            gone.add(slot)
                        elif um[u] & ~ms:
                            viol[slot] = viol.get(slot, 0) + 1
                r = []
                for a, keys, m, meta, slot in raw:
                    n1 = viol.get(slot, 0)
                    if slot in gone and keys[3] > n1:
                        n1 = keys[3]
                    r.append((a, keys[:3] + (min(n1, 8),) + keys[4:], m, meta, slot))
            self._loo[pos] = r
        return r

    def stat(self, label, removed=0):
        pos = self.B.label_mask[label] & ~removed
        s = self._stats.get((label, pos))
        if s is None:
            tab = self.table(label, removed)
            s = self._stats[(label, pos)] = TabStat(tab.get("gt", {}), profile_of(self.mined(pos)) if pos and tab else None)
        return s

    def prior(self, exclude=(), removed=0):
        if self.kind != "gt":
            return Engine.prior(self, exclude, removed)
        key = (frozenset(exclude), removed)
        p = self._priors.get(key)
        if p is None:
            parts = [(self.stat(l, removed), 1.0) for l in self.prior_labels if l not in exclude]
            p = self._priors[key] = Pool(parts, self.gt_min, len(self._priors))
        return p

    def own_table(self, pos):
        """Table of the task's own training positives: simulated few-unit splits inside `pos` only."""
        t = self._own_tabs.get(pos)
        if t is None:
            t = self._own_tabs[pos] = self._build_table(None, pos)
        return t

    def own_stat(self, pos):
        s = self._own.get(pos)
        if s is None:
            s = self._own[pos] = TabStat(self.own_table(pos).get("gt", {}))
        return s

    def task_prior(self, base, pos):
        """The prior a learner uses for training positives `pos`, given the cross-family pool `base`."""
        if self.kind != "gt":
            if self.w_own <= 0.0 or not hasattr(base, "tot") or len({self.B.unit[i] for i in bits(pos)}) < max(2, self.own_min):
                return base
            key = (base.uid, pos)
            p = self._task.get(key)
            if p is None:
                p = self._task[key] = PriorBOwn(base, self.own_table(pos), self.w_own, (base.uid, len(self._task)))
            return p
        if not isinstance(base, Pool) or (self.w_own <= 0.0 and self.gamma <= 0.0):
            return base
        key = (base.uid, pos)
        p = self._task.get(key)
        if p is None:
            parts = base.parts
            if self.gamma > 0.0:
                prof = profile_of(self.mined(pos))[self.level]
                ws = [bhattacharyya(prof, s.profile[self.level]) ** self.gamma if s.profile else 0.0 for s, _ in parts]
                live = [w for (s, _), w in zip(parts, ws) if s.all[NG] > 0.0]
                mean = sum(live) / len(live) if live else 0.0
                if mean > 0.0:
                    parts = [(s, w0 * w / mean) for (s, w0), w in zip(parts, ws)]
            if self.w_own > 0.0 and len({self.B.unit[i] for i in bits(pos)}) >= max(2, self.own_min):
                parts = list(parts) + [(self.own_stat(pos), self.w_own)]
            p = self._task[key] = PriorX(parts, self.gt_min, (base.uid, len(self._task)))
        return p


def make_learner_factory(nested):
    """A replacement for nested.make_learner that asks the engine for a task prior when it offers one."""
    def make_learner(E, tau, cover):
        mode, cap = nested.COVER_MODE.get(cover, cover), nested.COVER_CAP.get(cover, 1.0)
        tp = getattr(E, "task_prior", None)

        def learner(task):
            prior = task.ctx if tp is None else tp(task.ctx, task.pos)
            conj, cm = build(E.mined(task.pos), prior, tau, task.neg, E.U, mode, cap)
            if cover in nested.COVER_ABSTAIN and (cm & task.neg).bit_count() > nested.COVER_ABSTAIN[cover]:
                return []
            return [tuple(conj)]
        return learner
    return make_learner


def install(nested, variants):
    """Register engines in nested.ENGINES and route nested.engine / nested.make_learner through XEngine.
    variants: {name: (miners, kwargs for XEngine)}. Returns the tuple of names."""
    import importlib
    stock = nested.engine
    for name, (miners, kw) in variants.items():
        nested.ENGINES[name] = ("xc", miners, dict(kw))

    def engine(name):
        spec = nested.ENGINES[name]
        if spec[0] != "xc":
            return stock(name)
        E = nested._W["E"].get(name)
        if E is None:
            fs = [getattr(importlib.import_module(m), f) for m, f in spec[1]]
            E = nested._W["E"][name] = XEngine(nested._W["B"], fs, **spec[2])
            for other in nested._W["E"].values():          # engines with the same miners share the mining caches
                if other is not E and other.miners == E.miners and other.drop_kinds == E.drop_kinds:
                    E._mined = other._mined
                    if (other.cap, other.split_reps, other.gt_cap, getattr(other, "loo", 0)) == (E.cap, E.split_reps, E.gt_cap, E.loo):
                        E._tables = other._tables
                        if isinstance(other, XEngine):
                            E._stats, E._own, E._loo, E._own_tabs = other._stats, other._own, other._loo, other._own_tabs
                        break
        return E
    nested.engine = engine
    nested.make_learner = make_learner_factory(nested)
    return tuple(variants)
