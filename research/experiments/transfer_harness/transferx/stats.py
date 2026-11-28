"""Frozen metric and statistics (DESIGN_FREEZE, TRANSFER_EXPERIMENT_DESIGN sections 4 and 7).

Nothing here is tunable: grid, floor and test are the frozen ones.
"""
import itertools
import math

GRID = (2, 3, 4, 6)
RHO_FLOOR = 0.10
CEILING = 0.90


def aulc(recall_by_n):
    return sum(recall_by_n[n] for n in GRID) / float(len(GRID))


def rho(a_arm, a_a0):
    """Fraction of the scratch learner's missing area closed; denominator floor 0.10; not clipped."""
    return (a_arm - a_a0) / max(1.0 - a_a0, RHO_FLOOR)


def sign_flip_p(diffs):
    """Exact one-sided sign-flip randomisation test on paired cluster differences.

    Statistic: mean difference. All 2^C sign patterns. Returns (p, n_patterns).
    """
    c = len(diffs)
    obs = sum(diffs)
    absd = [abs(d) for d in diffs]
    cnt = 0
    for signs in itertools.product((1, -1), repeat=c):
        if sum(s * a for s, a in zip(signs, absd)) >= obs - 1e-12:
            cnt += 1
    return cnt / float(2 ** c), 2 ** c


def holm(pvals, alpha=0.05):
    """Holm step-down; returns list of booleans (reject) in input order."""
    order = sorted(range(len(pvals)), key=lambda i: pvals[i])
    rej = [False] * len(pvals)
    for k, i in enumerate(order):
        if pvals[i] < alpha / (len(pvals) - k):
            rej[i] = True
        else:
            break
    return rej


def percentile(xs, q):
    xs = sorted(xs)
    if not xs:
        return float("nan")
    k = (len(xs) - 1) * q
    lo = int(math.floor(k))
    hi = int(math.ceil(k))
    return xs[lo] + (xs[hi] - xs[lo]) * (k - lo)


def self_test():
    p, n = sign_flip_p([0.1] * 8)
    assert n == 256 and abs(p - 1 / 256) < 1e-12, (p, n)
    p, _ = sign_flip_p([0.1] * 7 + [-0.01])
    assert abs(p - 2 / 256) < 1e-12, p      # all-but-one-small-negative is in the top 4 of 256
    assert holm([0.0039, 0.5, 0.9]) == [True, False, False]
    assert abs(rho(0.5, 0.95) - (-0.45 / 0.10)) < 1e-9      # floor on the denominator, not clipped below
    assert abs(rho(0.6, 0.2) - 0.5) < 1e-9
    assert aulc({2: 0, 3: 0.5, 4: 0.5, 6: 1.0}) == 0.5
    print("stats self-test ok")


if __name__ == "__main__":
    self_test()
