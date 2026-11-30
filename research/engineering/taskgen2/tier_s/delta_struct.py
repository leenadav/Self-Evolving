"""Tier S (rev 6.1 section 3): exact Δ_struct and max_i I(Y; X_i) from the task SPEC, by enumeration over the joint feature space. No sampling, no plug-in estimate. DRAFT, hash before use.
Implementation A (this file): exact rational probabilities (fractions.Fraction) on the full joint, entropies of the exact distributions evaluated with math.log2 at the end.
Implementation B (delta_struct_check.py) is written independently (integer counts, different traversal) and must agree to 1e-9.

Spec of a task's statistics (the only input):
  {"levels": [n_1, ..., n_k],      # feature i takes the values 0..n_i-1, FLAT: exactly uniform
   "y": {"type": "parity", "c": 0|1}            # Y = (sum of all features' values) mod 2 XOR c   (levels must be 2 for a pure XOR; any levels: parity of the values)
        | {"type": "single", "i": j}            # Y = X_j mod 2 (placebo: depends on one feature)
        | {"type": "and"}}                      # Y = 1 iff every X_i is odd (test only: shows why AND is rejected)
Δ_struct = I(Y; X_joint) - max_i I(Y; X_i)   (bits).
"""
import itertools, math
from fractions import Fraction

MAX_STATES = 1 << 22


def y_of(spec_y, x):
    t = spec_y["type"]
    if t == "parity":
        return (sum(x) + spec_y.get("c", 0)) % 2
    if t == "single":
        return x[spec_y["i"]] % 2
    if t == "and":
        return int(all(v % 2 == 1 for v in x))
    raise ValueError("unknown y type %r" % (t,))


def _H(dist):
    return -sum(float(p) * math.log2(float(p)) for p in dist if p > 0)


def information(spec):
    """Exact (H(Y), I(Y;X_joint), [I(Y;X_i) for each i], Δ_struct, max_i I)."""
    levels = spec["levels"]
    k = len(levels)
    states = 1
    for n in levels:
        states *= n
    if states > MAX_STATES:
        raise ValueError("joint feature space too large to enumerate: %d" % states)
    w = Fraction(1, states)
    pY = [Fraction(0), Fraction(0)]
    pXY = {}                      # (x tuple) -> y
    marg = [dict() for _ in range(k)]   # i -> {(xi, y): prob}
    for x in itertools.product(*[range(n) for n in levels]):
        y = y_of(spec["y"], x)
        pY[y] += w
        pXY[x] = y
        for i in range(k):
            marg[i][(x[i], y)] = marg[i].get((x[i], y), Fraction(0)) + w
    HY = _H(pY)
    # Y is a deterministic function of x: H(Y | X_joint) = 0, so I(Y; X_joint) = H(Y); computed from the joint anyway:
    HYgX = 0.0
    for x, y in pXY.items():
        HYgX += 0.0   # P(y|x) = 1 for every x
    I_joint = HY - HYgX
    I_single = []
    for i in range(k):
        px = {}
        for (xi, y), p in marg[i].items():
            px[xi] = px.get(xi, Fraction(0)) + p
        H_cond = 0.0
        for xi, pxi in px.items():
            cond = [marg[i].get((xi, y), Fraction(0)) / pxi for y in (0, 1)]
            H_cond += float(pxi) * _H(cond)
        I_single.append(HY - H_cond)
    mx = max(I_single)
    return {"H_Y": HY, "I_joint": I_joint, "I_single": I_single, "max_I_single": mx, "delta_struct": I_joint - mx}


if __name__ == "__main__":
    import json, sys
    print(json.dumps(information(json.load(open(sys.argv[1]))), sort_keys=True))
