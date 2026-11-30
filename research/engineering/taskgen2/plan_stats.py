"""Counts only (no pool, no vocabulary of the key holder, no seed beyond the printed one): plan statistics of two chain plans for the Theorist's hub/decoy proposal.
For each task of cycles 2-4: the number of EARLIER-cycle plantings of its best primitive (max over P_t). Run: python3 plan_stats.py"""
import random, statistics, sys


def stats(plan):
    """plan: list of cycles; each cycle a list of tasks; a task is a list of primitive ids. Returns (min, median, p10, share of tasks with best >= 2) over cycles 2-4."""
    seen, best = {}, []
    for c, tasks in enumerate(plan):
        if c >= 1:
            for t in tasks:
                best.append(max(seen.get(p, 0) for p in t))
        for t in tasks:
            for p in t:
                seen[p] = seen.get(p, 0) + 1   # counted AFTER the cycle: same-cycle plantings never count
        # the loop above adds this cycle's plantings only after the whole cycle was scored
    best.sort()
    return min(best), statistics.median(best), best[len(best) // 10], sum(b >= 2 for b in best) / len(best)


def design_a(rng, hubs, decoys):
    """|P_t| = 1. Cycle 1: `hubs` hubs planted twice each and `decoys` one-off decoys (2*hubs + decoys = 32); cycles 2-4 plant hubs only (a decoy has no earlier planter)."""
    assert 2 * hubs + decoys == 32
    c1 = [["h%d" % i] for i in range(hubs)] * 2 + [["x%d" % i] for i in range(decoys)]
    rng.shuffle(c1)
    plan = [c1]
    for _ in range(3):
        plan.append([["h%d" % (i % hubs)] for i in range(32)])
    return plan


def design_b(rng, hubs=32, decoy_slots=32, pool=32):
    """|P_t| = 2. Cycle 1: each task plants two hubs (every hub twice). Cycles 2-4: slot A reuses a hub, slot B is a decoy planted once (decoy_slots of the 96 tasks) or another hub."""
    c1 = []
    hs = ["h%d" % i for i in range(hubs)] * 2
    rng.shuffle(hs)
    c1 = [[hs[2 * i], hs[2 * i + 1]] for i in range(32)]
    plan = [c1]
    slotsB = ["x%d" % i for i in range(decoy_slots)] + ["h%d" % (i % hubs) for i in range(96 - decoy_slots)]
    rng.shuffle(slotsB)
    k = 0
    for _ in range(3):
        cyc = []
        for i in range(32):
            a = "h%d" % rng.randrange(hubs)
            b = slotsB[k]; k += 1
            cyc.append([a, b] if b != a else [a, "h%d" % ((int(a[1:]) + 1) % hubs)])
        plan.append(cyc)
    return plan


if __name__ == "__main__":
    rng = random.Random("taskgen2-plan-stats-dev-1")
    print("seed taskgen2-plan-stats-dev-1 (counts only)")
    for name, plan in [("A |P|=1, 16 hubs, 0 decoys", design_a(rng, 16, 0)), ("A |P|=1, 12 hubs, 8 decoys", design_a(rng, 12, 8)), ("A |P|=1, 8 hubs, 16 decoys", design_a(rng, 8, 16)),
                       ("B |P|=2, 32 hubs, 32 decoy slots", design_b(rng))]:
        mn, md, p10, ok = stats(plan)
        used = len({p for cyc in plan for t in cyc for p in t})
        hubs_used = len({p for cyc in plan for t in cyc for p in t if p[0] == "h"})
        print("%-36s distinct primitives planted %2d (hubs %2d); best-primitive earlier plantings, cycles 2-4: min %d, median %.1f, p10 %d, share with >= 2: %.2f" % (name, used, hubs_used, mn, md, p10, ok))
