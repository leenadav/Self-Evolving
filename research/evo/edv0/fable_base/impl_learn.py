#!/usr/bin/env python3
"""IMPL-LEARN-1 driver (dev only, NOT COUNTED, SELECTED-ON): learn a knocked-out SEL-DESIGN family from implementation
traffic only, per IMPL-LEARN-1 RULE rev 1.2 (edv0/phase2/nextsrc/runs/IMPL_LEARN1_RULE.md 84504394, SIGNED) read with
IMPL_LEARN1_ERRATA.md rev 2.1 (ff31efe1).

Run by the key holder only: the implementation rows (NXS-1 rows, KH custody) are an input file that no builder lane opens.
fable_b0.py and fable_dev/ are not changed: this file rebuilds fable-b0's P4 balanced learner (fable_dev 67d1ed8, conservative
menu) with fable_dev's own Bench, nested.engine / make_learner / pick, and swaps only F's positive set.

Universe: the SEL-DESIGN design traffic (fable_b0 design filter, sha pinned) plus the implementation rows appended AFTER the
design rows. Appended rows carry the label "impl:<token>" (no '!' flag), their ledgered group id as unit ("impl:<token>:<group>")
and are never NEAR-merged with design rows, so every design row's unit, fold and label mask is the one b0 used (checked).
Implementation rows are excluded from every prior (exclude=) and every inner table (removed=), and are never scored.

Arms, per eligible F (ledger order = opaque index order), all at P4 balanced (RULE §5):
  a1   b0-absent: F removed from training entirely; F emits no rule, so F's TP and attributed FP are 0 by construction.
  a2   impl-trained: F's training positives = F's implementation rows only. F's rows of every label (B.related(F): F's
       positives plus every '!' row sharing a NEAR+stem unit with them, plus the '!' rows the KH ledgers as attributed to
       F by another field, errata E5) are absent from training and prior in every fold.
  a3   as a2 minus every F implementation row within byte Levenshtein <= 2 (edit distance < 3) of any row of related(F)
       (bytes only, no label; RULE §5.3 and O4). The removed count is the CF 6 near-copy count.
  a4   wrong-family control: pair (F, G), both F and G knocked out (related(F) | related(G) out of training and prior), G's
       implementation rows trained as F's positives, scored on F's real rows. Pairs: the ledgered cyclic shifts of the
       eligible list; F's pick is recomputed by P4's procedure with G also removed from F's inner tables.
  a5a  real-data reference, out-of-fold: fable-b0's outer grouped 5-fold CV of F (= B.cv); must equal the published b0 outer
       numbers of F on every key, else VOID.
  a5b  real-data reference, in-sample: one rule fit on all design rows with F's real positives (seed of fold 0), scored on
       the design rows it was fit on.
Scoring (a2-a4): the fold masks of F are b0's; in fold k the test rows are F's fold-k design rows, the training rows are
the other design rows minus the knockout, plus the implementation positives. Every real F row is scored once (in its fold)
and never trained; negatives are scored out of fold as in b0 (RULE §6). FP attribution: b0-absent (and "F and G absent")
emits no F rule, so an arm's attributed FP is the FP of F's rule itself.
P4 pick: nested.run picks F's configuration from inner CV on the OTHER families with related(F) removed; F's own rows are never
used. Errata rev 2: a2-a3 use the pick recomputed with knock_mask(F) (related(F) plus F's ledgered extra '!' rows) removed
from every inner table, a4 the pick recomputed with F's and G's knock masks removed; the recomputed pick is reported next to
b0's published pick and a difference is descriptive (no VOID). a5a and a5b use b0's published pick, and a5a must equal b0's
published outer numbers on every key, else VOID.

Bars B1-B4 and the outcome string are computed as RULE §7 states, with errata E2: B1 denominator = a5b TP (in-sample), the
holdout-only descriptive line against a5a (out of fold), B2 allowance = per family min(a5a, a5b) '!' FP, summed.
Output: counts per family alias only (no payload, no value).

  python3 impl_learn.py --fable-dev DIR --design-traffic F --b0-result F --impl-rows F --ledger F --rule F --errata F
                        --out NEW [--procs 4]
Seeds: harness.Bench.task's fold seed int(sha256("<token>:<k>")[:8], 16) for fold k (a1-a4, a5a); a5b uses k = 0. The pool is
fork-based (state set before the fork); results do not depend on --procs.

impl-rows: JSONL, one object per row {"family": <sha8 token>, "group": <str>, "transport": "tcp"|"udp", "hex": <payload>}.
ledger: JSON {"rule_sha256", "impl_rows_sha256", "eligible": [{"token", "alias"}...], "extras": [{"token", "alias"}...],
"control_shifts": [1..m-1], "extra_bang": {<token>: [<input_id of a '!' design row attributed to that family outside
related(F)>...]} (errata E5; empty lists when none)}; a missing or mismatching item = "not run: ledger incomplete".
"""
import argparse
import hashlib
import json
import math
import multiprocessing
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lsk_run as R  # noqa: E402  (pins, sha, tree_sha, tok, check_fold, SEL_DESIGN)

RULE_SHA = "8450439442f4819ecd81c47fcceac167fa3daf78ac49c306379d75470a951019"     # IMPL_LEARN1_RULE.md rev 1.2 SIGNED
ERRATA_SHA = "ff31efe1b42ca7d8131d5212453fd0659bacc51792d035f7e153dd5190feb73a"   # IMPL_LEARN1_ERRATA.md rev 2.1
IMPL_PREFIX = "impl:"
POINT = "balanced"
MENU = "conservative"
FRACTION = 0.5                  # RULE §7 B1
BAR_DENOMINATOR = "a5b"          # RULE §7 B1: arm-5 TP over all of F's real positives (in-sample here; see docstring)
NEAR = 2                         # edit distance < 3 (RULE §5.3 / B4)
BINS = ((0, 2), (3, 9), (10, None))
KEYS = ("tp", "n", "groups_hit", "groups", "cp_lower", "fpb", "nb", "fpo", "no", "fpb_own", "abst")
LEDGER_KEYS = ("rule_sha256", "impl_rows_sha256", "eligible", "extras", "control_shifts", "extra_bang")
_W = {}


# ---------------------------------------------------------------- inputs

def load_impl(path):
    """{token: [(group, transport, msg)]} in file order; refuses a family outside SEL-DESIGN (VOID scope)."""
    out = {}
    with open(path, encoding="utf-8") as f:
        for n, line in enumerate(f, 1):
            if not line.strip():
                continue
            r = json.loads(line)
            if set(r) != {"family", "group", "transport", "hex"}:
                raise SystemExit("impl rows line %d: keys must be family, group, transport, hex: refused" % n)
            if r["family"] not in R.SEL_DESIGN:
                raise SystemExit("VOID (scope): impl rows line %d: family outside SEL-DESIGN" % n)
            if r["transport"] not in ("tcp", "udp") or not str(r["group"]):
                raise SystemExit("impl rows line %d: bad transport or empty group: refused" % n)
            out.setdefault(r["family"], []).append((str(r["group"]), r["transport"], bytes.fromhex(r["hex"])))
    return out


def check_ledger(led, rule_sha, impl_sha, impl):
    """RULE §8: every item present and matching, else 'not run: ledger incomplete'. Returns (eligible, extras, shifts)."""
    miss = [k for k in LEDGER_KEYS if k not in led]
    if miss:
        raise SystemExit("not run: ledger incomplete (missing %s)" % miss)
    if led["rule_sha256"] != rule_sha or led["impl_rows_sha256"] != impl_sha:
        raise SystemExit("not run: ledger incomplete (rule or impl-rows sha mismatch)")
    elig = [(e["token"], e["alias"]) for e in led["eligible"]]
    extras = [(e["token"], e["alias"]) for e in led["extras"]]
    toks = [t for t, _ in elig + extras]
    if len(set(toks)) != len(toks) or any(t not in R.SEL_DESIGN for t in toks):
        raise SystemExit("VOID (scope): ledger family repeated or outside SEL-DESIGN")
    if any(t not in impl for t in toks):
        raise SystemExit("not run: ledger incomplete (a ledgered family has no impl rows)")
    m = len(elig)
    shifts = list(led["control_shifts"])
    if m >= 2 and sorted(shifts) != list(range(1, m)):
        raise SystemExit("not run: ledger incomplete (control_shifts must be 1..m-1)")
    eb = led["extra_bang"]
    if not isinstance(eb, dict) or set(eb) != set(toks) or any(not isinstance(v, list) for v in eb.values()):
        raise SystemExit("not run: ledger incomplete (extra_bang must list every ledgered family, empty lists allowed)")
    return elig, extras, shifts


def extra_bang_masks(B, traffic, eb, n0):
    """{token: mask} of the ledgered extra '!' rows (errata E5), by input_id in the design traffic (row i = line i).
    Every listed id must be a '!' design row, else 'not run: ledger incomplete'."""
    ids = {}
    with open(traffic, encoding="utf-8") as f:
        for line in f:
            if line.strip():
                ids[json.loads(line).get("input_id")] = len(ids)
    if len(ids) != n0:
        raise SystemExit("not run: ledger incomplete (design traffic input_ids are not unique)")
    out = {}
    for t, lst in eb.items():
        m = 0
        for x in lst:
            i = ids.get(x)
            if i is None or not B.bang >> i & 1:
                raise SystemExit("not run: ledger incomplete (extra_bang id is not a '!' design row)")
            m |= 1 << i
        out[t] = m
    return out


def knock_mask(B, labels):
    """related(lab) plus the ledgered extra '!' rows of lab, over the knocked-out labels."""
    extra = _W.get("extra", {})
    m = 0
    for lab in labels:
        m |= B.related(lab) | extra.get(R.tok(lab), 0)
    return m


# ---------------------------------------------------------------- universe

def build_bench(fable_dev, traffic, impl, targets=R.SEL_DESIGN):
    """fable_dev's Bench over `traffic` with the implementation rows appended after the design rows (see docstring).
    Returns (B, nested, n_design, {token: impl row mask})."""
    if fable_dev not in sys.path:
        sys.path.insert(0, fable_dev)
    import fdata
    import harness
    import nested
    fdata.TARGET_TOKENS = list(targets)
    harness.TARGET_TOKENS = list(targets)
    d = fdata.Data(traffic, check_sha=False)
    n0 = len(d.rows)
    for t in sorted(impl):
        for g, tr, msg in impl[t]:
            d.rows.append({"i": len(d.rows), "msg": msg, "transport": tr, "label": IMPL_PREFIX + t,
                           "unit": "%s%s:%s" % (IMPL_PREFIX, t, g), "bang": False})
    d.labels = sorted({r["label"] for r in d.rows})
    if any(R.tok(lab) in targets for lab in d.labels if lab.startswith(IMPL_PREFIX)):
        raise SystemExit("impl label token collides with a target token: refused")
    orig = harness.Data
    harness.Data = lambda *a, **k: d
    try:
        B = harness.Bench(traffic, check_sha=False)
    finally:
        harness.Data = orig
    nested._W["B"], nested._W["E"] = B, {}
    masks = {t: B.label_mask.get(IMPL_PREFIX + t, 0) for t in impl}
    return B, nested, n0, masks


def impl_labels(B):
    return tuple(lab for lab in B.label_mask if lab.startswith(IMPL_PREFIX))


def label_of(B, ft):
    return next(lab for lab in B.targets if R.tok(lab) == ft)


def cfgs_all(nested):
    engines, late = next((e, lt) for m, e, lt in nested.MENUS if m == MENU)
    late = tuple(e for e in late if e not in engines)
    return nested.grid(tuple(engines) + late)


# ---------------------------------------------------------------- P4 pick

def inner_table(B, nested, fo, removed, skip, cfgs):
    """nested._inner_fo for outer family fo, with `removed` taken out of every inner universe and the families in `skip`
    not scored. Implementation labels are excluded from every prior."""
    excl = impl_labels(B)
    out = {}
    by_engine = {}
    for cfg in cfgs:
        by_engine.setdefault(cfg[0], []).append(cfg)
    for e, lst in by_engine.items():
        E = nested.engine(e)
        for g in B.targets:
            if g in skip:
                continue
            prior = E.prior(exclude=(fo, g) + excl, removed=removed | B.related(g))
            for cfg in lst:
                _, c, t, u = cfg
                r = B.cv(g, nested.make_learner(E, t, c, u), removed=removed, ctx=prior)
                out[cfg + (R.tok(g),)] = (r["tp"], r["fpb"], r["fpo"], r["n"])
    return out


def p4_pick(B, nested, F, G=None, cfgs=None):
    """P4 balanced pick for F (nested.run stage 1 at the base point) in the universe without F (and G), without impl rows."""
    cfgs = cfgs or cfgs_all(nested)
    skip = {F} if G is None else {F, G}
    removed = knock_mask(B, tuple(skip)) | all_impl(B)
    mb, mo = next((b, o) for name, b, o in nested.BUDGETS if name == nested.BASE_POINT)
    assert nested.BASE_POINT == POINT
    cfg, _ = nested.pick(inner_table(B, nested, F, removed, skip, cfgs), cfgs, mb, mo)
    return cfg


def all_impl(B):
    m = 0
    for lab in impl_labels(B):
        m |= B.label_mask[lab]
    return m


# ---------------------------------------------------------------- arms

def design_mask(n0):
    return (1 << n0) - 1


def arm_cv(B, nested, F, cfg, P, knock, n0, spy=None):
    """F's grouped 5-fold CV with training positives P (implementation rows) and the design rows of `knock` (labels)
    out of training and prior. Returns the per-fold rules' masks and the counts."""
    from core import bits
    import harness
    from fdata import FOLDS
    e, c, t, u = cfg
    E = nested.engine(e)
    ko = knock_mask(B, knock)
    prior = E.prior(exclude=tuple(knock) + impl_labels(B), removed=ko | all_impl(B))
    learner = nested.make_learner(E, t, c, u)
    D = design_mask(n0)
    if P & D:
        raise AssertionError("implementation positives must be appended rows")
    masks = []
    for k in range(FOLDS):
        test = B.fold_masks(F)[k] & D
        train = (D & ~test & ~ko) | P
        seed = int(hashlib.sha256(("%s:%d" % (R.tok(F), k)).encode()).hexdigest()[:8], 16)
        task = harness.Task(B.U, P, train & ~P, train, B.bang & train, harness.Guard(B.cls, train),
                            harness.Guard(B.unit, train), harness.GuardMasks(B.unit_mask, train), seed, prior)
        R.check_fold(task, test)
        if train & ko:
            raise AssertionError("a knocked-out row is in training")
        if spy is not None:
            spy(task, test)
        rule = learner(task) if P else []
        masks.append((B.U.rule_mask(rule, test) if rule else 0, test, bool(rule)))
    return counts(B, F, masks, bits)


def arm5a(B, nested, F, cfg):
    """fable-b0's outer CV of F, fold by fold exactly as harness.Bench.cv (B.task with the impl rows removed)."""
    from core import bits
    from fdata import FOLDS
    e, c, t, u = cfg
    E = nested.engine(e)
    prior = E.prior(exclude=(F,) + impl_labels(B), removed=B.related(F))
    learner = nested.make_learner(E, t, c, u)
    masks = []
    for k in range(FOLDS):
        task, test = B.task(F, k, all_impl(B), prior)
        rule = learner(task) if task.pos else []
        masks.append((B.U.rule_mask(rule, test) if rule else 0, test, bool(rule)))
    return counts(B, F, masks, bits)


def arm5b(B, nested, F, cfg, n0):
    """In-sample: one rule fit on every design row (F's real positives as positives), scored on those rows."""
    from core import bits
    import harness
    e, c, t, u = cfg
    E = nested.engine(e)
    prior = E.prior(exclude=(F,) + impl_labels(B), removed=B.related(F))
    D = design_mask(n0)
    pos = B.label_mask[F] & D
    seed = int(hashlib.sha256(("%s:%d" % (R.tok(F), 0)).encode()).hexdigest()[:8], 16)
    task = harness.Task(B.U, pos, D & ~pos, D, B.bang & D, harness.Guard(B.cls, D), harness.Guard(B.unit, D),
                        harness.GuardMasks(B.unit_mask, D), seed, prior)
    rule = nested.make_learner(E, t, c, u)(task) if pos else []
    return counts(B, F, [(B.U.rule_mask(rule, D) if rule else 0, D, bool(rule))], bits)


def counts(B, F, masks, bits):
    posm = B.label_mask[F]
    rel = B.related(F)
    r = dict.fromkeys(("tp", "n", "fpb", "nb", "fpo", "no", "fpb_own", "abst"), 0)
    hit = 0
    for m, test, emitted in masks:
        tpos, tb, to = test & posm, test & B.bang, test & ~B.bang & ~posm
        r["tp"] += (m & tpos).bit_count()
        r["n"] += tpos.bit_count()
        r["fpb"] += (m & tb).bit_count()
        r["nb"] += tb.bit_count()
        r["fpo"] += (m & to).bit_count()
        r["no"] += to.bit_count()
        r["fpb_own"] += (m & tb & rel).bit_count()
        r["abst"] += 0 if emitted else 1
        hit |= m & tpos
    units = {}
    for i in bits(posm):
        units.setdefault(B.unit[i], []).append(i)
    r["groups"] = r["units"] = len(units)
    r["groups_hit"] = sum(1 for rows in units.values() if all(hit >> i & 1 for i in rows))
    r["cp_lower"] = round(cp_lower(r["groups_hit"], r["groups"]), 4)
    r["_hit"] = hit
    return r


def cp_lower(k, n, alpha=0.05):
    """Exact one-sided (1 - alpha) Clopper-Pearson lower bound for k successes of n (0 when k == 0)."""
    if k == 0 or n == 0:
        return 0.0

    def tail(p):                            # P(X >= k | n, p)
        return sum(math.comb(n, j) * p ** j * (1 - p) ** (n - j) for j in range(k, n + 1))
    lo, hi = 0.0, 1.0
    for _ in range(60):
        mid = (lo + hi) / 2
        if tail(mid) < alpha:
            lo = mid
        else:
            hi = mid
    return lo


def lev_capped(a, b, cap):
    """Byte Levenshtein distance, or cap if it is >= cap."""
    if abs(len(a) - len(b)) >= cap:
        return cap
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
        if min(cur) >= cap:
            return cap
        prev = cur
    return min(prev[len(b)], cap)


def near_copies(B, F, P):
    """Mask of the rows of P within edit distance <= NEAR of any row of related(F) (bytes only)."""
    from core import bits
    from fdata import within
    held = [B.U.msgs[i] for i in bits(knock_mask(B, (F,)))]
    out = 0
    for i in bits(P):
        if any(within(B.U.msgs[i], h, NEAR) for h in held):
            out |= 1 << i
    return out


def distance_bins(B, hit, P):
    from core import bits
    train = [B.U.msgs[i] for i in bits(P)]
    out = [0] * len(BINS)
    for i in bits(hit):
        d = min((lev_capped(B.U.msgs[i], m, BINS[-1][0]) for m in train), default=BINS[-1][0])
        out[next(j for j, (lo, hi) in enumerate(BINS) if d >= lo and (hi is None or d <= hi))] += 1
    return out


def slim(r):
    return {k: r[k] for k in KEYS}


# ---------------------------------------------------------------- jobs

def family_job(args):
    """a1, a2, a3, a5a, a5b for one family (worker)."""
    from core import bits
    from fdata import FOLDS
    ft, b0_pick, b0_outer = args
    B, nested, n0, imasks = _W["B"], _W["nested"], _W["n0"], _W["imasks"]
    F = label_of(B, ft)
    cfg = p4_pick(B, nested, F)                     # errata rev 2: a2-a3 pick, extras removed; a difference is descriptive
    b0cfg = tuple(b0_pick)
    void = []
    P = imasks[ft]
    a5a = arm5a(B, nested, F, b0cfg)
    if any(a5a[k] != b0_outer[k] for k in R.KEYS):
        void.append("arm 5a does not reproduce b0's published outer numbers")
    a5b = arm5b(B, nested, F, b0cfg, n0)
    a2 = arm_cv(B, nested, F, cfg, P, (F,), n0)
    nc = near_copies(B, F, P)
    extra = _W.get("extra", {}).get(ft, 0)
    a3 = arm_cv(B, nested, F, cfg, P & ~nc, (F,), n0)
    a1 = dict.fromkeys(KEYS, 0)
    a1.update(n=a2["n"], nb=a2["nb"], no=a2["no"], groups=a2["groups"], abst=FOLDS)
    return ft, {"pick": list(cfg), "pick_b0": list(b0cfg), "pick_differs": list(cfg) != list(b0cfg), "void": void, "impl_rows": P.bit_count(),
                "impl_groups": len({B.unit[i] for i in bits(P)}), "near_copies": nc.bit_count(),
                "extra_bang_outside_related": (extra & ~B.related(F)).bit_count(),
                "a3_impl_rows": (P & ~nc).bit_count(), "distance_bins_a2": distance_bins(B, a2["_hit"], P),
                "a1": a1, "a2": slim(a2), "a3": slim(a3), "a5a": slim(a5a), "a5b": slim(a5b)}


def control_job(args):
    """a4 for the pair (F, G): both knocked out, G's impl rows trained as F's positives."""
    ft, gt = args
    B, nested, n0, imasks = _W["B"], _W["nested"], _W["n0"], _W["imasks"]
    F, G = label_of(B, ft), label_of(B, gt)
    cfg = p4_pick(B, nested, F, G)
    r = arm_cv(B, nested, F, cfg, imasks[gt], (F, G), n0)
    return (ft, gt), dict(slim(r), pick=list(cfg))


# ---------------------------------------------------------------- bars

def bars(fams, elig, ctl, shifts):
    """RULE §7 on the eligible families; returns (outcome, details)."""
    m = len(elig)
    if m < 2:
        return "not exercised", {"m": m}
    toks = [t for t, _ in elig]
    det = {"m": m, "chance_line": round(1.0 / m, 4), "denominator": BAR_DENOMINATOR}

    def b1(arm):
        tp = sum(fams[t][arm]["tp"] for t in toks)
        den = sum(fams[t][BAR_DENOMINATOR]["tp"] for t in toks)
        hold = sum(fams[t]["a5a"]["tp"] for t in toks)
        fam_ok = [t for t in toks if fams[t][arm]["cp_lower"] > 0
                  and all(fams[t][arm]["tp"] > ctl[(t, g)]["tp"] for g in toks if g != t)]
        ok = tp >= FRACTION * den and len(fam_ok) >= 2
        return ok, {"tp": tp, "denominator_tp": den, "ratio": round(tp / den, 4) if den else None,
                    "holdout_only_ratio_a5a": round(tp / hold, 4) if hold else None,
                    "families_counted": len(fam_ok)}

    def b2(arm):
        fpb = sum(fams[t][arm]["fpb"] for t in toks)
        a5a = sum(fams[t]["a5a"]["fpb"] for t in toks)
        a5b = sum(fams[t]["a5b"]["fpb"] for t in toks)
        allow = sum(min(fams[t]["a5a"]["fpb"], fams[t]["a5b"]["fpb"]) for t in toks)   # errata rev 1 E2: per family
        fpo = sum(fams[t][arm]["fpo"] for t in toks)
        return fpb <= allow and fpo == 0, {"fpb": fpb, "fpb_allowance": allow, "fpb_a5a": a5a, "fpb_a5b": a5b, "fpo": fpo}

    pooled_ctl = {s: sum(ctl[(toks[i], toks[(i + s) % m])]["tp"] for i in range(m)) for s in shifts}

    def b3(arm):
        tp = sum(fams[t][arm]["tp"] for t in toks)
        return all(tp > v for v in pooled_ctl.values()), {"tp": tp, "control_pooled_tp": pooled_ctl}

    res = {}
    for arm in ("a2", "a3"):
        res[arm] = {}
        for name, f in (("B1", b1), ("B2", b2), ("B3", b3)):
            ok, d = f(arm)
            res[arm][name] = dict(d, ok=ok)
    det["bars"] = res
    a2, a3 = res["a2"], res["a3"]
    if not a2["B1"]["ok"]:
        return "no effect", det
    if not a2["B3"]["ok"]:
        return "effect not attributable", det
    if not a2["B2"]["ok"]:
        return "effect at a precision cost", det
    if not all(a3[b]["ok"] for b in ("B1", "B2", "B3")):
        return "effect only with near-copies", det
    k = a2["B1"]["families_counted"]
    return "learned from implementation traffic in %d families" % k, det


# ---------------------------------------------------------------- main

def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--fable-dev", "--design-traffic", "--b0-result", "--impl-rows", "--ledger", "--rule", "--errata", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--procs", type=int, default=min(4, os.cpu_count() or 1))
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit("out exists: refused (one run, RULE §7)")
    fable_dev = os.path.abspath(a.fable_dev)
    if R.sha(a.design_traffic) != R.DESIGN_SHA or R.sha(a.b0_result) != R.B0_DESIGN_SHA:
        raise SystemExit("design traffic or b0 result is not the pinned file: refused")
    if R.tree_sha(fable_dev) != R.FABLE_DEV_TREE_SHA or R.sha(os.path.join(fable_dev, "result.json")) != R.FABLE_DEV_RESULT_SHA:
        raise SystemExit("fable_dev is not the pinned learner: refused")
    rule_sha, impl_sha = R.sha(a.rule), R.sha(a.impl_rows)
    if rule_sha != RULE_SHA or R.sha(a.errata) != ERRATA_SHA:
        raise SystemExit("rule or errata is not the signed file: refused")
    impl = load_impl(a.impl_rows)
    with open(a.ledger, encoding="utf-8") as f:
        led = json.load(f)
    elig, extras, shifts = check_ledger(led, rule_sha, impl_sha, impl)
    with open(a.b0_result) as f:
        b0 = json.load(f)[MENU]["result"]
    t0 = time.time()
    B, nested, n0, imasks = build_bench(fable_dev, a.design_traffic, impl)
    _W.update(B=B, nested=nested, n0=n0, imasks=imasks, extra=extra_bang_masks(B, a.design_traffic, led["extra_bang"], n0))
    alias = dict(elig + extras)
    fjobs = [(t, b0["picks"][POINT][t], b0["outer"][POINT][t]) for t, _ in elig + extras]
    toks = [t for t, _ in elig]
    cjobs = [(toks[i], toks[(i + s) % len(toks)]) for s in shifts for i in range(len(toks))]
    ctx = multiprocessing.get_context("fork")
    if a.procs > 1:
        with ctx.Pool(a.procs) as pool:
            fres = dict(pool.map(family_job, fjobs, chunksize=1))
            cres = dict(pool.map(control_job, cjobs, chunksize=1))
    else:
        fres = dict(map(family_job, fjobs))
        cres = dict(map(control_job, cjobs))
    void = sorted({v for r in fres.values() for v in r["void"]})
    if void:
        outcome, det = "VOID (scope)", {"reasons": void}
    else:
        outcome, det = bars(fres, elig, cres, shifts)
    out = {"tool": "impl_learn.py", "status": "DEV ONLY, NOT COUNTED, SELECTED-ON", "outcome": outcome, "detail": det,
           "families": {alias[t]: fres[t] for t in alias},
           "eligible": [al for _, al in elig], "extras": [al for _, al in extras],
           "controls": {"%s<-%s" % (alias[f], alias[g]): v for (f, g), v in cres.items()},
           "seconds": round(time.time() - t0),
           "pins": {"impl_learn_sha256": R.sha(os.path.abspath(__file__)), "lsk_run_sha256": R.sha(R.__file__),
                    "fable_dev_tree_sha256": R.FABLE_DEV_TREE_SHA, "design_traffic_sha256": R.DESIGN_SHA,
                    "b0_result_sha256": R.B0_DESIGN_SHA, "rule_sha256": rule_sha, "errata_sha256": ERRATA_SHA, "impl_rows_sha256": impl_sha,
                    "ledger_sha256": R.sha(a.ledger), "time_utc": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime())}}
    os.makedirs(a.out)
    p = os.path.join(a.out, "impl_learn.json")
    with open(p, "w") as f:
        json.dump(out, f, indent=1, sort_keys=True)
    print(json.dumps({"outcome": outcome, "sha256": R.sha(p)}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
