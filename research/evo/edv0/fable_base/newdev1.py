#!/usr/bin/env python3
"""NEWDEV-1 adapter (dev only, NOT COUNTED, SUPPLIED; one run, by the KH, in custody): fable-b0 P4 on tool-built rows of
two new dev families under leave-groups-out K = 2 folds, per NEWDEV1_RULE rev 0.2.1
(edv0/phase2/nextsrc/runs/NEWDEV1_RULE.md, sha256 pinned below, refused otherwise). fable_dev/ and fable_b0.py are not
changed: like pre1_run.py, this driver calls fable_dev's own learner.

Input (KH custody, never in git): --rows, one JSON object per line, rows that passed the judge and the KH's drops:
  {"family": "C1"|"C10", "id": HMAC row id, "group": HMAC group id, "fold": "A"|"B", "label": "pos"|"bang",
   "step": "det"|"seeded" (pos), "edits": ["sub"|"ins"|"del", ...] (bang), "source": source row id (bang),
   "transport": "tcp"|"udp", "hex": first client payload}
Names never appear: families are "C1" / "C10", rows and groups are HMAC ids.

Per family C (universe = the pinned design traffic 115086d6, unchanged, plus C's rows; the other new family is not in it):
  pick      C's P4 configuration exactly as fable_b0's final pass picks a new family's: nested._inner_fo over the 15
            SEL-DESIGN families with C's rows removed, prior excluding C, then nested.pick at the base point (balanced,
            21 / 1), stage 1 (gate 0). Nothing of C is used to pick.
  folds     the KH's fold column (RULE §5). Train on one fold (C's positives + '!' of that fold, plus every design row),
            test on the other, both directions. Prior: E.prior(exclude=(C,), removed=related(C)) as nested's outer pass.
  spy test  (a) no test-fold row is a training row (masks disjoint); (b) no test positive within edit distance < 3 of any
            training row of C (a failure VOIDs: it holds by construction of the groups); (c) test '!' rows within edit
            distance < 3 of any training row of C are dropped before scoring and counted; (d) the minimum cross-fold
            distance (test rows vs C's training rows) is printed.
  arms      1 learner (fable_dev's make_learner at C's pick); 2 memorise-NN (accept iff a nearest training row, among
            every training row of the universe, is a positive of C; ties: accept if ANY tied row is a C positive, the
            stricter reading of pin d284f03d); 3 widen-all ceiling = PRE-1 W4 (every b / e atom of the learner rule
            dropped); 4 K = 20 shuffled-label draws (C's training-fold positive / '!' labels permuted under seed
            sha256("NEWDEV-1|SHUF|" + RULE sha + "|" + k), then trained as arm 1); 5 style control (each family's two
            fold rules applied to the other family's positives; descriptive).
Metrics and bars: RULE §7 (B1-B4, outcome = first matching string). B3: new other-family FP = SEL-DESIGN-labelled design
rows accepted by C's rule (either direction) that fable-b0's own design rules do not already mis-accept (b0's outer fold
rules rebuilt on the pure design universe; that rebuild must equal the published b0, else VOID).

Edit distance: Levenshtein on the first client payload bytes (pin d284f03d).
Outputs (counts only, no bytes): newdev1_result.json; newdev1_decisions.jsonl (id, family, fold, label, per-arm decision;
the CF's redacted re-derivation file, RULE §8.7).

  python3 newdev1.py --fable-dev DIR --design-traffic F --b0-result F --rule NEWDEV1_RULE.md --rows ROWS.jsonl --out NEW
                     [--controls 20] [--procs 1]
"""
import argparse
import hashlib
import json
import math
import os
import random
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import lsk_run as R  # noqa: E402
import pre1_run as P  # noqa: E402

RULE_SHA = "1a500fa7433c13bbb5d64cbfa71d2dc47bf87be0ff6a1008ff3c7c9b2cbca1a3"
FAMILIES = ("C1", "C10")
FOLDS2 = ("A", "B")
BANG_LABEL = "!malformed"
SHUF_K = 20
DIST = 3          # RULE §3 / §5: edit distance < 3 links / is "near"


def pos_label(fam):
    return "newdev:" + fam


# ------------------------------------------------------------------ edit distance
def lev(a, b, cap=None):
    """Levenshtein distance of byte strings a, b. With cap, the exact distance when it is <= cap, else cap + 1 (banded
    dynamic programme)."""
    if cap is None:
        prev = list(range(len(b) + 1))
        for i, ca in enumerate(a, 1):
            cur = [i]
            for j, cb in enumerate(b, 1):
                cur.append(min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != cb)))
            prev = cur
        return prev[-1]
    inf = cap + 1
    if abs(len(a) - len(b)) > cap:
        return inf
    prev = [j if j <= cap else inf for j in range(len(b) + 1)]
    for i in range(1, len(a) + 1):
        lo, hi = max(1, i - cap), min(len(b), i + cap)
        cur = [inf] * (len(b) + 1)
        cur[0] = i if i <= cap else inf
        ca = a[i - 1]
        for j in range(lo, hi + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (ca != b[j - 1]), inf)
        if min(cur[max(0, lo - 1):hi + 1]) >= inf:
            return inf
        prev = cur
    return min(prev[len(b)], inf)


def nearest(m, refs):
    """(min distance, indices at it) of message m over refs [(index, msg)], exact, with length pruning."""
    best, at = None, []
    for i, r in sorted(refs, key=lambda x: abs(len(x[1]) - len(m))):
        if best is not None and abs(len(r) - len(m)) > best:
            break
        d = lev(m, r, best)
        if best is None or d < best:
            best, at = d, [i]
        elif d == best:
            at.append(i)
    return best, at


# ------------------------------------------------------------------ statistics
def binom_cdf(k, n, p):
    if k < 0:
        return 0.0
    if k >= n:
        return 1.0
    s, c = 0.0, 1.0
    for i in range(k + 1):
        if i:
            c = c * (n - i + 1) / i
        s += c * p ** i * (1 - p) ** (n - i)
    return s


def clopper_pearson(x, n, alpha=0.05):
    if n == 0:
        return None
    def solve(f, lo=0.0, hi=1.0):
        for _ in range(60):
            mid = (lo + hi) / 2
            if f(mid):
                lo = mid
            else:
                hi = mid
        return round((lo + hi) / 2, 4)
    lower = 0.0 if x == 0 else solve(lambda p: 1 - binom_cdf(x - 1, n, p) < alpha / 2)
    upper = 1.0 if x == n else solve(lambda p: binom_cdf(x, n, p) > alpha / 2)
    return [lower, upper]


# ------------------------------------------------------------------ input
def load_rows(path):
    rows = []
    with open(path) as f:
        for line in f:
            if line.strip():
                rows.append(json.loads(line))
    ids = set()
    for r in rows:
        if r["family"] not in FAMILIES or r["fold"] not in FOLDS2 or r["label"] not in ("pos", "bang"):
            raise SystemExit("row %s: family / fold / label outside the RULE: refused" % r.get("id"))
        if r["id"] in ids:
            raise SystemExit("row id %s repeated: refused" % r["id"])
        ids.add(r["id"])
        if r["transport"] not in ("tcp", "udp"):
            raise SystemExit("row %s: transport: refused" % r["id"])
        bytes.fromhex(r["hex"])
    return rows


def write_universe(design_traffic, rows, fam, path):
    """Design lines unchanged (same order, same indices), then C's rows. Stem = the group, so a mutant shares its source
    row's unit."""
    with open(design_traffic, "rb") as f:
        raw = f.read()
    lines = [ln for ln in raw.split(b"\n") if ln.strip()]
    mine = [r for r in rows if r["family"] == fam]
    with open(path, "wb") as f:
        for ln in lines:
            f.write(ln + b"\n")
        for r in mine:
            f.write(json.dumps({"family_case": False, "hex": r["hex"], "input_id": r["id"], "provenance": "newdev",
                                "label": pos_label(fam) if r["label"] == "pos" else BANG_LABEL,
                                "source": "newdev id=%s/%s" % (r["group"], r["id"]), "split": "dev",
                                "transport": r["transport"]}, sort_keys=True).encode() + b"\n")
    return len(lines), mine


# ------------------------------------------------------------------ learner plumbing
def load_bench(fable_dev, path, targets):
    sys.path.insert(0, fable_dev)
    import fdata
    import harness
    import nested
    fdata.TARGET_TOKENS = list(targets)
    harness.TARGET_TOKENS = list(targets)
    B = harness.Bench(path, check_sha=False)
    nested._W["B"], nested._W["E"] = B, {}
    return B, nested


def pick_for(B, nested, F):
    """fable_b0 final-pass pick of the new family F: stage 1 at the base point over the conservative grid."""
    engines, late = next((e, lt) for m, e, lt in nested.MENUS if m == "conservative")
    late = tuple(e for e in late if e not in engines)
    cfgs = nested.grid(tuple(engines) + late)
    _, table = nested._inner_fo((B.targets.index(F), tuple(cfgs)))
    mb, mo = next((b, o) for n, b, o in nested.BUDGETS if n == nested.BASE_POINT)
    cfg, sc = nested.pick(table, cfgs, mb, mo)
    return cfg, sc


def make_task(B, train, pos, bang, cls, seed, prior):
    from harness import Guard, GuardMasks, Task
    return Task(B.U, pos, train & ~pos, train, bang & train, Guard(cls, train), Guard(B.unit, train),
                GuardMasks(B.unit_mask, train), seed, prior)


# ------------------------------------------------------------------ one family
def run_family(fable_dev, design_traffic, rows, fam, n_controls, log):
    from core import bits
    tmp = tempfile.mkdtemp(prefix="newdev1_")
    path = os.path.join(tmp, "universe.jsonl")
    try:
        n_design, mine = write_universe(design_traffic, rows, fam, path)
        F_tok = R.tok(pos_label(fam))
        B, nested = load_bench(fable_dev, path, tuple(R.SEL_DESIGN) + (F_tok,))
    finally:
        os.remove(path)
        os.rmdir(tmp)
    F = next(l for l in B.targets if R.tok(l) == F_tok)
    idx = {r["id"]: n_design + j for j, r in enumerate(mine)}
    row_of = {n_design + j: r for j, r in enumerate(mine)}
    fold_mask = {k: sum(1 << idx[r["id"]] for r in mine if r["fold"] == k) for k in FOLDS2}
    cm = fold_mask["A"] | fold_mask["B"]
    posm = B.label_mask[F]
    assert posm & ~cm == 0 and (B.bang & cm) == sum(1 << idx[r["id"]] for r in mine if r["label"] == "bang")
    groups = {k: {r["group"] for r in mine if r["fold"] == k} for k in FOLDS2}
    out = {"rows": len(mine), "positives": posm.bit_count(), "bang": (B.bang & cm).bit_count(),
           "groups_per_fold": {k: len(v) for k, v in groups.items()}}
    if min(len(v) for v in groups.values()) < 2:
        out["outcome"] = "not run (coverage)"
        return out, [], None
    cfg, inner = pick_for(B, nested, F)
    out["pick"], out["pick_inner"] = list(cfg), list(inner)
    E = nested.engine(cfg[0])
    prior = E.prior(exclude=(F,), removed=B.related(F))
    learner = nested.make_learner(E, cfg[2], cfg[1], cfg[3])
    cls_pos, cls_bang = B.cls[next(iter(bits(posm)))], None
    for lab, m in B.label_mask.items():
        if lab == BANG_LABEL and m:
            cls_bang = B.cls[next(iter(bits(m)))]
    rules, dec, spy = {}, {}, {"dropped_test_bang": 0, "min_cross_fold_distance": None}
    for k in FOLDS2:
        test = fold_mask[k]
        train = B.U.all & ~test
        if train & test:
            raise SystemExit("spy test (a): a test row is a training row: VOID")
        ctrain = cm & train
        ctr_msgs = [(i, B.U.msgs[i]) for i in bits(ctrain)]
        keep = 0
        for i in bits(test):
            d = min((lev(B.U.msgs[i], m, DIST - 1) for _, m in ctr_msgs), default=DIST)
            dfull = nearest(B.U.msgs[i], ctr_msgs)[0]
            mcd = spy["min_cross_fold_distance"]
            spy["min_cross_fold_distance"] = dfull if mcd is None else min(mcd, dfull)
            if d < DIST:
                if posm >> i & 1:
                    raise SystemExit("spy test (b): a test positive is within distance < 3 of a training row: VOID")
                spy["dropped_test_bang"] += 1
                dec[row_of[i]["id"]] = {"dropped_near_training": True}
                continue
            keep |= 1 << i
        seed = int(hashlib.sha256(("%s:%s" % (F_tok, k)).encode()).hexdigest()[:8], 16)
        task = make_task(B, train, posm & train, B.bang, B.cls, seed, prior)
        rule = learner(task)
        if not rule:
            out["outcome"] = "not run (operational)"
            out["empty_rule_fold"] = k
            return out, [], None
        rules[k] = rule
        acc = B.U.rule_mask(rule, keep)
        pos_t = [(B.unit[i], B.U.msgs[i]) for i in bits(posm & train)]
        wide = P.apply(rule, P.ceiling(rule, pos_t, free=True), pos_t)[0]
        acc_w = B.U.rule_mask(wide, keep)
        refs = [(i, B.U.msgs[i]) for i in bits(train)]
        tb_train = B.bang & ctrain
        fit = (B.U.rule_mask(rule, tb_train) & tb_train).bit_count()
        rules[k + "_fit"] = (fit, tb_train.bit_count())
        for i in bits(keep):
            _, at = nearest(B.U.msgs[i], refs)
            r = row_of[i]
            dec[r["id"]] = {"learner": bool(acc >> i & 1), "widen": bool(acc_w >> i & 1),
                            "memorise": any(posm >> j & 1 for j in at), "shuffled": []}
        # shuffled-label control
        crow = list(bits(ctrain))
        labs = [bool(posm >> i & 1) for i in crow]
        for d in range(n_controls):
            rng = random.Random(int(hashlib.sha256(("NEWDEV-1|SHUF|%s|%d" % (RULE_SHA, d)).encode()).hexdigest(), 16))
            perm = labs[:]
            rng.shuffle(perm)
            pos_s = (posm & ~ctrain) | sum(1 << i for i, p in zip(crow, perm) if p)
            bang_s = (B.bang & ~ctrain) | sum(1 << i for i, p in zip(crow, perm) if not p)
            cls_s = list(B.cls)
            for i, p in zip(crow, perm):
                cls_s[i] = cls_pos if p else cls_bang
            rule_s = learner(make_task(B, train, pos_s & train, bang_s, cls_s, seed, prior))
            acc_s = B.U.rule_mask(rule_s, keep) if rule_s else 0
            for i in bits(keep):
                dec[row_of[i]["id"]]["shuffled"].append(bool(acc_s >> i & 1))
        # B3: SEL-DESIGN-labelled design rows the rule accepts (all are training rows here)
        design_fam = 0
        for lab in B.targets:
            if lab != F:
                design_fam |= B.label_mask[lab]
        rules[k + "_design_accept"] = B.U.rule_mask(rule, design_fam & ((1 << n_design) - 1))
        rules[k + "_design_bang_accept"] = (B.U.rule_mask(rule, B.bang & ((1 << n_design) - 1))).bit_count()
    out["spy"] = spy
    return out, [(row_of[idx[i]], v) for i, v in sorted(dec.items())], rules


def b0_misaccepted(fable_dev, design_traffic, b0_result):
    """Design row indices that fable-b0's own outer fold rules accept for a family other than their label (pure design
    universe; the rebuild must equal the published b0)."""
    B, nested = R.setup(fable_dev, design_traffic)
    from core import bits
    P._W.update(B=B, nested=nested)
    with open(b0_result) as f:
        b0 = json.load(f)["conservative"]["result"]
    picks = b0["picks"][R.POINT]
    toks = sorted((R.tok(F) for F in B.targets), key=lambda t: P.DIDS[t])
    a1, mis = {}, 0
    for G in B.targets:
        ft = R.tok(G)
        ms, ts = [], []
        for rule, pos, idx, test, train in P.outer(B, nested, G, picks[ft]):
            m = B.U.rule_mask(rule, test) if rule else 0
            ts.append(test)
            ms.append(m)
            mis |= m & ~B.label_mask[G]
        a1[ft] = P.score(B, ft, ms, ts)
    void = P.b0_void(toks, a1, b0)
    return void, mis, B.n, sum(1 for _ in bits(mis))


# ------------------------------------------------------------------ metrics and bars
def family_metrics(dec_rows, rules, mis, n_controls):
    pos = [(r, v) for r, v in dec_rows if r["label"] == "pos" and "learner" in v]
    bang = [(r, v) for r, v in dec_rows if r["label"] == "bang" and "learner" in v]

    def rate(lst, key, d=None):
        if not lst:
            return None
        acc = sum(1 for _, v in lst if (v[key][d] if d is not None else v[key]))
        return [acc, len(lst)]

    def share(x):
        return None if x is None or x[1] == 0 else x[0] / x[1]

    out = {"held_out_positives": len(pos), "held_out_bang": len(bang),
           "dropped_test_bang_near_training": sum(1 for _, v in dec_rows if v.get("dropped_near_training"))}
    for arm in ("learner", "memorise", "widen"):
        rec, ba = rate(pos, arm), rate(bang, arm)
        grp = {}
        for r, v in pos:
            g = grp.setdefault(r["group"], [0, 0])
            g[0] += v[arm]
            g[1] += 1
        g_half = sum(1 for a, n in grp.values() if a * 2 >= n)
        out[arm] = {"recall": rec, "bang_accept": ba, "groups": len(grp), "groups_recall_ge_half": g_half,
                    "group_cp95": clopper_pearson(g_half, len(grp)),
                    "recall_det": rate([x for x in pos if x[0].get("step") == "det"], arm),
                    "recall_seeded": rate([x for x in pos if x[0].get("step") == "seeded"], arm),
                    "bang_accept_sub_only": rate([x for x in bang if set(x[0].get("edits", [])) == {"sub"}], arm),
                    "bang_accept_with_indel": rate([x for x in bang if set(x[0].get("edits", [])) - {"sub"}], arm),
                    "row_cp95": clopper_pearson(*rec) if rec else None}
    shuf = []
    for d in range(n_controls):
        shuf.append({"recall": rate(pos, "shuffled", d), "bang_accept": rate(bang, "shuffled", d)})
    out["shuffled"] = shuf
    fit = [rules[k + "_fit"] for k in FOLDS2]
    tf = sum(a for a, _ in fit) / max(1, sum(n for _, n in fit))
    out["train_fit_bang"] = [sum(a for a, _ in fit), sum(n for _, n in fit)]
    new_fp = {k: (rules[k + "_design_accept"] & ~mis).bit_count() for k in FOLDS2}
    out["new_other_family_fp"] = new_fp
    out["design_bang_accepted"] = {k: rules[k + "_design_bang_accept"] for k in FOLDS2}
    L = out["learner"]
    rec, ba = share(L["recall"]), share(L["bang_accept"]) or 0.0
    b1 = rec is not None and rec >= 0.5 and L["groups_recall_ge_half"] * 2 >= L["groups"]
    b2 = ba <= min(tf + 0.05, 0.20)
    b3 = all(v == 0 for v in new_fp.values())
    M = out["memorise"]
    b4a = rec is not None and rec > (share(M["recall"]) or 0.0) and ba <= (share(M["bang_accept"]) or 0.0)
    b4b = all(rec is not None and rec > (share(s["recall"]) or 0.0) and ba <= (share(s["bang_accept"]) or 0.0)
              for s in shuf)
    out["bars"] = {"B1": b1, "B2": b2, "B3": b3, "B4a": b4a, "B4b": b4b,
                   "B2_cap": round(min(tf + 0.05, 0.20), 4), "chance_line_approx": round(1 / (n_controls + 1), 4)}
    return out


OUTCOMES = ("VOID (scope)", "not run (operational)", "not run (coverage)", "not run (judge)", "no learning",
            "learning at a precision cost", "not attributable",
            "learns from tool-built data under an independent judge (dev, 2 families)")


def outcome(per):
    """RULE §7: the first matching string across both families (adapter-level outcomes only; scope / judge are KH's)."""
    for f in FAMILIES:
        if per[f].get("outcome") == "not run (operational)":
            return "not run (operational)"
    for f in FAMILIES:
        if per[f].get("outcome") == "not run (coverage)":
            return "not run (coverage)"
    bars = {f: per[f]["metrics"]["bars"] for f in FAMILIES}
    if any(not b["B1"] for b in bars.values()):
        return "no learning"
    if any(not (b["B2"] and b["B3"]) for b in bars.values()):
        return "learning at a precision cost"
    if any(not (b["B4a"] and b["B4b"]) for b in bars.values()):
        return "not attributable"
    return OUTCOMES[-1]


def style_control(rows, rules_of):
    """Each family's fold rules applied to the OTHER family's positives (descriptive)."""
    from core import Universe
    out = {}
    for f in FAMILIES:
        other = [r for r in rows if r["family"] != f and r["label"] == "pos"]
        rs = rules_of.get(f)
        if rs is None or not other:
            out[f] = None
            continue
        U = Universe([{"msg": bytes.fromhex(r["hex"]), "transport": r["transport"]} for r in other])
        a = {k: U.rule_mask(rs[k]).bit_count() for k in FOLDS2}
        either = (U.rule_mask(rs["A"]) | U.rule_mask(rs["B"])).bit_count()
        out[f] = {"other_positives": len(other), "accepted_by_fold_rule": a, "accepted_by_either": either}
    return out


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--fable-dev", "--design-traffic", "--b0-result", "--rule", "--rows", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--controls", type=int, default=SHUF_K)
    a = ap.parse_args(argv)
    if os.path.exists(a.out):
        raise SystemExit("out exists: refused (one run)")
    if R.sha(a.rule) != RULE_SHA:
        raise SystemExit("RULE is not NEWDEV1_RULE rev 0.2.1: refused")
    if a.controls != SHUF_K:
        raise SystemExit("K is fixed at 20 (RULE §6): refused")
    fable_dev = os.path.abspath(a.fable_dev)
    if R.sha(a.design_traffic) != R.DESIGN_SHA or R.sha(a.b0_result) != R.B0_DESIGN_SHA:
        raise SystemExit("design traffic or b0 result is not the pinned file: refused")
    if R.tree_sha(fable_dev) != R.FABLE_DEV_TREE_SHA:
        raise SystemExit("fable_dev is not the pinned learner: refused")
    rows = load_rows(a.rows)
    t0 = time.time()
    pins = {"newdev1_sha256": R.sha(os.path.abspath(__file__)), "pre1_run_sha256": R.sha(P.__file__),
            "lsk_run_sha256": R.sha(R.__file__), "rule_sha256": RULE_SHA, "rows_sha256": R.sha(a.rows),
            "design_traffic_sha256": R.DESIGN_SHA, "b0_result_sha256": R.B0_DESIGN_SHA,
            "fable_dev_tree_sha256": R.FABLE_DEV_TREE_SHA}
    os.makedirs(a.out)
    void, mis, n_design, n_mis = b0_misaccepted(fable_dev, a.design_traffic, a.b0_result)
    if void:
        P._write(a.out, "newdev1_result.json", {"pins": pins, "outcome": "VOID", "b0_rebuild_differs": void})
        return 0
    per, rules_of, dec_all = {}, {}, []
    for fam in FAMILIES:
        out, dec_rows, rules = run_family(fable_dev, a.design_traffic, rows, fam, a.controls, print)
        if rules is not None and "outcome" not in out:
            out["metrics"] = family_metrics(dec_rows, rules, mis, a.controls)
            rules_of[fam] = {k: rules[k] for k in FOLDS2}
        per[fam] = out
        dec_all += dec_rows
    result = {"pins": pins, "b0_misaccepted_design_rows": n_mis, "families": per,
              "style_control": style_control(rows, rules_of), "outcome": outcome(per),
              "reading": "a pass means 'learns from tool-built data under an independent judge'; it says nothing about "
                         "reserve transfer, real implementations' traffic, or the counted bar.",
              "label": "(R) supplied: tool protocol definitions (training data) and reference-parser dissectors (judge)",
              "seconds": round(time.time() - t0), "status": "DEV ONLY, NOT COUNTED, SUPPLIED; one run"}
    P._write(a.out, "newdev1_result.json", result)
    with open(os.path.join(a.out, "newdev1_decisions.jsonl"), "w") as f:
        for r, v in dec_all:
            f.write(json.dumps({"id": r["id"], "family": r["family"], "group": r["group"], "fold": r["fold"],
                                "label": r["label"], "step": r.get("step"), "edits": r.get("edits"), **v},
                               sort_keys=True) + "\n")
    print(json.dumps({"outcome": result["outcome"], "seconds": result["seconds"]}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
