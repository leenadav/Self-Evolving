"""Observation planning: probabilities may ORDER candidates, never eliminate them, and a fixed boundary-aware share of observations is kept beside anything uncertainty-driven.
Target-free: a domain adapter supplies the candidate list, the scores and a pool of boundary-aware observations (length extremes, new framings, other lineages)."""
import random

BOUNDARY_SHARE = 0.25


def order_candidates(cands, score):
    """All candidates, most promising first (score descending, ties by original position). Nothing is dropped, whatever its score."""
    idx = sorted(range(len(cands)), key=lambda i: (-score(cands[i]), i))
    return [cands[i] for i in idx]


def plan_observations(n, uncertain, boundary_pool, seed, share=BOUNDARY_SHARE):
    """n observations: round(share*n) drawn from boundary_pool (a fixed, seeded draw, no scores involved) and the rest taken from `uncertain` in the given order.
    Returns [(source, observation)] with source 'boundary' or 'uncertain'. If a list is short the other fills the gap but the boundary share is never below the fixed count while the pool has items."""
    k = min(int(round(share * n)), len(boundary_pool))
    rng = random.Random("evo-observe:%s" % (seed,))
    pool = list(boundary_pool)
    rng.shuffle(pool)
    out = [("boundary", x) for x in pool[:k]]
    rest = [("uncertain", x) for x in list(uncertain)[: n - k]]
    out += rest
    for x in pool[k:]:
        if len(out) >= n:
            break
        out.append(("boundary", x))
    return out[:n]
