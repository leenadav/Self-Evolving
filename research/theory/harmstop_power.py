#!/usr/bin/env python3
"""Harm-stop theory for PREREG_E_CUM section 5 (draft). Standard library only.
  python3 -I harmstop_power.py --self-test | (no args: print tables)
Rule: after cycle j>=2, stop if the one-sided 95% lower bound (family bootstrap) of mean D over that cycle's n tasks exceeds 1 bit.
Normal model for the miss side: LB = mean - Z*sigma*sqrt(DE/n)."""
import math, random, sys
Z = 1.645
def phi(x): return 0.5*(1+math.erf(x/math.sqrt(2)))
def p_stop(mu, sigma, n=32, de=1.0, line=1.0):
    se = sigma*math.sqrt(de/n)
    return 1-phi((line+Z*se-mu)/se)
def p_detect_by(mu, sigma, looks, n=32, de=1.0):
    p = p_stop(mu, sigma, n, de)
    return 1-(1-p)**looks
def mu_needed(sigma, n=32, de=1.0, power=0.8):
    se = sigma*math.sqrt(de/n); return 1+Z*se+0.8416*se   # mean at which p_stop = 0.8
def bootstrap_lb(d, fam, rng, B=400):
    ids = sorted(set(fam)); by = {i:[x for x,f in zip(d,fam) if f==i] for i in ids}
    ms = []
    for _ in range(B):
        pick = [rng.choice(ids) for _ in ids]; v = [x for i in pick for x in by[i]]
        ms.append(sum(v)/len(v))
    ms.sort(); return ms[int(0.05*B)]
def selftest():
    rng = random.Random(1)
    # false stop is impossible when every D_t <= 1: the percentile bound cannot exceed the max of the data
    for _ in range(300):
        n = 32; fam = [i//4 for i in range(n)]
        d = [rng.choice([1.0, 1.0, 0.0, -3.0, 0.58, -0.4]) for _ in range(n)]
        assert bootstrap_lb(d, fam, rng, 100) <= 1.0 + 1e-12
    assert abs(p_stop(1.0, 1.0)-0.05) > 0  # at mu = 1 a normal model gives ~0.05, but D <= 1 caps it at 0 (see doc)
    assert p_stop(3, 1) > 0.999 and p_stop(1.2, 3) < 0.2
    print("harmstop self-test ok")
def main():
    if "--self-test" in sys.argv: selftest(); return
    print("per-look stop probability p (n = 32 per cycle): mu (bits above 0) x sigma, DE")
    for de in (1.0, 2.0):
        for sigma in (1.0, 2.0, 3.0):
            row = [f"mu={mu}: p={p_stop(mu,sigma,32,de):.2f}" for mu in (1.2, 1.5, 2.0, 3.0)]
            print(f"DE={de} sigma={sigma}: " + " | ".join(row) + f" | mu for p=0.8: {mu_needed(sigma,32,de):.2f}")
    print("detected by the m-th look (looks after cycles 2..K, K = 4, 5, 6 = 128/160/192 tasks): cumulative")
    for K in (4,5,6):
        looks = K-1
        for mu, sigma, de in ((1.5,2.0,1.0),(1.5,2.0,2.0),(2.0,2.0,2.0),(1.2,3.0,2.0)):
            print(f"K={K} looks={looks} mu={mu} sigma={sigma} DE={de}: P(stop at some look)={p_detect_by(mu,sigma,looks,32,de):.2f}")
if __name__ == "__main__": main()
