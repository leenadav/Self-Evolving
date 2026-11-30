#!/usr/bin/env python3
"""Monte Carlo of A0 against B0 under the budget model of m5_budget.py (companion of M5_BUDGET_THEORY.md). Standard library only.
  python3 -I m5_arms.py --self-test
  python3 -I m5_arms.py [--sims 2000] [--seed 20261130]
Model [G]: n = 73 exposed clusters; each arm spends d = 1 query to expose a cluster and c queries per candidate edit; it attacks the k clusters (chosen at random, no
information) that maximise its expected count under its own prior, with t = (Q/k - d)/c candidate edits each; a cluster is solved iff the true fix's rank in the arm's
order is <= t. Ranks of the true fix: uniform over N = 1000 ('weak', random order), log-uniform over N ('strong'), or strong for a fraction w of clusters and uniform for
the rest. The two arms' draws for a cluster share their uniform draw with probability rho (the same clusters tend to be easy for both). Reported: the mean of
S_A0 - S_B0, P(S_A0 - S_B0 >= 8), and the power of the exact one-sided McNemar test of m5_power.py on the paired solved indicators (alpha 0.05)."""
import math, random, sys
sys.path.insert(0, __file__.rsplit("/", 1)[0] if "/" in __file__ else ".")
import m5_budget as B
import m5_power as P

N = 1000
N_CL = 73
MODELS = {
    "strong": (B.F_loguniform(N), 1.0),
    "30%strong": (B.F_mix(0.3, N), 0.3),
    "weak": (B.F_uniform(N), 0.0),
}


def draw_rank(u, w, rng):
    """Rank from the model with strong fraction w: log-uniform with prob w, else uniform."""
    if w >= 1.0 or (w > 0.0 and rng.random() < w):
        return N ** u
    return 1 + (N - 1) * u


def one_arm(model, Q, c, d=1):
    F, w = MODELS[model]
    s, k, t = B.solved(N_CL, Q, d, c, F)
    return w, k, t


def simulate(a_model, b_model, Q, c, sims, seed, rho=0.5):
    rng = random.Random(seed)
    wa, ka, ta = one_arm(a_model, Q, c)
    wb, kb, tb = one_arm(b_model, Q, c)
    diffs, sup, sa, sb = [], 0, 0.0, 0.0
    for _ in range(sims):
        A, Bv = [], []
        for _c in range(N_CL):
            ua = rng.random()
            ub = ua if rng.random() < rho else rng.random()
            A.append(draw_rank(ua, wa, rng))
            Bv.append(draw_rank(ub, wb, rng))
        ia = set(rng.sample(range(N_CL), ka)) if ka else set()
        ib = set(rng.sample(range(N_CL), kb)) if kb else set()
        xa = [1 if (i in ia and A[i] <= ta) else 0 for i in range(N_CL)]
        xb = [1 if (i in ib and Bv[i] <= tb) else 0 for i in range(N_CL)]
        a_only = sum(1 for i in range(N_CL) if xa[i] and not xb[i])
        b_only = sum(1 for i in range(N_CL) if xb[i] and not xa[i])
        d_ = a_only + b_only
        diffs.append(sum(xa) - sum(xb))
        cr = P.crit(d_) if d_ > 0 else None
        if cr is not None and a_only >= cr:
            sup += 1
        sa += sum(xa)
        sb += sum(xb)
    m = sum(diffs) / float(sims)
    p8 = sum(1 for x in diffs if x >= 8) / float(sims)
    return m, p8, sup / float(sims), sa / sims, sb / sims


def main(sims=2000, seed=20261130):
    print("n = %d clusters, N = %d, rho 0.5, %d sims; cells: E[A0-B0] / P(A0-B0 >= 8) / P(McNemar supported)  (E[S_A0], E[S_B0])" % (N_CL, N, sims))
    pairs = [("strong", "weak"), ("strong", "30%strong"), ("30%strong", "weak"), ("30%strong", "30%strong"), ("weak", "weak"), ("strong", "strong")]
    for Q in (500, 1000, 2000):
        for (a, b) in pairs:
            row = []
            for c in (1, 2, 4):
                m, p8, sp, sa, sb = simulate(a, b, Q, c, sims, seed)
                row.append("c=%d: %+.1f / %.2f / %.2f (%.1f, %.1f)" % (c, m, p8, sp, sa, sb))
            print("Q=%4d A0=%-9s B0=%-9s  %s" % (Q, a, b, " | ".join(row)))


def sensitivity(sims=500, seed=20261130):
    """N-sensitivity at Q = 2000, c = 2 (PREREG_M5 section 6.1)."""
    global N
    for n_edits in (1000, 3000, 10000):
        N = n_edits
        for (a, b) in (("30%strong", "weak"), ("strong", "30%strong")):
            m, p8, sp, _, _ = simulate(a, b, 2000, 2, sims, seed)
            print("N=%5d A0=%-9s B0=%-9s E=%+.1f P(>=8)=%.2f McNemar=%.2f" % (n_edits, a, b, m, p8, sp))


def selftest():
    m, p8, sp, sa, sb = simulate("weak", "weak", 500, 2, 300, 1)
    assert abs(m) < 1.0 and p8 < 0.02, (m, p8)             # equal arms: no material difference
    m2, p82, sp2, sa2, sb2 = simulate("strong", "weak", 2000, 2, 300, 1)
    assert m2 > 10 and p82 > 0.9 and sp2 > 0.9, (m2, p82, sp2)
    m3, p83, sp3, _, _ = simulate("strong", "weak", 500, 4, 300, 1)
    assert m3 < m2
    print("m5_arms self-test: ok")


if __name__ == "__main__":
    if "--self-test" in sys.argv:
        selftest()
    elif "--sensitivity" in sys.argv:
        sensitivity()
    else:
        sims = int(sys.argv[sys.argv.index("--sims") + 1]) if "--sims" in sys.argv else 2000
        seed = int(sys.argv[sys.argv.index("--seed") + 1]) if "--seed" in sys.argv else 20261130
        main(sims, seed)
