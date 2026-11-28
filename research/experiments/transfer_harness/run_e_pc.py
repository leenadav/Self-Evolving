#!/usr/bin/env python3
"""PC1 / PC2 (F-8) for learner v3 on the TUNING half. Descriptive: P-E1a had already failed (E stopped by T-1b).
usage: run_e_pc.py CASES OUT"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transferx import data, run3, split, stats  # noqa: E402


def main():
    cases, out = sys.argv[1], sys.argv[2]
    fams = data.load_families(cases)
    cm, f2c = data.load_clusters()
    tune, rep = split.halves(f2c, fams)
    a0u = run3.run_scratch3(fams, tune, "uniform")
    a0f = run3.run_scratch3(fams, tune, "freq")
    res = {"half": "tuning", "learner": "v3 (E)", "comparators": "A0-expr uniform (primary), A0-expr freq",
           "ceiling_rule": "A0-expr AULC > 0.90 excluded", "arms": {}}
    for arm in ("PC1", "PC2"):
        r = run3.run_arm3(fams, f2c, tune, tune, None, arm)
        for cname, a0 in (("uniform", a0u), ("freq", a0f)):
            by = {}
            for f in tune:
                if a0u[f]["aulc"] > stats.CEILING:
                    continue
                by.setdefault(f2c[f], []).append(stats.rho(r[f]["aulc"], a0[f]["aulc"]))
            d_c = {c: sum(v) / len(v) for c, v in by.items()}
            mean = sum(d_c.values()) / len(d_c)
            pos = sum(1 for v in d_c.values() if v > 0)
            res["arms"]["%s_vs_A0e_%s" % (arm, cname)] = {"per_cluster_rho": d_c, "mean_cluster_rho": mean,
                                                           "clusters_positive": pos, "n_clusters": len(d_c),
                                                           "PC1_pass": (mean >= 0.25 and pos >= len(d_c) - 1) if arm == "PC1" else None}
        res["arms"][arm + "_aulc"] = {f: r[f]["aulc"] for f in tune}
        res["arms"][arm + "_evals_mean"] = {f: r[f]["evals_mean"] for f in tune}
    json.dump(res, open(out, "w"), indent=1, sort_keys=True)
    for k, v in res["arms"].items():
        if "per_cluster_rho" in v:
            print(k, "mean %+.3f positive %d/%d pass=%s" % (v["mean_cluster_rho"], v["clusters_positive"], v["n_clusters"], v["PC1_pass"]),
                  {c: round(x, 3) for c, x in v["per_cluster_rho"].items()})


if __name__ == "__main__":
    main()
