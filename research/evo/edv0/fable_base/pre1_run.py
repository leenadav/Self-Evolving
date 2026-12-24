#!/usr/bin/env python3
"""PRE-1 driver (dev only, NOT COUNTED, SELECTED-ON design set): a value-widening policy pre-trained on the other design
families, per PRE-1 RULE rev 0.2.1 (edv0/phase2/pre1/RULE.md, final, sha256 c4a0a00a423640af5da71fc7eb688114997922da56bd164a05164f7baa281116,
refused otherwise) and ERRATA rev 0 (pre1/ERRATA.md, sha256 25b5f7e0e0b3aeb658764e8eef0142fb38e96d9243b1859fb5cb11999dd8906c,
given with --errata, refused otherwise; both shas are pinned in every output, and the RULE sha seeds the controls).
Outcome order (RULE §8): VOID (arm 1 differs from published b0, checked in count mode and in run mode before any other
outcome), then NOT EXERCISED / NOT EXERCISED (policy), then the bars.

fable_b0.py and fable_dev/ are not changed (so fable_b0's output is byte-identical by construction): like lsk_run.py, this
driver rebuilds fable-b0's outer fold rules (P4 balanced, conservative menu, fable_dev 67d1ed8) with fable_dev's own learner
and edits them post-build.

Slots (RULE §2): every plain ("b", j, V) and ("e", j, V) atom and every tlvT / tlvK / tlvB atom of an emitted conjunction.
Options, narrow to wide: W1 range [min V, max V] (b/e); W2 bit-OR closure {v : v & ~OR(V) == 0} (b/e); W3 int16: a b atom
at j and a b atom at j + 1 in the same conjunction are replaced by ("lsk.u", j, 2, order, ((lo, hi),)) over the training
positives' 16-bit values (order: big-endian unless only the little-endian G4 role test passes, i.e. high byte 1-2 distinct
and low byte >= 3 distinct); W4 free (the atom is dropped; b/e); W5 tlv hull (lsk_hook.hull_atom, <= 256 values). An option
that leaves the atom unchanged is not offered. One option per slot; slots are taken in the fixed order (offset, kind b < e
< tlv); a slot whose byte a W3 already took is skipped.

Features (RULE §3) from the fold's TRAINING positives only (asserted: no test-fold row index reaches them): option one-hot,
kind one-hot (b, e, tlvT, tlvK, tlvB), width, distinct values, training groups showing the slot, distinct / groups,
span / 256, largest sorted gap / 256, popcount of OR, popcount of AND, fraction of even values, log2 of the accepted-set size,
and whether a kif atom of the conjunction has its key byte at the slot's offset (b slots only).
Model (RULE §3): L2 logistic regression, C = 1.0 (penalty 1 / (2C) * |w|^2, intercept unpenalised), standardised features,
IRLS for 50 iterations, no class weights. Decision: per slot the option with the highest p if p >= 0.5 (ties: narrower).

Inner leave-one-family-out for held-out F (RULE §4): removed_F = every row sharing a unit with related(F) or with F's
ledgered extra '!' rows (--extra-bang); for every other design family g: g's P4 pick recomputed with removed_F out of every
inner universe and prior (prior excludes F), g's 5 fold rules learned with removed_F out, and for every (slot, option)
applied ALONE: y = 1 iff it newly accepts >= 1 of g's test-fold positives and newly accepts 0 '!' rows and 0 other rows among ALL of g's design negatives (test and training folds, removed_F
out). Credit (RULE rev 0.2.1 §4): only conjunct ci of slot (ci, ai) changes, so a newly accepted row is one that the
unwidened rule rejects, whose conjunct ci has every other atom holding and fails only at the slot, and that the widened
conjunct accepts: exactly the sole-failing-atom definition (tested literally). One policy per F, fit once and frozen; its coefficient sha and the RULE §4a prints are written to disk before any F
row is scored.

Arms (RULE §6): a1 b0 (must equal fable-b0's published outer numbers per family, else VOID); a2 b0 + policy; a3 ceiling
(W3, W5, else W2, else W1 at every slot; never W4); a3b W4 at every b/e slot; a4 K = 20 controls: per (F, fold) the same
number of slots as a2 drawn uniformly among the eligible slots, a2's multiset of options in random order, each to a drawn
slot where it applies, else a uniform choice among the options that apply; seed sha256("PRE-1|" + RULE sha + "|" + k).

  count  RULE §7 step 0: label-free, the design rows of F (any label) whose decision differs between a1 and a3 (and a3b,
         descriptive), per family and pooled. Below 8 pooled: NOT EXERCISED. Then STOP for the CF and the RT.
  run    needs --count (step 0 of the same code, RULE and inputs, pooled >= 8). Fits the 15 policies, writes the §4a file,
         counts a1 vs a2 and a1 vs every control label-free (pooled a2 below 6: "NOT EXERCISED (policy)", nothing scored),
         then scores every arm and applies bars P1-P4. Per-family lines are omitted for D04, D13 and D14 (RULE §8).

  python3 pre1_run.py count|run --fable-dev DIR --design-traffic F --b0-result F --rule RULE.md --errata ERRATA.md --extra-bang F
         --out NEW
                                [--count STEP0.json] [--procs 4]
extra-bang: JSON {<token>: [<input_id of a '!' design row attributed to that family outside related(F)>, ...]} for all 15
design tokens (empty lists allowed).
"""
import argparse
import hashlib
import json
import math
import multiprocessing
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lsk_run as R  # noqa: E402  (pins, setup, check_fold)
import lsk_hook as H  # noqa: E402  (hull_atom, lsk.u evaluation)

OPTIONS = ("W1", "W2", "W3", "W4", "W5")
KINDS = ("b", "e", "tlvT", "tlvK", "tlvB")
BE_KINDS = ("b", "e")
TLV = frozenset(("tlvT", "tlvK", "tlvB"))
DIDS = {t: "D%02d" % (i + 1) for i, t in enumerate(sorted(R.SEL_DESIGN))}
NO_FAMILY_LINE = ("D04", "D13", "D14")
C_L2 = 1.0
IRLS_ITERS = 50
THRESHOLD = 0.5
K = 20
RULE_SHA = "c4a0a00a423640af5da71fc7eb688114997922da56bd164a05164f7baa281116"     # RULE rev 0.2.1, final (ERRATA)
ERRATA_SHA = "25b5f7e0e0b3aeb658764e8eef0142fb38e96d9243b1859fb5cb11999dd8906c"   # ERRATA rev 0
STEP0_MIN = 8
POLICY_MIN = 6
TP_BAR = 117
FPB_BAR = 22
NUMERIC = ("width", "n_distinct", "n_groups", "distinct_per_group", "span", "max_gap", "or_pop", "and_pop", "even_frac",
           "log2_size", "kif_key")
FEATURES = tuple("opt_" + o for o in OPTIONS) + tuple("kind_" + k for k in KINDS) + NUMERIC
_W = {}


# ---------------------------------------------------------------- slots and options

def observed(a, pos):
    """Training positives' values at a b/e slot (bytes), or the tlv atom's own fitted set (as ints)."""
    k = a[0]
    if k == "b":
        return [m[a[1]] for _, m in pos if len(m) > a[1]]
    if k == "e":
        return [m[len(m) - 1 - a[1]] for _, m in pos if len(m) > a[1]]
    s = a[4] if k == "tlvB" else a[3]
    return [int.from_bytes(t, "big") if isinstance(t, bytes) else t for t in s]


def offset(a):
    if a[0] in BE_KINDS:
        return a[1]
    return 1 << 20                              # tlv slots come after every fixed offset


def int16(pos, j):
    """("lsk.u", j, 2, order, ((lo, hi),)) over the training positives' 16-bit values at (j, j + 1), or None."""
    hi_vals = {m[j] for _, m in pos if len(m) >= j + 2}
    lo_vals = {m[j + 1] for _, m in pos if len(m) >= j + 2}
    order = "little" if (len(lo_vals) in (1, 2) and len(hi_vals) >= 3 and not (len(hi_vals) in (1, 2) and len(lo_vals) >= 3)) \
        else "big"
    vals = [int.from_bytes(m[j:j + 2], order) for _, m in pos if len(m) >= j + 2]
    if not vals:
        return None
    return ("lsk.u", j, 2, order, ((min(vals), max(vals)),))


def option_atom(conj, ai, opt, pos):
    """(new atom or None for drop, partner index or None) for option opt at atom ai, or False when it does not apply or
    changes nothing."""
    a = conj[ai]
    k = a[0]
    if k in BE_KINDS and opt in ("W1", "W2", "W4"):
        V = a[2]
        if opt == "W4":
            return None, None
        if not V:
            return False
        if opt == "W1":
            w = (k, a[1], frozenset(range(min(V), max(V) + 1)))
        else:
            o = 0
            for v in V:
                o |= v
            w = (k, a[1], frozenset(v for v in range(256) if v & ~o == 0))
        return (w, None) if w != a else False
    if k == "b" and opt == "W3":
        partner = next((i for i, x in enumerate(conj) if x[0] == "b" and x[1] == a[1] + 1), None)
        if partner is None:
            return False
        w = int16(pos, a[1])
        return (w, partner) if w is not None else False
    if k in TLV and opt == "W5":
        w = H.hull_atom(a, TLV)
        return (w, None) if w != a else False
    return False


def slots(rule, pos):
    """[(ci, ai, [applicable options])] in the fixed order (conjunction, offset, kind)."""
    out = []
    for ci, conj in enumerate(rule):
        order = sorted(range(len(conj)), key=lambda i: (offset(conj[i]), KINDS.index(conj[i][0]) if conj[i][0] in KINDS else 9, i))
        for ai in order:
            if conj[ai][0] not in KINDS:
                continue
            ops = [o for o in OPTIONS if option_atom(conj, ai, o, pos) is not False]
            if ops:
                out.append((ci, ai, ops))
    return out


def apply(rule, chosen, pos):
    """rule with {(ci, ai): option} applied in the fixed slot order; a slot whose atom a W3 already consumed is skipped.
    Returns (new rule, {(ci, ai): option actually applied})."""
    done = {}
    new = []
    for ci, conj in enumerate(rule):
        atoms = list(conj)
        gone = set()
        order = sorted(range(len(conj)), key=lambda i: (offset(conj[i]), KINDS.index(conj[i][0]) if conj[i][0] in KINDS else 9, i))
        for ai in order:
            opt = chosen.get((ci, ai))
            if opt is None or ai in gone:
                continue
            r = option_atom(conj, ai, opt, pos)
            if r is False:
                continue
            w, partner = r
            if partner is not None:
                if partner in gone:
                    continue
                gone.add(partner)
                atoms[partner] = None
            atoms[ai] = w
            gone.add(ai)
            done[(ci, ai)] = opt
        new.append(tuple(x for x in atoms if x is not None))
    return new, done


def accepted_size(a, opt, w):
    if opt == "W4":
        return 256
    if w[0] == "lsk.u":
        lo, hi = w[4][0]
        return hi - lo + 1
    s = w[4] if w[0] == "tlvB" else (w[3] if w[0] in TLV else w[2])
    return max(1, len(s))


def cons_bytes(cons):
    """Byte offsets a kif consequent constrains when its key matches (ERRATA E3)."""
    k = cons[0]
    if k == "b":
        return {cons[1]}
    if k == "z":
        return set(range(cons[1], cons[2]))
    if k == "lf":
        return set(range(cons[1], cons[1] + cons[2]))
    if k == "sum":
        return set(range(cons[1], cons[1] + cons[2]))
    return set()


def kif_key(conj, j):
    """ERRATA E3: 1 when offset j is a consequent byte of a kif atom of the same conjunction (the key byte is not governed)."""
    return int(any(x[0] == "kif" and j in cons_bytes(x[2]) for x in conj))


def features(conj, ai, opt, pos):
    a = conj[ai]
    vals = observed(a, pos)
    d = sorted(set(vals))
    groups = {u for u, m in pos if a[0] in TLV or len(m) > a[1]}
    w, _ = option_atom(conj, ai, opt, pos)
    o, an = 0, (d[0] if d else 0)
    for v in d:
        o |= v
        an &= v
    width = 2 if opt == "W3" else (max((len(t) for t in (a[4] if a[0] == "tlvB" else a[3]) if isinstance(t, bytes)), default=1)
                                   if a[0] in TLV else 1)
    gaps = [y - x for x, y in zip(d, d[1:])]
    num = (width, len(d), len(groups), len(d) / len(groups) if groups else 0.0,
           ((d[-1] - d[0] + 1) / 256.0) if d else 0.0, (max(gaps) / 256.0) if gaps else 0.0,
           bin(o).count("1"), bin(an).count("1") if d else 0, (sum(1 for v in vals if v % 2 == 0) / len(vals)) if vals else 0.0,
           math.log2(accepted_size(a, opt, w if w is not None else a)), kif_key(conj, a[1]) if a[0] == "b" else 0)
    return tuple(1.0 if o_ == opt else 0.0 for o_ in OPTIONS) + tuple(1.0 if k == a[0] else 0.0 for k in KINDS) + \
        tuple(float(x) for x in num)


# ---------------------------------------------------------------- model: L2 logistic, IRLS

def _solve(A, b):
    n = len(b)
    M = [row[:] + [b[i]] for i, row in enumerate(A)]
    for c in range(n):
        p = max(range(c, n), key=lambda r: abs(M[r][c]))
        M[c], M[p] = M[p], M[c]
        if abs(M[c][c]) < 1e-12:
            continue
        for r in range(n):
            if r != c and M[r][c]:
                f = M[r][c] / M[c][c]
                M[r] = [x - f * y for x, y in zip(M[r], M[c])]
    return [M[i][n] / M[i][i] if abs(M[i][i]) >= 1e-12 else 0.0 for i in range(n)]


def fit(X, y):
    """{"mu", "sd", "coef"} (coef[0] = intercept), or a degenerate policy when y has one class."""
    n = len(X)
    if not n or len(set(y)) < 2:
        return {"degenerate": True, "constant": int(bool(y) and y[0] == 1)}
    d = len(X[0])
    mu = [sum(x[j] for x in X) / n for j in range(d)]
    sd = [math.sqrt(sum((x[j] - mu[j]) ** 2 for x in X) / n) or 1.0 for j in range(d)]
    Z = [[1.0] + [(x[j] - mu[j]) / sd[j] for j in range(d)] for x in X]
    lam = 1.0 / C_L2
    beta = [0.0] * (d + 1)
    for _ in range(IRLS_ITERS):
        g = [0.0] * (d + 1)
        Hm = [[0.0] * (d + 1) for _ in range(d + 1)]
        for z, t in zip(Z, y):
            eta = max(-30.0, min(30.0, sum(b * v for b, v in zip(beta, z))))
            p = 1.0 / (1.0 + math.exp(-eta))
            wt = p * (1.0 - p)
            for i in range(d + 1):
                g[i] += (t - p) * z[i]
                zi = wt * z[i]
                row = Hm[i]
                for k in range(d + 1):
                    row[k] += zi * z[k]
        for i in range(1, d + 1):
            g[i] -= lam * beta[i]
            Hm[i][i] += lam
        step = _solve(Hm, g)
        beta = [b + s for b, s in zip(beta, step)]
    return {"degenerate": False, "mu": mu, "sd": sd, "coef": beta}


def prob(pol, x):
    if pol["degenerate"]:
        return float(pol["constant"])
    eta = pol["coef"][0] + sum(c * (v - m) / s for c, v, m, s in zip(pol["coef"][1:], x, pol["mu"], pol["sd"]))
    return 1.0 / (1.0 + math.exp(-max(-30.0, min(30.0, eta))))


def coef_sha(pol):
    return hashlib.sha256(json.dumps(pol, sort_keys=True).encode()).hexdigest()


def decide(pol, rule, pos):
    """{(ci, ai): option} the policy widens (highest p >= THRESHOLD; ties go to the narrower option)."""
    out = {}
    for ci, ai, ops in slots(rule, pos):
        best = None
        for o in ops:                                  # OPTIONS order = narrow to wide, so ">" keeps the narrower on ties
            p = prob(pol, features(rule[ci], ai, o, pos))
            if p >= THRESHOLD and (best is None or p > best[0]):
                best = (p, o)
        if best is not None:
            out[(ci, ai)] = best[1]
    return out


def ceiling(rule, pos, free=False):
    out = {}
    for ci, ai, ops in slots(rule, pos):
        if free:
            if "W4" in ops:
                out[(ci, ai)] = "W4"
            continue
        for o in ("W3", "W5", "W2", "W1"):
            if o in ops:
                out[(ci, ai)] = o
                break
    return out


# ---------------------------------------------------------------- rules with training-row indices

def fold_rules(B, nested, G, cfg, removed, prior_exclude):
    """G's 5 fold rules: [(rule, pos [(unit, msg)], pos row indices, test mask, train mask)]."""
    from core import bits
    from fdata import FOLDS
    e, c, t, u = cfg
    E = nested.engine(e)
    prior = E.prior(exclude=tuple(prior_exclude), removed=removed | B.related(G))
    learner = nested.make_learner(E, t, c, u)
    out = []
    for k in range(FOLDS):
        task, test = B.task(G, k, removed, prior)
        R.check_fold(task, test)
        rule = learner(task) if task.pos else []
        idx = list(bits(task.pos))
        out.append((rule, [(task.unit[i], task.U.msgs[i]) for i in idx], idx, test, task.train))
    return out


def unit_closure(B, m):
    from core import bits
    out = 0
    for i in bits(m):
        out |= B.unit_mask[B.unit[i]]
    return out


def removed_for(B, F):
    return unit_closure(B, B.related(F) | _W.get("extra", {}).get(R.tok(F), 0))


def pick_without(B, nested, g, F, removed):
    engines, late = next((e, lt) for m, e, lt in nested.MENUS if m == "conservative")
    cfgs = nested.grid(tuple(engines) + tuple(e for e in late if e not in engines))
    rem = removed | B.related(g)
    table = {}
    for e in sorted({c[0] for c in cfgs}):
        E = nested.engine(e)
        for h in B.targets:
            if h in (F, g):
                continue
            prior = E.prior(exclude=(F, g, h), removed=rem | B.related(h))
            for cfg in cfgs:
                if cfg[0] == e:
                    r = B.cv(h, nested.make_learner(E, cfg[2], cfg[1], cfg[3]), removed=rem, ctx=prior)
                    table[cfg + (R.tok(h),)] = (r["tp"], r["fpb"], r["fpo"], r["n"])
    mb, mo = next((b, o) for name, b, o in nested.BUDGETS if name == nested.BASE_POINT)
    return nested.pick(table, cfgs, mb, mo)[0]


def examples(B, g, rules, removed):
    """RULE §4 tuples of g's fold rules: (X, y, stats)."""
    posm = B.label_mask[g]
    live = B.U.all & ~removed
    negs = live & ~posm
    X, y = [], []
    st = {"tuples": 0, "positive": 0}
    for rule, pos, idx, test, train in rules:
        if not rule:
            continue
        if any(test >> i & 1 for i in idx):
            raise AssertionError("a test-fold row reached feature computation")
        base_t = B.U.rule_mask(rule, test & posm)
        base_n = B.U.rule_mask(rule, negs)
        for ci, ai, ops in slots(rule, pos):
            for o in ops:
                new, _ = apply(rule, {(ci, ai): o}, pos)
                rec = B.U.rule_mask(new, test & posm) & ~base_t
                fp = B.U.rule_mask(new, negs) & ~base_n
                lab = int(bool(rec) and not fp)
                X.append(features(rule[ci], ai, o, pos))
                y.append(lab)
                st["tuples"] += 1
                st["positive"] += lab
    return X, y, st


# ---------------------------------------------------------------- jobs

def outer(B, nested, F, pick):
    """F's b0 outer fold rules (as fable-b0 / lsk_run.fold_rules)."""
    return fold_rules(B, nested, F, tuple(pick), 0, (F,))


def count_job(args):
    fi, ft, pick = args
    B, nested = _W["B"], _W["nested"]
    F = B.targets[fi]
    rows = {"a3": 0, "a3b": 0}
    a1, tests = [], []
    for rule, pos, idx, test, train in outer(B, nested, F, pick):
        tests.append(test)
        a1.append(B.U.rule_mask(rule, test) if rule else 0)
        if not rule:
            continue
        b0 = B.U.rule_mask(rule, test)
        for arm, free in (("a3", False), ("a3b", True)):
            new, _ = apply(rule, ceiling(rule, pos, free), pos)
            rows[arm] += (B.U.rule_mask(new, test) ^ b0).bit_count()
    rows["a1_score"] = score(B, ft, a1, tests)
    return ft, rows


def policy_job(args):
    """Fit F's policy on the inner tuples of the other 14 families (no row of removed_F anywhere)."""
    fi, ft = args
    B, nested = _W["B"], _W["nested"]
    F = B.targets[fi]
    removed = removed_for(B, F)
    X, y = [], []
    picks = {}
    for g in B.targets:
        if g == F:
            continue
        cfg = pick_without(B, nested, g, F, removed)
        picks[R.tok(g)] = list(cfg)
        rules = fold_rules(B, nested, g, cfg, removed, (F, g))
        for rule, pos, idx, test, train in rules:
            if train & removed or test & removed:
                raise AssertionError("VOID: a row of removed_F reached g's rule or scoring")
        x, yy, _ = examples(B, g, rules, removed)
        X += x
        y += yy
    pol = fit(X, y)
    return ft, {"policy": pol, "coef_sha256": coef_sha(pol), "tuples": len(y), "positive": sum(y),
                "fraction_positive": round(sum(y) / len(y), 6) if y else 0.0, "g_picks": picks}


def arms_job(args):
    """Arms a1, a2, a3, a3b on F's outer folds with F's frozen policy; returns masks and per-fold widenings."""
    fi, ft, pick, pol = args
    B, nested = _W["B"], _W["nested"]
    F = B.targets[fi]
    out = {"a1": [], "a2": [], "a3": [], "a3b": [], "tests": [], "a2_options": [], "eligible": [], "pos": []}
    for rule, pos, idx, test, train in outer(B, nested, F, pick):
        if any(test >> i & 1 for i in idx):
            raise AssertionError("a test-fold row reached feature computation")
        out["tests"].append(test)
        out["a1"].append(B.U.rule_mask(rule, test) if rule else 0)
        ch = decide(pol, rule, pos) if rule else {}
        new, done = apply(rule, ch, pos)
        out["a2"].append(B.U.rule_mask(new, test) if rule else 0)
        out["a2_options"].append(sorted(done.values()))
        for arm, free in (("a3", False), ("a3b", True)):
            new, _ = apply(rule, ceiling(rule, pos, free), pos) if rule else ([], {})
            out[arm].append(B.U.rule_mask(new, test) if rule else 0)
        out["eligible"].append([(ci, ai, ops) for ci, ai, ops in slots(rule, pos)] if rule else [])
    return ft, out


def control_draw(rng, rule, opts, elig, pos):
    """One fold of one control draw: n = len(opts) eligible slots from the seeded stream, a2's option multiset spread over
    them (an option a slot lacks is replaced by a uniform choice among its own). ERRATA E5: W3 covers j and j+1; a j+1
    already drawn is replaced by the next slot of the stream, and one that is not drawn yet is skipped."""
    n = len(opts)
    stream = rng.sample(elig, len(elig))           # the seeded slot stream; the first n are the draw
    pool = list(opts)
    rng.shuffle(pool)
    chosen, blocked = {}, set()
    for ci, ai, ops in stream:
        if len(chosen) >= n:
            break
        if (ci, ai) in blocked:
            continue
        o = next((x for x in pool if x in ops), None)
        if o is not None:
            pool.remove(o)
        else:
            o = rng.choice(ops)
        chosen[(ci, ai)] = o
        if o == "W3":                                 # ERRATA E5: W3 covers j and j+1; a drawn j+1 is replaced
            partner = (ci, option_atom(rule[ci], ai, "W3", pos)[1])
            blocked.add(partner)
            gone = chosen.pop(partner, None)
            if gone is not None:
                pool.append(gone)                     # its option goes back, so the multiset is kept
    return chosen


def control_masks(B, nested, fams, arms, picks, rule_sha):
    """a4: K draws; one RNG per draw k, families in D order, folds in order. Returns (masks, shortfall per draw)."""
    out = {k: {} for k in range(K)}
    short = [0] * K
    rules = {ft: outer(B, nested, next(lab for lab in B.targets if R.tok(lab) == ft), picks[ft]) for ft in fams}
    for k in range(K):
        rng = random.Random(int(hashlib.sha256(("PRE-1|%s|%d" % (rule_sha, k)).encode()).hexdigest(), 16))
        for ft in fams:
            ms = []
            for (rule, pos, idx, test, train), opts, elig in zip(rules[ft], arms[ft]["a2_options"], arms[ft]["eligible"]):
                n = len(opts)
                if not rule or not n:
                    ms.append(B.U.rule_mask(rule, test) if rule else 0)
                    continue
                chosen = control_draw(rng, rule, opts, elig, pos)
                short[k] += n - len(chosen)
                new, _ = apply(rule, chosen, pos)
                ms.append(B.U.rule_mask(new, test))
            out[k][ft] = ms
    return out, short


def score(B, ft, masks, tests):
    from core import bits
    F = next(lab for lab in B.targets if R.tok(lab) == ft)
    posm = B.label_mask[F]
    s = {"tp": 0, "n": 0, "fpb": 0, "fpo": 0}
    hit = 0
    for m, t in zip(masks, tests):
        s["tp"] += (m & t & posm).bit_count()
        s["n"] += (t & posm).bit_count()
        s["fpb"] += (m & t & B.bang).bit_count()
        s["fpo"] += (m & t & ~B.bang & ~posm).bit_count()
        hit |= m & t & posm
    units = {}
    for i in bits(posm):
        units.setdefault(B.unit[i], []).append(i)
    s["groups"] = len(units)
    s["groups_hit"] = sum(1 for rows in units.values() if all(hit >> i & 1 for i in rows))
    return s


def b0_void(toks, a1_scores, b0):
    """RULE §6/§8: the D ids whose arm 1 differs from fable-b0's published outer numbers (tp, n, fpb, fpo)."""
    pub = b0["outer"][R.POINT]
    return [DIDS[ft] for ft in toks if any(a1_scores[ft][k] != pub[ft][k] for k in ("tp", "n", "fpb", "fpo"))]


def step0_outcome(void, pooled_a3):
    """VOID is checked first (RULE §8 order), then the step-0 floor."""
    if void:
        return "VOID"
    return "NOT EXERCISED" if pooled_a3 < STEP0_MIN else None


def early_outcome(void, pooled_a2):
    """Run mode, before any scoring of arms 2-4: VOID first, then the policy floor; None means go on to the bars."""
    if void:
        return "VOID"
    return "NOT EXERCISED (policy)" if pooled_a2 < POLICY_MIN else None


def bars(per, ctl_pooled, widened_fams):
    """RULE §8 on per-family scores {ft: {arm: score}}; returns (outcome, detail)."""
    def pool(arm, skip=()):
        p = {"tp": 0, "fpb": 0, "fpo": 0}
        for ft, s in per.items():
            if ft not in skip:
                for k in p:
                    p[k] += s[arm][k]
        return p
    a1, a2 = pool("a1"), pool("a2")
    gainers = [ft for ft, s in per.items() if s["a2"]["groups_hit"] - s["a1"]["groups_hit"] >= 1]
    p1 = a2["tp"] >= TP_BAR and len(gainers) >= 2
    p2 = a2["fpb"] <= FPB_BAR and a2["fpo"] == 0
    p3 = all(a2["tp"] > c["tp"] and a2["fpb"] <= c["fpb"] for c in ctl_pooled)
    p4 = widened_fams >= 3
    top = max(per, key=lambda ft: per[ft]["a2"]["tp"] - per[ft]["a1"]["tp"]) if per else None
    det = {"a1": a1, "a2": a2, "P1": p1, "P2": p2, "P3": p3, "P4": p4, "gain_families": len(gainers),
           "families_widened": widened_fams, "chance_line_upper_bound": round(1.0 / (K + 1), 4),
           "without_top_gain_family": pool("a2", (top,)) if top else None,
           "controls_tp_min_median_max": _mmm([c["tp"] for c in ctl_pooled]),
           "controls_fpb_min_median_max": _mmm([c["fpb"] for c in ctl_pooled])}
    if not p4:
        return "degenerate policy", det
    if not p1:
        return "no effect", det
    if not p2:
        return "effect at a precision cost", det
    if not p3:
        return "effect not attributable to the policy", det
    return "pre-trained widening improves design recall at no precision cost (dev, selected-on)", det


def _mmm(v):
    v = sorted(v)
    return [v[0], v[len(v) // 2], v[-1]] if v else None


def public(d):
    """Drop the per-family entries of D04, D13 and D14 (RULE §8)."""
    return {k: v for k, v in d.items() if k not in NO_FAMILY_LINE}


# ---------------------------------------------------------------- main

def load_extra(B, traffic, path, n):
    with open(path) as f:
        eb = json.load(f)
    if set(eb) != set(R.SEL_DESIGN) or any(not isinstance(v, list) for v in eb.values()):
        raise SystemExit("extra-bang must list all 15 design tokens (empty lists allowed): refused")
    ids = {}
    with open(traffic, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                ids[json.loads(line).get("input_id")] = len(ids)
    if len(ids) != n:
        raise SystemExit("design traffic input_ids are not unique: refused")
    out = {}
    for t, lst in eb.items():
        m = 0
        for x in lst:
            i = ids.get(x)
            if i is None or not B.bang >> i & 1:
                raise SystemExit("extra-bang id is not a '!' design row: refused")
            m |= 1 << i
        out[t] = m
    return out


def pmap(procs, f, jobs):
    if procs > 1:
        with multiprocessing.get_context("fork").Pool(procs) as pool:
            return dict(pool.map(f, jobs, chunksize=1))
    return dict(map(f, jobs))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("count", "run"))
    for k in ("--fable-dev", "--design-traffic", "--b0-result", "--rule", "--errata", "--extra-bang", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--count")
    ap.add_argument("--procs", type=int, default=min(4, os.cpu_count() or 1))
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit("out exists: refused (one run)")
    fable_dev = os.path.abspath(a.fable_dev)
    if R.sha(a.design_traffic) != R.DESIGN_SHA or R.sha(a.b0_result) != R.B0_DESIGN_SHA:
        raise SystemExit("design traffic or b0 result is not the pinned file: refused")
    if R.tree_sha(fable_dev) != R.FABLE_DEV_TREE_SHA:
        raise SystemExit("fable_dev is not the pinned learner: refused")
    me, rule_sha, extra_sha = R.sha(os.path.abspath(__file__)), R.sha(a.rule), R.sha(a.extra_bang)
    if rule_sha != RULE_SHA:
        raise SystemExit("RULE is not the final rev 0.2.1 (c4a0a00a): refused")
    if R.sha(a.errata) != ERRATA_SHA:
        raise SystemExit("ERRATA is not rev 0 (25b5f7e0): refused")
    pins = {"pre1_run_sha256": me, "rule_sha256": rule_sha, "errata_sha256": ERRATA_SHA, "extra_bang_sha256": extra_sha,
            "lsk_run_sha256": R.sha(R.__file__), "lsk_hook_sha256": R.sha(H.__file__), "design_traffic_sha256": R.DESIGN_SHA,
            "b0_result_sha256": R.B0_DESIGN_SHA, "fable_dev_tree_sha256": R.FABLE_DEV_TREE_SHA}
    if a.mode == "run":
        if not a.count:
            raise SystemExit("run needs --count (step 0 of this code, RULE and inputs): refused")
        with open(a.count) as f:
            c = json.load(f)
        if c.get("mode") != "count" or c.get("pins") != pins:
            raise SystemExit("--count is not step 0 of this code, RULE and inputs: refused")
        if c.get("outcome") is not None:
            raise SystemExit("step 0 was NOT EXERCISED: refused")
    with open(a.b0_result) as f:
        b0 = json.load(f)["conservative"]["result"]
    picks = b0["picks"][R.POINT]
    t0 = time.time()
    B, nested = R.setup(fable_dev, a.design_traffic)
    _W.update(B=B, nested=nested, extra=load_extra(B, a.design_traffic, a.extra_bang, B.n))
    order = sorted(range(len(B.targets)), key=lambda i: DIDS[R.tok(B.targets[i])])
    toks = [R.tok(B.targets[i]) for i in order]
    os.makedirs(a.out)
    if a.mode == "count":
        res = pmap(a.procs, count_job, [(i, R.tok(B.targets[i]), picks[R.tok(B.targets[i])]) for i in order])
        void = b0_void(toks, {ft: res[ft].pop("a1_score") for ft in toks}, b0)
        pooled = {arm: sum(r[arm] for r in res.values()) for arm in ("a3", "a3b")}
        outcome = step0_outcome(void, pooled["a3"])
        if outcome == "VOID":
            _write(a.out, "pre1_step0.json", {"mode": "count", "step": 0, "pins": pins, "outcome": "VOID",
                                              "a1_differs_from_b0": void, "seconds": round(time.time() - t0)})
            return 0
        out = {"mode": "count", "step": 0, "pins": pins, "pooled_rows_a1_vs_a3": pooled["a3"],
               "pooled_rows_a1_vs_a3b_descriptive": pooled["a3b"], "a1_equals_b0": True,
               "families": public({DIDS[ft]: res[ft] for ft in toks}),
               "outcome": outcome, "seconds": round(time.time() - t0),
               "status": "DEV ONLY, NOT COUNTED, SELECTED-ON; label-free; STOP for the CF and the RT"}
        _write(a.out, "pre1_step0.json", out)
        return 0
    pols = pmap(a.procs, policy_job, [(i, R.tok(B.targets[i])) for i in order])
    arms = pmap(a.procs, arms_job, [(i, R.tok(B.targets[i]), picks[R.tok(B.targets[i])], pols[R.tok(B.targets[i])]["policy"])
                                    for i in order])
    ctl, ctl_short = control_masks(B, nested, toks, arms, picks, rule_sha)
    a2_rows = {ft: sum((x ^ y).bit_count() for x, y in zip(arms[ft]["a2"], arms[ft]["a1"])) for ft in toks}
    ctl_rows = [sum((x ^ y).bit_count() for ft in toks for x, y in zip(ctl[k][ft], arms[ft]["a1"])) for k in range(K)]
    widened = {ft: [len(o) for o in arms[ft]["a2_options"]] for ft in toks}
    pre = {"mode": "run", "part": "RULE 4a, written before any F row is scored", "pins": pins,
           "families": public({DIDS[ft]: {"tuples": pols[ft]["tuples"], "positive": pols[ft]["positive"],
                                          "fraction_positive": pols[ft]["fraction_positive"],
                                          "coef_sha256": pols[ft]["coef_sha256"], "degenerate": pols[ft]["policy"]["degenerate"],
                                          "widened_per_fold": widened[ft],
                                          "options_per_fold": arms[ft]["a2_options"],
                                          "g_picks_recomputed": {DIDS[g]: v for g, v in pols[ft]["g_picks"].items()},
                                          "rows_a1_vs_a2": a2_rows[ft]} for ft in toks}),
           "coef_sha256_all": {DIDS[ft]: pols[ft]["coef_sha256"] for ft in toks},
           "pooled_rows_a1_vs_a2": sum(a2_rows.values()), "pooled_rows_a1_vs_controls": ctl_rows,
           "control_slot_shortfall": ctl_short}
    _write(a.out, "pre1_policies.json", pre)
    void = b0_void(toks, {ft: score(B, ft, arms[ft]["a1"], arms[ft]["tests"]) for ft in toks}, b0)
    early = early_outcome(void, pre["pooled_rows_a1_vs_a2"])
    if early is not None:
        _write(a.out, "pre1_result.json", {"mode": "run", "pins": pins, "outcome": early, "a1_differs_from_b0": void,
                                             "seconds": round(time.time() - t0)})
        return 0
    per = {ft: {arm: score(B, ft, arms[ft][arm], arms[ft]["tests"]) for arm in ("a1", "a2", "a3", "a3b")} for ft in toks}
    ctl_pooled = []
    for k in range(K):
        p = {"tp": 0, "fpb": 0, "fpo": 0}
        for ft in toks:
            s = score(B, ft, ctl[k][ft], arms[ft]["tests"])
            for x in p:
                p[x] += s[x]
        ctl_pooled.append(p)
    fams_widened = sum(1 for ft in toks if any(widened[ft]))
    outcome, det = bars(per, ctl_pooled, fams_widened)
    pooled = {arm: {x: sum(per[ft][arm][x] for ft in toks) for x in ("tp", "n", "fpb", "fpo", "groups_hit")}
              for arm in ("a1", "a2", "a3", "a3b")}
    _write(a.out, "pre1_result.json", {"mode": "run", "pins": pins, "outcome": outcome, "detail": det, "pooled": pooled,
                                        "families": public({DIDS[ft]: per[ft] for ft in toks}),
                                        "controls_pooled": ctl_pooled, "seconds": round(time.time() - t0),
                                        "status": "DEV ONLY, NOT COUNTED, SELECTED-ON"})
    return 0


def _write(d, name, obj):
    p = os.path.join(d, name)
    with open(p, "w") as f:
        json.dump(obj, f, indent=1, sort_keys=True)
    print(json.dumps({"file": name, "sha256": R.sha(p), "outcome": obj.get("outcome")}), flush=True)


if __name__ == "__main__":
    sys.exit(main())
