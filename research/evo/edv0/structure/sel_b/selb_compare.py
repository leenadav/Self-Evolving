#!/usr/bin/env python3
"""SEL-B vs fable-b0: the comparison fixed in RULE.md (SPLIT.md rev 2 s2 rule 8, s3), on design.json or final.json.

  python3 -I selb_compare.py <design.json | final.json>

Pairs (SEL-B eps -> fable-b0 point), fixed before the read: PRIMARY 0.015 -> wide; secondary 0.01 -> mid, 0.02 -> wide.
Route 1: SEL '!' FP <= fable '!' FP - max(5, ceil(fable '!' FP / 2)), SEL TP >= fable TP, SEL other FP <= fable other FP.
Route 2: SEL TP >= fable TP + 8 with a TP gain in >= 2 families, SEL '!' FP <= fable '!' FP, SEL other FP <= fable other FP.
Each pair is also computed without family 0fb4af4a (when present).
"""
import json
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from selb_run import POINTS, pooled, selb_per_family  # noqa: E402

PAIRS = (("0.015", "wide", "PRIMARY"), ("0.01", "mid", "secondary"), ("0.02", "wide", "secondary"))
BIG = "0fb4af4a"


def routes(s, f, sel_per, fab_per, fams):
    r1 = s["fpb"] <= f["fpb"] - max(5, math.ceil(f["fpb"] / 2)) and s["tp"] >= f["tp"] and s["fpo"] <= f["fpo"]
    gain_fams = sum(1 for t in fams if sel_per[t]["tp"] > fab_per[t]["tp"])
    r2 = s["tp"] >= f["tp"] + 8 and gain_fams >= 2 and s["fpb"] <= f["fpb"] and s["fpo"] <= f["fpo"]
    return r1, r2, gain_fams


def b_value(o, nfam):
    lim_b, lim_o = 5 * nfam / 22, nfam / 22
    best = None
    for eps in o["settings"]["eps"]:
        s = pooled(selb_per_family(o["selb"], eps))
        if s["fpb"] <= lim_b and s["fpo"] <= lim_o and (best is None or s["tp"] > best[0]):
            best = (s["tp"], "eps %s" % eps)
    fb = None
    for p in POINTS:
        s = pooled(o["fable_b0"]["outer"][p])
        if s["fpb"] <= lim_b and s["fpo"] <= lim_o and (fb is None or s["tp"] > fb[0]):
            fb = (s["tp"], p)
    return best, fb, lim_b, lim_o


def main(path):
    o = json.load(open(path))
    fams_all = o["families"]
    print("file %s  mode %s  families %d" % (os.path.basename(path), o["mode"], len(fams_all)))
    for label, fams in (("all families", fams_all), ("without %s" % BIG, [t for t in fams_all if t != BIG])):
        if label.startswith("without") and BIG not in fams_all:
            continue
        print("\n== %s (%d)" % (label, len(fams)))
        for eps, point, kind in PAIRS:
            sel_per = {t: r for t, r in selb_per_family(o["selb"], float(eps)).items() if t in fams}
            fab_per = {t: o["fable_b0"]["outer"][point][t] for t in fams}
            s, f = pooled(sel_per), pooled(fab_per)
            r1, r2, g = routes(s, f, sel_per, fab_per, fams)
            verdict = "EFFECT (route %s)" % ("1" if r1 else "2") if (r1 or r2) else "no decidable difference"
            print("  %-9s SEL-B eps %-5s %3d/%3d !FP %2d oFP %2d  vs  fable-b0 %-6s %3d/%3d !FP %2d oFP %2d | dTP %+d, families with TP gain %d -> %s"
                  % (kind, eps, s["tp"], s["n"], s["fpb"], s["fpo"], point, f["tp"], f["n"], f["fpb"], f["fpo"], s["tp"] - f["tp"], g, verdict))
    best, fb, lb, lo = b_value(o, len(fams_all))
    print("\nscaled B (s3): '!' FP <= %.2f, other FP <= %.2f -> B-value SEL-B %s, fable-b0 %s" % (lb, lo, best, fb))
    m = pooled(o["fable_b0"]["memorise"])
    print("memorise-exact: %d/%d !FP %d oFP %d" % (m["tp"], m["n"], m["fpb"], m["fpo"]))


if __name__ == "__main__":
    main(sys.argv[1])
