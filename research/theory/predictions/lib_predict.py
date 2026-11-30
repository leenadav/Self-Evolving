#!/usr/bin/env python3
"""Predictive probabilities for PREREG_LIBRARY_SEALED (pools 5 and 6), before the key holder draws. Draft; stdlib only.
Demo: 13 of 68 open tasks covered (plain). Model: covered ~ Binomial(n_open, p), p ~ Beta(a, b) from the demo with a discount w on the
demo evidence (w = 1 full, 0.5 half: the operator was designed after the demo leak checks, so the demo is optimistic).
Free parameter: n_open per pool (the number of open tasks after the two-edit step), unknown until the key holder releases it.
  python3 -I lib_predict.py --self-test | tables"""
import math, sys
K, M = 13, 68
def lbeta(a, b): return math.lgamma(a)+math.lgamma(b)-math.lgamma(a+b)
def bb_pmf(k, n, a, b):
    return math.exp(math.lgamma(n+1)-math.lgamma(k+1)-math.lgamma(n-k+1)+lbeta(k+a, n-k+b)-lbeta(a, b))
def post(w): return 1+w*K, 1+w*(M-K)
def p_cover_at_least(n, frac, w):          # P(covered/n >= frac) on one pool
    a, b = post(w); kmin = math.ceil(frac*n-1e-12)
    return sum(bb_pmf(k, n, a, b) for k in range(kmin, n+1))
def p_pooled_less(n1, n2, frac, w):        # P(pooled coverage < frac): two pools share p (same generator)
    a, b = post(w); n = n1+n2; kmax = math.ceil(frac*n)-1
    return sum(bb_pmf(k, n, a, b) for k in range(0, kmax+1))
def p_floor(n1, n2, w, covered_min=8):     # P(pooled covered >= 8), the gain-clause floor (covered-both ~ covered here)
    a, b = post(w); n = n1+n2
    return sum(bb_pmf(k, n, a, b) for k in range(covered_min, n+1))
def selftest():
    a, b = post(1.0); assert abs(sum(bb_pmf(k, 50, a, b) for k in range(51))-1) < 1e-9
    assert p_cover_at_least(60, 0.08, 1.0) > p_cover_at_least(60, 0.30, 1.0)
    print("lib_predict self-test ok")
if __name__ == "__main__":
    if "--self-test" in sys.argv: selftest(); sys.exit()
    for w in (1.0, 0.5):
        a, b = post(w); print(f"\n=== demo evidence weight w={w}: Beta({a:.1f},{b:.1f}), mean p = {a/(a+b):.3f}")
        print("n_open per pool | P(each pool cov>=0.08) (both: ^2 if independent given p, shown per pool) | P(cov in [0.10,0.30]) | P(pooled cov<0.04) | P(pooled covered>=8)")
        for n in (30, 50, 68, 100):
            lo = p_cover_at_least(n, 0.10, w)-p_cover_at_least(n, 0.30+1e-9, w)
            print(f"{n:4d} | {p_cover_at_least(n,0.08,w):.2f} | {lo:.2f} | {p_pooled_less(n,n,0.04,w):.3f} | {p_floor(n,n,w):.2f}")
