#!/usr/bin/env python3
"""Power arithmetic for PREREG_E_CUM (section 6). Standard library only, normal approximation of the mean paired log cost ratio.
  python3 -I e_cum_power.py --self-test     (checks table values)
  python3 -I e_cum_power.py                 (prints the tables)
Setting: d_t = ln(cost_self_t / cost_fresh_t) over N paired late tasks, sd sigma; the one-sided 95 % bound of the mean is mean +- 1.645 sigma sqrt(DE / N), where DE is the
design effect of family clustering (DE = 1 independent tasks). Supported when the upper bound of the ratio is <= 0.7; falsified when the lower bound exceeds 0.7 (the bar itself is excluded from above)."""
import math, sys
Z = 1.645


def phi(x):
    return 0.5 * (1 + math.erf(x / math.sqrt(2)))


def power_supported(n, sigma, ratio, de=1.0, line=0.7):
    se = sigma * math.sqrt(de / n)
    return phi((math.log(line) - Z * se - math.log(ratio)) / se)


def power_falsified(n, sigma, ratio, de=1.0, line=0.7):
    se = sigma * math.sqrt(de / n)
    return 1 - phi((math.log(line) + Z * se - math.log(ratio)) / se)


def main():
    for n in (64, 96):
        for de in (1.0, 1.5, 2.0):
            print("N=%d DE=%.1f" % (n, de))
            for s in (0.6, 1.0, 1.4):
                print("  sigma=%.1f supported at ratio 0.4/0.5/0.6: %s ; falsified at ratio 1.0/0.8: %s" % (
                    s, "/".join("%.2f" % power_supported(n, s, r, de) for r in (0.4, 0.5, 0.6)),
                    "/".join("%.2f" % power_falsified(n, s, r, de) for r in (1.0, 0.8))))


def self_test():
    assert abs(power_supported(64, 1.0, 0.5) - 0.85) < 0.02
    assert abs(power_supported(64, 1.0, 0.6) - 0.34) < 0.03
    assert power_supported(64, 1.0, 0.5, de=2.0) < power_supported(64, 1.0, 0.5)
    assert power_supported(64, 1.0, 0.7) < 0.1 + 0.5      # at the line itself power is about the size of the bound
    assert abs(power_falsified(64, 1.0, 1.0) - 0.89) < 0.02
    assert power_falsified(64, 1.0, 0.7) < 0.06
    assert power_supported(64, 0.6, 0.5) > power_supported(64, 1.4, 0.5)
    print("ok")


if __name__ == "__main__":
    self_test() if "--self-test" in sys.argv else main()
