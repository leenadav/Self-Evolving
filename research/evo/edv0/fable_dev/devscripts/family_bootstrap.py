"""Post-hoc reading of the registered outer numbers (written after the outer pass; nothing is selected with it).

How much do the pooled numbers depend on which families are in the set?  The 22 families of result.json are resampled
with replacement; for every resample the pooled recall (sum of TP / sum of n) and the pooled "!" false positives are
recomputed.  Prints the registered value, a 95% percentile interval, and the value without the family that contributes
the most true positives.  Reads counts only: no traffic, no label.

It also prints the registered numbers split by the number of groups a family has (more than 8 groups / at most 8).

    python3 devscripts/family_bootstrap.py result.json
"""
import json, random, sys

SEED, B = 20261219, 20000


def main():
    D = json.load(open(sys.argv[1]))
    for menu in D:
        res = D[menu]["result"]
        for series in ("outer", "outer_clean"):
            for p in ("tight", "strict", "mid", "wide", "balanced", "loose"):
                per = [res[series][p][f] for f in sorted(res[series][p])]
                rng = random.Random(SEED)
                rec, fpb = [], []
                for _ in range(B):
                    s = [per[rng.randrange(len(per))] for _ in per]
                    rec.append(sum(r["tp"] for r in s) / sum(r["n"] for r in s))
                    fpb.append(sum(r["fpb"] for r in s))
                rec.sort()
                fpb.sort()
                lo, hi = int(0.025 * B), int(0.975 * B) - 1
                tp, n, fb = sum(r["tp"] for r in per), sum(r["n"] for r in per), sum(r["fpb"] for r in per)
                top = max(per, key=lambda r: r["tp"])
                print("%-12s %-10s %-8s recall %3d / %d = %.3f [%.3f, %.3f] | \"!\" FP %2d [%d, %d] | without the largest contributor "
                      "(%d of %d): %d / %d = %.3f, \"!\" FP %d" % (
                          menu, "registered" if series == "outer" else "fold-clean", p, tp, n, tp / n, rec[lo], rec[hi], fb, fpb[lo], fpb[hi],
                          top["tp"], top["n"], tp - top["tp"], n - top["n"], (tp - top["tp"]) / (n - top["n"]), fb - top["fpb"]))

    print()
    for menu in D:
        res = D[menu]["result"]
        for p in ("tight", "strict", "mid", "wide", "balanced", "loose"):
            cells = []
            for name, big in (("more than 8 groups", True), ("at most 8 groups", False)):
                rs = [r for r in res["outer"][p].values() if (r["units"] > 8) == big]
                tp, n = sum(r["tp"] for r in rs), sum(r["n"] for r in rs)
                cells.append("%d families with %s: %3d / %3d (%3d groups) = %.3f, \"!\" FP %2d of %d (%d in a group of the family), other FP %d" % (
                    len(rs), name, tp, n, sum(r["units"] for r in rs), tp / n, sum(r["fpb"] for r in rs), sum(r["nb"] for r in rs),
                    sum(r["fpb_own"] for r in rs), sum(r["fpo"] for r in rs)))
            print("%-12s %-8s %s | %s" % (menu, p, cells[0], cells[1]))


if __name__ == "__main__":
    main()
