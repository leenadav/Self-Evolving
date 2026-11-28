#!/usr/bin/env python3
"""Headroom analysis (tuning half): per family and n, oracle ceiling, abstention under each certificate, look-alike
acceptance. Oracle = PC1 ranking (r from the target's full message set). usage: headroom.py CASES OUT_JSON"""
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from transferx import data, run, split, stats, learner, learner5 as L5  # noqa: E402
import run_stage_b as B  # noqa: E402
import run_variant_selection_v4 as SEL  # noqa: E402

CONFIGS = {"oracle_uniform": ("PC1", False), "oracle_both": ("PC1", True),
           "first_uniform": ("A0-first", False), "first_both": ("A0-first", True)}


def main():
    cases, outp = sys.argv[1], sys.argv[2]
    fa_all = data.load_families(cases)
    cm, f2c = data.load_clusters()
    tuning, _ = split.halves(f2c, fa_all)
    fams = {f: fa_all[f] for f in tuning}
    res = {"scope": "tuning half, 20 resamples per n, 19.93 bits", "families": {}}
    for t in tuning:
        pool = run.pool_for(t, fams, f2c)
        q = L5.freq_table([x for f in pool for x in fams[f]])
        negs = SEL.negatives(fams, f2c, t, sorted(fams))
        row = {}
        for n in stats.GRID:
            cell = {"messages": len(fams[t])}
            for name, (arm, uf) in CONFIGS.items():
                rec, ab, fa, nn = [], 0, {k: 0 for k in negs}, 0
                for j in range(run.N_RESAMPLE):
                    train, test = run.split(fams[t], t, n, j)
                    rng = random.Random(run.seed_of("hr", name, t, n, j))
                    mod, _ = L5.learn5(train, B.make_rank(arm, None, rng, fams[t], None), q, use_freq=uf)
                    rec.append(run.recall(mod, test))
                    if mod is None:
                        ab += 1
                    else:
                        nn += 1
                        for k, L in negs.items():
                            fa[k] += sum(learner.accepts(mod, x) for x in L)
                cell[name] = {"recall": sum(rec) / len(rec), "abstain": ab / float(run.N_RESAMPLE),
                              "structural_cap": 1 - ab / float(run.N_RESAMPLE),
                              "lookalike_accept_rate_given_certified": {k: (fa[k] / float(nn * len(negs[k])) if nn else None) for k in negs}}
            row[n] = cell
        res["families"][t] = row
    # v2c abstention from the selection run
    j = json.load(open(os.path.join(HERE, "results", "variant_selection_v4_a.json")))["candidates"]["v2c"]["a0"]
    for t in tuning:
        for n in stats.GRID:
            res["families"][t][n]["v2c_scratch"] = {"recall": j[t]["recall"][str(n)] if str(n) in j[t]["recall"] else j[t]["recall"][n],
                                                    "abstain": j[t]["abstain"][str(n)] if str(n) in j[t]["abstain"] else j[t]["abstain"][n]}
    json.dump(res, open(outp, "w"), indent=1)
    hdr = "| family | n | v2c recall | v2c abst | oracle recall (unif) | abst (unif) | oracle recall (unif+freq) | abst (unif+freq) | A0-first recall (both) | look-alike accept, cross / flip1 / window4 / trunc (oracle, both) |\n|---|---|---|---|---|---|---|---|---|---|\n"
    rows = []
    for t in tuning:
        for n in stats.GRID:
            c = res["families"][t][n]
            la = c["oracle_both"]["lookalike_accept_rate_given_certified"]
            f = lambda x: "-" if x is None else "%.2f" % x
            rows.append("| %s | %d | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f | %.2f | %s |" % (
                t, n, c["v2c_scratch"]["recall"], c["v2c_scratch"]["abstain"], c["oracle_uniform"]["recall"],
                c["oracle_uniform"]["abstain"], c["oracle_both"]["recall"], c["oracle_both"]["abstain"],
                c["first_both"]["recall"], " / ".join(f(la[k]) for k in ("cross_cluster", "flip1", "window4", "trunc_tail"))))
    open(outp.replace(".json", "_table.md"), "w").write(hdr + "\n".join(rows) + "\n")
    print(hdr + "\n".join(rows))


if __name__ == "__main__":
    main()
