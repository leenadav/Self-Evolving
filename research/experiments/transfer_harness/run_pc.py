#!/usr/bin/env python3
"""Positive control (registered in GATE_REGISTRATION.md section 3). usage: run_pc.py CASES OUT [v2c]"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transferx import data, run, stats, learner  # noqa: E402


def main():
    cases, out = sys.argv[1], sys.argv[2]
    ver = sys.argv[3] if len(sys.argv) > 3 else "v2c"
    learner.SET_RULE = ver
    run.clear_cache()
    fams = data.load_families(cases)
    cm, f2c = data.load_clusters()
    dev = sorted(fams)
    a0 = run.run_scratch(fams, dev)
    pc = run.run_arm(fams, f2c, dev, None, "PC")
    by = {}
    for f in dev:
        by.setdefault(f2c[f], []).append(stats.rho(pc[f]["aulc"], a0[f]["aulc"]))
    d_c = {c: sum(v) / len(v) for c, v in by.items()}
    mean = sum(d_c.values()) / len(d_c)
    pos = sum(1 for v in d_c.values() if v > 0)
    res = {"learner": ver, "registered_rule": "mean cluster rho >= 0.10 and >= 6 of 8 clusters positive",
           "per_cluster_rho": d_c, "mean_cluster_rho": mean, "clusters_positive": pos,
           "pass": mean >= 0.10 and pos >= 6,
           "per_target": {f: {"A0": a0[f]["aulc"], "PC": pc[f]["aulc"]} for f in dev}}
    json.dump(res, open(out, "w"), indent=1, sort_keys=True)
    print(ver, "mean cluster rho %.4f, positive %d/8, pass=%s" % (mean, pos, res["pass"]))


if __name__ == "__main__":
    main()
