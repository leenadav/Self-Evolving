#!/usr/bin/env python3
"""Nested leave-one-family-out protocol.

A CONFIGURATION is (engine, cover, tau, gate):
  engine  a reliability prior kind plus a set of generic invariant miners (ENGINES). Prior kinds: "gt" (Good-Turing estimate
          per atom class, fitted on the other families), "bucket" (pooled count tables of the other families), "own" (the "gt"
          estimate whose pool also holds a table computed from the task's own training units, xc_prior.py)
  tau     every mined invariant whose prior violation rate q is <= tau enters the rule (a conjunction)
  cover   0: nothing more. 1 / 2: further invariants (any q) are added until no training negative survives the rule -
          1 picks the invariant with the most rejections per unit of risk first, 2 the most reliable rejecting one first
  gate    0: always emit the rule. u > 0: emit nothing when the task has fewer than u training groups (abstention)

For an outer family F_o:
  INNER  every other target G is scored by grouped 5-fold CV inside the universe without F_o's rows and without any row that
         shares a unit with F_o; the reliability prior used for G is fitted without F_o and without G (and without rows that
         share a unit with either). Every configuration of the grid is scored this way; `pick` chooses ONE per budget.
  OUTER  F_o is scored once by grouped 5-fold CV in the full universe with the picked configuration and a prior fitted
         without F_o (and without rows sharing a unit with F_o).
Nothing of F_o is used to fit a prior or to pick a configuration.

A MENU is (name, engines, late engines). The pick has two stages (function run):
  stage 1  at BASE_POINT one configuration is picked from the whole grid of the engines and the late engines, gate 0;
  stage 2  at every tighter operating point the configuration is that base configuration plus a gate, and only the gate is
           picked (GATES). The tighter points therefore differ from the base point in ONE number: how many training groups
           a family needs before a rule is emitted for it.
           A point with a larger budget than the base point is picked like the base point (whole grid, gate 0).
Reference points "<name>*" are the ablation: a one-stage pick over the grid of the menu's engines alone - no late (own-table)
engine and no abstention - at the same budgets.
"""
import importlib
import multiprocessing

from core import bits
import fdata
from fdata import tok
from harness import Bench
from learn import Engine, build, h32
from xc_prior import XEngine

TAUS = (0.005, 0.01, 0.02, 0.03, 0.05, 0.075, 0.1, 0.125, 0.15, 0.175, 0.2, 0.25, 0.3, 0.4, 0.5, 0.7, 1.0)
COVERS = (0, 1, 2)
# experimental cover variants (not in the grid; see PROGRESS.md): risk caps, redundant cover, abstention on surviving negatives
COVER_CAP = {4: 0.5, 6: 0.5, 7: 0.3, 8: 0.2}
COVER_MODE = {3: 2, 4: 1, 6: 5, 7: 5, 8: 5, 9: 1}      # 5: redundant cover (every invariant that rejects a surviving training negative)
COVER_ABSTAIN = {9: 0, 3: 0}
MINERS_STRONG = (("mine", "mine"), ("m_rel", "mine_rel"), ("m_tlv", "mine_tlv"), ("m_text", "mine_text"))
MINERS_ALL = (("mine", "mine"), ("m_rel", "mine_rel_all"), ("m_tlv", "mine_tlv"), ("m_text", "mine_text_all"))
MINERS_PLAIN = (("mine", "mine"), ("plain", "mine_rel_plain_all"), ("plain", "mine_tlv_plain"), ("plain", "mine_text_plain_all"))
ENGINES = {
    "gt-plain": ("gt", MINERS_PLAIN),
    "bucket-plain": ("bucket", MINERS_PLAIN),
    "gt-all": ("gt", MINERS_ALL),
    "bucket-all": ("bucket", MINERS_ALL),
    "gt-strong": ("gt", MINERS_STRONG),
    "bucket-strong": ("bucket", MINERS_STRONG),
    "own-plain": ("own", MINERS_PLAIN, {"w_own": 16.0}),
    "own-all": ("own", MINERS_ALL, {"w_own": 16.0}),
}
DEFAULT_ENGINES = ("gt-all", "bucket-all")
# The two registered menus (RULE.md): the conservative one is the primary result, the extended one a secondary analysis.
# (name, engines, late engines)
MENUS = (("conservative", ("gt-plain", "bucket-plain"), ("own-plain",)), ("extended", ("gt-all", "bucket-all"), ("own-all",)))
# The own-table engines are offered at the base point only: on the inner families their gain is confined to budgets of about
# 15 '!' FP and more, and in a one-stage pick at the strict point they made the conservative menu unstable (PROGRESS.md).
BASE_POINT = "balanced"
GATES = (0, 2, 3, 4, 5, 6, 8, 10, 12, 16)       # minimum number of training groups for a rule to be emitted (0: no gate)
REF = "*"                                       # suffix of the reference points (one-stage pick, no abstention)
# name, max inner '!' FP, max inner other-family FP (pooled over the 21 inner families)
BUDGETS = (("tight", 2, 1), ("strict", 4, 1), ("mid", 9, 1), ("wide", 15, 1), ("balanced", 21, 1), ("loose", 40, 1))
SIZES = (1, 2, 3, 5)
PERMUTE_SEED = 20261218
KEYS = ("tp", "n", "fpb", "nb", "fpo", "no", "fpb_own", "units", "abst")

_W = {"B": None, "E": {}}


def grid(engines):
    return [(e, c, t, 0) for e in engines for c in COVERS for t in TAUS]


def make_learner(E, tau, cover, gate=0, clean=None):
    """The registered learner. clean=None: the cross-family prior is the one handed over in task.ctx (fitted by the caller
    on every row of the other labels). clean=(labels): the FOLD-CLEAN sensitivity variant - the cross-family prior is fitted
    here on the TRAINING rows of the task only (without `labels` and the rows related to them), so that no row of the
    held-out fold reaches the rule in any way."""
    own = getattr(E, "task_prior", None)          # "own" engines: the pool of the prior depends on the training positives
    rel = 0
    for lab in clean or ():
        rel |= E.B.related(lab)

    def learner(task):
        if gate and len({task.unit[i] for i in bits(task.pos)}) < gate:
            return []                       # fewer training groups than the gate of this operating point: emit nothing
        base = task.ctx if clean is None else E.prior(exclude=tuple(clean), removed=rel | (E.U.all & ~task.train))
        prior = base if own is None else own(base, task.pos)
        conj, cm = build(E.mined(task.pos), prior, tau, task.neg, E.U, COVER_MODE.get(cover, cover), COVER_CAP.get(cover, 1.0))
        if cover in COVER_ABSTAIN and (cm & task.neg).bit_count() > COVER_ABSTAIN[cover]:
            return []                       # the rule still accepts known negatives of its own training data: emit nothing
        return [tuple(conj)]
    return learner


def engine(name):
    E = _W["E"].get(name)
    if E is None:
        spec = ENGINES[name]
        fs = [getattr(importlib.import_module(m), f) for m, f in spec[1]]
        kw = spec[2] if len(spec) > 2 else {}
        E = XEngine(_W["B"], fs, **kw) if spec[0] == "own" else Engine(_W["B"], fs, prior_kind=spec[0], **kw)
        for other in _W["E"].values():             # same miners: same mined invariants, so the mining cache is shared
            if other.miners == E.miners and other.drop_kinds == E.drop_kinds:
                E._mined = other._mined
                break
        _W["E"][name] = E
    return E


def _inner_fo(args):
    """Scores of the configurations `cfgs` on every inner family of outer family number fo_idx."""
    fo_idx, cfgs = args
    B = _W["B"]
    fo = B.targets[fo_idx]
    removed = B.related(fo)
    by_engine = {}
    for cfg in cfgs:
        by_engine.setdefault(cfg[0], []).append(cfg)
    out = {}
    for e, lst in by_engine.items():
        E = engine(e)
        for g in B.targets:
            if g == fo:
                continue
            prior = E.prior(exclude=(fo, g), removed=removed | B.related(g))
            for cfg in lst:
                _, c, t, u = cfg
                r = B.cv(g, make_learner(E, t, c, u), removed=removed, ctx=prior)
                out[cfg + (tok(g),)] = (r["tp"], r["fpb"], r["fpo"], r["n"])
    return tok(fo), out


def pick(table_fo, cfgs, max_bang, max_other):
    """The configuration with the most inner TP among those with pooled inner '!' FP <= max_bang and other-family FP <=
    max_other; when none qualifies, the one with the fewest inner false positives (ties: more TP). Remaining ties: the
    earlier configuration of the grid. Returns (cfg, pooled inner score (tp, fpb, fpo, n))."""
    acc = {cfg: [0, 0, 0, 0] for cfg in cfgs}
    for key, v in table_fo.items():             # key = configuration + (inner family,)
        a = acc.get(key[:-1])
        if a is not None:
            for j in range(4):
                a[j] += v[j]
    best = None
    for i, cfg in enumerate(cfgs):
        tp, fpb, fpo, n = acc[cfg]
        ok = fpb <= max_bang and fpo <= max_other
        key = (1, tp, -(fpb + fpo), -i) if ok else (0, -(fpb + fpo), tp, -i)
        if best is None or key > best[0]:
            best = (key, cfg, tuple(acc[cfg]))
    return best[1], best[2]


def keep_first(g):
    """Data-efficiency curve: keep g training groups of the family (hash order, deterministic)."""
    def keep(B, task, k):
        # the order hashes the group NUMBER, which follows the row order of the file: for a given file the curve is
        # deterministic, but (unlike every other number of the run) it is not invariant to a reordering of the rows
        units = sorted({task.unit[i] for i in bits(task.pos)}, key=lambda u: h32("curve", task.seed, u))
        m = 0
        for u in units[:g]:
            m |= B.unit_mask[u] & task.pos
        return m
    return keep


def slim(r):
    return {k: r[k] for k in KEYS}


def _outer_fo(args):
    fo_idx, cfgs, with_curve = args
    import base
    B = _W["B"]
    fo = B.targets[fo_idx]
    out = {"cfg": {}, "curve": {}, "clean": {}}
    for cfg in cfgs:
        e, c, t, u = cfg
        E = engine(e)
        prior = E.prior(exclude=(fo,), removed=B.related(fo))
        learner = make_learner(E, t, c, u)
        out["cfg"][cfg] = slim(B.cv(fo, learner, removed=0, ctx=prior))
        if with_curve:
            out["curve"][cfg] = {g: slim(B.cv(fo, learner, removed=0, ctx=prior, keep=keep_first(g))) for g in SIZES}
            # sensitivity: the same configuration with the cross-family prior fitted on the training folds only
            out["clean"][cfg] = slim(B.cv(fo, make_learner(E, t, c, u, clean=(fo,)), removed=0))
    out["memorise"] = slim(B.cv(fo, base.memorise_exact))
    return tok(fo), out


def _map(pool, f, jobs):
    return [f(j) for j in jobs] if pool is None else pool.map(f, jobs, chunksize=1)


def run(path, engines=DEFAULT_ENGINES, procs=4, permute_seed=None, inner_only=False, with_curve=True, check_sha=True, log=print,
        late=(), outer_ok=False):
    """The whole protocol. Returns a JSON-serialisable dict keyed by opaque family tokens. `late`: engines whose
    configurations are offered at BASE_POINT only (appended to the grid after `engines`). `outer_ok`: the outer pass on
    the registered traffic file runs only when the caller says so explicitly (run.py does, once); any other caller that
    forgets inner_only=True is stopped here instead of evaluating the outer families by accident."""
    B = Bench(path, check_sha=check_sha, permute_seed=permute_seed)
    if not inner_only and not outer_ok and B.data.sha256.startswith(fdata.TRAFFIC_SHA_PREFIX):
        raise SystemExit("nested.run: the outer pass on the registered traffic file needs outer_ok=True (only run.py sets it); "
                         "use inner_only=True")
    _W["B"], _W["E"] = B, {}
    late = tuple(e for e in late if e not in engines)
    cfgs_ref, cfgs_all = grid(engines), grid(tuple(engines) + late)
    bud = {name: (mb, mo) for name, mb, mo in BUDGETS}
    points = [name for name, _, _ in BUDGETS] + [name + REF for name, _, _ in BUDGETS]
    nt = len(B.targets)
    pool = multiprocessing.get_context("fork").Pool(procs) if procs > 1 else None
    try:
        tables = dict(_map(pool, _inner_fo, [(i, tuple(cfgs_all)) for i in range(nt)]))
        toks = [tok(l) for l in B.targets]
        # stage 1: the base configuration of every outer split; then the gated versions of all base configurations
        base = {fo: pick(tables[fo], cfgs_all, *bud[BASE_POINT]) for fo in toks}
        gated = sorted({cfg[:3] + (u,) for cfg, _ in base.values() for u in GATES if u})
        if gated:
            for fo, t in _map(pool, _inner_fo, [(i, tuple(gated)) for i in range(nt)]):
                tables[fo].update(t)
        res = {"engines": list(engines), "late_engines": list(late), "base_point": BASE_POINT, "gates": list(GATES),
               "points": points, "taus": list(TAUS), "budgets": [list(b) for b in BUDGETS], "families": toks,
               "picks": {}, "inner": {}, "predicted": {}, "predicted_per": {},
               "n_pos": {tok(l): B.label_mask[l].bit_count() for l in B.targets}}
        picks = {}
        for point in points:
            mb, mo = bud[point[:-len(REF)] if point.endswith(REF) else point]
            picks[point] = {}
            res["picks"][point], res["inner"][point], res["predicted_per"][point] = {}, {}, {}
            pred = [0.0, 0.0, 0.0]
            for fo in toks:
                if point.endswith(REF):                 # ablation: one stage, the menu's engines alone, no gate
                    cfg, sc = pick(tables[fo], cfgs_ref, mb, mo)
                elif point == BASE_POINT:
                    cfg, sc = base[fo]
                elif mb > bud[BASE_POINT][0]:           # looser than the base point: one stage over the whole grid, no gate
                    cfg, sc = pick(tables[fo], cfgs_all, mb, mo)
                else:                                   # stage 2: the base configuration, only the gate is picked
                    cfg, sc = pick(tables[fo], [base[fo][0][:3] + (u,) for u in GATES], mb, mo)
                picks[point][fo] = cfg
                res["picks"][point][fo] = list(cfg)
                res["inner"][point][fo] = list(sc)
                # prediction for fo: its INNER score, under the configuration picked for fo, in the other outer splits
                oth = [tables[f2][cfg + (fo,)] for f2 in toks if f2 != fo]
                res["predicted_per"][point][fo] = [round(sum(v[j] for v in oth) / len(oth), 2) for j in range(3)]
                for j in range(3):
                    pred[j] += sum(v[j] for v in oth) / len(oth)
            res["predicted"][point] = [round(x, 2) for x in pred]
            log("inner pick [%s]: predicted outer TP %.2f  '!' FP %.2f  other FP %.2f" % ((point,) + tuple(res["predicted"][point])))
        if inner_only:
            return res
        jobs = [(i, tuple(sorted({picks[p][toks[i]] for p in points})), with_curve) for i in range(nt)]
        outer = dict(_map(pool, _outer_fo, jobs))
    finally:
        if pool is not None:
            pool.close()
            pool.join()
    res["outer"], res["curve"], res["memorise"] = {}, {}, {fo: outer[fo]["memorise"] for fo in toks}
    res["outer_clean"] = {}
    for p in points:
        res["outer"][p] = {fo: outer[fo]["cfg"][picks[p][fo]] for fo in toks}
        if with_curve:
            res["curve"][p] = {str(g): {fo: outer[fo]["curve"][picks[p][fo]][g] for fo in toks} for g in SIZES}
            res["outer_clean"][p] = {fo: outer[fo]["clean"][picks[p][fo]] for fo in toks}
    return res


def pooled(per):
    s = {k: 0 for k in KEYS}
    s["fam"] = 0
    for r in per.values():
        for k in KEYS:
            s[k] += r[k]
        s["fam"] += bool(r["n"] and r["tp"] >= 0.9 * r["n"] and r["fpb"] == 0 and r["fpo"] == 0)
    return s
