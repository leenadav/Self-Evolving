#!/usr/bin/env python3
"""Learned conditioning for the relation learner (PREREG_CONDITIONING.md). A conditional relation = an affine, xor, length or checksum spec that holds inside a condition,
the source byte at a fixed offset taking one of at most 8 values. Python 3.9, standard library only."""
import collections, random
import relation_learner as R

COND_TYPES = ("affine", "xor", "length", "checksum")
SEL_OFFS = tuple(range(0, R.MAXOFF + 1)) + tuple(range(-16, 0))
MAX_VALUES = 8
IN_SUPPORT = 0.9
OUT_SUPPORT = 0.5


POSTHOC_NO_TARGET_SELECTOR = True     # a rule since the Theorist's review of #188: the selector's byte range must be disjoint from the target field in every view (negative offsets resolved against the message length). False reproduces the registered HC1 run (the first rev, before the leak was found)


def _sel(src, d, sp=None, intra=False):
    i = d if d >= 0 else len(src) + d
    if not (0 <= i < len(src)):
        return None
    if POSTHOC_NO_TARGET_SELECTOR and intra and sp is not None:
        t = sp.toff if sp.toff >= 0 else len(src) + sp.toff
        if t <= i < t + sp.w:
            return None
    return src[i]


def _stage(sp, vs, intra, k0, lo, hi):
    rs = R._residuals(sp, vs, intra)
    a = len(rs)
    if a < k0:
        return None
    m = R._mode([r for _, r in rs])[1]
    return a, m


def set_posthoc(on):
    global POSTHOC_NO_TARGET_SELECTOR
    POSTHOC_NO_TARGET_SELECTOR = bool(on)


def mine_conditional(views, intra, types=COND_TYPES, seed="rl", exclude=(), return_rejected=False, heldout=True, control=True, min_views=R.MIN_VIEWS):
    """Conditional relations of a view list (best net gain first, targets non-overlapping and not overlapping `exclude`)."""
    n = len(views)
    specs = R._enumerate(tuple(types), R.MAXOFF, intra)
    ntype = collections.Counter(sp.type for sp in specs)
    idx = list(range(n))
    random.Random("cond-sample|" + seed).shuffle(idx)      # a seeded shuffle, not a stride: a stride aliases with the periodic order of real sessions
    s64 = [views[i] for i in sorted(idx[:64])]
    s24 = [views[i] for i in sorted(idx[:24])]
    surv = []
    for sp in specs:
        a = _stage(sp, s24, intra, 12, 0, 0)
        if a is None or a[1] < 3:
            continue
        a, m = _stage(sp, s64, intra, 16, 0, 0) or (0, 0)
        if a and m >= 8 and 0.12 <= m / a < 0.9:
            surv.append(sp)
    cands = []
    for sp in surv:
        rs = R._residuals(sp, views, intra)
        if not rs:
            continue
        k, m = R._mode([r for _, r in rs])
        if m / float(n) >= R.MIN_SUPPORT or m < min_views:
            continue            # holds nearly everywhere (the unconditional miner's) or too rarely
        hit = [False] * n
        for i, r in rs:
            if r == k:
                hit[i] = True
        best = None
        examined = 0           # (offset, value) pairs with at least 10 views that this spec's selector search looked at (the multiplicity the condition is charged for)
        per_d = []
        for d in SEL_OFFS:
            grp = collections.defaultdict(lambda: [0, 0])
            sv = []
            for i, v in enumerate(views):
                x = _sel(v[1], d, sp, intra)
                sv.append(x)
                if x is not None:
                    grp[x][0] += 1
                    grp[x][1] += hit[i]
            examined += sum(1 for x, (c, h) in grp.items() if c >= 10)
            vals = sorted((x for x, (c, h) in grp.items() if c >= 10 and h / float(c) >= IN_SUPPORT), key=lambda x: -grp[x][0])[:MAX_VALUES]
            if not vals:
                continue
            inside = [i for i in range(n) if sv[i] in vals]
            outside = [i for i in range(n) if sv[i] not in vals]
            if len(inside) < min_views or not outside:
                continue
            h_in = sum(hit[i] for i in inside) / float(len(inside))
            h_out = sum(hit[i] for i in outside) / float(len(outside))
            if h_in < IN_SUPPORT or h_out >= OUT_SUPPORT:
                continue
            S = [views[i] for i in inside]
            if len(set(v[0] for v in S)) < 2:
                continue
            p, h, nn, kk, g = R._gain(sp, S, ntype, intra)
            per_d.append((d, vals, S, p, nn, kk, g, h_out, len(outside)))
        for d, vals, S, p, nn, kk, g, h_out, n_out in per_d:        # charged after the whole search: each selected value costs log2 of the number of pairs examined
            cost = len(vals) * R._log2(max(2, examined))
            net = g - cost
            if net > 0 and (best is None or net > best[0]):
                best = (net, d, vals, S, p, nn, kk, g, h_out, n_out, cost, examined)
        if best:
            cands.append((best[0], sp, best))
    cands.sort(key=lambda c: -c[0])
    kept, used, rejected = [], list(exclude), []
    for net, sp, (_, d, vals, S, p, nn, kk, g, h_out, n_out, cost, examined) in cands:
        lo = R._tstart_nominal(sp)
        if any(R._overlap(lo, sp.w, u) for u in used):
            continue
        A, B = R._split(S, seed)
        lins = sorted(set(v[0] for v in S))
        rec, ok = R._validate(sp, S, intra, kk, p, nn, net, ntype, A, B, lins, control, heldout)
        rec["condition"] = {"selector_offset": d, "values": sorted(vals), "inside_views": nn, "inside_support": round(p, 4), "outside_views": n_out, "outside_support": round(h_out, 4),
                            "condition_cost_bits": round(cost, 1), "selector_value_pairs_examined": examined, "gain_before_condition_cost": round(g, 1)}
        rec["conditional"] = True
        if ok:
            kept.append(rec); used.append((lo, sp.w))
        elif return_rejected and len(rejected) < 12:
            rejected.append(rec)
    return kept + rejected if return_rejected else kept
