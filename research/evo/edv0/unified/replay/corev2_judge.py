"""CORE_V2_COMPARE section 2 judge for one flag's proxy look: "A + flag" against "A", ADAPTER-ABLATED proxy scores from corev2_look.py.
Reads only the look's json files (never the test). No score is computed here that the look did not write.

    python3 -B corev2_judge.py LOOK_DIR BASE_ARM FLAG_ARM [--flag F4|F2|F1|F3|F3b] [--half-budget-dir DIR]

Per format (mean over the builds present; the rule expects 3):
  above / below = mean ablated difference (flag minus base) of at least +0.05 / at most -0.05, in the same direction (difference of at least
  0.05 that way) in at least 2 of the 3 builds; anything else is a tie.
  false-accept change = mean over builds of the flag arm's proxy false-accept rate minus the base arm's.
Bar, every flag: above on at least 2 of 8, below on 0 of 8, and no format's false-accept rate up by more than 0.02.
Alternatives (each also needs below on 0 and the false-accept condition):
  F4, F3b: false-accept rate down by at least 0.02 on at least 2 of 8.
  F2: the flag arm run at 10,000 questions (--half-budget-dir, its own look directory with the same arm name) reaches the base arm's
      20,000-question ablated score on at least 4 of 8 (mean over builds, flag at 10k >= base at 20k).
Tie rule: short of the bar and of its alternative = NOT ADOPTED. Prints the fenced count and share per arm, format and build, flags
"fence-affected" (any arm above 0.5% of its questions), the running look count is the caller's (one judge call = one look), and every crash."""
import argparse
import glob
import json
import os

DEV = ("png", "gif", "bmp", "gzip", "wav", "jpeg", "lz4", "bplist")
STEP, FA_UP, FA_DOWN = 0.05, 0.02, 0.02


def load(d, arm):
    out = {}
    for p in glob.glob(os.path.join(d, arm, "*.json")):
        r = json.load(open(p)); out[(r["format"], r["build"])] = r
    return out


def m(r):
    return r["menus"]["ablated"]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("look"); ap.add_argument("base"); ap.add_argument("flag_arm"); ap.add_argument("--flag", default="")
    ap.add_argument("--half-budget-dir")
    a = ap.parse_args()
    A, F = load(a.look, a.base), load(a.look, a.flag_arm)
    for R in (A, F):
        if any("balanced" not in m(r) for r in R.values()):
            raise SystemExit("a smoke directory (nothing scored) is not a look")
    H = load(a.half_budget_dir, a.flag_arm) if a.half_budget_dir else {}
    above = below = fa_up = fa_down = reach = crashes = 0; affected = []
    print("%-7s %-24s %-10s %-9s %s" % ("format", "ablated diff per build", "mean", "verdict", "FA change"))
    for f in DEV:
        bs = sorted(b for (g, b) in A if g == f and (g, b) in F)
        if not bs:
            print("%-7s missing" % f); continue
        d = [m(F[(f, b)])["balanced"] - m(A[(f, b)])["balanced"] for b in bs]
        mean = sum(d) / len(d)
        up, dn = sum(x >= STEP for x in d), sum(x <= -STEP for x in d)
        v = "above" if mean >= STEP and up >= 2 else "below" if mean <= -STEP and dn >= 2 else "tie"
        above += v == "above"; below += v == "below"
        fa = sum(m(F[(f, b)])["false_accept"] - m(A[(f, b)])["false_accept"] for b in bs) / len(bs)
        fa_up += fa > FA_UP; fa_down += fa <= -FA_DOWN
        if H:
            hb = [b for b in bs if (f, b) in H]
            if hb and sum(m(H[(f, b)])["balanced"] for b in hb) / len(hb) >= sum(m(A[(f, b)])["balanced"] for b in hb) / len(hb):
                reach += 1
        print("%-7s %-24s %+.3f    %-9s %+.3f" % (f, " ".join("%+.3f" % x for x in d), mean, v, fa))
        for name, R in ((a.base, A), (a.flag_arm, F)):
            for b in bs:
                for menu, x in R[(f, b)]["menus"].items():
                    if x.get("fenced_share", 0) > 0.005:
                        affected.append((f, name, b, menu, x["fenced"], x["fenced_share"]))
                    if "crash" in x:
                        crashes += 1
                        print("   CRASH %s %s build %d %s: %s" % (name, f, b, menu, x["crash"][:120]))
                    if x.get("fenced_in_confirm"):
                        print("   fenced in confirmation: %s %s build %d %s: %d" % (name, f, b, menu, x["fenced_in_confirm"]))
    fa_ok = fa_up == 0
    bar = above >= 2 and below == 0 and fa_ok
    alt = None
    if a.flag in ("F4", "F3b"):
        alt = fa_down >= 2 and below == 0 and fa_ok
    elif a.flag == "F2" and H:
        alt = reach >= 4 and below == 0 and fa_ok
    print("above on %d of 8, below on %d of 8; false-accept up by more than 0.02 on %d; down by at least 0.02 on %d%s" % (
        above, below, fa_up, fa_down, ("; F2 reaches the base's 20k score at 10k on %d of 8" % reach) if H else ""))
    print("fence-affected (an arm above 0.5%% of its questions): %s" % (sorted({x[0] for x in affected}) or "none"))
    for x in affected:
        print("   %s %s build %d %s: fenced %d (%.2f%%)" % (x[0], x[1], x[2], x[3], x[4], 100 * x[5]))
    print("VERDICT %s: %s" % (a.flag or a.flag_arm, "ADOPTED (bar)" if bar else "ADOPTED (alternative)" if alt else "NOT ADOPTED"),
          "- a dev adoption, not shown" if bar or alt else "", "(crashed runs, scored as accepts everything: %d)" % crashes)


if __name__ == "__main__":
    main()
