#!/usr/bin/env python3
"""Adds to results/headroom.json: share of v2c scratch templates (all identical positions constant) that would
also pass the frequency-null certificate. usage: headroom_v2c_freq.py CASES"""
import json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from transferx import data, run, split, stats, learner, kb as kbm, learner5 as L5  # noqa: E402

fa = data.load_families(sys.argv[1])
cm, f2c = data.load_clusters()
tuning, _ = split.halves(f2c, fa)
fams = {f: fa[f] for f in tuning}
learner.SET_RULE = "v2c"
learner.set_variant("v2c")
P = os.path.join(HERE, "results", "headroom.json")
R = json.load(open(P))
for t in tuning:
    q = L5.freq_table([x for f in run.pool_for(t, fams, f2c) for x in fams[f]])
    for n in stats.GRID:
        ok = ab_u = 0
        for j in range(run.N_RESAMPLE):
            train, _ = run.split(fams[t], t, n, j)
            mod, _s = learner.learn(train, kbm.KB(), "uniform")
            if mod is None:
                ab_u += 1
            elif L5.bits_freq(mod, q) >= L5.CERT_BITS:
                ok += 1
        R["families"][t][str(n)]["v2c_scratch"]["pass_freq_cert_share"] = ok / float(run.N_RESAMPLE)
json.dump(R, open(P, "w"), indent=1)
for t in tuning:
    print(t, [R["families"][t][str(n)]["v2c_scratch"]["pass_freq_cert_share"] for n in stats.GRID])
