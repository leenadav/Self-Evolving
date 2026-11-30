#!/usr/bin/env python3
"""Power arithmetic for PREREG_M5 (section 6). Standard library only, exact.
  python3 -I m5_power.py --self-test
  python3 -I m5_power.py [--n N]   (prints the tables; N = the actual denominator, default 73)
Setting: n paired clusters (primary n = 73). Arm A fixes a cluster with probability pa, arm B with pb; the pair is correlated through
the joint probability P11 = pa*pb + rho*sqrt(pa(1-pa)pb(1-pb)). The test is the exact one-sided McNemar test: among the d discordant clusters,
x are A-only; reject H0 (A not better) when P(Binom(d, 1/2) >= x) < 0.05. Power is summed exactly over d ~ Binom(n, p10 + p01) and x | d ~ Binom(d, p10 / (p10 + p01)).
Clusters are treated as independent units; a fix that clears several clusters at once makes them positively dependent, which widens the real spread (stated in the prereg)."""
import math, sys


def tail(d, x):
    """P(Binom(d, 1/2) >= x)."""
    return sum(math.comb(d, k) for k in range(x, d + 1)) / 2.0 ** d


def crit(d, alpha=0.05):
    """Smallest x with tail(d, x) < alpha (None if even x = d is not enough)."""
    for x in range(0, d + 1):
        if tail(d, x) < alpha:
            return x
    return None


def joint(pa, pb, rho):
    p11 = pa * pb + rho * math.sqrt(pa * (1 - pa) * pb * (1 - pb))
    p11 = max(0.0, min(p11, pa, pb, pa + pb - 0.0))
    return p11


def power(n, pa, pb, rho=0.5, alpha=0.05):
    p11 = joint(pa, pb, rho)
    p10, p01 = pa - p11, pb - p11
    pd = p10 + p01
    if pd <= 0:
        return 0.0
    q = p10 / pd
    tot = 0.0
    for d in range(1, n + 1):
        wd = math.comb(n, d) * pd ** d * (1 - pd) ** (n - d)
        c = crit(d, alpha)
        if c is None:
            continue
        pw = sum(math.comb(d, x) * q ** x * (1 - q) ** (d - x) for x in range(c, d + 1))
        tot += wd * pw
    return tot


def min_diff(n, pb, rho=0.5, target=0.8):
    """Smallest true gain pa - pb (step 1/n) with power >= target, or None."""
    for k in range(1, n + 1):
        pa = pb + k / float(n)
        if pa > 1:
            return None
        if power(n, pa, pb, rho) >= target:
            return k
    return None


def main(n=73):
    print("exact one-sided McNemar, n = %d clusters, alpha 0.05" % n)
    print("clusters fixed by B -> smallest true gain in clusters with power >= 0.8 (rho 0.5 / 0.2 / 0.8)")
    for fb in (2, 5, 10, 20, 30):
        row = [min_diff(n, fb / float(n), r) for r in (0.5, 0.2, 0.8)]
        print("  B fixes %2d of %d: %s" % (fb, n, row))
    print("power at A fixes 15, B fixes 5 (rho 0.5): %.2f ; false-reject rate at equal arms 10 and 10: %.3f" % (power(n, 15 / 73., 5 / 73.), power(n, 10 / 73., 10 / 73.)))
    print("observed counts needed: with d discordant clusters, A must win at least crit(d):")
    for d in (5, 8, 10, 15, 20, 30):
        print("  d=%2d -> A-only >= %s" % (d, crit(d)))


def selftest():
    assert abs(tail(5, 5) - 1 / 32.) < 1e-12 and crit(5) == 5 and crit(4) is None
    assert crit(10) == 9 and crit(20) == 15
    assert power(73, 0.2, 0.2, 0.5) <= 0.05
    assert power(73, 0.3, 0.05, 0.5) > 0.8
    assert power(73, 0.15, 0.05, 0.5) < power(73, 0.25, 0.05, 0.5)
    print("m5_power self-test: ok")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        selftest()
    elif "--n" in sys.argv:
        main(int(sys.argv[sys.argv.index("--n") + 1]))
    else:
        main()
