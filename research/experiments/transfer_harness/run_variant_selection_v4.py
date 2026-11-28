#!/usr/bin/env python3
"""Selection of v4a/v4b/v4c vs v2c on the tuning half, A0 only (SELECTION_V4_PREREG.md).
usage: run_variant_selection_v4.py CASES_JSON OUT_JSON VARIANT [VARIANT...]
v4b / v4c are refused unless config/f10_c4_passed.json exists (falsifier's C4 certificate pass)."""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from transferx import data, run, stats, learner, split, gate  # noqa: E402

C4 = os.path.join(HERE, "config", "f10_c4_passed.json")


def share(fams, targets):
    out = {}
    for n in stats.GRID:
        r = v = 0
        for t in targets:
            for j in range(run.N_RESAMPLE):
                train, _ = run.split(fams[t], t, n, j)
                mod, _s = learner.learn(train, run.kbm.KB(), "uniform")
                if mod:
                    for s in mod["segs"]:
                        r += s[0] == "R"
                        v += s[0] == "V" and False
                    # R/(R+V) over non-CONST positions
                    v += sum(s[1] for s in mod["segs"] if s[0] == "V")
        out[n] = r / float(r + v) if r + v else 0.0
    return out


def negatives(fams, f2c, t, tuning):
    rng = random.Random(run.seed_of("neg", t))
    cross = [m for f in tuning if f2c[f] != f2c[t] for m in fams[f]]
    own = fams[t]
    syn = {"flip1": [], "window4": [], "trunc_tail": []}
    for _ in range(300):
        m = bytearray(rng.choice(own))
        m[rng.randrange(len(m))] = rng.randrange(256)
        syn["flip1"].append(bytes(m))
        m = bytearray(rng.choice(own))
        if len(m) >= 4:
            p = rng.randrange(len(m) - 3)
            m[p:p + 4] = bytes(rng.randrange(256) for _ in range(4))
        syn["window4"].append(bytes(m))
        m = rng.choice(own)
        k = rng.randrange(4, max(5, len(m) + 1))
        syn["trunc_tail"].append(bytes(m[:k]) + bytes(rng.randrange(256) for _ in range(rng.randrange(0, 8))))
    return {"cross_cluster": cross, **syn}


def spec(fams, f2c, targets, tuning):
    cnt = {}
    for t in targets:
        negs = negatives(fams, f2c, t, tuning)
        for j in range(run.N_RESAMPLE):
            train, _ = run.split(fams[t], t, 4, j)
            mod, _s = learner.learn(train, run.kbm.KB(), "uniform")
            for k, L in negs.items():
                c = cnt.setdefault(k, [0, 0])
                c[1] += len(L)
                if mod:
                    c[0] += sum(learner.accepts(mod, m) for m in L)
    tot_fa = sum(v[0] for v in cnt.values())
    tot_n = sum(v[1] for v in cnt.values())
    return {"per_class": {k: {"false_accept": v[0], "n": v[1]} for k, v in cnt.items()},
            "false_accept": tot_fa, "n": tot_n, "cp95_upper": gate.cp_upper(tot_fa, tot_n, 0.05)}


def main():
    cases, out, vs = sys.argv[1], sys.argv[2], sys.argv[3:]
    for v in vs:
        if v in ("v4b", "v4c") and not os.path.exists(C4):
            sys.exit("refused: %s needs config/f10_c4_passed.json (falsifier C4 pass), not present" % v)
    learner.SET_RULE = "v2c"
    fams = data.load_families(cases)
    cm, f2c = data.load_clusters()
    tuning, _rep = split.halves(f2c, fams)
    res = {"scope": "tuning half only; A0 uniform; no reporting half, no KB arms", "tuning_families": tuning,
           "cases_sha256": data.sha256_file(cases), "learner_hash": split.learner_hash(), "candidates": {}}
    ordered = ["v2c"] + [v for v in vs if v != "v2c"]
    for v in ordered:
        learner.set_variant(v)
        run.clear_cache()
        a0 = run.run_scratch(fams, tuning, order="uniform")
        res["candidates"][v] = {"a0": a0, "mean_aulc": sum(a0[f]["aulc"] for f in tuning) / len(tuning),
                                "ceiling_excluded": [f for f in tuning if a0[f]["aulc"] > stats.CEILING],
                                "range_share": share(fams, tuning) if v in ("v4b", "v4c") else None,
                                "specificity": spec(fams, f2c, tuning, tuning)}
        print(v, "mean AULC %.4f" % res["candidates"][v]["mean_aulc"], flush=True)
    base = res["candidates"]["v2c"]
    sel = {"winner": None, "rows": {}}
    for v in ordered[1:]:
        c = res["candidates"][v]
        d = [c["a0"][f]["aulc"] - base["a0"][f]["aulc"] for f in tuning]
        md = sum(d) / len(d)
        sd = math.sqrt(sum((x - md) ** 2 for x in d) / (len(d) - 1))
        se = sd / math.sqrt(len(d))
        row = {"mean_diff": md, "per_family_diff": dict(zip(tuning, d)), "se_family_level": se,
               "no_family_falls_gt_0.05": min(d) >= -0.05, "gain_ge_0.02": md >= 0.02, "gain_gt_2se": md > 2 * se,
               "spec_veto": c["specificity"]["cp95_upper"] > base["specificity"]["cp95_upper"]}
        row["eligible"] = row["no_family_falls_gt_0.05"] and row["gain_ge_0.02"] and row["gain_gt_2se"] and not row["spec_veto"]
        sel["rows"][v] = row
    el = [v for v, r in sel["rows"].items() if r["eligible"]]
    if el:
        sel["winner"] = max(el, key=lambda v: res["candidates"][v]["mean_aulc"])
    res["selection"] = sel
    json.dump(res, open(out, "w"), indent=1)
    print("winner:", sel["winner"] or "no variant selected (v2c kept)")
    for v, r in sel["rows"].items():
        print(v, {k: (round(x, 4) if isinstance(x, float) else x) for k, x in r.items() if k != "per_family_diff"})


if __name__ == "__main__":
    main()
