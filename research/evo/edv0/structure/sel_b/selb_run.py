#!/usr/bin/env python3
"""SEL-B driver (dev, NOT COUNTED). Design mode: SEL-DESIGN only (SEL-FINAL rows refused by the loader).

  python3 -I selb_run.py design --traffic <traffic_dev.jsonl> --out <dir> [--eps ...] [--J 5] [--delta 0.05]

Runs fable-b0 (Fable's nested.run, conservative menu, unchanged code, prior and inner tables refit on the loaded
universe = SEL-DESIGN + non-target labels) and SEL-B (selb.run_family) on every SEL-DESIGN family. SEL-B's sequence
for outer family F is Fable's balanced base configuration for F (picked from the other design families' inner tables,
nothing of F), tau from strictest to loosest.
"""
import argparse
import hashlib
import json
import multiprocessing
import os
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
FABLE = os.environ.get("FABLE_DIR") or os.path.join(HERE, "..", "..", "fable_dev")
sys.path.insert(0, FABLE)
sys.path.insert(0, HERE)

import harness  # noqa: E402
import nested  # noqa: E402
import selb  # noqa: E402
import selb_data  # noqa: E402
from fdata import tok  # noqa: E402

ENGINES, LATE = ("gt-plain", "bucket-plain"), ("own-plain",)
POINTS = [b[0] for b in nested.BUDGETS]
DELTA_CHECK = 0.05      # bound check: a fold is flagged when its test count of accepted negative groups is significant
                        # against eps at this level (one-sided binomial tail)


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def code_shas():
    out = {}
    for d, names in ((HERE, ("selb.py", "selb_data.py", "selb_run.py")),
                     (FABLE, ("nested.py", "harness.py", "fdata.py", "learn.py", "xc_prior.py", "core.py", "mine.py", "plain.py",
                              "m_rel.py", "m_tlv.py", "m_text.py", "base.py"))):
        for n in names:
            out[n] = sha_file(os.path.join(d, n))
    return out


def install(targets):
    harness.Data = selb_data.SelData
    harness.TARGET_TOKENS = list(targets)


def pooled(per_fam):
    s = {"tp": 0, "n": 0, "fpb": 0, "fpo": 0, "abst": 0, "famA": 0}
    for r in per_fam.values():
        for k in ("tp", "n", "fpb", "fpo", "abst"):
            s[k] += r[k]
        s["famA"] += bool(r["n"] and r["tp"] >= 0.9 * r["n"] and r["fpb"] == 0 and r["fpo"] == 0)
    return s


def selb_per_family(fam_out, eps):
    per = {}
    for f in fam_out:
        r = {"tp": 0, "n": 0, "fpb": 0, "fpo": 0, "abst": 0, "fg": 0, "ng_test": 0, "bound_viol": 0, "emitted": 0}
        for fold in f["folds"]:
            r["n"] += fold["test"]["n"]
            p = fold["pick"][str(eps)]
            if p is None:
                r["abst"] += 1
                continue
            r["emitted"] += 1
            r["tp"] += p["tp"]
            r["fpb"] += p["fpb"]
            r["fpo"] += p["fpo"]
            r["fg"] += p["fg"]
            r["ng_test"] += fold["test"]["ng"]
            r["bound_viol"] += selb.binom_sf(p["fg"], fold["test"]["ng"], eps) < DELTA_CHECK
        per[f["tok"]] = r
    return per


def design(a):
    perm = nested.PERMUTE_SEED if a.control else None
    install(selb_data.DESIGN)
    t0 = time.time()
    res = nested.run(a.traffic, engines=ENGINES, late=LATE, procs=a.procs, with_curve=False, outer_ok=True, log=lambda *x: None,
                     check_sha=not a.no_sha_check, permute_seed=perm)
    B = harness.Bench(a.traffic, check_sha=not a.no_sha_check, permute_seed=perm)   # same loader, same universe
    assert [tok(l) for l in B.targets] == res["families"]
    nested._W["B"], nested._W["E"] = B, {}
    selb._W["B"] = B
    jobs = []
    pool = multiprocessing.get_context("fork").Pool(a.procs)
    try:
        tables = None
        if a.seq == "xfam":
            cfgs_all = nested.grid(ENGINES + LATE)
            tables = dict(pool.map(nested._inner_fo, [(i, tuple(cfgs_all)) for i in range(len(B.targets))], chunksize=1))
        for i, l in enumerate(B.targets):
            base = res["picks"][nested.BASE_POINT][tok(l)]
            seq = selb.sequence(a.seq, base_cfg=base, order_table=tables[tok(l)] if tables else None)
            jobs.append((i, seq, a.J, a.eps, a.delta))
        fam_out = pool.map(selb.run_family, jobs, chunksize=1)
    finally:
        pool.close()
        pool.join()
    out = {"mode": "design" + ("-control" if perm else ""), "permute_seed": perm, "families": res["families"], "settings": {"J": a.J, "eps": a.eps, "delta": a.delta, "seq": a.seq},
           "input_sha256": B.data.input_sha256, "traffic_sha256": B.data.sha256, "refused_rows": B.data.refused,
           "code": code_shas(), "fable_b0": {"picks": res["picks"], "outer": res["outer"], "memorise": res["memorise"]},
           "selb": fam_out, "seconds": round(time.time() - t0, 1)}
    os.makedirs(a.out, exist_ok=True)
    tag = "design_control" if perm else "design"
    p = os.path.join(a.out, tag + ".json")
    with open(p, "w") as fh:
        json.dump(out, fh, sort_keys=True)
    with open(os.path.join(a.out, tag + "_report.txt"), "w") as fh:
        report(out, fh)
    report(out, sys.stdout)
    return p


def _inner_all(args):
    """Inner score of configurations on design family number g_idx in the DESIGN universe, no outer family removed:
    the SEL-FINAL picks use all 15 design families (nested._inner_fo with no fo)."""
    g_idx, cfgs = args
    B = nested._W["B"]
    g = B.targets[g_idx]
    out = {}
    by_engine = {}
    for cfg in cfgs:
        by_engine.setdefault(cfg[0], []).append(cfg)
    for e, lst in by_engine.items():
        E = nested.engine(e)
        prior = E.prior(exclude=(g,), removed=B.related(g))
        for cfg in lst:
            _, c, t, u = cfg
            r = B.cv(g, nested.make_learner(E, t, c, u), removed=0, ctx=prior)
            out[cfg + (tok(g),)] = (r["tp"], r["fpb"], r["fpo"], r["n"])
    return out


def fable_picks(table, score_gated):
    """nested.run's pick logic (unstarred points) on ONE pooled table. score_gated(cfgs) -> table entries for them."""
    bud = {name: (mb, mo) for name, mb, mo in nested.BUDGETS}
    cfgs_all = nested.grid(ENGINES + LATE)
    base, _ = nested.pick(table, cfgs_all, *bud[nested.BASE_POINT])
    gated = [base[:3] + (u,) for u in nested.GATES if u]
    table.update(score_gated(gated))
    picks = {}
    for point in POINTS:
        mb, mo = bud[point]
        if point == nested.BASE_POINT:
            cfg = base
        elif mb > bud[nested.BASE_POINT][0]:
            cfg, _ = nested.pick(table, cfgs_all, mb, mo)
        else:
            cfg, _ = nested.pick(table, [base[:3] + (u,) for u in nested.GATES], mb, mo)
        picks[point] = cfg
    return base, picks


def _outer_one(args):
    """fable-b0 outer score of family fo_idx (full universe) for the given configurations, plus memorise-exact."""
    fo_idx, cfgs = args
    import base as fbase
    B = nested._W["B"]
    fo = B.targets[fo_idx]
    out = {}
    for cfg in cfgs:
        e, c, t, u = cfg
        E = nested.engine(e)
        prior = E.prior(exclude=(fo,), removed=B.related(fo))
        out[cfg] = nested.slim(B.cv(fo, nested.make_learner(E, t, c, u), removed=0, ctx=prior))
    return tok(fo), out, nested.slim(B.cv(fo, fbase.memorise_exact))


def final(a):
    """The one SEL-FINAL pass: the real run, then the shuffled-label control (same code, permuted labels)."""
    rule_sha = sha_file(a.rule)
    if rule_sha != a.final_pass:
        raise SystemExit("--final-pass %s does not match sha256 of %s (%s)" % (a.final_pass, a.rule, rule_sha))
    _final_once(a, rule_sha, None)
    _final_once(a, rule_sha, nested.PERMUTE_SEED)


def _final_once(a, rule_sha, perm):
    t0 = time.time()
    selb_data.MODE["final"] = None
    # phase A: the DESIGN universe (SEL-FINAL rows refused), inner tables of all 15 design families -> picks
    install(selb_data.DESIGN)
    Bd = harness.Bench(a.traffic, check_sha=not a.no_sha_check, permute_seed=perm)
    nested._W["B"], nested._W["E"] = Bd, {}
    cfgs_all = nested.grid(ENGINES + LATE)
    ctx = multiprocessing.get_context("fork")
    with ctx.Pool(a.procs) as pool:
        table = {}
        for t in pool.map(_inner_all, [(i, tuple(cfgs_all)) for i in range(len(Bd.targets))], chunksize=1):
            table.update(t)

        def score_gated(cfgs):
            out = {}
            for t in pool.map(_inner_all, [(i, tuple(cfgs)) for i in range(len(Bd.targets))], chunksize=1):
                out.update(t)
            return out
        base, picks = fable_picks(table, score_gated)
    design_input_sha = Bd.data.input_sha256
    # phase B: the full universe; outer families = SEL-FINAL; cross-family prior without any SEL-FINAL label
    selb_data.set_final(rule_sha, code_shas()["selb_run.py"])
    install(selb_data.FINAL)
    B = harness.Bench(a.traffic, check_sha=not a.no_sha_check, permute_seed=perm)
    final_labels = set(B.targets)
    nested._W["B"], nested._W["E"] = B, {}
    selb._W["B"] = B
    for e in ENGINES + LATE:
        E = nested.engine(e)
        E.prior_labels = [l for l in E.prior_labels if l not in final_labels]
        assert not set(E.prior_labels) & final_labels
    cfgs = tuple(sorted(set(picks.values())))
    seq = selb.sequence("tau", base_cfg=base)
    with ctx.Pool(a.procs) as pool:
        fb = pool.map(_outer_one, [(i, cfgs) for i in range(len(B.targets))], chunksize=1)
        fam_out = pool.map(selb.run_family, [(i, seq, a.J, a.eps, a.delta) for i in range(len(B.targets))], chunksize=1)
    outer = {p: {t: o[picks[p]] for t, o, _ in fb} for p in POINTS}
    out = {"mode": "final" + ("-control" if perm else ""), "permute_seed": perm, "families": [tok(l) for l in B.targets],
           "settings": {"J": a.J, "eps": a.eps, "delta": a.delta, "seq": "tau"}, "rule_sha256": rule_sha,
           "final_log": selb_data.LOG, "design_input_sha256": design_input_sha, "input_sha256": B.data.input_sha256,
           "traffic_sha256": B.data.sha256, "refused_rows": B.data.refused, "code": code_shas(),
           "fable_b0": {"base": list(base), "picks": {p: list(c) for p, c in picks.items()}, "outer": outer,
                        "memorise": {t: m for t, _, m in fb}},
           "selb": fam_out, "seconds": round(time.time() - t0, 1)}
    os.makedirs(a.out, exist_ok=True)
    tag = "final_control" if perm else "final"
    with open(os.path.join(a.out, tag + ".json"), "w") as fh:
        json.dump(out, fh, sort_keys=True)
    with open(os.path.join(a.out, tag + "_report.txt"), "w") as fh:
        report(out, fh)
    report(out, sys.stdout)


def report(o, fh):
    pr = lambda *x: print(*x, file=fh)  # noqa: E731
    pr("mode %s  families %d  input_sha256 %s  refused %d  seconds %s" % (o["mode"], len(o["families"]), o["input_sha256"][:16],
                                                                        o["refused_rows"], o["seconds"]))
    pr("settings", json.dumps(o["settings"]))
    pr("\nfable-b0 (conservative, refit on loaded universe): point TP/n  '!'FP  oFP  abst  famA")
    for p in POINTS:
        s = pooled(o["fable_b0"]["outer"][p])
        pr("  %-9s %3d/%3d  %3d  %3d  %3d  %d" % (p, s["tp"], s["n"], s["fpb"], s["fpo"], s["abst"], s["famA"]))
    pr("\nSEL-B: eps  TP/n  '!'FP  oFP  abst(folds)  famA  | bound check: emitted folds, folds flagged (P(X>=fg|ng,eps)<0.05), pooled test fg/ng")
    for eps in o["settings"]["eps"]:
        per = selb_per_family(o["selb"], eps)
        s = pooled(per)
        em = sum(r["emitted"] for r in per.values())
        bv = sum(r["bound_viol"] for r in per.values())
        fg = sum(r["fg"] for r in per.values())
        ng = sum(r["ng_test"] for r in per.values())
        pr("  %-6s %3d/%3d  %3d  %3d  %3d  %d  | %d  %d  %d/%d" % (eps, s["tp"], s["n"], s["fpb"], s["fpo"], s["abst"], s["famA"], em, bv, fg, ng))
    pr("\nper family: fable-b0 strict / balanced | SEL-B per eps (TP/!FP/oFP [abst])")
    for t in o["families"]:
        fb = o["fable_b0"]["outer"]
        cells = ["%d/%d/%d" % (fb[p][t]["tp"], fb[p][t]["fpb"], fb[p][t]["fpo"]) for p in ("strict", "balanced")]
        sb = []
        for eps in o["settings"]["eps"]:
            r = selb_per_family([f for f in o["selb"] if f["tok"] == t], eps)[t]
            sb.append("%d/%d/%d[%d]" % (r["tp"], r["fpb"], r["fpo"], r["abst"]))
        n = fb["strict"][t]["n"]
        pr("  %s n=%3d  %s | %s" % (t, n, "  ".join(cells), "  ".join(sb)))


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("mode", choices=("design", "final"))
    ap.add_argument("--final-pass", help="sha256 of RULE.md: the one SEL-FINAL pass")
    ap.add_argument("--rule", help="path of RULE.md (its sha256 must equal --final-pass)")
    ap.add_argument("--control", action="store_true", help="design mode: shuffled-label control (nested.PERMUTE_SEED)")
    ap.add_argument("--no-sha-check", action="store_true", help="tests only (synthetic traffic)")
    ap.add_argument("--traffic", required=True)
    ap.add_argument("--out", required=True)
    ap.add_argument("--eps", type=float, nargs="+", default=[0.01, 0.015, 0.02, 0.03, 0.05])
    ap.add_argument("--J", type=int, default=5)
    ap.add_argument("--delta", type=float, default=0.05)
    ap.add_argument("--seq", choices=("tau", "xfam", "base"), default="tau")
    ap.add_argument("--procs", type=int, default=4)
    a = ap.parse_args()
    if a.mode == "final":
        if not a.final_pass or not a.rule:
            raise SystemExit("final mode needs --final-pass <RULE.md sha256> and --rule <RULE.md>")
        final(a)
    else:
        if a.final_pass:
            raise SystemExit("--final-pass is only for final mode")
        design(a)


if __name__ == "__main__":
    main()
