#!/usr/bin/env python3
"""FILETYPE-11, two reports beside the verdict, after code8/run.py has run.

  python3 beside.py --audio TAR --sample DIR --result RESULT.json --out OUT.json [--work WORK]

direct: an ordinary learner that skips our translation. It gets the sound's own numbers (20 equal parts of the spoken piece, 39 numbers each) and as many answers as the engine heard, about recordings drawn at random.
  It may keep silent below the threshold, chosen on the test, at which its names are as often right as the engine's. Its one setting (C) is the best of six on the test, in its favour. A crude baseline: no time-warp, no network.
never (with --work): what the built programs say about recordings of words that the engine never met. Every name is wrong.
"""
import argparse
import collections
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
FT = os.path.dirname(HERE)
sys.path[:0] = [FT, os.path.join(FT, "code"), os.path.join(FT, "code3"), HERE]
import sources  # noqa: E402

draw = sources.load("ft11_draw", os.path.join(HERE, "draw.py"))
PARTS, ANSWERS, BUILDS = 20, 800, 3


def matched(ranked, precision):
    """ranked: right or wrong, surest first. (right names, names) for the longest start whose share of right ones is at least precision."""
    best, ok = (0, 0), 0
    for n, r in enumerate(ranked, 1):
        ok += r
        if ok >= precision * n:
            best = (ok, n)
    return best


def direct(a, share):
    import numpy as np
    from sklearn.linear_model import LogisticRegression
    with open(os.path.join(a.sample, "rows.json")) as f:
        R = json.load(f)
    with open(os.path.join(a.sample, "source.json")) as f:
        S = [(y, n) for y, n in json.load(f)]
    kept = {r["y"] for r in R}
    S = [s for s in S if s[0] in kept]                                    # rows.json has the same order without the never-met words
    assert [y for y, _ in S] == [r["y"] for r in R]
    sound, signs = draw.read(a.audio, kept), draw.Signs()

    def numbers(x):
        F = signs.shape(x)
        at = np.linspace(0, len(F) - 1, PARTS)
        return np.stack([np.interp(at, np.arange(len(F)), F[:, k]) for k in range(F.shape[1])], 1).ravel()
    X = np.stack([numbers(sound[y][n]) for y, n in S])
    y, test = np.array([r["y"] for r in R]), np.array([r["half"] == "test" for r in R])
    X = (X - X[~test].mean(0)) / X[~test].std(0)
    out = []
    for b in range(1, BUILDS + 1):
        I = random.Random("direct%d" % b).sample(np.flatnonzero(~test).tolist(), ANSWERS)
        best = None
        for C in (.0001, .001, .01, .1, 1, 10):
            m = LogisticRegression(C=C, max_iter=500).fit(X[I], y[I])
            p = m.predict_proba(X[test])
            ok = m.classes_[p.argmax(1)] == y[test]
            r = {"C": C, "right without silence": int(ok.sum()), "at the engine's precision (right, named)": matched(ok[np.argsort(-p.max(1))].tolist(), share[b - 1])}
            best = max(best or r, r, key=lambda r: (r["at the engine's precision (right, named)"][0], r["right without silence"]))
        out.append(best)
    return {"test": int(test.sum()), "builds": out}


def never(a):
    eight = sources.load("ft8_run", os.path.join(FT, "code8", "run.py"))
    with open(os.path.join(a.sample, "never.json")) as f:
        R = json.load(f)
    paths, res = [os.path.join(a.sample, "never", r["id"] + ".bin") for r in R], {"recordings": len(R)}
    for b in range(1, BUILDS + 1):
        said = [next((m[13:] for m in c if m.startswith("text/x-found-")), None) for c in eight.host.ask(os.path.join(a.work, "build%d" % b), paths)]
        n = collections.Counter("%s as %s" % (r["y"], s) for r, s in zip(R, said) if s)
        res["build %d" % b] = {"named": sum(n.values()), "most": n.most_common(8)}
    return res


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    for k in ("--audio", "--sample", "--result", "--out"):
        ap.add_argument(k, required=True)
    ap.add_argument("--work")
    a = ap.parse_args()
    if os.path.exists(a.out):
        raise SystemExit("%s exists" % a.out)
    with open(a.result) as f:
        E = json.load(f)["engine"]
    last = [E[b][max(E[b], key=int)] for b in sorted(E)]
    share = [x["right"] / max(1, x["named"]) for x in last]
    res = {"engine's share of right names": share, "direct": direct(a, share)}
    if a.work:
        res["never"] = never(a)
    with open(a.out, "w") as f:
        json.dump(res, f, indent=1)
    print(json.dumps(res))


if __name__ == "__main__":
    main()
