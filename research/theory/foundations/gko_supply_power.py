#!/usr/bin/env python3
"""Arithmetic behind GKO_FALLBACK_OPTIONS.md. Python 3.9, stdlib only. python3 gko_supply_power.py --self-test
(1) Predictive distribution of the number of passing / distinct-cluster sites of G-KO v3 under the visit caps, from the only count seen (8 passes in 216 tested sites)
    and, separately, from the v2 pass rate (34 of 628). Visit caps (PREREG_GKO_V3 section 2): at most 30 tested sites per kind in phase 1 (11 kinds) and 150 in phase 2.
    Distinct clusters = 29/34 of passes in v2 (T6 dedupe); family cap not modelled (it only lowers the count).
(2) Exact binomial confidence interval half-widths and one-sided power for a recall proportion at small N.
(3) Paired comparison of two systems (McNemar exact) power at small N."""
import math, random, sys

def binom_pmf(n, k, p):
    return math.comb(n, k) * p ** k * (1 - p) ** (n - k)

def binom_sf(n, k, p):          # P(X >= k)
    return sum(binom_pmf(n, i, p) for i in range(k, n + 1))

def predictive_tail(n, k, a, b, rng, draws=4000):
    s = 0.0
    for _ in range(draws):
        p = rng.betavariate(a, b); s += binom_sf(n, k, p)
    return s / draws

def clopper_pearson(k, n, alpha=0.05):
    def lo(k, n):
        if k == 0: return 0.0
        a, b = 0.0, k / n
        for _ in range(60):
            m = (a + b) / 2
            if binom_sf(n, k, m) > alpha / 2: b = m
            else: a = m
        return (a + b) / 2
    def hi(k, n):
        if k == n: return 1.0
        a, b = k / n, 1.0
        for _ in range(60):
            m = (a + b) / 2
            if 1 - binom_sf(n, k + 1, m) > alpha / 2: a = m
            else: b = m
        return (a + b) / 2
    return lo(k, n), hi(k, n)

def one_sided_power(n, p0, p1, alpha=0.05):
    """Reject H0: p <= p0 when X >= c, c the smallest count with exact size <= alpha; return (c, size, power at p1)."""
    for c in range(n + 1):
        if binom_sf(n, c, p0) <= alpha: return c, binom_sf(n, c, p0), binom_sf(n, c, p1)
    return None, None, 0.0

def mcnemar_power(n, p10, p01, alpha=0.05):
    """n gaps; discordant probabilities p10 (A right, B wrong) and p01. Exact one-sided sign test on the discordant pairs; power by enumeration over the trinomial."""
    pw = 0.0
    for d in range(n + 1):
        pd = binom_pmf(n, d, p10 + p01)
        if pd == 0: continue
        q = p10 / (p10 + p01)
        # smallest c with P(Bin(d,.5) >= c) <= alpha
        c = None
        for cc in range(d + 1):
            if sum(math.comb(d, i) for i in range(cc, d + 1)) / 2 ** d <= alpha: c = cc; break
        if c is None: continue
        pw += pd * binom_sf(d, c, q)
    return pw

def self_test():
    rng = random.Random(3)
    caps = 11 * 30 + 150
    print(f'visit caps: {caps} tested sites at most')
    for label, a, b in (('interrupted run 8/216', 9, 209), ('v2 rate 34/628', 35, 595)):
        mean = a / (a + b)
        exp_pass = caps * mean
        print(f'{label}: rate {mean:.3f}, expected passes {exp_pass:.1f}, expected distinct clusters about {0.85 * exp_pass:.1f}')
        for need in (12, 20, 30):
            kp = math.ceil(need / 0.85)
            print(f'   P(distinct clusters >= {need}) ~ P(passes >= {kp}) = {predictive_tail(caps, kp, a, b, rng):.3f}')
    print('Clopper-Pearson 95% intervals for a recall proportion:')
    for n in (8, 12, 18, 24, 30):
        k = round(0.5 * n); lo, hi = clopper_pearson(k, n); print(f'   N={n:2d}, observed {k}/{n}: [{lo:.2f}, {hi:.2f}] (half-width {(hi-lo)/2:.2f})')
    print('One-sided exact test of H0: recall <= 0.4 (size <= 0.05), power at true recall 0.6 / 0.7:')
    for n in (8, 12, 18, 24, 30):
        c, size, pw = one_sided_power(n, 0.4, 0.6); _, _, pw7 = one_sided_power(n, 0.4, 0.7)
        print(f'   N={n:2d}: reject at >= {c}/{n} (size {size:.3f}); power {pw:.2f} at 0.6, {pw7:.2f} at 0.7')
    print('Stop rule direction: P(observed recall < 0.4 | true recall 0.6), exact:')
    for n in (8, 12, 18, 24, 30):
        k = math.ceil(0.4 * n) - 1; print(f'   N={n:2d}: P(X <= {k}) = {1 - binom_sf(n, k + 1, 0.6):.3f}')
    print('Paired comparison, system A vs B, A better by 0.20 (p10=0.30, p01=0.10) and by 0.30 (p10=0.40, p01=0.10): exact sign-test power at alpha 0.05')
    for n in (12, 18, 24, 30, 60):
        print(f'   N={n:2d}: {mcnemar_power(n, .30, .10):.2f} / {mcnemar_power(n, .40, .10):.2f}')
    assert abs(binom_sf(10, 0, 0.3) - 1) < 1e-9
    print('gko_supply_power ok')

if __name__ == '__main__':
    if '--self-test' in sys.argv: self_test()
    else: print(__doc__)
