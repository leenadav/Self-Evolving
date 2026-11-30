#!/usr/bin/env python3
"""Analysis for relation experiment 3 as pre-registered (PREREG_RELATION_EXPERIMENT3.md). Standard library only.
  analyse3.py results/rows3.json > results/analysis3.txt | analyse3.py --self-test"""
import json, math, random, statistics as st, sys

BOOT, SEED = 10000, 20261129
ARMS = ("A", "B", "D", "P", "BS")
BUDGET = 600000
INVOCAB = ("K5", "K6", "K7", "K8")


def cov(row, arm, budget):
    xs = row["arms"][arm]
    return sum(1.0 for x in xs if x["accepted"] and x["total_evals"] <= budget) / len(xs)


def ci(d):
    rng = random.Random(SEED); n = len(d)
    ms = sorted(sum(d[rng.randrange(n)] for _ in range(n)) / n for _ in range(BOOT))
    return ms[int(0.025 * BOOT)], ms[int(0.975 * BOOT)]


def paired(rows, a, b, budget):
    d = [cov(r, a, budget) - cov(r, b, budget) for r in rows]
    m = sum(d) / len(d); lo, hi = ci(d)
    return m, lo, hi


def block(rows, label, budget):
    out = ["## %s, budget %d message evaluations (%d tasks)" % (label, budget, len(rows))]
    for arm in ARMS:
        c = st.mean(cov(r, arm, budget) for r in rows)
        ev = [x["total_evals"] for r in rows for x in r["arms"][arm] if x["accepted"]]
        h = st.mean(x["harm"] for r in rows for x in r["arms"][arm])
        out.append("%s: coverage %.3f, median evals to accept (accepted runs) %s, mean harm %.5f" % (arm, c, "%.0f" % st.median(ev) if ev else "n/a", h))
    res = {}
    for a, b in (("D", "A"), ("D", "P"), ("B", "A"), ("BS", "A"), ("BS", "D")):
        m, lo, hi = paired(rows, a, b, budget); res[a + b] = (m, lo, hi)
        out.append("paired coverage %s - %s = %.3f, 95%% CI [%.3f, %.3f]" % (a, b, m, lo, hi))
    return "\n".join(out), res


def verdict(rows, budget=BUDGET):
    inv = [r for r in rows if r["kind"] in INVOCAB]
    txt, res = block(inv, "PRIMARY in-vocabulary kinds K5-K8", budget)
    room = res["BSA"][0] >= 0.30 and res["BSA"][1] > 0
    da, dp = res["DA"], res["DP"]
    if not room:
        v = "ROOM NOT ESTABLISHED"
    elif da[0] >= 0.30 and da[1] > 0 and dp[1] > 0:
        v = "SEARCH ADMITS THE NEW TYPE AND IT HELPS"
    elif da[2] < 0:
        v = "SEARCH HURTS"
    else:
        v = "NOT SUPPORTED"
    return txt, v


def main(path):
    doc = json.load(open(path)); rows = doc["rows"]
    txt, v = verdict(rows)
    print(txt); print("\nprimary verdict: " + v)
    for k in ("K5", "K6", "K7", "K8", "K9"):
        rk = [r for r in rows if r["kind"] == k]
        print("\n" + block(rk, "kind %s (descriptive)" % k, BUDGET)[0])
        print("discovered an expression in %d of %d tasks; placebo search found something in %d" % (sum(1 for r in rk if r["n_discovered"] > 0), len(rk), sum(1 for r in rk if r["placebo_n"] > 0)))
    for mult in (4, 16):
        print("\n" + block([r for r in rows if r["kind"] in INVOCAB], "sensitivity K5-K8", BUDGET * mult)[0])


def self_test():
    def row(kind, a, d, p, bs):
        mk = lambda ev: [{"accepted": ev is not None, "total_evals": ev, "harm": 0.0}] * 2
        return {"kind": kind, "arms": {"A": mk(a), "B": mk(a), "D": mk(d), "P": mk(p), "BS": mk(bs)}}
    rows = [row("K5", 5000000, 10000, 5000000, 5000) for _ in range(20)]
    assert verdict(rows)[1] == "SEARCH ADMITS THE NEW TYPE AND IT HELPS"
    rows = [row("K5", 5000000, 5000000, 5000000, 5000) for _ in range(20)]
    assert verdict(rows)[1] == "NOT SUPPORTED"
    rows = [row("K5", 5000, 5000, 5000, 5000) for _ in range(20)]
    assert verdict(rows)[1] == "ROOM NOT ESTABLISHED"
    print("self-test ok")


if __name__ == "__main__":
    self_test() if sys.argv[1:] == ["--self-test"] else main(sys.argv[1])
