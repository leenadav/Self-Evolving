#!/usr/bin/env python3
"""Power arithmetic for PREREG_E_CUM (section 6). Standard library only, normal approximation of the mean paired log2 cost difference.
  python3 -I e_cum_power.py --self-test     (checks table values)
  python3 -I e_cum_power.py                 (prints the tables)
Setting: D_t = log2(cost_SELF_t) - log2(cost_FRESH_t) over N paired late tasks (cost censored at the cap Q, so |D_t| <= log2 Q), sd sigma (in bits). The one-sided 95 %
bound of the mean is mean +- 1.645 sigma sqrt(DE / N), DE = design effect of family clustering (1 = independent tasks).
Primary, one interval [LB, UB] read four ways: supported UB < 0; material UB <= m; real but immaterial UB < 0 and LB > m; falsified LB > m and UB >= 0, with m = log2(0.7) = -0.515."""
import math, sys
Z = 1.645
MATERIAL = math.log2(0.7)


def phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def power_upper_below(n, sigma, mu, de=1.0, line=0.0):
    """P(upper bound of the mean D < line) when the true mean is mu (bits)."""
    se = sigma * math.sqrt(de / n)
    return phi((line - Z * se - mu) / se)


def power_lower_above(n, sigma, mu, de=1.0, line=MATERIAL):
    """P(lower bound of the mean D > line) when the true mean is mu (bits): the power to falsify 'no material gain'."""
    se = sigma * math.sqrt(de / n)
    return 1 - phi((line + Z * se - mu) / se)


def n_needed(sigma, mu, de=1.0, line=0.0, power=0.8):
    """Smallest N with power >= `power` for the line, by search."""
    n = 2
    while power_upper_below(n, sigma, mu, de, line) < power:
        n += 1
        if n > 10000:
            return None
    return n


def main():
    for de in (1.0, 2.0):
        print("DE=%.1f" % de)
        for s in (1.0, 1.5, 2.0):
            print("  sigma=%.1f bits: primary at true ratio 0.8/0.7/0.5, N=64: %s ; N for 0.8 power at ratio 0.7/0.5: %s ; material at ratio 0.5/0.4, N=64: %s" % (
                s, "/".join("%.2f" % power_upper_below(64, s, math.log2(r), de) for r in (0.8, 0.7, 0.5)),
                "/".join(str(n_needed(s, math.log2(r), de)) for r in (0.7, 0.5)),
                "/".join("%.2f" % power_upper_below(64, s, math.log2(r), de, MATERIAL) for r in (0.5, 0.4))))


def self_test():
    assert abs(power_upper_below(64, 1.44, math.log2(0.5)) - 1.0) < 0.01
    assert abs(power_upper_below(64, 1.44, math.log2(0.7)) - 0.89) < 0.02
    assert abs(power_upper_below(64, 1.44, 0.0) - 0.05) < 0.005            # size at no effect
    assert abs(power_upper_below(64, 1.44, math.log2(0.5), 1.0, MATERIAL) - 0.85) < 0.03
    assert power_upper_below(64, 1.44, math.log2(0.5), 2.0, MATERIAL) < power_upper_below(64, 1.44, math.log2(0.5), 1.0, MATERIAL)
    assert abs(power_lower_above(64, 1.5, 0.0, 2.0) - 0.62) < 0.02          # falsify "no material gain" at no true effect
    n = n_needed(1.44, math.log2(0.7))
    assert power_upper_below(n, 1.44, math.log2(0.7)) >= 0.8 > power_upper_below(n - 1, 1.44, math.log2(0.7))
    print("ok")


if __name__ == "__main__":
    self_test() if "--self-test" in sys.argv else main()
