#!/usr/bin/env python3
"""Markdown tables from the JSON that run.py writes (`python3 run.py --traffic <path> --out result.json`).

    python3 report_md.py result.json [--points tight,strict,mid,wide,balanced,loose]

Prints, per menu: the headline table (every operating point next to the earlier results and the controls), the picked
configurations, the per-family table and the data-efficiency curve. Opaque family tokens only; every rate has its n and its
number of groups beside it. Works on an --inner-only JSON too (then only the picks and the predicted numbers are printed).
"""
import argparse
import json
import sys

# Published earlier development results on the same 22 families (as published; n = 266 positives).
PRIORS = (("COVERAGE-1 stack C (earlier result, as published)", 171, 163, 46), ("ASTRA-Q1 (earlier result, as published)", 60, 23, 1))
KEYS = ("tp", "n", "fpb", "nb", "fpo", "no", "units", "abst")


def pooled(per):
    s = {k: 0 for k in KEYS}
    s["fam"] = 0
    for r in per.values():
        for k in KEYS:
            s[k] += r[k]
        s["fam"] += bool(r["n"] and r["tp"] >= 0.9 * r["n"] and r["fpb"] == 0 and r["fpo"] == 0)
    return s


def budget_of(res, point):
    bud = {b[0]: b[1:] for b in res["budgets"]}
    return bud[point.rstrip("*")]


def picks_line(res, point, top=3):
    cnt = {}
    for cfg in res["picks"][point].values():
        cnt[tuple(cfg)] = cnt.get(tuple(cfg), 0) + 1
    items = sorted(cnt.items(), key=lambda kv: (-kv[1], kv[0]))
    s = "; ".join("%s, cover %d, tau %g, gate %d (x%d)" % (c + (k,)) for c, k in items[:top])
    return s + ("; ..." if len(items) > top else "")


def headline(res, ctl, out):
    has_outer = "outer" in res
    n = sum(res["n_pos"].values())
    w = out.write
    if has_outer:
        w("| operating point | inner budget ('!' FP / other FP) | TP / n (groups) | recall | '!' FP / '!' row evaluations | other FP / "
          "evaluations | families at recall >= 0.90 with 0 FP | predicted TP / '!' FP / other FP |\n|---|---|---|---|---|---|---|---|\n")
    else:
        w("| operating point | inner budget ('!' FP / other FP) | predicted TP (n = %d) / '!' FP / other FP |\n|---|---|---|\n" % n)
    for p in res["points"]:
        mb, mo = budget_of(res, p)
        pr = res["predicted"][p]
        if not has_outer:
            w("| %s | %d / %d | %.1f / %.1f / %.1f |\n" % (p, mb, mo, pr[0], pr[1], pr[2]))
            continue
        s = pooled(res["outer"][p])
        w("| %s | %d / %d | %d / %d (%d) | %.3f | %d / %d | %d / %d | %d of %d | %.1f / %.1f / %.1f |\n" % (
            p, mb, mo, s["tp"], s["n"], s["units"], s["tp"] / max(1, s["n"]), s["fpb"], s["nb"], s["fpo"], s["no"], s["fam"],
            len(res["outer"][p]), pr[0], pr[1], pr[2]))
    if has_outer:
        for name, tp, fb, fo in PRIORS:
            w("| %s | | %d / %d | %.3f | %d | %d | | |\n" % (name, tp, n, tp / n, fb, fo))
        m = pooled(res["memorise"])
        w("| control: memorise-exact (zero by construction: identical payloads share a group) | | %d / %d (%d) | %.3f | %d / %d | %d / %d | %d of %d | |\n" % (
            m["tp"], m["n"], m["units"], m["tp"] / max(1, m["n"]), m["fpb"], m["nb"], m["fpo"], m["no"], m["fam"], len(res["memorise"])))
        if ctl is not None:
            for p in ctl["points"]:
                c = pooled(ctl["outer"][p])
                w("| control: shuffled labels, %s | | %d / %d (%d) | %.3f | %d / %d | %d / %d | %d of %d | |\n" % (
                    p, c["tp"], c["n"], c["units"], c["tp"] / max(1, c["n"]), c["fpb"], c["nb"], c["fpo"], c["no"], c["fam"],
                    len(ctl["outer"][p])))


def per_family(res, points, out):
    has_outer = "outer" in res
    w = out.write
    w("| token | n | groups | " + " | ".join(points) + " |\n|---|---|---|" + "---|" * len(points) + "\n")
    tot = {p: [0, 0, 0] for p in points}
    for fo in res["families"]:
        cells = []
        units = None
        for p in points:
            if has_outer:
                r = res["outer"][p][fo]
                units = r["units"]
                v = (r["tp"], r["fpb"], r["fpo"])
                cells.append("%d / %d / %d" % v)
            else:
                v = tuple(res["predicted_per"][p][fo])
                cells.append("%.1f / %.1f / %.1f" % v)
            for j in range(3):
                tot[p][j] += v[j]
        w("| %s | %d | %s | %s |\n" % (fo, res["n_pos"][fo], "" if units is None else units, " | ".join(cells)))
    fmt = "%d / %d / %d" if has_outer else "%.1f / %.1f / %.1f"
    w("| pooled | %d | | %s |\n" % (sum(res["n_pos"].values()), " | ".join(fmt % tuple(tot[p]) for p in points)))


def curve(res, points, out):
    w = out.write
    sizes = sorted(next(iter(res["curve"].values())), key=int)
    w("| operating point | " + " | ".join("%s groups" % g for g in sizes) + " | all groups |\n|---|" + "---|" * (len(sizes) + 1) + "\n")
    for p in points:
        cells = []
        for g in sizes:
            s = pooled(res["curve"][p][g])
            cells.append("%d / %d (%d) ; %d ; %d" % (s["tp"], s["n"], s["units"], s["fpb"], s["fpo"]))
        s = pooled(res["outer"][p])
        cells.append("%d / %d (%d) ; %d ; %d" % (s["tp"], s["n"], s["units"], s["fpb"], s["fpo"]))
        w("| %s | %s |\n" % (p, " | ".join(cells)))


def clean(res, points, out):
    w = out.write
    w("| operating point | registered: TP / n (groups) ; '!' FP ; other FP | fold-clean prior: TP / n (groups) ; '!' FP ; other FP | "
      "families at recall >= 0.90 with 0 FP (registered ; fold-clean) |\n|---|---|---|---|\n")
    for p in points:
        s, c = pooled(res["outer"][p]), pooled(res["outer_clean"][p])
        w("| %s | %d / %d (%d) ; %d ; %d | %d / %d (%d) ; %d ; %d | %d ; %d |\n" % (
            p, s["tp"], s["n"], s["units"], s["fpb"], s["fpo"], c["tp"], c["n"], c["units"], c["fpb"], c["fpo"], s["fam"], c["fam"]))


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("json")
    ap.add_argument("--points", default=None, help="comma-separated points for the per-family table (default: the unstarred ones)")
    a = ap.parse_args(argv)
    with open(a.json) as f:
        dump = json.load(f)
    out = sys.stdout
    for menu in dump:
        res, ctl = dump[menu]["result"], dump[menu].get("shuffled")
        has_outer = "outer" in res
        out.write("\n## Menu: %s (engines: %s; late engines: %s)\n\n" % (menu, ", ".join(res["engines"]), ", ".join(res.get("late_engines", []))))
        out.write("### Headline%s\n\n" % ("" if has_outer else " (INNER ONLY: predicted numbers, no outer pass)"))
        headline(res, ctl, out)
        out.write("\n### Picked configurations (22 outer splits)\n\n| operating point | configurations |\n|---|---|\n")
        for p in res["points"]:
            out.write("| %s | %s |\n" % (p, picks_line(res, p)))
        points = a.points.split(",") if a.points else [p for p in res["points"] if not p.endswith("*")]
        out.write("\n### Per family: %s TP / '!' FP / other FP\n\n" % ("outer" if has_outer else "predicted"))
        per_family(res, points, out)
        if has_outer and res.get("outer_clean"):
            out.write("\n### Sensitivity: the same picked configurations with the cross-family prior fitted on the training folds "
                      "only (fold-clean)\n\n")
            clean(res, res["points"], out)
        if has_outer and res.get("curve"):
            out.write("\n### Data-efficiency curve: TP / n (groups of the family in the data) ; '!' FP ; other FP, with the training "
                      "groups per family capped\n\n")
            curve(res, res["points"], out)
    return 0


if __name__ == "__main__":
    sys.exit(main())
