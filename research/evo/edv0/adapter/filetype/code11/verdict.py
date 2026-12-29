#!/usr/bin/env python3
"""FILETYPE-11: the verdict of RULE.md, read off result.json (code8/run.py) and beside.json (beside.py).  python3 verdict.py result.json beside.json"""
import json
import sys

RIGHT, RELIABLE, FOUND = 0.6, 0.9, 10
WRITTEN = "This rule's own bars were written after two rehearsals on 17 other words by the same speakers"


def span(v):
    v = [round(100 * x) for x in v]
    return "%d%%" % v[0] if min(v) == max(v) else "%d%% to %d%%" % (min(v), max(v))


def verdict(E, N):
    B = sorted(E["engine"])
    last, early = [E["engine"][b]["8"] for b in B], [E["engine"][b]["2"] for b in B]
    wrong = [1 - x["right"] / max(1, x["named"]) for x in last]
    was = [1 - x["right"] / max(1, x["named"]) for x in early]
    C = E["corrected (wrong early, right now, no name now, right names spoilt, share wrong early, now)"]
    gone = {k: [(c[1] + c[2], c[3], c[0]) for c in C[k]] for k in ("engine", "ordinary")}
    miss = ["no clear growth " + k for k, v in sorted(E["growth ci90"].items()) if v[0] <= 0]
    miss += ["%d early mistakes gone, %d right names spoilt" % g[:2] for g in gone["engine"] if g[0] <= g[1]]
    miss += ["early mistakes gone do not clearly outnumber right names spoilt"] if E["net ci90"][0] <= 0 else []
    miss += ["the share of wrong names did not fall in build %s" % b for b, w, v in zip(B, wrong, was) if w >= v]
    miss += ["only %d of %d recordings get their right name" % (x["right"], E["test files"]) for x in last if x["right"] < RIGHT * E["test files"]]
    miss += ["worse than ordinary methods"] if "WORSE THAN ORDINARY METHODS" in E["outcome"] else []
    more = all(e[0] - e[1] > o[0] - o[1] for e, o in zip(gone["engine"], gone["ordinary"]))
    good = all(w <= 1 - RELIABLE for w in wrong) and min(len(x["good"]) for x in last) >= FOUND
    head = "DOES NOT LEARN WELL ENOUGH FROM SOUND" if miss else "LEARNS FROM SOUND AND GETS BETTER WITH ANSWERS, " + (
        "CORRECTING ITSELF MORE THAN AN ORDINARY LEARNER" if more else "AS ANY LEARNER DOES")
    head += ", RELIABLY" if good else ", BUT NOT RELIABLY: %s OF ITS NAMES ARE WRONG" % span(wrong)
    out = ["FILETYPE-8's verdict: " + E["outcome"].split(". From no kind")[0], WRITTEN, head + " (dev, not counted)"]
    out += ["Misses: " + "; ".join(miss)] if miss else []
    out.append("Early mistakes gone, right names spoilt, of so many early mistakes: engine %s; ordinary learner %s" % tuple(", ".join("%d, %d of %d" % g for g in gone[k]) for k in ("engine", "ordinary")))
    if "never" in N:
        n = N["never"]
        out.append("It names %s of the recordings of words it never met, wrongly" % span([n["build %s" % b]["named"] / n["recordings"] for b in B]))
    return ". ".join(out) + "."


if __name__ == "__main__":
    print(verdict(*(json.load(open(p)) for p in sys.argv[1:3])))
