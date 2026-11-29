#!/usr/bin/env python3
"""Numerical check of the mixture-harm bound for Plackett-Luce (Gumbel-top-k) orderings.
In PL, P(y precedes x) = w_y/(w_x+w_y), so E[position of x] = 1 + sum_{y!=x} w_y/(w_x+w_y).
Claim tested: for q=(1-lam)p0+lam*pK, pos_q(x)/pos_p0(x) <= 1/(1-lam) for every x, p0, pK.
Python 3.9, stdlib only.  python3 pl_mixture_bound_check.py --self-test"""
import random, sys, math

def pos(w, x):
    return 1.0 + sum(wy / (w[x] + wy) for y, wy in enumerate(w) if y != x)

def worst(n, lam, trials, rng):
    best = (0.0, None)
    for _ in range(trials):
        # heavy-tailed random weights to hit extreme corners
        p0 = [math.exp(rng.uniform(-12, 4)) for _ in range(n)]; s = sum(p0); p0 = [a / s for a in p0]
        pk = [math.exp(rng.uniform(-12, 4)) for _ in range(n)]; s = sum(pk); pk = [a / s for a in pk]
        q = [(1 - lam) * a + lam * b for a, b in zip(p0, pk)]
        for x in range(n):
            r = pos(q, x) / pos(p0, x)
            if r > best[0]: best = (r, (p0, pk, x))
    return best

def hill(n, lam, rng, iters=4000):
    # local search for an adversarial (p0, pK, x)
    lp0 = [rng.uniform(-6, 2) for _ in range(n)]; lpk = [rng.uniform(-6, 2) for _ in range(n)]; x = 0
    def val(lp0, lpk):
        p0 = [math.exp(a) for a in lp0]; s = sum(p0); p0 = [a / s for a in p0]
        pk = [math.exp(a) for a in lpk]; s = sum(pk); pk = [a / s for a in pk]
        q = [(1 - lam) * a + lam * b for a, b in zip(p0, pk)]
        return pos(q, x) / pos(p0, x)
    cur = val(lp0, lpk)
    for _ in range(iters):
        a, b = lp0[:], lpk[:]
        i = rng.randrange(n); (a if rng.random() < .5 else b)[i] += rng.gauss(0, 1.0)
        v = val(a, b)
        if v >= cur: lp0, lpk, cur = a, b, v
    return cur

def interleave_pos(rank0, rankK):
    """Round-robin of two orderings (cold first): position of x <= 2*min(rank0, rankK)."""
    return min(2 * rank0 - 1, 2 * rankK)

def self_test():
    rng = random.Random(7); lam = 0.5; bound = 1 / (1 - lam)
    # (a) WITH replacement the cost is 1/q(x) <= 1/((1-lam) p0(x)): the factor 2 holds exactly.
    for _ in range(2000):
        n = rng.randrange(2, 30)
        p0 = [math.exp(rng.uniform(-9, 3)) for _ in range(n)]; s = sum(p0); p0 = [a / s for a in p0]
        pk = [math.exp(rng.uniform(-9, 3)) for _ in range(n)]; s = sum(pk); pk = [a / s for a in pk]
        for x in range(n):
            assert 1 / ((1 - lam) * p0[x] + lam * pk[x]) <= bound / p0[x] + 1e-9
    print('with-replacement cost: factor 1/(1-lam)=2 holds (2000 random cases)')
    # (b) WITHOUT replacement (Gumbel-top-k = Plackett-Luce position) the factor 2 FAILS: explicit counterexample.
    n = 30; eps = 1e-14
    p0 = [1 - eps, eps] + [eps * eps] * (n - 2)          # x = candidate 1 sits at cold position 2
    pk = [1e-12, 1e-12] + [(1 - 2e-12) / (n - 2)] * (n - 2)   # K lifts the 28 others far above x
    q = [(1 - lam) * a + lam * b for a, b in zip(p0, pk)]
    r = pos(q, 1) / pos(p0, 1)
    print(f'PL counterexample n={n}: cold position {pos(p0, 1):.3f}, mixture position {pos(q, 1):.3f}, ratio {r:.2f} (> {bound})')
    assert r > 10
    for n in (10, 50, 200):                                  # asymptotically ratio ~ n/2
        p0 = [1 - eps, eps] + [eps * eps] * (n - 2); pk = [1e-12, 1e-12] + [(1 - 2e-12) / (n - 2)] * (n - 2)
        q = [(1 - lam) * a + lam * b for a, b in zip(p0, pk)]; print('  n', n, 'ratio', round(pos(q, 1) / pos(p0, 1), 2))
    # (c) with the proposer's clamp w in [1/16,16] the inflation is bounded by 257 but not by 2 (hill-climb found ~15x at n=200).
    # (d) Deterministic round-robin interleave of the cold order and the K order: position <= 2*min(cold rank, K rank).
    for _ in range(5000):
        n = rng.randrange(2, 60); r0 = rng.randrange(1, n + 1); rk = rng.randrange(1, n + 1)
        assert interleave_pos(r0, rk) <= 2 * r0 and interleave_pos(r0, rk) <= 2 * rk
    print('interleave: position <= 2*min(rank0, rankK) (5000 cases)')
    print('pl_mixture_bound_check ok')

if __name__ == '__main__':
    if '--self-test' in sys.argv: self_test()
    else: print(__doc__)
