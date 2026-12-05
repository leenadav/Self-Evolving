#!/usr/bin/env python3
"""W2-C part c: does hit-rate eviction (a learner-observable repair) undo the damage of 1/8 false admissions (N5)?
A library entry 'hits' when it covers a later ADMITTED fix before learning. Entries with 0 hits after `age` tasks are evicted.
Run: python3 -B attacks2c.py"""
import sys, os, math, json
from fractions import Fraction
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import evo_model as E

doms = (5, 6, 6, 8)
U = E.universe(doms)
sep = [(0, 1, None, None), (1, None, 2, None), (2, 3, None, 5), (3, None, None, 0)]


def run(rate, age, rmax=64, T=200, seed=7):
    eng = E.Engine(doms, "lgg", Fraction(1, 2), rmax, True)
    born, hits, costs, evicted = {}, {}, [], 0
    for t in range(T):
        order = E.shuffled(U, "ctx", seed, t)
        k = E.h64("mech", seed, t) % 4
        inst = [u for u in order if E.match(sep[k], u)]
        target = inst[E.h64("inst", seed, t) % len(inst)]
        gens, w = eng.plan(order)
        rec = []
        cost, _, found = E.edf_dovetail(gens, w, lambda u: u == target, record=rec)
        costs.append(cost)
        adm = rec[-1]
        if rate and E.h64("false", seed, t) % rate == 0:
            adm = U[E.h64("junk", seed, t) % len(U)]
        for p in eng.lib:
            if E.match(p, adm):
                hits[p] = hits.get(p, 0) + 1
        before = set(eng.lib)
        eng.learn(adm)
        for p in eng.lib:
            if p not in before:
                born[p] = t
                hits.setdefault(p, 0)
        if age is not None:
            keep = [p for p in eng.lib if not (hits.get(p, 0) == 0 and t - born.get(p, t) >= age)]
            evicted += len(eng.lib) - len(keep)
            eng.lib = keep
    prec = []
    for p in eng.lib:
        ins = [u for u in U if E.match(p, u)]
        prec.append(round(sum(any(E.match(m, u) for m in sep) for u in ins) / len(ins), 3))
    return {"total_cost": sum(costs), "last20_mean_cost": sum(costs[-20:]) / 20.0, "library_size": len(eng.lib),
            "mean_precision": round(sum(prec) / len(prec), 3) if prec else None, "evicted": evicted}


R = {"exact_labels_no_evict": run(0, None), "false_1in8_no_evict": run(8, None),
     "false_1in8_evict_age30": run(8, 30), "false_1in8_evict_age10": run(8, 10),
     "exact_labels_evict_age30": run(0, 30)}
with open(os.path.join(HERE, "attacks2c_results.json"), "w") as f:
    json.dump(R, f, indent=1, sort_keys=True)
print(json.dumps(R, indent=1, sort_keys=True))
