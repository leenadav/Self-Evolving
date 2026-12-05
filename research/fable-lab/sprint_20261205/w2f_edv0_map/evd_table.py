#!/usr/bin/env python3
"""W2-F check: earliest-virtual-deadline merge of MAIN (weight 1-eps) and GENERIC (weight eps) under EDv0's per-gap
candidate budget (64 cap - m1_observation - probe - submission reserve = 61). Deterministic, stdlib only.
Prints, per eps: generic ranks reached within 61, the position at which MAIN rank r is tested (exact simulation vs the
ceil(r/(1-eps)) bound), and the predicted checks on the 8 recorded gaps (RESULTS.md:79-97: 7 gaps fixed at MAIN rank 1
with 4 checks each, S4-1 with 5 candidates built and 12 checks)."""
import math
from fractions import Fraction as Fr

CAND = 61


def merge(eps, n_main, n_gen):
    """Order of (gen, rank) tested; k-th item of g has deadline k/w_g; ties go to MAIN; eps=0 -> MAIN only."""
    w = {"MAIN": 1 - eps, "GEN": eps}
    k = {"MAIN": 0, "GEN": 0}
    n = {"MAIN": n_main, "GEN": n_gen}
    out = []
    while True:
        best = None
        for g in ("MAIN", "GEN"):
            if w[g] == 0 or k[g] >= n[g]:
                continue
            d = Fr(k[g] + 1) / w[g]
            if best is None or d < best[0]:
                best = (d, g)
        if best is None:
            return out
        g = best[1]
        k[g] += 1
        out.append((g, k[g]))


def main():
    for eps in (Fr(0), Fr(1, 16), Fr(1, 8), Fr(1, 4), Fr(1, 2)):
        order = merge(eps, 200, 200)
        first61 = order[:CAND]
        gen_reached = sum(1 for g, _ in first61 if g == "GEN")
        pos = {}
        for i, (g, r) in enumerate(order, 1):
            if g == "MAIN":
                pos[r] = i
        rows = []
        for r in (1, 3, 5, 48):
            bound = math.ceil(r / (1 - eps))
            rows.append("r=%d at %d (bound %d)%s" % (r, pos[r], bound, "" if pos[r] <= bound else " VIOLATED"))
        # 8-gap prediction: 3 fixed checks (obs, probe, submission) + candidates up to the fix
        rank1 = 7 * (3 + pos[1])
        s41 = 12 - 5 + pos[5]
        print("eps=%-5s generic ranks within 61: %2d | %s | 8-gap checks: %d" % (eps, gen_reached, "; ".join(rows), rank1 + s41))


if __name__ == "__main__":
    main()
