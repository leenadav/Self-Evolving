#!/usr/bin/env python3
"""Per-cluster rho of Stage B arms against the stronger v5p scratch arm (chosen per cluster after the fact; biases
against transfer, F-11 section 3). Applies the F-8 positive-control rule. usage: analyze_stage_b.py STAGE_B_JSON OUT_JSON"""
import json
import sys
import os

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transferx import data, stats  # noqa: E402

R = json.load(open(sys.argv[1]))
cm, f2c = data.load_clusters()
fams = R["families"]
clusters = sorted({f2c[f] for f in fams})
arms = R["arms"]
scr = [a for a in ("A0-rand", "A0-first", "A0-run") if a in arms]
out = {"clusters": clusters, "stronger_scratch": {}, "rho": {}, "ceiling_excluded_families": []}
for c in clusters:
    fs = [f for f in fams if f2c[f] == c]
    means = {a: sum(arms[a][f]["aulc"] for f in fs) / len(fs) for a in scr}
    out["stronger_scratch"][c] = max(means, key=means.get)
base = {f: arms[out["stronger_scratch"][f2c[f]]][f]["aulc"] for f in fams}
out["ceiling_excluded_families"] = [f for f in fams if base[f] > stats.CEILING]
for a in arms:
    if a in scr:
        continue
    per_c = {}
    for c in clusters:
        v = [stats.rho(arms[a][f]["aulc"], base[f]) for f in fams if f2c[f] == c and base[f] <= stats.CEILING]
        per_c[c] = sum(v) / len(v) if v else None
    ok = [x for x in per_c.values() if x is not None]
    out["rho"][a] = {"per_cluster": per_c, "mean": sum(ok) / len(ok), "positive_clusters": sum(x > 0 for x in ok),
                     "non_ceiling_clusters": len(ok)}
if "PC1" in out["rho"]:
    p1, ok1 = out["rho"]["PC1"], None
    ok1 = p1["mean"] >= 0.25 and p1["positive_clusters"] >= p1["non_ceiling_clusters"] - 1
    out["PC1_pass"] = ok1
if "PC2" in out["rho"]:
    out["PC2_near_zero"] = abs(out["rho"]["PC2"]["mean"]) <= 0.05
out["absolute_aulc_per_family"] = {a: {f: arms[a][f]["aulc"] for f in fams} for a in arms}
v2c = "results/variant_selection_v4_a.json"
if os.path.exists(v2c):
    j = json.load(open(v2c))["candidates"]["v2c"]["a0"]
    out["absolute_aulc_per_family"]["v2c_A0"] = {f: j[f]["aulc"] for f in fams}
    out["F10_selected_variant"] = "none selected (v4a below the 0.02 rule; v4b/v4c not run)"
json.dump(out, open(sys.argv[2], "w"), indent=1)
print(json.dumps({k: out[k] for k in out if k != "absolute_aulc_per_family"}, indent=1))
