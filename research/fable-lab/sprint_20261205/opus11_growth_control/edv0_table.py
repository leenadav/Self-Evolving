#!/usr/bin/env python3
"""Exact 64-check budget table for EDv0 (uses exact merge position from growth_sim.pos). stdlib only."""
import json, sys
from fractions import Fraction as Fr
sys.path.insert(0, __file__.rsplit("/", 1)[0]); from growth_sim import pos
B = 64; BIG = 10**6; rows = []
def mx(pred, hi=400):
    best = None
    for m in range(1, hi):
        if pred(m): best = m
    return best
for rG in (8, 16, 32, 48, 56, 64, 88):
    for eps in (Fr(1, 8), Fr(1, 4), Fr(1, 2)):
        W = lambda m: [1-eps] + [eps/m]*m
        gen_fits = pos(0, rG, W(1), [BIG, BIG]) <= B          # independent of m up to rounding (shared eps)
        rows.append({"rank_generic": rG, "eps": str(eps), "generic_fits_any_m(shared_eps)": gen_fits,
                     "max_m_rank1_concept_fits": mx(lambda m: pos(1, 1, W(m), [BIG]+[9]*m) <= B),
                     "max_m_rank9_concept_fits": mx(lambda m: pos(1, 9, W(m), [BIG]+[9]*m) <= B),
                     "RR_max_m_generic_fits_L9": mx(lambda m: pos(0, rG, [Fr(1, m+1)]*(m+1), [BIG]+[9]*m) <= B) if rG <= B else None,
                     "RR_max_m_generic_fits_Linf": mx(lambda m: pos(0, rG, [Fr(1, m+1)]*(m+1), [BIG]*(m+1)) <= B) if rG <= B else None})
json.dump(rows, open(__file__.replace("edv0_table.py", "edv0_table.json"), "w"), indent=1)
print("rG eps genfits maxm_r1 maxm_r9 RR_L9 RR_Linf")
for r in rows: print(*r.values())
