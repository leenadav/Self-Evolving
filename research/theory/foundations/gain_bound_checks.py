#!/usr/bin/env python3
"""Numerical checks for EVOLUTION_MECHANISM_FOUNDATIONS_1.md.  Python 3.9, stdlib only.  python3 gain_bound_checks.py --self-test
 1. Guessing-cost sandwich (Arikan 1996): for sorted guessing, (sum sqrt p)^2/(1+ln N) <= E[G] <= (sum sqrt p)^2, and with side information
    E[G|K] is sandwiched by sum_k (sum_x sqrt P(x,k))^2.  So log E[G] = H_{1/2} +- log(1+ln N): saving is governed by the Renyi-1/2 entropy drop.
 2. Fano-type coverage bound: coverage c of a size-m space needs I >= d(c || m/N) bits (binary KL), c*log2(N/m) - h(c) as a corollary.
 3. Planted-regularity generator: oracle ratio r_I(q,R) and the learning curve of a Dirichlet-smoothed learner (tasks needed).
 4. Anytime-valid betting e-process: expected tasks to admission for a bounded paired score.
"""
import math, random, sys

def guess_cost(p):               # optimal (descending) guessing, expected number of guesses
    return sum((i + 1) * a for i, a in enumerate(sorted(p, reverse=True)))

def renyi_half_cost(p): return sum(math.sqrt(a) for a in p) ** 2

def kl_bin(p, q):
    def t(a, b): return 0.0 if a == 0 else a * math.log2(a / b)
    return t(p, q) + t(1 - p, 1 - q)

def r_oracle(q, R):              # exact: oracle puts the archetype's recipe first
    return (q * 1 + (1 - q) * (R + 2) / 2) / ((R + 1) / 2)

def learning_curve(A, R, q, tasks, seeds, alpha=0.5, rng=None):
    """Mean cost ratio (rank of the true recipe under the learned ordering / cold mean rank) after t training tasks, archetype observable."""
    ratios = [0.0] * tasks; cold = (R + 1) / 2
    for s in range(seeds):
        rho = [rng.randrange(R) for _ in range(A)]
        cnt = [[0.0] * R for _ in range(A)]
        def draw(a): return rho[a] if rng.random() < q else rng.randrange(R)
        for t in range(tasks):
            a = rng.randrange(A); order = sorted(range(R), key=lambda r: (-(cnt[a][r] + alpha), rng.random()))
            truth = draw(a); ratios[t] += (order.index(truth) + 1) / cold
            cnt[a][truth] += 1
    return [x / seeds for x in ratios]

def eprocess_tasks(delta, sigma, alpha, seeds, rng, lam=None, cap=20000):
    """Tasks until sup of prod(1+lam*(s-m)) >= 1/alpha for scores s in [-1,1] with mean delta+m... here m=0 and mean delta."""
    lam = lam if lam is not None else min(0.5, delta / (sigma ** 2))
    out = []
    for _ in range(seeds):
        e = 0.0; t = 0                   # log e-process
        while t < cap:
            t += 1
            s = max(-1.0, min(1.0, rng.gauss(delta, sigma)))
            e += math.log(1 + lam * s)
            if e >= math.log(1 / alpha): break
        out.append(t)
    out.sort(); return out[len(out) // 2], out[int(0.9 * len(out))]

def self_test():
    rng = random.Random(11)
    # 1. guessing sandwich, unconditional and conditional
    for _ in range(300):
        n = rng.randrange(2, 200); p = [math.exp(rng.uniform(-8, 3)) for _ in range(n)]; s = sum(p); p = [a / s for a in p]
        g = guess_cost(p); u = renyi_half_cost(p); lo = u / (1 + math.log(n))
        assert lo - 1e-9 <= g <= u + 1e-9, (g, lo, u)
    for _ in range(200):
        nk, nx = rng.randrange(1, 8), rng.randrange(2, 80)
        J = [[math.exp(rng.uniform(-8, 3)) for _ in range(nx)] for _ in range(nk)]; s = sum(map(sum, J)); J = [[a / s for a in r] for r in J]
        g = sum(sum((i + 1) * a for i, a in enumerate(sorted(r, reverse=True))) for r in J)   # E[G|K] when K is known, sorted per k
        u = sum(sum(math.sqrt(a) for a in r) ** 2 for r in J)
        assert u / (1 + math.log(nx)) - 1e-9 <= g <= u + 1e-9
    print('1. guessing sandwich holds (500 random cases)')
    # 2. Fano-type bound: coverage c of m-subset space, N candidates, needs d(c||m/N) bits; tighter than c*log2(N/m)-h(c)
    N, m = 2 ** 20, 2 ** 10
    for c in (0.1, 0.5, 0.9):
        h = -c * math.log2(c) - (1 - c) * math.log2(1 - c)
        print(f'2. N=2^20, m=2^10, coverage {c}: needs >= {kl_bin(c, m / N):.2f} bits (corollary {c * math.log2(N / m) - h:.2f})')
        assert kl_bin(c, m / N) >= c * math.log2(N / m) - h - 1e-9
    # 3. generator sizing
    for q in (0.9, 0.8, 0.7):
        print(f'3. oracle ratio r_I(q={q}, R=50) = {r_oracle(q, 50):.3f}')
    A, R, q = 6, 50, 0.9
    lc = learning_curve(A, R, q, 80, 400, rng=rng)
    avg = lambda a, b: sum(lc[a:b]) / (b - a)
    print(f'   A={A} R={R} q={q}: ratio tasks1-10 {avg(0,10):.2f}, 11-20 {avg(10,20):.2f}, 21-40 {avg(20,40):.2f}, 41-80 {avg(40,80):.2f} (oracle {r_oracle(q,R):.2f})')
    assert avg(0, 10) > avg(40, 80) and avg(40, 80) < 0.7
    A2 = 12; lc2 = learning_curve(A2, R, q, 160, 300, rng=rng)
    print(f'   A={A2}: tasks 1-20 {sum(lc2[:20])/20:.2f}, 21-40 {sum(lc2[20:40])/20:.2f}, 41-80 {sum(lc2[40:80])/40:.2f}, 81-160 {sum(lc2[80:])/80:.2f}')
    # 4. e-process sizing: score = clip(ln(cost_frozen/cost_edited)/L, -1, 1), L = ln 4
    L = math.log(4)
    for ratio, sd_d in ((0.7, 1.0), (0.7, 1.5), (0.5, 1.0)):
        delta = math.log(1 / ratio) / L; sigma = sd_d / L
        for alpha in (0.05, 0.05 * 0.6079 / 100):
            med, p90 = eprocess_tasks(delta, sigma, alpha, 300, rng)
            print(f'4. true ratio {ratio}, sd of log-ratio {sd_d}, alpha {alpha:.2e}: median {med} tasks, 90th pct {p90}')
    print('gain_bound_checks ok')

if __name__ == '__main__':
    if '--self-test' in sys.argv: self_test()
    else: print(__doc__)
