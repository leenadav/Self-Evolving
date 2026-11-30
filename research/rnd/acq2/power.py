"""ACQ-2 power plan (design only). Seed 11's released marginals are used here for power and never as evidence.

Arms are compared on the scorer's grid KS: P's calls are the smallest k in KS whose run found the site, so a planner's
calls are rounded up to the same grid before the paired sign test (ties, including both censored, are dropped).
Within a task the two arms are drawn independently from their marginal grid distributions; seed 11 gives only
marginals, and the 9-32 bin of A-pool is split evenly between 16 and 32.

  python3 -B power.py              prints the table
  python3 -B power.py --self-test"""
import math
import random
import sys

KS = (8, 16, 32, 64, "cens")
# Seed 11, released descriptives (30 tasks): A-pool-site found within 8 / 32 / 64 = 3 / 19 / 21; P = 3 / 5 / 5.
SEED11 = {"A": {8: 3, 16: 8, 32: 8, 64: 2, "cens": 9}, "P": {8: 3, 16: 1, 32: 1, 64: 0, "cens": 25}}


def binom_tail(n, b):
    """One-sided exact sign-test p: P(X >= b), X ~ Bin(n, 1/2)."""
    return sum(math.comb(n, i) for i in range(b, n + 1)) / 2 ** n if n else 1.0


def shrink(a, p, w):
    """A-pool's marginal moved a fraction w of the way towards P's (w = 1 is the null)."""
    return {k: (1 - w) * a[k] + w * p[k] for k in KS}


def draw(rng, m):
    tot = sum(m.values())
    u, acc = rng.random() * tot, 0.0
    for k in KS:
        acc += m[k]
        if u < acc:
            return KS.index(k)
    return len(KS) - 1


def power(a, p, n, reps=20000, seed=0, alpha=0.05):
    rng = random.Random("acq2-power:%d" % seed)
    hit = 0
    for _ in range(reps):
        b = c = 0
        for _ in range(n):
            x, y = draw(rng, a), draw(rng, p)
            if x == y:
                continue  # a tie, including both censored
            if x < y:
                b += 1
            else:
                c += 1
        hit += binom_tail(b + c, b) < alpha
    return hit / reps


def mcnemar_power(pa, pp, n, reps=20000, seed=1, alpha=0.05):
    rng = random.Random("acq2-mcn:%d" % seed)
    hit = 0
    for _ in range(reps):
        b = c = 0
        for _ in range(n):
            x, y = rng.random() < pa, rng.random() < pp
            b += x and not y
            c += y and not x
        hit += binom_tail(b + c, b) < alpha
    return hit / reps


def table():
    a, p = SEED11["A"], SEED11["P"]
    rows = []
    for w, name in ((0.0, "seed-11 marginals"), (0.5, "half the effect"), (0.75, "a quarter of the effect"),
                    (1.0, "null (size)")):
        m = shrink(a, p, w)
        pa64 = 1 - m["cens"] / 30
        rows.append((name, power(m, p, 30), power(m, p, 60), power(m, p, 90), mcnemar_power(pa64, 5 / 30, 30),
                     mcnemar_power(pa64, 5 / 30, 90)))
    # Design effect 2 (reported only): tasks clustered within seed and family count as half as many independent ones.
    m = shrink(a, p, 0.5)
    pa64 = 1 - m["cens"] / 30
    rows.append(("half the effect, design effect 2", power(m, p, 15), power(m, p, 30), power(m, p, 45),
                 mcnemar_power(pa64, 5 / 30, 15), mcnemar_power(pa64, 5 / 30, 45)))
    return rows


def self_test():
    assert binom_tail(0, 0) == 1.0 and abs(binom_tail(5, 5) - 1 / 32) < 1e-12 and binom_tail(4, 0) == 1.0
    m = SEED11["A"]
    assert shrink(m, SEED11["P"], 0.0) == {k: float(v) for k, v in m.items()}
    assert sum(SEED11["A"].values()) == 30 and sum(SEED11["P"].values()) == 30
    size = power(SEED11["P"], SEED11["P"], 60, reps=4000)
    assert size <= 0.05, size  # the exact test keeps its size under the null
    assert power(m, SEED11["P"], 30, reps=2000) > 0.8
    print("acq2 power self-test: ok")


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    else:
        print("scenario | sign n=30 | n=60 | n=90 | McNemar k=64 n=30 | n=90")
        for r in table():
            print("%s | %.3f | %.3f | %.3f | %.3f | %.3f" % r)
