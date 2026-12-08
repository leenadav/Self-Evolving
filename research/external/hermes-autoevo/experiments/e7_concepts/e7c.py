#!/usr/bin/env python3
"""E7 Part C: adaptive research economics. The learner decides per round between random and active
experiments, from its own measured surprise per unit of total cost (queries x c_q + its own compute ops).
Usage: python3 e7c.py [dev|eval]"""
import json, pathlib, random, sys, collections, multiprocessing as mp
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "e6_axd"))
import axd

R = pathlib.Path(__file__).resolve().parents[2] / "results"
axd.ENGINES["V3s"] = dict(kind="sequence", f=axd.make_fifo(5), alphabet=16, length=20)
TARGET = {"V4": 0.97, "V3s": 0.99, "D1": 0.97, "D2s": 0.99}
axd.ENGINES["D2s"] = dict(kind="sequence", f=axd.make_lru(7), alphabet=16, length=20)


def ops():
    c = axd.CNT
    return c["atom_evals"] + c["split_evals"] + c["feature_evals"] + c["pred_atom"]


def surprises(model, levels, kind, data):
    t, at, _ = model
    if kind == "vector":
        return sum(axd.predict(t, x, at) != y for x, y in data)
    feats = [ft for ft in axd.SEQ_FEATS if axd.feat_level(ft) in levels]
    return sum(axd.predict(t, axd.seq_features(x, y, i, feats), at) != y[i] for x, y in data for i in range(len(x)))


def run(name, arm, seed, cq, budget):
    spec = axd.ENGINES[name]
    rng = random.Random(seed * 31 + sum(map(ord, name)))
    axd.CNT.clear()
    L = axd.Learner(spec, "random" if arm == "random-only" else "axd-fresh", rng)
    batch = 8 if spec["kind"] == "vector" else 4
    _, ev = axd.evalsets(name if name in ("V4", "D1") else "V3", spec) if spec["kind"] == "vector" else axd.evalsets("V3", spec)
    stats = {"random": [0.0, 0], "active": [0.0, 0]}
    choices, reached, cost = [], None, 0.0
    while True:
        o0 = ops()
        old = L.model
        if arm == "econ":
            if stats["random"][1] < 2 or stats["active"][1] < 2:
                strat = "random" if stats["random"][1] <= stats["active"][1] else "active"
            elif rng.random() < 0.1:
                strat = rng.choice(["random", "active"])
            else:
                strat = max(stats, key=lambda s: stats[s][0] / stats[s][1])
        else:
            strat = "random" if arm == "random-only" else "active"
        n0 = len(L.data)
        if strat == "random" and arm == "econ":
            L.arm = "random"; L.step(batch); L.arm = "axd-fresh"; L.maybe_expand(); L.model = L.fit()
        else:
            L.step(batch)
        new = L.data[n0:]
        sur = surprises(old, L.levels, spec["kind"], new) if old is not None else len(new)
        rc = batch * cq + (ops() - o0)
        cost += rc
        stats[strat][0] += sur / rc; stats[strat][1] += 1
        choices.append(strat)
        snap = dict(axd.CNT)
        acc = L.accuracy(ev)  # measurement only: not charged
        axd.CNT.clear(); axd.CNT.update(snap)
        if reached is None and acc >= TARGET[name]:
            reached = cost
        if cost >= budget or len(L.queries) >= (400 if spec["kind"] == "vector" else 120) or reached is not None and arm != "econ-full":
            return dict(engine=name, arm=arm, seed=seed, cq=cq, cost_to_target=reached, final_acc=acc, total_cost=cost,
                        queries=len(L.queries), frac_active=round(choices.count("active") / len(choices), 3))


def job(a):
    return run(*a)


if __name__ == "__main__":
    mode = sys.argv[1] if len(sys.argv) > 1 else "dev"
    engines = ["D1", "D2s"] if mode == "dev" else ["V4", "V3s"]
    seeds = range(1, 3) if mode == "dev" else range(1, 6)
    BUD = {"V4": {1e4: 3e8, 1e8: 3.2e10}, "V3s": {1e4: 1.5e9, 1e8: 1.2e10}, "D1": {1e4: 3e8, 1e8: 3.2e10}, "D2s": {1e4: 1.5e9, 1e8: 1.2e10}}
    jobs = [(n, a, s, cq, BUD[n][cq]) for n in engines for cq in (1e4, 1e8) for a in ("random-only", "active-only", "econ") for s in seeds]
    with mp.Pool(4) as p:
        rows = p.map(job, jobs)
    summ = collections.defaultdict(dict)
    for n in engines:
        for cq in (1e4, 1e8):
            for a in ("random-only", "active-only", "econ"):
                rs = [r for r in rows if r["engine"] == n and r["cq"] == cq and r["arm"] == a]
                cs = [r["cost_to_target"] for r in rs]
                summ[f"{n}/cq={cq:g}"][a] = dict(reached=sum(c is not None for c in cs), n=len(rs),
                                                 mean_cost=(sum(c if c is not None else BUD[n][cq] for c in cs) / len(rs)),
                                                 frac_active=round(sum(r["frac_active"] for r in rs) / len(rs), 2))
    json.dump(dict(mode=mode, summary=summ, rows=rows), open(R / f"e7c_{mode}.json", "w"), indent=1)
    print(json.dumps(summ, indent=0))
