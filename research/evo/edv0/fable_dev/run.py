#!/usr/bin/env python3
"""One command for the whole evaluation:

    python3 run.py --traffic <path to traffic_dev.jsonl>

For each registered menu of invariant miners (nested.MENUS: the conservative menu is the primary result, the extended menu
a secondary analysis):
  1. INNER   for each of the 22 target families as outer family: score every configuration on the 21 inner families
             (the outer family's rows and units removed) and pick one configuration per operating point (nested.run:
             a base configuration at the base point nested.BASE_POINT, then only an abstention gate at the tighter
             points; a point looser than the base point is picked like the base point; the points marked * are picked
             in one stage without the late engine and without abstention, for reference).
  2. OUTER   one grouped 5-fold CV of the outer family with its picked configuration (prior fitted without it).
  3. CURVE   the same with 1, 2, 3, 5 training groups per family.
  4. CONTROLS  memorise-exact baseline; the whole procedure again on row-permuted labels (must collapse).

`--inner-only` stops after step 1 and prints the predicted numbers (used to write RULE.md before the single outer pass).
Everything printed or written is keyed by opaque family tokens; no payload bytes are written.
"""
import argparse
import json
import os
import sys
import time

import nested

# Published earlier development results on the same 22 families (prior_results in the task bundle), for side-by-side reading.
PRIORS = (("COVERAGE-1 stack C", 171, 163, 46), ("ASTRA-Q1", 60, 23, 1))


def table(title, per, out):
    s = nested.pooled(per)
    print("\n%s" % title, file=out)
    print("  token      n  units   TP  recall  '!'FP(own)  otherFP", file=out)
    for fo in sorted(per):
        r = per[fo]
        star = "*" if r["n"] and r["tp"] >= 0.9 * r["n"] and r["fpb"] == 0 and r["fpo"] == 0 else ""
        print("  %s %3d  %4d  %3d   %.2f   %3d(%3d)    %3d  %s" % (fo, r["n"], r["units"], r["tp"], r["tp"] / max(1, r["n"]),
                                                              r["fpb"], r["fpb_own"], r["fpo"], star), file=out)
    print("  POOLED  recall %d/%d (%d units)   '!' FP %d/%d row evaluations   other-family FP %d/%d   families with recall>=0.90 "
          "and 0 FP: %d/%d" % (s["tp"], s["n"], s["units"], s["fpb"], s["nb"], s["fpo"], s["no"], s["fam"], len(per)), file=out)
    return s


def report(res, ctl, out=sys.stdout, menu=""):
    summary = {}
    print("\n" + "=" * 100 + "\nMENU: %s   engines: %s" % (menu, ", ".join(res["engines"])), file=out)
    bud = {b[0]: b[1:] for b in res["budgets"]}
    for name in res["points"]:
        if name not in res.get("outer", {}):
            continue
        mb, mo = bud[name.rstrip(nested.REF)]
        s = table("OUTER leave-one-family-out, operating point '%s' (inner budget: '!' FP <= %d, other FP <= %d)" % (name, mb, mo),
                  res["outer"][name], out)
        summary[name] = s
        p = res["predicted"][name]
        print("  predicted from inner folds (computed without the outer pass): TP %.2f  '!' FP %.2f  other FP %.2f" % tuple(p), file=out)
        a = s["fam"] >= 5
        b = s["tp"] >= 120 and s["fpb"] <= 5 and s["fpo"] <= 1
        print("  breakthrough test: (A) >= 5 families with recall >= 0.90 and 0 FP: %s (%d)   (B) TP >= 120 with '!' FP <= 5 and "
              "other FP <= 1: %s" % ("MET" if a else "not met", s["fam"], "MET" if b else "not met"), file=out)
    if summary:
        print("\nSIDE BY SIDE (pooled over the 22 families; n = %d positives)" % next(iter(summary.values()))["n"], file=out)
        print("  %-28s  TP   '!'FP  otherFP" % "", file=out)
        for nm, tp, fb, fo in PRIORS:
            print("  %-28s %3d   %4d   %4d   (earlier result, as published)" % (nm, tp, fb, fo), file=out)
        m = nested.pooled(res["memorise"])
        print("  %-28s %3d   %4d   %4d   (control; zero by construction: identical payloads share a group, hence a fold)"
              % ("memorise-exact", m["tp"], m["fpb"], m["fpo"]), file=out)
        for name, s in summary.items():
            print("  %-28s %3d   %4d   %4d" % ("this work [%s]" % name, s["tp"], s["fpb"], s["fpo"]), file=out)
        if ctl is not None:
            for name in res["points"]:
                c = nested.pooled(ctl["outer"][name])
                print("  %-28s %3d   %4d   %4d   (control: row-permuted labels, n = %d)" % ("shuffled [%s]" % name, c["tp"], c["fpb"], c["fpo"], c["n"]), file=out)
    if res.get("outer_clean"):
        print("\nSENSITIVITY: FOLD-CLEAN PRIOR (same picked configurations; the cross-family prior is fitted on the training folds "
              "only, so no row of the held-out fold reaches a rule)", file=out)
        print("  point        registered TP / '!'FP / otherFP      fold-clean TP / '!'FP / otherFP   families (A)", file=out)
        for name in res["points"]:
            s, c = summary[name], nested.pooled(res["outer_clean"][name])
            print("  %-10s   %3d / %3d / %3d                      %3d / %3d / %3d                    %d" % (
                name, s["tp"], s["fpb"], s["fpo"], c["tp"], c["fpb"], c["fpo"], c["fam"]), file=out)
    if res.get("curve"):
        print("\nDATA-EFFICIENCY CURVE (training groups per family capped at g; same picked configurations)", file=out)
        print("  point      g   TP/n (units)      '!'FP  otherFP", file=out)
        for name in res["points"]:
            for g in nested.SIZES:
                s = nested.pooled(res["curve"][name][str(g)])
                print("  %-9s  %d   %3d/%d (%d)   %5d   %5d" % (name, g, s["tp"], s["n"], s["units"], s["fpb"], s["fpo"]), file=out)
            s = summary[name]
            print("  %-9s all  %3d/%d (%d)   %5d   %5d" % (name, s["tp"], s["n"], s["units"], s["fpb"], s["fpo"]), file=out)


def jsonable(res):
    return json.loads(json.dumps(res, sort_keys=True, default=str))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--traffic", required=True, help="path to traffic_dev.jsonl")
    ap.add_argument("--menu", default="both", choices=["both"] + [m[0] for m in nested.MENUS])
    ap.add_argument("--procs", type=int, default=min(4, os.cpu_count() or 1))
    ap.add_argument("--out", default=None, help="write the result JSON (opaque tokens only) to this file")
    ap.add_argument("--inner-only", action="store_true", help="stop before the outer pass")
    ap.add_argument("--no-controls", action="store_true", help="skip the shuffled-label control")
    ap.add_argument("--no-sha-check", action="store_true")
    a = ap.parse_args(argv)
    t0 = time.time()
    here = os.path.dirname(os.path.abspath(__file__))
    if not a.inner_only and not os.path.exists(os.path.join(here, "RULE.md")):
        print("RULE.md is missing. The outer pass may run only after the method and its predicted numbers are written down and "
              "committed (nested-evaluation rule); use --inner-only until then.", file=sys.stderr)
        return 2
    dump = {}
    for menu, engines, late in nested.MENUS:
        if a.menu not in ("both", menu):
            continue
        res = nested.run(a.traffic, engines, a.procs, inner_only=a.inner_only, check_sha=not a.no_sha_check, late=late,
                         outer_ok=not a.inner_only)
        ctl = None
        if a.inner_only:
            print("\nMENU %s - INNER ONLY (no outer pass was run). Picked configurations per operating point:" % menu)
            for name in res["points"]:
                cnt = {}
                for fo, cfg in res["picks"][name].items():
                    cnt[tuple(cfg)] = cnt.get(tuple(cfg), 0) + 1
                print("  %-10s predicted TP %6.2f  '!' FP %5.2f  other FP %4.2f | %s" % (
                    (name,) + tuple(res["predicted"][name]) + ("; ".join("%s cover=%d tau=%g gate=%d x%d" % (c + (k,)) for c, k in sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))),)))
        else:
            if not a.no_controls:
                print("\nshuffled-label control: the whole procedure on row-permuted labels (seed %d) ..." % nested.PERMUTE_SEED)
                ctl = nested.run(a.traffic, engines, a.procs, permute_seed=nested.PERMUTE_SEED, with_curve=False,
                                 check_sha=not a.no_sha_check, log=lambda s: None, late=late, outer_ok=True)
            report(res, ctl, menu=menu)
        dump[menu] = {"result": jsonable(res), "shuffled": None if ctl is None else jsonable(ctl)}
    if a.out:
        with open(a.out, "w") as f:
            json.dump(dump, f, indent=1, sort_keys=True)
    print("\nseconds %.0f" % (time.time() - t0))
    return 0


if __name__ == "__main__":
    sys.exit(main())
