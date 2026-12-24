#!/usr/bin/env python3
"""PRE-2 driver (dev only, NOT COUNTED, SELECTED-ON design set): PRE-1's pipeline with a soft net target.

PRE-1 (pre1_run.py, pinned 6762e387) came out NOT EXERCISED (policy): about 2 of ~1,200 tuples per held-out family had a
positive 0/1 label. PRE-2 changes only the target and the decision; everything else (slots, menu W1-W5, features, removed_F,
the 210 recomputed g picks, fold rules, spy asserts, arms, matched controls, bars) is pre1_run's code, imported unchanged,
so pre1_run.py stays byte-identical.

Target (per g, slot, option, applied alone): net = (g's test-fold positives newly accepted)
                                                   - 2 x (new '!' FP) - 2 x (new other FP) over ALL of g's design negatives
(training folds included, removed_F out). Only conjunct ci of the slot changes, so a newly accepted positive is exactly
sole-failing-atom credit (PRE-1 RULE rev 0.2.1 definition).
Model: ridge regression, alpha = 1 (intercept unpenalised), features standardised per fit.
Decision: per slot, the option with the highest predicted net (ties: smaller accepted fraction of the covered byte space,
then table order W1-W5); slots with predicted
net > 0 are ranked by predicted net (ties: fixed slot order) and at most CAP = 3 are widened per F per fold, counted after
W3 consumes its partner (W3 is one slot; a slot whose byte a chosen W3 covers is skipped).
PRE-1 RULE c4a0a00a and ERRATA 25b5f7e0 hold except for the target, model and decision; both are pinned in every output.
Step 0 re-runs under PRE-2's pins and must reproduce PRE-1's pooled a1-vs-a3 count (20); otherwise VOID.
The label-only precheck (tuples with net > 0, per F and pooled) is printed in the 4a file before any F row is scored.
Controls: as PRE-1 (pre1_run.control_draw, a2's slot count and option multiset), seeds sha256("PRE-2|" + RULE sha + "|" + k).

  python3 pre2_run.py count|run --fable-dev DIR --design-traffic F --b0-result F --rule PRE2_RULE.md --errata ERRATA.md --pre2-errata PRE2_ERRATA.md
         --extra-bang F --out NEW
         [--count STEP0.json] [--procs N]
"""
import argparse
import hashlib
import json
import math
import os
import random
import sys
import time

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import pre1_run as P  # noqa: E402  (PRE-1 code, unchanged)

R, H = P.R, P.H
ALPHA = 1.0
CAP = 3
FP_WEIGHT = 2
STEP0_EXPECT = 20          # PRE-1 step 0 (KH seq 216/217, pre1_step0.json d8c6040b)
RULE_SHA = "f70eff495cb82b0965cc246790e0e8899831054327cd610f47d35ce3a2972836"   # PRE-2 RULE rev 0.2, signed
PRE2_ERRATA_SHA = "9b02091ea5f6ae2286292f9b33822c7ddf7331129ff45caf1719f894a2c93fcf"   # PRE2_ERRATA rev 0 (P2-E1, P2-E2)
OUTCOME7 = ("pre-trained widening (attempt 2, soft target) improves design recall at no precision cost "
            "(dev, selected-on)")
LABELS = ["declared attempt 2 of 2, same bars",
          "two attempts (PRE-1 and PRE-2) at the same bar; the chance line 1/21 is per attempt and is not adjusted",
          "attempt 2: target and decision re-specified after PRE-1's target-sparsity finding (seen data, no TP/FP read)"]


def net_examples(B, g, rules, removed):
    """(X, y, stats): one tuple per (fold, slot, option) of g's fold rules, y = the net target."""
    posm = B.label_mask[g]
    negs = B.U.all & ~removed & ~posm
    X, y = [], []
    st = {"tuples": 0, "net_positive": 0, "net_zero": 0, "net_negative": 0, "R": 0, "B": 0, "O": 0}
    for rule, pos, idx, test, train in rules:
        if not rule:
            continue
        if any(test >> i & 1 for i in idx):
            raise AssertionError("a test-fold row reached feature computation")
        base_t = B.U.rule_mask(rule, test & posm)
        base_n = B.U.rule_mask(rule, negs)
        for ci, ai, ops in P.slots(rule, pos):
            for o in ops:
                new, _ = P.apply(rule, {(ci, ai): o}, pos)
                rec = (B.U.rule_mask(new, test & posm) & ~base_t).bit_count()
                fp = B.U.rule_mask(new, negs) & ~base_n
                nb, no = (fp & B.bang).bit_count(), (fp & ~B.bang).bit_count()
                net = rec - FP_WEIGHT * nb - FP_WEIGHT * no
                X.append(P.features(rule[ci], ai, o, pos))
                y.append(net)
                st["tuples"] += 1
                st["net_positive" if net > 0 else ("net_zero" if net == 0 else "net_negative")] += 1
                st["R"] += rec
                st["B"] += nb
                st["O"] += no
    return X, y, st


def fit_ridge(X, y):
    """{"mu", "sd", "coef"} (coef[0] = intercept, unpenalised); no tuples gives a constant-0 model."""
    n = len(X)
    if not n:
        return {"degenerate": True, "constant": 0.0}
    d = len(X[0])
    mu = [sum(x[j] for x in X) / n for j in range(d)]
    sd = [math.sqrt(sum((x[j] - mu[j]) ** 2 for x in X) / n) or 1.0 for j in range(d)]
    Z = [[1.0] + [(x[j] - mu[j]) / sd[j] for j in range(d)] for x in X]
    A = [[sum(z[i] * z[k] for z in Z) for k in range(d + 1)] for i in range(d + 1)]
    for i in range(1, d + 1):
        A[i][i] += ALPHA
    b = [sum(z[i] * t for z, t in zip(Z, y)) for i in range(d + 1)]
    return {"degenerate": False, "mu": mu, "sd": sd, "coef": P._solve(A, b)}


def predict(m, x):
    if m["degenerate"]:
        return float(m["constant"])
    return m["coef"][0] + sum(c * (v - mu) / s for c, v, mu, s in zip(m["coef"][1:], x, m["mu"], m["sd"]))


def accepted_fraction(conj, ai, opt, pos):
    """RULE §4.1 width (PRE2_ERRATA P2-E1): the option's accepted-set size in that slot over the size of the byte space it covers (256 per
    byte; W3 covers two bytes, so 65536). W4 (free) is 1.0, the widest."""
    w, _ = P.option_atom(conj, ai, opt, pos)
    a = conj[ai]
    return P.accepted_size(a, opt, w if w is not None else a) / (65536.0 if opt == "W3" else 256.0)


def option_key(conj, ai, opt, pos):
    """Tie order: narrow to wide by accepted fraction, then table order W1, W2, W3, W4, W5."""
    return (accepted_fraction(conj, ai, opt, pos), P.OPTIONS.index(opt))


def decide_net(m, rule, pos):
    """{(ci, ai): option}: best option per slot by predicted net (option_key order on ties), predicted net > 0, top CAP by
    predicted net (fixed slot order on ties), W3 counted as one slot and its partner byte skipped."""
    cand = []
    for order, (ci, ai, ops) in enumerate(P.slots(rule, pos)):
        best = None
        for o in sorted(ops, key=lambda o_: option_key(rule[ci], ai, o_, pos)):   # narrow first: ">" keeps it on ties
            v = predict(m, P.features(rule[ci], ai, o, pos))
            if best is None or v > best[0]:
                best = (v, o)
        if best is not None and best[0] > 0:
            cand.append((-best[0], order, ci, ai, best[1]))
    out, blocked = {}, set()
    for _, _, ci, ai, o in sorted(cand):
        if len(out) >= CAP:
            break
        if (ci, ai) in blocked:
            continue
        if o == "W3":
            partner = (ci, P.option_atom(rule[ci], ai, "W3", pos)[1])
            if partner in out:                         # its byte is already widened alone: keep that, skip W3 here
                continue
            blocked.add(partner)
        out[(ci, ai)] = o
    return out


def policy_job(args):
    """F's model on the net tuples of the other 14 families (no row of removed_F anywhere: pre1_run's asserts)."""
    fi, ft = args
    B, nested = P._W["B"], P._W["nested"]
    F = B.targets[fi]
    removed = P.removed_for(B, F)
    X, y, picks = [], [], {}
    tot = {k: 0 for k in ("net_positive", "net_zero", "net_negative", "R", "B", "O")}
    for g in B.targets:
        if g == F:
            continue
        cfg = P.pick_without(B, nested, g, F, removed)
        picks[R.tok(g)] = list(cfg)
        rules = P.fold_rules(B, nested, g, cfg, removed, (F, g))
        for rule, pos, idx, test, train in rules:
            if train & removed or test & removed:
                raise AssertionError("VOID: a row of removed_F reached g's rule or scoring")
        x, yy, st = net_examples(B, g, rules, removed)
        X += x
        y += yy
        for k in tot:
            tot[k] += st[k]
    m = fit_ridge(X, y)
    fitted_pos = sum(1 for x in X if predict(m, x) > 0)
    return ft, dict(tot, policy=m, coef_sha256=P.coef_sha(m), tuples=len(y), net_sum=sum(y),
                    fitted_net_positive=fitted_pos, g_picks=picks)


def arms_job(args):
    fi, ft, pick, m = args
    B, nested = P._W["B"], P._W["nested"]
    F = B.targets[fi]
    out = {"a1": [], "a2": [], "a3": [], "a3b": [], "tests": [], "a2_options": [], "eligible": []}
    for rule, pos, idx, test, train in P.outer(B, nested, F, pick):
        if any(test >> i & 1 for i in idx):
            raise AssertionError("a test-fold row reached feature computation")
        out["tests"].append(test)
        out["a1"].append(B.U.rule_mask(rule, test) if rule else 0)
        ch = decide_net(m, rule, pos) if rule else {}
        new, done = P.apply(rule, ch, pos)
        out["a2"].append(B.U.rule_mask(new, test) if rule else 0)
        out["a2_options"].append(sorted(done.values()))
        for arm, free in (("a3", False), ("a3b", True)):
            new, _ = P.apply(rule, P.ceiling(rule, pos, free), pos) if rule else ([], {})
            out[arm].append(B.U.rule_mask(new, test) if rule else 0)
        out["eligible"].append(list(P.slots(rule, pos)) if rule else [])
    return ft, out


def control_masks(B, nested, fams, arms, picks, rule_sha):
    out = {k: {} for k in range(P.K)}
    short = [0] * P.K
    rules = {ft: P.outer(B, nested, next(lab for lab in B.targets if R.tok(lab) == ft), picks[ft]) for ft in fams}
    for k in range(P.K):
        rng = random.Random(int(hashlib.sha256(("PRE-2|%s|%d" % (rule_sha, k)).encode()).hexdigest(), 16))
        for ft in fams:
            ms = []
            for (rule, pos, idx, test, train), opts, elig in zip(rules[ft], arms[ft]["a2_options"], arms[ft]["eligible"]):
                if not rule or not opts:
                    ms.append(B.U.rule_mask(rule, test) if rule else 0)
                    continue
                chosen = P.control_draw(rng, rule, opts, elig, pos)
                short[k] += len(opts) - len(chosen)
                new, _ = P.apply(rule, chosen, pos)
                ms.append(B.U.rule_mask(new, test))
            out[k][ft] = ms
    return out, short


def step0_outcome(void, pooled_a3):
    if void:
        return "VOID"
    if pooled_a3 != STEP0_EXPECT:
        return "VOID"                                  # step 0 must reproduce PRE-1's count
    return None


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("mode", choices=("count", "run"))
    for k in ("--fable-dev", "--design-traffic", "--b0-result", "--rule", "--errata", "--pre2-errata", "--extra-bang",
              "--out"):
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
    rule_sha = R.sha(a.rule)
    if rule_sha != RULE_SHA:
        raise SystemExit("RULE is not the signed PRE-2 RULE: refused")
    if R.sha(a.errata) != P.ERRATA_SHA:
        raise SystemExit("ERRATA is not PRE-1 ERRATA rev 0 (25b5f7e0): refused")
    if R.sha(a.pre2_errata) != PRE2_ERRATA_SHA:
        raise SystemExit("PRE2_ERRATA is not rev 0 (9b02091e): refused")
    pins = {"pre2_run_sha256": R.sha(os.path.abspath(__file__)), "pre1_run_sha256": R.sha(P.__file__),
            "rule_sha256": rule_sha, "pre1_rule_sha256": P.RULE_SHA, "errata_sha256": P.ERRATA_SHA,
            "pre2_errata_sha256": PRE2_ERRATA_SHA,
            "extra_bang_sha256": R.sha(a.extra_bang), "lsk_run_sha256": R.sha(R.__file__),
            "lsk_hook_sha256": R.sha(H.__file__), "design_traffic_sha256": R.DESIGN_SHA,
            "b0_result_sha256": R.B0_DESIGN_SHA, "fable_dev_tree_sha256": R.FABLE_DEV_TREE_SHA}
    if a.mode == "run":
        if not a.count:
            raise SystemExit("run needs --count (step 0 of this code, RULE and inputs): refused")
        with open(a.count) as f:
            c = json.load(f)
        if c.get("mode") != "count" or c.get("pins") != pins:
            raise SystemExit("--count is not step 0 of this code, RULE and inputs: refused")
        if c.get("outcome") is not None:
            raise SystemExit("step 0 was VOID: refused")
    with open(a.b0_result) as f:
        b0 = json.load(f)["conservative"]["result"]
    picks = b0["picks"][R.POINT]
    t0 = time.time()
    B, nested = R.setup(fable_dev, a.design_traffic)
    P._W.update(B=B, nested=nested, extra=P.load_extra(B, a.design_traffic, a.extra_bang, B.n))
    order = sorted(range(len(B.targets)), key=lambda i: P.DIDS[R.tok(B.targets[i])])
    toks = [R.tok(B.targets[i]) for i in order]
    D = P.DIDS
    os.makedirs(a.out)
    if a.mode == "count":
        res = P.pmap(a.procs, P.count_job, [(i, R.tok(B.targets[i]), picks[R.tok(B.targets[i])]) for i in order])
        void = P.b0_void(toks, {ft: res[ft].pop("a1_score") for ft in toks}, b0)
        pooled = {arm: sum(r[arm] for r in res.values()) for arm in ("a3", "a3b")}
        outcome = step0_outcome(void, pooled["a3"])
        out = {"mode": "count", "step": 0, "pins": pins, "outcome": outcome, "a1_differs_from_b0": void,
               "pooled_rows_a1_vs_a3": pooled["a3"], "expected_a1_vs_a3": STEP0_EXPECT,
               "pooled_rows_a1_vs_a3b_descriptive": pooled["a3b"], "seconds": round(time.time() - t0),
               "status": "DEV ONLY, NOT COUNTED, SELECTED-ON; label-free; STOP for the CF and the RT"}
        if void:
            out = {k: out[k] for k in ("mode", "step", "pins", "outcome", "a1_differs_from_b0", "seconds")}
        P._write(a.out, "pre2_step0.json", out)
        return 0
    pols = P.pmap(a.procs, policy_job, [(i, R.tok(B.targets[i])) for i in order])
    arms = P.pmap(a.procs, arms_job, [(i, R.tok(B.targets[i]), picks[R.tok(B.targets[i])],
                                        pols[R.tok(B.targets[i])]["policy"]) for i in order])
    ctl, ctl_short = control_masks(B, nested, toks, arms, picks, rule_sha)
    a2_rows = {ft: sum((x ^ y).bit_count() for x, y in zip(arms[ft]["a2"], arms[ft]["a1"])) for ft in toks}
    ctl_rows = [sum((x ^ y).bit_count() for ft in toks for x, y in zip(ctl[k][ft], arms[ft]["a1"])) for k in range(P.K)]
    widened = {ft: [len(o) for o in arms[ft]["a2_options"]] for ft in toks}
    pre = {"mode": "run", "part": "RULE 4a, written before any F row is scored", "pins": pins,
           "families": P.public({D[ft]: {"tuples": pols[ft]["tuples"], "net_positive": pols[ft]["net_positive"],
                                         "net_zero": pols[ft]["net_zero"], "net_negative": pols[ft]["net_negative"],
                                         "R_sum": pols[ft]["R"], "B_sum": pols[ft]["B"], "O_sum": pols[ft]["O"],
                                         "net_sum": pols[ft]["net_sum"],
                                         "fitted_net_positive_in_sample": pols[ft]["fitted_net_positive"],
                                         "coef_sha256": pols[ft]["coef_sha256"],
                                         "widened_per_fold": widened[ft], "options_per_fold": arms[ft]["a2_options"],
                                         "g_picks_recomputed": {D[g]: v for g, v in pols[ft]["g_picks"].items()},
                                         "rows_a1_vs_a2": a2_rows[ft]} for ft in toks}),
           "pooled": {k: sum(pols[ft][kk] for ft in toks) for k, kk in
                      (("net_positive", "net_positive"), ("net_zero", "net_zero"), ("net_negative", "net_negative"),
                       ("R_sum", "R"), ("B_sum", "B"), ("O_sum", "O"), ("tuples", "tuples"))},
           "coef_sha256_all": {D[ft]: pols[ft]["coef_sha256"] for ft in toks},
           "pooled_rows_a1_vs_a2": sum(a2_rows.values()), "pooled_rows_a1_vs_controls": ctl_rows,
           "control_slot_shortfall": ctl_short}
    P._write(a.out, "pre2_policies.json", pre)
    void = P.b0_void(toks, {ft: P.score(B, ft, arms[ft]["a1"], arms[ft]["tests"]) for ft in toks}, b0)
    early = P.early_outcome(void, pre["pooled_rows_a1_vs_a2"])
    if early is not None:
        P._write(a.out, "pre2_result.json", {"mode": "run", "pins": pins, "outcome": early, "a1_differs_from_b0": void,
                                              "seconds": round(time.time() - t0)})
        return 0
    per = {ft: {arm: P.score(B, ft, arms[ft][arm], arms[ft]["tests"]) for arm in ("a1", "a2", "a3", "a3b")}
           for ft in toks}
    ctl_pooled = []
    for k in range(P.K):
        p = {"tp": 0, "fpb": 0, "fpo": 0}
        for ft in toks:
            s = P.score(B, ft, ctl[k][ft], arms[ft]["tests"])
            for x in p:
                p[x] += s[x]
        ctl_pooled.append(p)
    outcome, det = P.bars(per, ctl_pooled, sum(1 for ft in toks if any(widened[ft])))
    outcome = OUTCOME7 if outcome.startswith("pre-trained widening improves") else outcome
    pooled = {arm: {x: sum(per[ft][arm][x] for ft in toks) for x in ("tp", "n", "fpb", "fpo", "groups_hit")}
              for arm in ("a1", "a2", "a3", "a3b")}
    P._write(a.out, "pre2_result.json", {"mode": "run", "pins": pins, "outcome": outcome, "detail": det,
                                          "pooled": pooled, "families": P.public({D[ft]: per[ft] for ft in toks}),
                                          "controls_pooled": ctl_pooled, "seconds": round(time.time() - t0),
                                          "status": "DEV ONLY, NOT COUNTED, SELECTED-ON", "labels": LABELS})
    return 0


if __name__ == "__main__":
    sys.exit(main())
