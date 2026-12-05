#!/usr/bin/env python3
"""Opus 4 vs opus2 rsynth.py: dev examples are generated with plants() of the TARGET (rsynth.py:116-122, 537), i.e. inputs
placed at the target's own constants (+-small offsets). For every 'const' knockout, count the constant values c in
[0,300] such that T[c] (target with that one constant replaced) is consistent with dev. 1 = dev alone identifies the
true constant (a teaching set built from the answer). Compare with dev generated from the DEFICIENT program's plants
(what a learner-side generator could lawfully do). Snapshot import; writes nothing."""
import importlib.util, os, sys, json
sys.dont_write_bytecode = True
here = os.path.dirname(os.path.abspath(__file__))
spec = importlib.util.spec_from_file_location("rs", os.path.join(here, "copied", "rsynth_opus2_snapshot.py"))
rs = importlib.util.module_from_spec(spec); spec.loader.exec_module(rs)
def n_consistent(T, P, dev):
    diff = [p for (p, t) in rs.nodes(T) if t[0] == 'int' and rs.get(P, p) != t]
    if len(diff) != 1: return None
    path = diff[0]
    return sum(all(rs.run(rs.put(T, path, rs.I(c)), x) == y for x, y in dev) for c in range(0, 301))
res = {"target_planted_dev": {}, "deficient_planted_dev": {}}
for si, T in enumerate(rs.SEEDS):
    devT = [(x, rs.run(T, x)) for x in rs.gen_inputs(T, 1000 + si, 40)]
    ks = rs.knockouts(T, devT)
    for j, P in enumerate(ks.get('const', [])):
        devP = [(x, rs.run(T, x)) for x in rs.gen_inputs(P, 1000 + si, 40)]   # same seed, learner-side plants
        a, b = n_consistent(T, P, devT), n_consistent(T, P, devP)
        res["target_planted_dev"][a] = res["target_planted_dev"].get(a, 0) + 1
        res["deficient_planted_dev"][b] = res["deficient_planted_dev"].get(b, 0) + 1
print(json.dumps({"histogram_of_#consistent_constants (1 = identified by dev alone)": res}, default=str))
