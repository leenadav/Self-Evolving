#!/usr/bin/env python3
"""F8 window sweep (F8_PREREGISTRATION.md). usage: f8_sweep.py CASES OUT_JSON   (fixtures, tuning half, veto only)"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from transferx import data, run, split, stats, learner, kb as kbm, learner5 as L5  # noqa: E402
import run_stage_b as B  # noqa: E402

WS = (24, 96, 192, 512, 2000)
ARMS = ("PC1", "A0-rand", "A0-first", "A0-run")


def sweep_family(msgs, name, q, ws=WS):
    out = {}
    for W in ws:
        learner.WMAX = W
        learner.BUDGET = 6 * W
        cell = {}
        for n in stats.GRID:
            row = {}
            for arm in ARMS:
                rec, ab = [], 0
                for j in range(run.N_RESAMPLE):
                    train, test = run.split(msgs, name, n, j)
                    rng = random.Random(run.seed_of("f8", arm, name, W, n, j))
                    mod, _ = L5.learn5(train, B.make_rank(arm, None, rng, msgs, None), q)
                    rec.append(run.recall(mod, test))
                    ab += mod is None
                row[arm] = {"recall": sum(rec) / len(rec), "abstain": ab / float(run.N_RESAMPLE)}
            rec, ab = [], 0
            for j in range(run.N_RESAMPLE):
                train, test = run.split(msgs, name, n, j)
                mod, _ = learner.learn(train, kbm.KB(), "uniform")
                rec.append(run.recall(mod, test))
            row["v2c_scratch"] = {"recall": sum(rec) / len(rec)}
            cell[n] = row
        out[W] = cell
        print(name, W, flush=True)
    learner.WMAX = 24
    learner.BUDGET = 400
    return out


def evaluate(res, clusters_of, ws=WS):
    """res[family][W][n][arm]. Returns per-W cluster headroom, survivors, K1, K2."""
    fams = sorted(res)
    summ = {}
    for W in ws:
        per_f = {}
        for f in fams:
            au = {a: sum(res[f][W][n][a]["recall"] for n in stats.GRID) / len(stats.GRID) for a in ARMS}
            per_f[f] = au
        clusters = sorted({clusters_of[f] for f in fams})
        ch = {}
        for c in clusters:
            fs = [f for f in fams if clusters_of[f] == c]
            means = {a: sum(per_f[f][a] for f in fs) / len(fs) for a in ARMS[1:]}
            best = max(means, key=means.get)
            keep = [f for f in fs if per_f[f][best] <= stats.CEILING]
            ch[c] = {"best_scratch": best, "surviving_families": keep,
                     "headroom": (sum(per_f[f]["PC1"] - per_f[f][best] for f in keep) / len(keep)) if keep else None}
        summ[W] = {"per_family_aulc": per_f, "clusters": ch,
                   "clusters_surviving_ceiling": sum(1 for v in ch.values() if v["headroom"] is not None),
                   "clusters_with_headroom_ge_0.10": sum(1 for v in ch.values() if v["headroom"] is not None and v["headroom"] >= 0.10)}
    return summ


def main():
    learner.SET_RULE = "v2c"
    learner.set_variant("v2c")
    cases, outp = sys.argv[1], sys.argv[2]
    fa = data.load_families(cases)
    cm, f2c = data.load_clusters()
    tuning, _ = split.halves(f2c, fa)
    fams = {f: fa[f] for f in tuning}
    res = {}
    for f in tuning:
        q = L5.freq_table([x for g in run.pool_for(f, fams, f2c) for x in fams[g]])
        res[f] = sweep_family(fams[f], f, q)
    summ = evaluate(res, f2c)
    k1_fams = [f for f in ("kerberos", "onc-rpc", "ldap") if res[f][2000][4]["PC1"]["abstain"] > 0.5]
    k1 = len(k1_fams) >= 2
    k2 = {W: summ[W]["clusters_with_headroom_ge_0.10"] < 3 for W in WS if W >= 96}
    out = {"scope": "fixtures, tuning half, veto only", "windows": WS, "learner_hash": split.learner_hash(),
           "raw": {f: {str(W): {str(n): v for n, v in res[f][W].items()} for W in res[f]} for f in res},
           "summary": {str(W): v for W, v in summ.items()},
           "K1_abstention_gt_0.5_at_W2000_n4": {"families": k1_fams, "fires": k1},
           "K2_fewer_than_3_clusters_headroom_ge_0.10": {str(W): v for W, v in k2.items()},
           "K2_fires": any(k2.values()), "K3": "not evaluable: fixtures expose no seed",
           "veto": k1 or any(k2.values()), "can_support_go": False}
    json.dump(out, open(outp, "w"), indent=1)
    print(json.dumps({k: out[k] for k in ("K1_abstention_gt_0.5_at_W2000_n4", "K2_fewer_than_3_clusters_headroom_ge_0.10", "veto")}, indent=1))
    for W in WS:
        s = summ[W]
        print(W, "survive", s["clusters_surviving_ceiling"], "headroom>=.10", s["clusters_with_headroom_ge_0.10"],
              {c: (round(v["headroom"], 3) if v["headroom"] is not None else None) for c, v in s["clusters"].items()})


if __name__ == "__main__":
    main()
