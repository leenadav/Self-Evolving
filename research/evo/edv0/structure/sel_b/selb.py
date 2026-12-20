#!/usr/bin/env python3
"""SEL-B: per-family operating-point chooser for the fable_dev learner (dev only, NOT COUNTED).

For an outer family F and outer fold k, the chooser sees ONLY the training rows of that fold (F's training positive
groups and the training negatives) plus the cross-family prior that fable_dev already uses (fitted without F).
It runs an inner grouped CV on those training rows: positive groups of F are dealt round-robin (hash order) to J
sub-folds, every other training group goes to sub-fold hash % J. For every configuration of a fixed SEQUENCE
(ordered from conservative to aggressive WITHOUT looking at F) it counts
  tp_c   held-out training positives accepted
  fg_c   held-out negative groups with >= 1 accepted negative row ("!" or other label)
  ng     held-out negative groups (every training group with a negative row is held out once)
and the Clopper-Pearson upper bound U_c = CP_upper(fg_c, ng, delta). Fixed-sequence testing (Learn-then-Test style):
walk the sequence from the most conservative end, stop at the first c with U_c > eps; among the certified prefix pick
the one with the most tp_c (ties: earlier). Nothing certified, or fewer than 2 training positive groups -> abstain
(emit no rule). The picked configuration is then trained on the whole training fold and scored on the outer test fold.

Bound statement (checkable): for every emitted rule, the inner-CV estimate says its negative-GROUP acceptance rate is
<= eps at confidence 1-delta (family-wise over the sequence, by fixed-sequence testing). Assumptions: held-out groups
exchangeable with the test fold's groups; a rule trained on (J-1)/J of the training groups is representative of one trained
on all of them. Check: realized test-fold negative-group acceptance rate per emitted (family, fold) vs eps.
"""
import hashlib
import math
import os
import sys

FABLE = os.environ.get("FABLE_DIR") or os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "..", "fable_dev")
sys.path.insert(0, FABLE)

import nested  # noqa: E402
from core import bits  # noqa: E402
from fdata import FOLDS, tok  # noqa: E402
from harness import Guard, GuardMasks, Task  # noqa: E402

_W = {"B": None}


def h(*parts):
    return hashlib.sha256("|".join(str(p) for p in parts).encode()).hexdigest()


def binom_cdf(x, n, p):
    if p <= 0.0:
        return 1.0
    if p >= 1.0:
        return 1.0 if x >= n else 0.0
    s, lp, lq = 0.0, math.log(p), math.log1p(-p)
    for i in range(x + 1):
        s += math.exp(math.lgamma(n + 1) - math.lgamma(i + 1) - math.lgamma(n - i + 1) + i * lp + (n - i) * lq)
    return min(1.0, s)


def binom_sf(x, n, p):
    """P(X >= x | n, p)."""
    return 1.0 if x <= 0 else 1.0 - binom_cdf(x - 1, n, p)


def cp_upper(x, n, delta):
    """One-sided Clopper-Pearson upper bound: the p with P(X <= x | n, p) = delta."""
    if n == 0:
        return 1.0
    if x >= n:
        return 1.0
    lo, hi = x / n, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if binom_cdf(x, n, mid) > delta:
            lo = mid
        else:
            hi = mid
    return hi


def subtask(B, base_task, keep, ctx, seed):
    tr = base_task.train & keep
    pos = base_task.pos & tr
    return Task(B.U, pos, tr & ~pos, tr, B.bang & tr, Guard(B.cls, tr), Guard(B.unit, tr), GuardMasks(B.unit_mask, tr), seed, ctx)


def neg_groups(B, rows):
    """{unit: mask of its negative rows within `rows`} (rows = negative rows only)."""
    g = {}
    for i in bits(rows):
        u = B.unit[i]
        g[u] = g.get(u, 0) | (1 << i)
    return g


def inner_split(B, fo, k, task, J):
    """sub-fold masks over the training rows; positive groups dealt round-robin in hash order."""
    train = task.train
    pos_units = sorted({B.unit[i] for i in bits(task.pos)}, key=lambda u: h("selb-pos", tok(fo), k, u))
    J = min(J, len(pos_units))
    assign = {u: n % J for n, u in enumerate(pos_units)}
    masks = [0] * J
    for i in bits(train):
        u = B.unit[i]
        j = assign.get(u)
        if j is None:
            j = int(h("selb-neg", tok(fo), k, u), 16) % J
            assign[u] = j
        masks[j] |= 1 << i
    return masks


def run_family(args):
    """Per outer fold: inner CV table over `seq`, chooser, final rule, outer score. seq: list of cfgs (engine, cover, tau, 0)."""
    fo_idx, seq, J, eps_list, delta = args
    B = _W["B"]
    fo = B.targets[fo_idx]
    posm = B.label_mask[fo]
    priors = {}
    out = {"tok": tok(fo), "folds": []}
    for k in range(FOLDS):
        task, test = B.task(fo, k, 0, None)
        npu = len({B.unit[i] for i in bits(task.pos)})
        fold = {"k": k, "train_pos_groups": npu, "inner": None}
        tpos, tneg = test & posm, test & ~posm
        fold["test"] = {"n": tpos.bit_count(), "nb": (tneg & B.bang).bit_count(), "no": (tneg & ~B.bang).bit_count(),
                        "ng": len(neg_groups(B, tneg))}
        if npu >= 2:
            masks = inner_split(B, fo, k, task, J)
            tab = {}
            ng = 0
            for j, sj in enumerate(masks):
                negs = neg_groups(B, sj & task.neg)
                ng += len(negs)
                for cfg in seq:
                    e, c, t, u = cfg
                    E = nested.engine(e)
                    if e not in priors:
                        priors[e] = E.prior(exclude=(fo,), removed=B.related(fo))
                    st = subtask(B, task, ~sj, priors[e], int(h("selb-seed", tok(fo), k, j)[:8], 16))
                    rule = nested.make_learner(E, t, c, u)(st) if st.pos else []
                    m = B.U.rule_mask(rule, sj) if rule else 0
                    a = tab.setdefault(cfg, [0, 0, 0])
                    a[0] += (m & task.pos & sj).bit_count()
                    a[1] += sum(1 for gm in negs.values() if gm & m)
                    a[2] += (m & sj & task.neg & B.bang).bit_count()
            fold["inner"] = {"ng": ng, "npos": task.pos.bit_count(), "tab": [list(cfg) + tab[cfg] for cfg in seq]}
        # chooser per eps, then final rule + outer score (cache by cfg)
        scored = {}
        fold["pick"] = {}
        for eps in eps_list:
            pick = None
            if fold["inner"] is not None:
                best = None
                for cfg in seq:
                    tp, fg, _ = tab[cfg]
                    if cp_upper(fg, ng, delta) > eps:
                        break
                    if best is None or tp > best[0]:
                        best = (tp, cfg)
                if best is not None and best[0] > 0:
                    pick = best[1]
            if pick is not None and pick not in scored:
                e, c, t, u = pick
                E = nested.engine(e)
                if e not in priors:
                    priors[e] = E.prior(exclude=(fo,), removed=B.related(fo))
                task2, _ = B.task(fo, k, 0, priors[e])
                rule = nested.make_learner(E, t, c, u)(task2)
                m = B.U.rule_mask(rule, test) if rule else 0
                negs = neg_groups(B, tneg)
                scored[pick] = {"tp": (m & tpos).bit_count(), "fpb": (m & tneg & B.bang).bit_count(),
                                "fpo": (m & tneg & ~B.bang).bit_count(), "fg": sum(1 for gm in negs.values() if gm & m)}
            fold["pick"][str(eps)] = None if pick is None else {"cfg": list(pick), **scored[pick]}
        out["folds"].append(fold)
    return out


def sequence(kind, base_cfg=None, order_table=None):
    """Fixed conservative -> aggressive sequence of configurations, defined without F's rows."""
    if kind == "tau":                   # base (engine, cover); tau from strictest (1.0) to loosest
        e, c = base_cfg[0], base_cfg[1]
        return [(e, c, t, 0) for t in sorted(nested.TAUS, reverse=True)]
    if kind == "base":                  # Fable's base configuration only: the chooser decides emit / abstain (own-data gate)
        return [tuple(base_cfg[:3]) + (0,)]
    if kind == "xfam":                  # every configuration of the grid, ordered by pooled inner FP of the OTHER design
        acc = {}                        # families (fable inner table for F: F's rows removed), then by inner TP
        for key, v in order_table.items():
            a = acc.setdefault(tuple(key[:-1]), [0, 0, 0])
            a[0] += v[0]
            a[1] += v[1] + v[2]
        cfgs = sorted(acc, key=lambda c: (acc[c][1], acc[c][0], c))
        return cfgs
    raise ValueError(kind)
