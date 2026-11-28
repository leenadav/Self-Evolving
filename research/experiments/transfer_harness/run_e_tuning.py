#!/usr/bin/env python3
"""P-E1a: tuning half only, A0-expr (uniform and frequency order) vs A0 under v2c. No KB arm. usage: run_e_tuning.py CASES OUT"""
import json
import os
import sys

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from transferx import data, run, run3, split, stats, learner  # noqa: E402


def main():
    cases, out = sys.argv[1], sys.argv[2]
    fams = data.load_families(cases)
    cm, f2c = data.load_clusters()
    tune, rep = split.halves(f2c, fams)
    learner.SET_RULE = "v2c"
    run.clear_cache()
    a0 = run.run_scratch(fams, tune, order="uniform")            # v2c
    e_u = run3.run_scratch3(fams, tune, "uniform")
    e_f = run3.run_scratch3(fams, tune, "freq")
    diff_u = {f: e_u[f]["aulc"] - a0[f]["aulc"] for f in tune}
    diff_f = {f: e_f[f]["aulc"] - a0[f]["aulc"] for f in tune}
    res = {"half": "tuning", "families": tune, "A0_v2c": {f: a0[f]["aulc"] for f in tune},
           "A0e_uniform": {f: e_u[f]["aulc"] for f in tune}, "A0e_freq": {f: e_f[f]["aulc"] for f in tune},
           "diff_uniform": diff_u, "diff_freq": diff_f,
           "mean_diff_uniform": sum(diff_u.values()) / len(tune), "mean_diff_freq": sum(diff_f.values()) / len(tune),
           "abstain_max": {f: max(e_u[f]["abstain"].values()) for f in tune},
           "evals_mean_uniform": {f: e_u[f]["evals_mean"] for f in tune},
           "evals_mean_freq": {f: e_f[f]["evals_mean"] for f in tune},
           "P_E1a_rule": "mean AULC(A0-expr) - AULC(A0 v2c) >= +0.05 over the tuning families; comparator order: uniform (primary), freq beside it"}
    res["P_E1a_met_uniform"] = res["mean_diff_uniform"] >= 0.05
    res["P_E1a_met_freq"] = res["mean_diff_freq"] >= 0.05
    json.dump(res, open(out, "w"), indent=1, sort_keys=True)
    for f in tune:
        print("%-9s v2c %.3f  E-uniform %.3f  E-freq %.3f  abst %.2f" % (f, a0[f]["aulc"], e_u[f]["aulc"], e_f[f]["aulc"], res["abstain_max"][f]))
    print("mean diff uniform %+.3f freq %+.3f" % (res["mean_diff_uniform"], res["mean_diff_freq"]))


if __name__ == "__main__":
    main()
