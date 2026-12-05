#!/usr/bin/env python3
"""Item 12 robustness: the library-growth harm under OBSERVATIONAL-EQUIVALENCE pruning (BFS over behaviours on XS).
Cost = candidate programs generated (each frontier behaviour x each library symbol) until the target behaviour appears."""
import json
L0 = {"inc": lambda x: x + 1, "dbl": lambda x: 2 * x, "neg": lambda x: -x}
XS = (0, 1, 2, 3, 5)
def oe_cost(lib, target, max_depth=8):
    seen = {XS}; frontier = [XS]; cost = 0
    if target == XS: return 0
    for _ in range(max_depth):
        nxt = []
        for beh in frontier:
            for f in lib.values():
                cost += 1
                b = tuple(f(v) for v in beh)
                if b == target: return cost
                if b not in seen and max(abs(v) for v in b) < 10**6:
                    seen.add(b); nxt.append(b)
        frontier = nxt
    return None
def chain(names, x):
    for n in names: x = L0[n](x)
    return x
concepts = [("c1", lambda x: 2 * (x + 1), ["inc", "dbl"]), ("c2", lambda x: -(2 * x) + 1, ["dbl", "neg", "inc"]),
            ("c3", lambda x: 2 * (2 * (x + 1)), ["inc", "dbl", "dbl"]), ("c4", lambda x: -(4 * x), ["neg", "dbl", "dbl"])]
T1 = tuple(chain(["neg", "inc", "inc", "dbl", "inc"], x) for x in XS)
lib = dict(L0); rows = [{"k": 0, "T1_cost": oe_cost(lib, T1)}]
for name, f, mot in concepts:
    m = tuple(chain(mot, x) for x in XS)
    before = oe_cost(lib, m); lib[name] = f; after = oe_cost(lib, m)
    rows.append({"k": len(lib) - 3, "added": name, "motivating_before": before, "motivating_after": after,
                 "verified_useful": after < before, "T1_cost": oe_cost(lib, T1)})
print(json.dumps(rows))
