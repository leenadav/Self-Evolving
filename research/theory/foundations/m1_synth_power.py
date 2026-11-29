"""Power arithmetic for PREREG_M1_SYNTH (section 6). Standard library only.
  python3 -I m1_synth_power.py --self-test     (checks the table values within tolerance)
  python3 -I m1_synth_power.py                 (prints the tables)
"""
import math, random, sys
from math import comb

def _pmf(n, p):
    return [comb(n, i) * p ** i * (1 - p) ** (n - i) for i in range(n + 1)]

def cp_lower(k, n, a=0.05):
    lo, hi = 0.0, 1.0
    for _ in range(60):
        m = (lo + hi) / 2
        t = sum(comb(n, i) * m ** i * (1 - m) ** (n - i) for i in range(k, n + 1))
        lo, hi = (m, hi) if t <= a else (lo, m)
    return lo

def cp_upper(k, n, a=0.05):
    lo, hi = 0.0, 1.0
    for _ in range(60):
        m = (lo + hi) / 2
        t = sum(comb(n, i) * m ** i * (1 - m) ** (n - i) for i in range(0, k + 1))
        lo, hi = (m, hi) if t > a else (lo, m)
    return hi

def power_lower(n, thr, ptrue):
    kmin = next(k for k in range(n + 1) if cp_lower(k, n) >= thr)
    return kmin, sum(_pmf(n, ptrue)[kmin:])

def power_upper(n, thr, ptrue):
    kmax = max(k for k in range(n + 1) if cp_upper(k, n) <= thr)
    return kmax, sum(_pmf(n, ptrue)[:kmax + 1])

def paired(n, pa, pb, rho, alpha=0.05, sims=4000, seed=1):
    rnd = random.Random(seed)
    pab = pa * pb + rho * math.sqrt(pa * (1 - pa) * pb * (1 - pb))
    p10, p01 = pa - pab, pb - pab
    hits = 0
    for _ in range(sims):
        b = c = 0
        for _ in range(n):
            u = rnd.random()
            if u < p10: b += 1
            elif u < p10 + p01: c += 1
        m = b + c
        if m and sum(comb(m, i) for i in range(b, m + 1)) / 2 ** m <= alpha:
            hits += 1
    return hits / sims

def main():
    for n in (60, 90, 120, 200):
        print(n, power_lower(n, 0.6, 0.8), power_upper(n, 0.2, 0.05), power_upper(n, 0.2, 0.10))
    for n in (60, 90, 120):
        print(n, [paired(n, pa, 0.5, 0.4) for pa in (0.65, 0.7, 0.8)])

def self_test():
    assert power_lower(90, 0.6, 0.8)[0] == 63 and power_lower(60, 0.6, 0.8)[0] == 43
    assert power_upper(90, 0.2, 0.05)[0] == 11 and power_upper(120, 0.2, 0.05)[0] == 16
    assert abs(power_lower(90, 0.6, 0.8)[1] - 0.99) < 0.01
    assert abs(power_upper(90, 0.2, 0.10)[1] - 0.81) < 0.01
    assert abs(paired(90, 0.65, 0.5, 0.4) - 0.80) < 0.04
    assert abs(paired(90, 0.70, 0.5, 0.4) - 0.97) < 0.03
    assert abs(paired(120, 0.65, 0.5, 0.4) - 0.90) < 0.04
    print("ok")

if __name__ == "__main__":
    self_test() if "--self-test" in sys.argv else main()
