#!/usr/bin/env python3
"""W2-C part b: (i) T2 fails for behavioural-class targets; (ii) the PI knowledge measure ranks a lookup table
above the exact mechanism schemas on in-distribution future tasks. Run: python3 -B attacks2b.py"""
import sys, os, math, json, itertools
sys.dont_write_bytecode = True
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import evo_model as E

R = {}
# (i) targets = equivalence classes of candidates (many syntactic fixes, one behaviour)
U = ["a1", "a2", "b"]
cls = {"A": {"a1", "a2"}, "B": {"b"}}
def class_costs(order):
    return {k: 1 + min(order.index(u) for u in s) for k, s in cls.items()}
R["T2_class_targets"] = {" ".join(o): round(sum(math.log2(c) for c in class_costs(list(o)).values()), 4)
                         for o in itertools.permutations(U)}
# larger: 1440 candidates in 180 classes of 8 (attribute 3 unobserved); compare two orders
doms = (5, 6, 6, 8)
UU = E.universe(doms)
def cls_sum(order):
    first = {}
    for i, u in enumerate(order):
        first.setdefault(u[:3], i + 1)
    return round(sum(math.log2(c) for c in first.values()), 3), sum(c <= 64 for c in first.values())
R["T2_class_targets_1440"] = {"hash_order_(sum_log2, classes_within_64)": cls_sum(E.shuffled(UU, "z")),
                              "dedup_order_(one_per_class_first)": cls_sum(sorted(UU, key=lambda u: (u[3], E.h64("z", u)))),
                              "lexicographic_order": cls_sum(UU)}

# (ii) knowledge measure: lgg schemas vs memorize lookup, evaluated on future tasks from the SAME world
sep = [(0, 1, None, None), (1, None, 2, None), (2, 3, None, 5), (3, None, None, 0)]
engines = {m: E.Engine(doms, m) for m in ("lgg", "memorize")}
for t in range(200):
    order = E.shuffled(UU, "ctx", 7, t)
    k = E.h64("mech", 7, t) % 4
    inst = [u for u in order if E.match(sep[k], u)]
    tg = inst[E.h64("inst", 7, t) % len(inst)]
    for e in engines.values():
        e.learn(tg)
gen = E.Engine(doms, "generic")
fut = []
for t in range(200, 260):  # 60 future tasks, same generator as the training stream
    order = E.shuffled(UU, "ctx", 7, t)
    k = E.h64("mech", 7, t) % 4
    inst = [u for u in order if E.match(sep[k], u)]
    fut.append((order, inst[E.h64("inst", 7, t) % len(inst)]))
out = {}
for m, e in engines.items():
    bits = sum(math.log2(gen.solve(o, tg)) - math.log2(e.solve(o, tg)) for o, tg in fut)
    out[m] = {"bits_saved_on_60_future_tasks": round(bits, 2), "library_size": len(e.lib)}
# same libraries on future tasks from a shifted world (fresh instances of the same mechanisms only:
# targets never seen in training)
seen = set(tuple(p) for p in engines["memorize"].lib)
fut2 = [(o, tg) for o, tg in fut if tg not in seen]
for m, e in engines.items():
    bits = sum(math.log2(gen.solve(o, tg)) - math.log2(e.solve(o, tg)) for o, tg in fut2)
    out[m]["bits_on_future_tasks_with_unseen_targets"] = round(bits, 2)
out["n_future_unseen"] = len(fut2)
R["knowledge_measure_lookup_vs_schema"] = out
with open(os.path.join(HERE, "attacks2b_results.json"), "w") as f:
    json.dump(R, f, indent=1, sort_keys=True)
print(json.dumps(R, indent=1, sort_keys=True))
