#!/usr/bin/env python3
"""Budget arithmetic for M5 (companion of M5_BUDGET_THEORY.md). Standard library only.
  python3 -I m5_budget.py --self-test
  python3 -I m5_budget.py
Model. n clusters are exposed to the arm (found by the oracle or the pool). Total oracle budget Q is shared between discovery and fix verification (rev 5c).
Per cluster the arm spends d queries to expose it and c queries per candidate edit it verifies. It works on k <= n clusters, t = (Q/k - d)/c candidate edits
each (t >= 0). The true fix of a cluster sits at rank r in the arm's candidate order; the arm solves the cluster iff r <= t. Ranks are independent across
clusters with CDF F_arm. Expected clusters solved: S = k F(t), maximised over k. (A no-information arm picks its k clusters at random; an arm that knows
which clusters are easy does better, so S is a floor for a good prior and the arm's own claim only if its ranks are what F says.)"""
import math, sys


def F_uniform(N):
    return lambda t: min(1.0, max(0.0, t) / N)


def F_loguniform(N):
    return lambda t: 0.0 if t < 1 else min(1.0, math.log(t) / math.log(N))


def F_mix(w, N):
    """A fraction w of clusters have a fix with a strong prior (log-uniform), the rest uniform: a blunt model of a partial prior."""
    fu, fl = F_uniform(N), F_loguniform(N)
    return lambda t: w * fl(t) + (1 - w) * fu(t)


def solved(n, Q, d, c, F):
    """(S, k, t): the best expected number solved, over k = 1..n."""
    best = (0.0, 0, 0.0)
    for k in range(1, n + 1):
        t = (Q / float(k) - d) / c
        if t < 1:
            break
        s = k * F(math.floor(t))
        if s > best[0]:
            best = (s, k, t)
    return best


def need_delta_F(n, material=8):
    """Gain in F(t) between two arms that gives `material` clusters when both work on all n clusters."""
    return material / float(n)


def main():
    n, Q = 73, 500
    print("n = %d clusters exposed, Q = %d shared; d = 1 query to expose, c = queries per candidate edit" % (n, Q))
    for N in (100, 1000, 10000):
        for name, F in (("uniform (random edits)", F_uniform(N)), ("log-uniform (strong prior)", F_loguniform(N)), ("30% strong + 70% uniform", F_mix(0.3, N))):
            row = []
            for c in (1, 2, 4):
                s, k, t = solved(n, Q, 1, c, F)
                row.append("c=%d: S=%.1f (k=%d, t=%.1f)" % (c, s, k, t))
            print("  N=%5d %-30s %s" % (N, name, " | ".join(row)))
    print("per-cluster tries when all %d clusters are attacked: t = (Q/n - d)/c = %.1f at c=1, %.1f at c=2, %.1f at c=4" % (n, (Q / n - 1), (Q / n - 1) / 2.0, (Q / n - 1) / 4.0))
    print("a material difference of 8 clusters needs F_A0(t) - F_B0(t) >= %.2f at that t" % need_delta_F(n))
    print("pool coverage: a random draw of 500 of 652 pool pairs misses a cluster exposed by k pool pairs with probability about (1-500/652)^k:")
    for k in (1, 2, 3, 5):
        print("  k=%d: %.4f" % (k, (1 - 500 / 652.0) ** k))


def selftest():
    s, k, t = solved(73, 500, 1, 1, F_uniform(1000))
    assert s < 1.0, s                                   # random edits solve under one cluster at N = 1000
    s2, k2, t2 = solved(73, 500, 1, 1, F_loguniform(1000))
    assert s2 > 10 * s and k2 > 30, (s2, k2)
    assert solved(73, 500, 1, 4, F_loguniform(1000))[0] < s2   # costlier verification solves fewer
    assert solved(73, 5, 1, 1, F_uniform(10))[0] == 0.0 or solved(73, 5, 1, 1, F_uniform(10))[2] >= 1
    assert abs(need_delta_F(73) - 8 / 73.0) < 1e-12
    print("m5_budget self-test: ok")


if __name__ == "__main__":
    selftest() if "--self-test" in sys.argv else main()
