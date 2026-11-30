"""Chain planner (rev 6 (a)/(a2), Theorist's planting semantics, Plan A at |P_t| = 1). A plan is DATA: for each cycle a list of tasks, each task the list of primitive ids it plants (|P_t| = 1 here; one primitive per site).
Cycle 1 plants each of the h hubs twice and each of the d decoys once (2h + d = tasks per cycle); every task of cycle j >= 2 plants one hub, so each has >= 2 EARLIER-cycle planters (same-cycle plantings never count).
The pids are taken from a supplied list (the key holder's V gives them; the declared lists stay key-holder side). h, d and K are PARAMETERS of the spec, frozen there before any dev draw; the Theorist recommends h = 12, d = 8
(plan_stats.py has the counts). No pool, no seed other than the plan seed is used here."""
import random
import errors as E
import statistics

K, PER_CYCLE = 4, 32


def plan_a(pids, plan_seed, hubs=12, decoys=8, cycles=K, per_cycle=PER_CYCLE):
    E.require(2 * hubs + decoys == per_cycle, "cycle 1 has per_cycle plantings: 2h + d must equal it", E.PlanRefusal)
    E.require(len(pids) >= hubs + decoys, "V has too few primitives for this plan", E.PlanRefusal)
    rng = random.Random("taskgen2-chain-plan:%s" % plan_seed)
    chosen = rng.sample(list(pids), hubs + decoys)
    hub_ids, decoy_ids = chosen[:hubs], chosen[hubs:]
    c1 = [[h] for h in hub_ids] * 2 + [[x] for x in decoy_ids]
    rng.shuffle(c1)
    plan = [c1]
    for _ in range(cycles - 1):
        c = [[hub_ids[i % hubs]] for i in range(per_cycle)]
        rng.shuffle(c)
        plan.append(c)
    return {"cycles": plan, "hubs": hub_ids, "decoys": decoy_ids}


def plan_b(pids, plan_seed, hubs=16, decoys=32, cycles=K, per_cycle=PER_CYCLE):
    """|P_t| = 2 (CF's reading of rev 6 (a): one hub plus one fresh primitive). Cycle 1 has 2*per_cycle plantings: each hub twice (2h) and the rest decoys planted once (per_cycle*2 - 2h of the `decoys`);
    later tasks plant one hub (slot A, >= 2 earlier planters) and in slot B a not-yet-planted decoy while any are left, else another hub. Each task plants two DISTINCT primitives (one per site)."""
    E.require(2 * hubs <= 2 * per_cycle, "more hubs than cycle-1 slots allow", E.PlanRefusal)
    first_decoys = 2 * per_cycle - 2 * hubs
    E.require(first_decoys <= decoys, "not enough decoys for cycle 1", E.PlanRefusal)
    E.require(len(pids) >= hubs + decoys, "V has too few primitives for this plan", E.PlanRefusal)
    rng = random.Random("taskgen2-chain-plan-b:%s" % plan_seed)
    chosen = rng.sample(list(pids), hubs + decoys)
    hub_ids, decoy_ids = chosen[:hubs], chosen[hubs:]
    slots = [h for h in hub_ids] * 2 + decoy_ids[:first_decoys]
    for _ in range(1000):                         # shuffle until every cycle-1 task has two DISTINCT primitives
        rng.shuffle(slots)
        c1 = [[slots[2 * i], slots[2 * i + 1]] for i in range(per_cycle)]
        if all(x != y for x, y in c1):
            break
    else:
        raise E.PlanRefusal("cannot pair cycle-1 slots")
    left = list(decoy_ids[first_decoys:])
    plan = [c1]
    for _ in range(cycles - 1):
        c = []
        for i in range(per_cycle):
            a = hub_ids[rng.randrange(hubs)]
            b = left.pop() if left else next(h for h in rng.sample(hub_ids, hubs) if h != a)
            c.append([a, b])
        rng.shuffle(c)
        plan.append(c)
    return {"cycles": plan, "hubs": hub_ids, "decoys": decoy_ids}


def statistic(plan):
    """Plan statistic for the CF: per task of cycles >= 2, the number of EARLIER-cycle plantings of its best primitive: min, median, plus the best-constant share (largest share of any one primitive among all plantings)."""
    seen, best, total = {}, [], {}
    for c, tasks in enumerate(plan["cycles"]):
        if c >= 1:
            best += [max(seen.get(p, 0) for p in t) for t in tasks]
        for t in tasks:
            for p in t:
                seen[p] = seen.get(p, 0) + 1
                total[p] = total.get(p, 0) + 1
    n = sum(total.values())
    return {"min_earlier": min(best), "median_earlier": statistics.median(best), "best_constant_share": max(total.values()) / n,
            "distinct_planted": len(total), "plantings": n, "tasks_with_less_than_2": sum(b < 2 for b in best)}


def check(plan, per_cycle=PER_CYCLE):
    """Hard constraints; raises PlanRefusal. One primitive per site and per task here (|P_t| = 1); every later task has a primitive with >= 2 earlier planters; tasks per cycle fixed."""
    seen = {}
    for c, tasks in enumerate(plan["cycles"]):
        E.require(len(tasks) == per_cycle, "wrong number of tasks in a cycle", E.PlanRefusal)
        for t in tasks:
            E.require(1 <= len(t) == len(set(t)) <= 2, "a task plants one or two DISTINCT primitives", E.PlanRefusal)
            if c >= 1:
                E.require(max(seen.get(p, 0) for p in t) >= 2, "a task without 2 earlier planters", E.PlanRefusal)
        for t in tasks:
            for p in t:
                seen[p] = seen.get(p, 0) + 1
    return True
