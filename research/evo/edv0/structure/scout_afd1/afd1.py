#!/usr/bin/env python3
"""SCOUT-AFD-1 (dev, NOT COUNTED): Scout's test #1 (#392 comment 7865514544) on Fable's learner, SEL-DESIGN only.

Mandros, Boley & Vreeken (KDD 2017) reliable approximate functional dependency: for a keyed MAPPING X -> Y over k groups,
  S = (I(X;Y) - mean_pi I(X; pi Y)) / H(Y),
the mean over all k! permutations of Y (k <= 7) or over N_SAMPLED fixed-seed permutations (k > 7). A key unique to every
group predicts any shuffle perfectly and scores 0.

MAPPING. A rule's keyed atoms ("kif", ("kb", i, v), cons) are grouped by (key offset i, consequent slot): slot "len" for
cons ("lset", {l}) and slot ("b", j) for cons ("b", j, {w}). A mapping is ELIGIBLE when the rule holds >= 2 of its atoms
with >= 2 distinct outputs (Scout: complete categorical mappings with varying outputs; isolated one-way implications,
constants, numeric/region consequents (lf, sum, z) and transport keys are skipped). X = byte i, Y = the length (slot "len")
or byte j, on ONE message per training positive group: the group's row with the smallest
sha256("SCOUT-AFD-1|" + transport + ":" + payload hex) (a fixed hash order, not file order). Groups where X or Y cannot be
read are left out; a mapping is scored only when k >= 3 groups remain and H(Y) > 0.

PRUNE. Every keyed atom of every eligible mapping with S <= ZERO_TOL is dropped TOGETHER from Fable's rule. The pruned rule
is used only if it stays nonempty and accepts exactly the training negatives the original rule accepts (it can only accept
more, being a sub-conjunction); otherwise Fable's rule is kept. Nothing else changes: miners, prior, picks and gates are
Fable's (fable-b0 on the SEL-DESIGN universe, PINS.md P1 numbers), and an abstaining fold stays abstaining.

  python3 -I afd1.py --traffic <traffic_dev.jsonl> --out <dir> [--procs 4]
"""
import argparse
import hashlib
import itertools
import json
import math
import multiprocessing
import os
import random
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
SELB = os.path.join(HERE, "..", "sel_b")
sys.path.insert(0, SELB)
import selb_run  # noqa: E402  (puts fable_dev on sys.path)
import harness  # noqa: E402
import nested  # noqa: E402
import selb_data  # noqa: E402
from core import bits  # noqa: E402
from fdata import tok  # noqa: E402

ZERO_TOL = 1e-9
EXACT_K = 7
N_SAMPLED = 5040
SEED = "SCOUT-AFD-1"
_W = {"B": None}


def entropy(vals):
    n = len(vals)
    c = {}
    for v in vals:
        c[v] = c.get(v, 0) + 1
    return -sum(x / n * math.log2(x / n) for x in c.values())


def mutual_info(xs, ys):
    return entropy(xs) + entropy(ys) - entropy(list(zip(xs, ys)))


def afd_score(xs, ys, salt=""):
    """(S, k, null kind). Exact over all k! permutations for k <= EXACT_K, else N_SAMPLED seeded permutations."""
    k = len(xs)
    hy = entropy(ys)
    if hy <= 0:
        return None
    i0 = mutual_info(xs, ys)
    if k <= EXACT_K:
        perms = itertools.permutations(range(k))
        kind = "exact"
    else:
        rng = random.Random(int(hashlib.sha256((SEED + "|" + salt).encode()).hexdigest()[:16], 16))
        perms = (rng.sample(range(k), k) for _ in range(N_SAMPLED))
        kind = "sampled"
    tot = cnt = 0
    for p in perms:
        tot += mutual_info(xs, [ys[j] for j in p])
        cnt += 1
    return (i0 - tot / cnt) / hy, k, kind


def mappings(conj):
    """{(i, slot): [(v, out, atom)]} over the keyed byte-key atoms with a length or byte consequent."""
    out = {}
    for a in conj:
        if a[0] != "kif" or a[1][0] != "kb":
            continue
        i, v = a[1][1], a[1][2]
        cons = a[2]
        if cons[0] == "lset" and len(cons[1]) == 1:
            slot, val = "len", next(iter(cons[1]))
        elif cons[0] == "b" and len(cons[2]) == 1:
            slot, val = ("b", cons[1]), next(iter(cons[2]))
        else:
            continue
        out.setdefault((i, slot), []).append((v, val, a))
    return {key: lst for key, lst in out.items() if len(lst) >= 2 and len({x[1] for x in lst}) >= 2}


def representatives(B, pos):
    """One row per training positive group: smallest sha256(SEED | transport:hex)."""
    rep = {}
    for r in bits(pos):
        h = hashlib.sha256(("%s|%s:%s" % (SEED, B.U.trs[r], B.U.msgs[r].hex())).encode()).hexdigest()
        u = B.unit[r]
        if u not in rep or h < rep[u][0]:
            rep[u] = (h, r)
    return [r for _, r in sorted(rep.values())]


def prune(B, task, conj, salt):
    """(new conj or None, diagnostics)."""
    maps = mappings(conj)
    d = {"kif_atoms": sum(1 for a in conj if a[0] == "kif"), "eligible": len(maps), "scored": 0, "zero": 0, "dropped": 0,
         "scores": [], "status": None}
    if not maps:
        d["status"] = "no_eligible_mapping"
        return None, d
    reps = representatives(B, task.pos)
    drop = set()
    for (i, slot), lst in sorted(maps.items(), key=lambda kv: repr(kv[0])):
        xs, ys = [], []
        for r in reps:
            m = B.U.msgs[r]
            if len(m) <= i:
                continue
            if slot == "len":
                y = len(m)
            else:
                if len(m) <= slot[1]:
                    continue
                y = m[slot[1]]
            xs.append(m[i])
            ys.append(y)
        if len(xs) < 3:
            continue
        sc = afd_score(xs, ys, salt + "|" + repr((i, slot)))
        if sc is None:
            continue
        d["scored"] += 1
        d["scores"].append([round(sc[0], 6), sc[1], sc[2]])
        if sc[0] <= ZERO_TOL:
            d["zero"] += 1
            drop |= {a for _, _, a in lst}
    if not drop:
        d["status"] = "no_zero_score"
        return None, d
    new = [a for a in conj if a not in drop]
    if not new:
        d["status"] = "reverted_empty"
        return None, d
    old_neg = B.U.rule_mask([tuple(conj)], task.neg)
    new_neg = B.U.rule_mask([tuple(new)], task.neg)
    if new_neg & ~old_neg:
        d["status"] = "reverted_new_training_negative"
        return None, d
    d["dropped"] = len(conj) - len(new)
    d["status"] = "pruned"
    return new, d


def afd_learner(B, base_learner, fo, point, diag):
    def learner(task):
        rule = base_learner(task)
        if not rule:
            diag.append({"status": "abstain"})
            return rule
        new, d = prune(B, task, list(rule[0]), "%s|%s|%d" % (tok(fo), point, task.seed))
        diag.append(d)
        return [tuple(new)] if new is not None else rule
    return learner


def run_family(args):
    fo_idx, picks = args
    B = _W["B"]
    fo = B.targets[fo_idx]
    out = {"tok": tok(fo), "points": {}}
    for point, cfg in picks.items():
        e, c, t, u = cfg
        E = nested.engine(e)
        prior = E.prior(exclude=(fo,), removed=B.related(fo))
        base_r = B.cv(fo, nested.make_learner(E, t, c, u), removed=0, ctx=prior)
        diag = []
        afd_r = B.cv(fo, afd_learner(B, nested.make_learner(E, t, c, u), fo, point, diag), removed=0, ctx=prior)
        out["points"][point] = {"cfg": list(cfg), "base": nested.slim(base_r), "afd": nested.slim(afd_r), "diag": diag,
                                "base_folds": base_r["folds"], "afd_folds": afd_r["folds"]}
    return out



def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--procs", type=int, default=4)
    ap.add_argument("--no-sha-check", action="store_true", help="tests only (synthetic traffic)")
    a = ap.parse_args()
    run(a)


def run(a):
    if os.path.exists(a.out):
        raise SystemExit("%s exists: SCOUT-AFD-1 runs once (refused)" % a.out)
    os.makedirs(a.out)
    t0 = time.time()
    selb_data.MODE["final"], selb_data.MODE["keep"] = None, ()
    selb_run.install(selb_data.DESIGN)
    res = nested.run(a.traffic, engines=selb_run.ENGINES, late=selb_run.LATE, procs=a.procs, with_curve=False, outer_ok=True,
                     log=lambda *x: None, check_sha=not a.no_sha_check)
    B = harness.Bench(a.traffic, check_sha=not a.no_sha_check)
    toks = [tok(l) for l in B.targets]
    assert toks == res["families"]
    nested._W["B"], nested._W["E"] = B, {}
    _W["B"] = B
    jobs = [(i, {p: tuple(res["picks"][p][t]) for p in selb_run.POINTS}) for i, t in enumerate(toks)]
    with multiprocessing.get_context("fork").Pool(a.procs) as pool:
        fams = pool.map(run_family, jobs, chunksize=1)
    for f in fams:                                   # the recomputed baseline must equal nested.run's outer (fable-b0)
        for p in selb_run.POINTS:
            assert f["points"][p]["base"] == res["outer"][p][f["tok"]], (f["tok"], p)
    out = {"families": toks, "input_sha256": B.data.input_sha256, "refused_rows": B.data.refused,
           "traffic_sha256": B.data.sha256, "code": {n: selb_run.sha_file(os.path.join(HERE, n)) for n in ("afd1.py",)},
           "selb_code": selb_run.code_shas(), "settings": {"ZERO_TOL": ZERO_TOL, "EXACT_K": EXACT_K, "N_SAMPLED": N_SAMPLED},
           "fams": fams, "seconds": round(time.time() - t0, 1)}
    with open(os.path.join(a.out, "afd1.json"), "w") as fh:
        json.dump(out, fh, sort_keys=True)
    with open(os.path.join(a.out, "afd1_report.txt"), "w") as fh:
        report(out, fh)
    report(out, sys.stdout)


def pooled(per):
    s = {"tp": 0, "n": 0, "fpb": 0, "fpo": 0, "abst": 0, "famA": 0, "fam_rules": 0}
    for r in per.values():
        for k in ("tp", "n", "fpb", "fpo", "abst"):
            s[k] += r[k]
        s["famA"] += bool(r["n"] and r["tp"] >= 0.9 * r["n"] and r["fpb"] == 0 and r["fpo"] == 0)
        s["fam_rules"] += r["abst"] < 5
    return s


BIG = "0a12656f"


def verdict(base, afd, base_per, afd_per):
    """RULE rev 1 s4: +8 TP, >= 2 families each gaining >= 1 TP, the gain without 0a12656f >= 4, no more '!' / other FP."""
    gain = sum(1 for t in base_per if afd_per[t]["tp"] > base_per[t]["tp"])
    g_wo = sum(afd_per[t]["tp"] - base_per[t]["tp"] for t in base_per if t != BIG)
    ok = (afd["tp"] >= base["tp"] + 8 and gain >= 2 and g_wo >= 4 and afd["fpb"] <= base["fpb"] and afd["fpo"] <= base["fpo"])
    return ok, gain


def report(o, fh):
    pr = lambda *x: print(*x, file=fh)  # noqa: E731
    pr("SCOUT-AFD-1 on SEL-DESIGN (%d families)  input %s  refused %s  seconds %s" % (len(o["families"]), o["input_sha256"][:16],
                                                                                      o["refused_rows"], o["seconds"]))
    pr("point      fable-b0 TP/n !FP oFP famRules | AFD TP/n !FP oFP famRules | dTP gainFams  PASS(strict decides)")
    for label, fams in (("all", o["families"]), ("without 0a12656f", [t for t in o["families"] if t != "0a12656f"])):
        pr("== %s" % label)
        for p in selb_run.POINTS:
            bp = {f["tok"]: f["points"][p]["base"] for f in o["fams"] if f["tok"] in fams}
            ap_ = {f["tok"]: f["points"][p]["afd"] for f in o["fams"] if f["tok"] in fams}
            b, a = pooled(bp), pooled(ap_)
            ok, g = verdict(b, a, bp, ap_)
            pr("  %-9s %3d/%3d %3d %3d %2d | %3d/%3d %3d %3d %2d | %+d %d  %s" % (
                p, b["tp"], b["n"], b["fpb"], b["fpo"], b["fam_rules"], a["tp"], a["n"], a["fpb"], a["fpo"], a["fam_rules"],
                a["tp"] - b["tp"], g, ("PASS" if ok else "no pass") + (" <- decides" if p == "strict" and label == "all" else "")))
    pr("\nfold diagnostics (strict): status counts; mappings eligible/scored/zero; atoms dropped")
    for p in selb_run.POINTS:
        st, el, scd, zr, dr = {}, 0, 0, 0, 0
        for f in o["fams"]:
            for d in f["points"][p]["diag"]:
                st[d["status"]] = st.get(d["status"], 0) + 1
                el += d.get("eligible", 0)
                scd += d.get("scored", 0)
                zr += d.get("zero", 0)
                dr += d.get("dropped", 0)
        pr("  %-9s %s  eligible %d scored %d zero %d dropped %d" % (p, json.dumps(st, sort_keys=True), el, scd, zr, dr))
        # the pruned folds alone: fable-b0 vs AFD on exactly those folds (TP, n, '!' FP, other FP)
        sb, sa = [0, 0, 0, 0], [0, 0, 0, 0]
        for f in o["fams"]:
            r = f["points"][p]
            for k, d in enumerate(r["diag"]):
                if d["status"] == "pruned":
                    for j in range(4):
                        sb[j] += r["base_folds"][k][j]
                        sa[j] += r["afd_folds"][k][j]
        pr("  %-9s pruned folds only: fable-b0 TP %d/%d !FP %d oFP %d -> AFD TP %d/%d !FP %d oFP %d" % ((p,) + tuple(sb) + tuple(sa)))
    pr("\nper family (strict): fable-b0 TP/!FP/oFP [abst] -> AFD")
    for f in o["fams"]:
        b, a = f["points"]["strict"]["base"], f["points"]["strict"]["afd"]
        pr("  %s n=%3d  %d/%d/%d [%d] -> %d/%d/%d [%d]" % (f["tok"], b["n"], b["tp"], b["fpb"], b["fpo"], b["abst"], a["tp"], a["fpb"],
                                                         a["fpo"], a["abst"]))


if __name__ == "__main__":
    main()
