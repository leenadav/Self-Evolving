#!/usr/bin/env python3
"""Like-for-like sizing of the meta-gate e-process (Thm 11 of EVOLUTION_MECHANISM_FOUNDATIONS_1.md) against a KL lower bound.
Setup (identical for simulation and bound): score s = clip(ln(cost_frozen/cost_edited)/L, -1, 1), L = ln 4; the log-ratio is Gaussian with mean ln(1/ratio) and sd sd_d;
null mean m = 0; constant bet lam = min(0.5, mu/var) with mu, var the mean and variance of the CLIPPED score; stop when prod(1+lam*s) >= 1/alpha.
Lower bound (change-of-measure / KL): any level-alpha test that stops by time n with probability >= b under the alternative needs
   n * KL >= d(b || alpha),  KL = per-task KL(alt || null) of the (clipped) score law;  Gaussian small-shift form KL ~ mu^2/(2 var).
Reported: simulated mean, median, 80th and 90th percentile of the stopping time, and the bound at b = 0.5, 0.8, 0.9, for one null and for both nulls (frozen and placebo)
with independent scores of the same law.  Python 3.9 stdlib only.  python3 eprocess_sizing.py --self-test"""
import math, random, sys
L = math.log(4)

def d_bin(b, a):
    t = lambda x, y: 0.0 if x == 0 else x * math.log(x / y)
    return t(b, a) + t(1 - b, 1 - a)

def clipped_moments(delta_log, sd_d, rng, n=200000):
    xs = [max(-1.0, min(1.0, rng.gauss(delta_log, sd_d) / L)) for _ in range(n)]
    mu = sum(xs) / n; var = sum((x - mu) ** 2 for x in xs) / n
    return mu, var

def stop_time(delta_log, sd_d, alpha, lam, rng, cap=20000):
    e = 0.0; t = 0; th = math.log(1 / alpha)
    while t < cap:
        t += 1; e += math.log(1 + lam * max(-1.0, min(1.0, rng.gauss(delta_log, sd_d) / L)))
        if e >= th: return t
    return cap

def row(ratio, sd_d, alpha, rng, reps=400):
    dl = math.log(1 / ratio); mu, var = clipped_moments(dl, sd_d, rng); lam = min(0.5, mu / var)
    one = sorted(stop_time(dl, sd_d, alpha, lam, rng) for _ in range(reps))
    both = sorted(max(stop_time(dl, sd_d, alpha, lam, rng), stop_time(dl, sd_d, alpha, lam, rng)) for _ in range(reps))
    q = lambda v, p: v[min(len(v) - 1, int(p * len(v)))]
    kl = mu * mu / (2 * var)                                    # Gaussian small-shift form for the clipped score (approximation)
    lb = {b: d_bin(b, alpha) / kl for b in (0.5, 0.8, 0.9)}
    wald = math.log(1 / alpha) / kl                             # lower bound on the EXPECTED stopping time of any level-alpha sequential test (Wald)
    return dict(wald=wald, mu=mu, sd=math.sqrt(var), mean1=sum(one) / reps, med1=q(one, .5), p80=q(one, .8), p90=q(one, .9), med2=q(both, .5), p90_2=q(both, .9), lb=lb)

def self_test():
    rng = random.Random(21)
    print('ratio sd_d alpha | mu_s sd_s | one null: mean med p80 p90 | both nulls: med p90 | KL bound n at power .5 .8 .9 | Wald bound on mean')
    for ratio, sd_d in ((0.7, 1.0), (0.7, 1.5), (0.5, 1.0)):
        for alpha in (0.05, 0.05 * 6 / math.pi ** 2 / 100):
            r = row(ratio, sd_d, alpha, rng)
            print(f'{ratio} {sd_d} {alpha:.1e} | {r["mu"]:.3f} {r["sd"]:.3f} | {r["mean1"]:.0f} {r["med1"]} {r["p80"]} {r["p90"]} | {r["med2"]} {r["p90_2"]} | ' + ' '.join(f'{r["lb"][b]:.0f}' for b in (0.5, 0.8, 0.9)) + f' | {r["wald"]:.0f}')
            # consistency: simulated quantile at power b cannot beat the lower bound (allow Monte-Carlo slack and the Gaussian approximation of the KL)
            assert r['mean1'] >= 0.8 * r['wald'] and r['mean1'] <= 2.0 * r['wald'], r
            assert r['med1'] >= 0.8 * r['lb'][0.5] and r['p80'] >= 0.8 * r['lb'][0.8] and r['p90'] >= 0.8 * r['lb'][0.9], r
    print('eprocess_sizing ok')

if __name__ == '__main__':
    if '--self-test' in sys.argv: self_test()
    else: print(__doc__)
