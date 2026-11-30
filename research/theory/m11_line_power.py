#!/usr/bin/env python3
"""M11 per-layer line (PREREG_E_CUM pilot rule): point estimate of mean D <= +0.1 under each shift condition. Draft; stdlib only.
Normal model: Dhat ~ N(mu, se^2), se = sigma*sqrt(DE/n).  --self-test | (tables)"""
import math, sys
def phi(x): return 0.5*(1+math.erf(x/math.sqrt(2)))
def p_fail_point(mu, sigma, n, de, line=0.1):      # registered rule: fail if Dhat > line
    se = sigma*math.sqrt(de/n); return 1-phi((line-mu)/se)
def p_flag_lb(mu, sigma, n, de, line=0.1):          # alternative: fail only if 95% lower bound > line
    se = sigma*math.sqrt(de/n); return 1-phi((line+1.645*se-mu)/se)
def n_for(mu, sigma, de, line=0.1, power=0.8):      # tasks for the LB rule to flag mu with given power
    return math.ceil((1.645+0.8416)**2*sigma**2*de/(mu-line)**2)
def selftest():
    assert abs(p_fail_point(0.1,1,32,1)-0.5) < 1e-9
    assert p_flag_lb(0.1,1,32,1) < 0.051 and p_flag_lb(0.1,1,32,1) > 0.049
    assert n_for(0.5,2,2) > 250
    print("m11_line_power self-test ok")
if __name__ == "__main__":
    if "--self-test" in sys.argv: selftest(); sys.exit()
    print("registered point rule: P(fail) for true mean D = mu; n = tasks in the late cycles")
    for sigma, de in ((1,1),(2,1),(2,2)):
        for n in (32,64,96,128):
            print(f"sigma={sigma} DE={de} n={n:3d} se={sigma*math.sqrt(de/n):.2f} | "+" | ".join(f"mu={mu:+.1f}: {p_fail_point(mu,sigma,n,de):.2f}" for mu in (-0.5,0.0,0.1,0.3,0.5,1.0)))
    print("alternative (fail only if 95% LB > 0.1): P(flag)")
    for sigma, de in ((1,1),(2,1),(2,2)):
        for n in (32,64,96,128):
            print(f"sigma={sigma} DE={de} n={n:3d} | "+" | ".join(f"mu={mu:+.1f}: {p_flag_lb(mu,sigma,n,de):.2f}" for mu in (0.0,0.1,0.3,0.5,1.0)))
    print("tasks needed for 80% power under the LB rule: " + "; ".join(f"mu={mu} sigma={s} DE={de}: {n_for(mu,s,de)}" for mu in (0.5,1.0) for s,de in ((1,1),(2,1),(2,2))))
