#!/usr/bin/env python3
"""T-3 Stage B: v5p scratch arms and positive controls (tuning half only). Reporting half is not touched.
usage: run_stage_b.py CASES_JSON OUT_JSON ARM [ARM...]
ARM in: A0-rand A0-first A0-run PC1 PC2 A1 A3 A4 A-offset"""
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from transferx import data, run, split, stats, learner, learner5 as L5  # noqa: E402
import stage_a as SA  # noqa: E402
import run_variant_selection_v4 as SEL  # noqa: E402

_inst = {}


def fam_inst(fams, f):
    if f not in _inst:
        _inst[f] = SA.instances(fams[f], f)
    return _inst[f]


def feat(ctx, i):
    tr = ctx["train"]
    ell = ctx["ell"]
    if "cov" not in ctx:
        ctx["cov"] = SA.len_cover(tr, ell)
        ctx["lbk"] = SA.lb(min(len(s) for s in tr))
    same = ctx["same"]
    return (SA.ob(i), SA.vc(tr[0][i]), int(i in ctx["cov"]), int(i > 0 and same[i - 1]),
            int(i + 1 < ell and same[i + 1]), ctx["lbk"])


def perm_kb(kb, rng):
    """A3: permute the cell values within each table (same marginals, mapping destroyed)."""
    for t in kb.tabs:
        ks = list(t)
        vs = [t[k] for k in ks]
        rng.shuffle(vs)
        for k, v in zip(ks, vs):
            t[k] = v
    return kb


def make_rank(arm, kb, rng, target_msgs, marg):
    if arm == "A0-rand":
        return lambda c, i: (0.5, rng.random())
    if arm == "A0-first":
        return lambda c, i: (0.5, i)
    if arm == "A0-run":
        return lambda c, i: (0.5, (-c["runlen"][i], i))
    if arm in ("A1", "A3", "A-offset"):
        return lambda c, i: (kb.r({"n": c["n"], "phi": feat(c, i)}), i)
    if arm == "A4":
        return lambda c, i: (rng.choice(marg), i)
    if arm in ("PC1", "PC2"):
        cache = {}

        def r_true(c, i):
            b = c["train"][0][i]
            return sum(1 for m in target_msgs if len(m) > i and m[i] == b) / float(len(target_msgs))

        def rk(c, i):
            if arm == "PC1":
                return (r_true(c, i), i)
            key = id(c["train"])
            if key not in cache:
                idx = [j for j in range(c["ell"]) if c["same"][j]]
                vals = [r_true(c, j) for j in idx]
                rng.shuffle(vals)
                cache[key] = dict(zip(idx, vals))
            return (cache[key][i], i)
        return rk
    raise ValueError(arm)


def run_arm(fams, f2c, targets, arm, m=4):
    out = {}
    for t in targets:
        pool = run.pool_for(t, fams, f2c)
        q = L5.freq_table([x for f in pool for x in fams[f]])
        negs = SEL.negatives(fams, f2c, t, sorted(fams))
        kbarm = arm in ("A1", "A3", "A4", "A-offset")
        draws = run.R_DRAWS if kbarm else 1
        rec = {n: [] for n in stats.GRID}
        ab = {n: 0 for n in stats.GRID}
        cnt = {n: 0 for n in stats.GRID}
        nc = {n: [] for n in stats.GRID}
        bu = []
        bfq = []
        fa = [0, 0]
        for d in range(draws):
            kb = marg = None
            if kbarm:
                src = run.draw_sources(pool, f2c, m, t, d)
                inst = [x for f in src for x in fam_inst(fams, f)]
                kb = SA.KB(inst, "offset" if arm == "A-offset" else "full")
                marg = [kb.r(x) for x in inst]
                if arm == "A3":
                    kb = perm_kb(kb, random.Random(run.seed_of("a3", t, d)))
            for n in stats.GRID:
                for j in range(run.N_RESAMPLE):
                    train, test = run.split(fams[t], t, n, j)
                    rng = random.Random(run.seed_of("v5", arm, t, n, j, d))
                    rank = make_rank(arm, kb, rng, fams[t], marg)
                    mod, st = L5.learn5(train, rank, q)
                    rec[n].append(run.recall(mod, test))
                    cnt[n] += 1
                    ab[n] += mod is None
                    if mod:
                        nc[n].append(st["nconst"])
                        bu.append(st["bits_uniform"])
                        bfq.append(st["bits_freq"])
                        if n == 4:
                            for L in negs.values():
                                fa[0] += sum(learner.accepts(mod, x) for x in L)
                                fa[1] += len(L)
        r = {n: sum(v) / len(v) for n, v in rec.items()}
        mean = lambda v: sum(v) / len(v) if v else None
        out[t] = {"recall": r, "aulc": stats.aulc(r), "abstain": {n: ab[n] / float(cnt[n]) for n in stats.GRID},
                  "mean_constants": {n: mean(nc[n]) for n in stats.GRID},
                  "mean_bits_uniform": mean(bu), "mean_bits_freq": mean(bfq),
                  "lookalike_false_accept": fa[0], "lookalike_n": fa[1]}
    return out


def main():
    cases, outp, arms = sys.argv[1], sys.argv[2], sys.argv[3:]
    fams_all = data.load_families(cases)
    cm, f2c = data.load_clusters()
    tuning, _ = split.halves(f2c, fams_all)
    fams = {f: fams_all[f] for f in tuning}           # reporting half never loaded into the run
    res = json.load(open(outp)) if os.path.exists(outp) else {}
    res.update({"scope": "tuning half only", "families": tuning, "learner_hash": split.learner_hash(), "arms": res.get("arms", {})})
    for a in arms:
        res["arms"][a] = run_arm(fams, f2c, tuning, a)
        print(a, {t: round(res["arms"][a][t]["aulc"], 3) for t in tuning}, flush=True)
        json.dump(res, open(outp, "w"), indent=1)


if __name__ == "__main__":
    main()
