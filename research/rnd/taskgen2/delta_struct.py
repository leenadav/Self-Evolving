#!/usr/bin/env python3
"""Exact Delta_struct calculator for a taskgen/2 task spec (implementation A: entropy formulas).

Delta_struct = I(Y; X_joint) - max_i I(Y; X_i), in bits, by exact enumeration of the joint distribution.
Also max_proper_subset = max I(Y; X_S) over every feature subset S with 1 <= |S| < k (k = number of label
vars; None for k = 1), so a claim such as "every proper subset carries 0 bits" for a k-parity is checked.

A spec is JSON (demo or public specs only; never a sealed draw):
  {"features": [2, 2, 2, ...],                  # cardinality of each feature; features independent, exactly uniform
   "label": {"type": "parity", "vars": [0, 1]}} # or "and" (binary vars), or "table":
           {"type": "table", "vars": [0, 2], "table": {"0,1": 1, ...}}  # every combination of vars listed
Y is a deterministic function of the listed vars, so I(Y; X_joint) = H(Y). The label need not be balanced.

Method: enumerate every x in the product space with weight 1/N, then
  I(Y; X_joint) = H(Y) - H(Y | X_joint)   and   I(Y; X_i) = H(Y) - H(Y | X_i),
with H computed from exact Fraction probabilities and one float log2 per term.
The independent recompute is delta_struct_recompute.py (implementation B, a counting method).

Usage: delta_struct.py SPEC.json  |  delta_struct.py --self-test
Standard library only, Python 3.9 syntax.
"""
import argparse
import itertools
import json
import math
import sys
from fractions import Fraction
from functools import reduce

MAX_SPACE = 1 << 22
MAX_SUBSETS = 4096


def _label_fn(spec):
    lab = spec["label"]
    cards = spec["features"]
    vs = list(lab["vars"])
    if not vs or len(set(vs)) != len(vs) or any(v < 0 or v >= len(cards) for v in vs):
        raise ValueError("label vars must be distinct feature indices")
    t = lab["type"]
    if t in ("parity", "and"):
        if any(cards[v] != 2 for v in vs):
            raise ValueError(t + " needs binary vars")
        if t == "parity":
            return lambda x: reduce(lambda a, b: a ^ b, (x[v] for v in vs), 0)
        return lambda x: int(all(x[v] == 1 for v in vs))
    if t == "table":
        table = {}
        for k, y in lab["table"].items():
            table[tuple(int(p) for p in k.split(","))] = y
        need = set(itertools.product(*[range(cards[v]) for v in vs]))
        if set(table) != need:
            raise ValueError("table must list every combination of its vars exactly once")
        return lambda x: table[tuple(x[v] for v in vs)]
    raise ValueError(f"unknown label type: {t!r}")


def _h(dist):
    """Entropy in bits of a dict value -> Fraction probability."""
    return -sum(float(p) * math.log2(p) for p in dist.values() if p > 0)


def _cond_h(joint):
    """H(Y | Z) from a dict (z, y) -> Fraction."""
    pz = {}
    for (z, _y), p in joint.items():
        pz[z] = pz.get(z, 0) + p
    return _h(joint) - _h(pz)


def compute(spec):
    cards = [int(c) for c in spec["features"]]
    if not cards or any(c < 2 for c in cards):
        raise ValueError("features: a list of cardinalities >= 2")
    n = reduce(lambda a, b: a * b, cards, 1)
    if n > MAX_SPACE:
        raise ValueError(f"space too large for exact enumeration: {n}")
    f = _label_fn(spec)
    w = Fraction(1, n)
    py, pxy = {}, {}
    pxiy = [{} for _ in cards]
    for x in itertools.product(*[range(c) for c in cards]):
        y = f(x)
        py[y] = py.get(y, 0) + w
        pxy[(x, y)] = pxy.get((x, y), 0) + w
        for i, xi in enumerate(x):
            pxiy[i][(xi, y)] = pxiy[i].get((xi, y), 0) + w
    hy = _h(py)
    i_joint = hy - _cond_h(pxy)
    i_single = [hy - _cond_h(d) for d in pxiy]
    clean = lambda v: 0.0 if abs(v) < 1e-12 else v
    i_joint = clean(i_joint)
    i_single = [clean(v) for v in i_single]
    m = max(i_single)
    k = len(spec["label"]["vars"])
    mps = None  # max I(Y; X_S) over feature subsets with 1 <= |S| < k; None when k == 1
    if k > 1:
        nsub = sum(math.comb(len(cards), r) for r in range(1, k))
        if nsub > MAX_SUBSETS:
            raise ValueError(f"too many proper subsets: {nsub}")
        mps = 0.0
        for r in range(1, k):
            for sub in itertools.combinations(range(len(cards)), r):
                d = {}
                for (x, y), p in pxy.items():
                    key = (tuple(x[j] for j in sub), y)
                    d[key] = d.get(key, 0) + p
                mps = max(mps, clean(hy - _cond_h(d)))
    return {"H_Y": clean(hy), "I_joint": i_joint, "I_single": i_single, "max_proper_subset": mps,
            "max_single": m, "argmax_single": i_single.index(m), "delta_struct": clean(i_joint - m)}


def _self_test():
    def close(a, b):
        assert abs(a - b) < 1e-9, (a, b)
    r = compute({"features": [2, 2], "label": {"type": "parity", "vars": [0, 1]}})
    close(r["I_joint"], 1.0); close(r["max_single"], 0.0); close(r["delta_struct"], 1.0)
    r = compute({"features": [2, 2], "label": {"type": "and", "vars": [0, 1]}})
    hq = -(0.25 * math.log2(0.25) + 0.75 * math.log2(0.75))
    close(r["I_joint"], hq)                 # 0.8113 = H(1/4)
    close(r["max_single"], hq - 0.5)        # 0.3113
    close(r["delta_struct"], 0.5)
    r = compute({"features": [2, 2, 2, 2, 2], "label": {"type": "parity", "vars": [1, 3, 4]}})
    close(r["I_joint"], 1.0); close(r["max_single"], 0.0); close(r["delta_struct"], 1.0)
    close(r["max_proper_subset"], 0.0)  # k=3 parity: every pair of features carries 0 bits
    r = compute({"features": [2, 2, 2], "label": {"type": "and", "vars": [0, 1, 2]}})
    assert r["max_proper_subset"] > r["max_single"] > 0  # 3-AND: a pair says more than one feature
    r = compute({"features": [2, 2, 2], "label": {"type": "table", "vars": [2], "table": {"0": 0, "1": 1}}})
    close(r["I_joint"], 1.0); close(r["max_single"], 1.0); close(r["delta_struct"], 0.0); assert r["argmax_single"] == 2
    assert r["max_proper_subset"] is None
    tab = {f"{a},{b}": (a + b) % 3 for a in range(3) for b in range(3)}  # ternary parity
    r = compute({"features": [3, 3], "label": {"type": "table", "vars": [0, 1], "table": tab}})
    close(r["I_joint"], math.log2(3)); close(r["max_single"], 0.0); close(r["delta_struct"], math.log2(3))
    for bad in ({"features": [2, 3], "label": {"type": "parity", "vars": [0, 1]}},
                {"features": [2, 2], "label": {"type": "parity", "vars": [0, 0]}},
                {"features": [2, 2], "label": {"type": "table", "vars": [0], "table": {"0": 1}}},
                {"features": [2, 2], "label": {"type": "parity", "vars": [2]}}):
        try:
            compute(bad)
        except ValueError:
            continue
        raise AssertionError(f"accepted a bad spec: {bad!r}")
    print("delta_struct self-test: ok")


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    ap.add_argument("spec", nargs="?")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        _self_test()
        return 0
    if not a.spec:
        ap.error("SPEC.json or --self-test")
    with open(a.spec) as fh:
        print(json.dumps(compute(json.load(fh)), sort_keys=True))
    return 0


if __name__ == "__main__":
    sys.exit(main())
