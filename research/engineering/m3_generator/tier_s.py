"""Tier S (rev 6.1) draws: parity tasks on the M3 generator. PROPOSAL, nothing frozen.

draw_tier_s(seed, kind) -> m3_bundle.Task
  kind "chain":   shape key 13 or 14 (parity of bit 0 over 2 or 3 parsed fields), chosen by the seed with equal probability; recipe = (add-parity-clause, one of the six value rules, uniform)
  kind "placebo": shape key 15 (P0: one field, no interaction), same flat marginals, same recipe table
The key and the value rule are drawn independently, so I(key; (vrule, off)) = 0 exactly under this table (the true fix is always at offset 0 for every key); recipe_information() computes it.
Everything else (family, engine, D) is the generator's, seeded by the draw. Public seeds only here: the key holder draws sealed seeds with the same code and his own table seed.
"""
import math
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from m3_common import rng_for, admissible, all_families, family_part, family_compatible, PARITY_KEYS, parity_combos   # noqa: E402
import m3_task as T   # noqa: E402
from m3_bundle import Task   # noqa: E402

CHAIN_KEYS = (13, 14)
PLACEBO_KEY = 15
RECIPES = {k: [r for r in admissible(k)] for k in PARITY_KEYS}   # six per key, one kind, all value rules


def recipe_table(kind):
    """{(key, recipe): probability}. Chain: keys 13 and 14 with 1/2 each, recipes uniform over the six value rules; placebo: key 15, uniform recipes."""
    keys = CHAIN_KEYS if kind == "chain" else (PLACEBO_KEY,)
    return {(k, r): 1.0 / (len(keys) * len(RECIPES[k])) for k in keys for r in RECIPES[k]}


def recipe_information(kind="chain"):
    """I(key; (vrule, off)) in bits, exact, from the draw table. The true fix of every task is (site, its recipe, offset 0), so off is constant and the pair carries only the value rule."""
    tab = recipe_table(kind)
    pk, pv, pj = {}, {}, {}
    for (k, r), p in tab.items():
        pk[k] = pk.get(k, 0) + p
        pv[r[1]] = pv.get(r[1], 0) + p
        pj[(k, r[1])] = pj.get((k, r[1]), 0) + p
    return sum(p * math.log2(p / (pk[k] * pv[v])) for (k, v), p in pj.items() if p > 0)


def draw_tier_s(seed, kind="chain", part="D", tries=60):
    """Draw one task; Infeasible draws are redrawn with the next attempt index (the count is returned as task.draw_attempts)."""
    for attempt in range(tries):
        rng = rng_for("tier-s", kind, part, seed, attempt)
        tab = recipe_table(kind)
        items = sorted(tab.items(), key=lambda kv: (kv[0][0], kv[0][1]))
        x, acc, pick = rng.random(), 0.0, items[-1][0]
        for kr, p in items:
            acc += p
            if x < acc:
                pick = kr
                break
        key, recipe = pick
        fams = [f for f in all_families() if family_part(f) == part and family_compatible(f, key)]
        fam = fams[rng.randrange(len(fams))]
        try:
            task = Task(fam, rng.randrange(1, 10 ** 6), key, recipe)
        except T.Infeasible:
            continue
        task.draw_attempts = attempt + 1
        return task
    raise T.Infeasible("tier S draw %s/%s infeasible in %d tries" % (kind, seed, tries))


def true_guard(task):
    """The true engine's guard at the gap site: {"fields", "c", "key"}."""
    return task.mE["kinds"][task.site["kind_i"]]["guards"][task.site["gi"]]


def statistics_spec(task):
    """The task's statistics spec for the exact Δ_struct script: one flat binary feature (bit 0) per parity field, Y = the true engine's accept of the parity clause."""
    g = true_guard(task)
    return {"levels": [2] * len(g["fields"]), "y": {"type": "parity", "c": 1 - g["c"]}}   # accept iff XOR == c  <=>  parity + (1 - c) is even; c is folded into the XOR offset
