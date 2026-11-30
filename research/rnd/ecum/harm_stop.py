"""E-CUM mechanical harm stop (PREREG_E_CUM §5, E2): one bit per cycle, computed in the key holder's environment.

  python3 -B harm_stop.py --rows CYCLE_ROWS.json --seed SEED     prints {"stop": true|false, ...} and exits 0
  python3 -B harm_stop.py --self-test

Input: one cycle's rows, [{"task": id, "family": id, "self": q, "fresh": q}, ...]. Here q is the UNCHARGED query cost
of that arm on that task: queries to the first accept, censored at Q per arm-run (F1: no K-builder charge). The rows
cover every task of the cycle, so the stop runs only after all arms have finished it.

Rule: D_t = log2(self_t / fresh_t). The stop fires when the one-sided 95 % plain-percentile lower bound of the mean of
D_t, over a family-level bootstrap with 10,000 resamples and the committed seed, exceeds 1 bit.

Theory condition (ii), the integer comparison: D_t > 1 exactly when self_t > 2 * fresh_t, tested in integers. When
no task has self_t > 2 * fresh_t, every D_t is at most 1, so every resampled mean is at most 1 and the stop cannot fire.
It returns False with no bootstrap and no float at the boundary. When self_t == 2 * fresh_t, D_t is exactly 1.0.

What leaves the key holder's environment is the bit alone. The harness empties SELF's store when it is set."""
import argparse
import json
import math
import random
import sys

B = 10000
ALPHA = 0.05
LINE = 1.0


def d_of(s, f):
    if not (isinstance(s, int) and isinstance(f, int) and s >= 1 and f >= 1):
        raise ValueError("costs must be positive integers (queries, censored at Q)")
    if s == 2 * f:
        return 1.0
    return math.log2(s) - math.log2(f)


def lower_bound(rows, seed, b=B):
    fams = {}
    for r in rows:
        fams.setdefault(str(r["family"]), []).append(d_of(r["self"], r["fresh"]))
    keys = sorted(fams)
    rng = random.Random("ecum-harmstop:%s" % seed)
    means = []
    for _ in range(b):
        tot, n = 0.0, 0
        for _k in keys:
            ds = fams[keys[rng.randrange(len(keys))]]
            tot += sum(ds)
            n += len(ds)
        means.append(tot / n)
    means.sort()
    return means[int(math.floor(ALPHA * b))]


def stop(rows, seed):
    """(bit, detail). The bit is True only on a breach of the guard (some self_t > 2 * fresh_t, in integers)."""
    if not rows:
        raise ValueError("no rows: the stop runs on a completed cycle")
    breaches = sum(1 for r in rows if r["self"] > 2 * r["fresh"])
    if breaches == 0:
        return False, {"breaches": 0, "lower_bound": None, "bootstrap": False}
    lb = lower_bound(rows, seed)
    return lb > LINE, {"breaches": breaches, "lower_bound": lb, "bootstrap": True}


def self_test():
    rows = [{"task": "t%d" % i, "family": "f%d" % (i % 4), "self": 2 * (i + 1), "fresh": i + 1} for i in range(32)]
    assert stop(rows, "s") == (False, {"breaches": 0, "lower_bound": None, "bootstrap": False})  # D = 1 exactly: the guard
    assert d_of(6, 3) == 1.0 and d_of(3, 3) == 0.0 and d_of(7, 3) > 1.0
    bad = [dict(r, self=8 * r["fresh"]) for r in rows]  # D = 3 everywhere: a breach
    bit, det = stop(bad, "s")
    assert bit and det["breaches"] == 32 and abs(det["lower_bound"] - 3.0) < 1e-9, det
    one = [dict(r) for r in rows]
    one[0]["self"] = 2 * one[0]["fresh"] + 1  # one task just over the line: the bootstrap runs, the mean stays below 1
    bit, det = stop(one, "s")
    assert not bit and det["bootstrap"] and det["breaches"] == 1, det
    assert stop(bad, "s") == stop(bad, "s")  # the committed seed makes it deterministic
    gain = [dict(r, self=1, fresh=64) for r in rows]
    assert stop(gain, "s")[0] is False
    for s, f in ((0, 1), (1, 0), (1.0, 1)):
        try:
            d_of(s, f)
            raise AssertionError("non-integer or zero cost must be refused")
        except ValueError:
            pass
    print("harm_stop self-test: ok")


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--rows")
    ap.add_argument("--seed")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    with open(a.rows) as f:
        rows = json.load(f)
    bit, det = stop(rows, a.seed)
    print(json.dumps(dict(det, stop=bit), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
