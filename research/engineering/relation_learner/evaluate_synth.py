#!/usr/bin/env python3
"""Preregistered synthetic evaluation H1 to H4 (PREREG_RELATION_LEARNER.md). Seeds 100 and up (the unit tests use small seeds). Development data only."""
import argparse, json, sys, time
from multiprocessing import Pool
import synth, relation_learner as R

VARIANT = ["registered"]
TYPES6 = ("affine", "xor", "length", "checksum", "counter", "table")


def jobs():
    J = []
    for kd in TYPES6:
        for i in range(10):
            J.append(dict(h="H1", kind=kd, seed=100 + i))
    for i in range(10):
        J.append(dict(h="H1-echo", kind="echo", seed=100 + i))
    for i in range(30):
        J.append(dict(h="H2-random", kind=TYPES6[i % 6], seed=200 + i, null=True))
    for i in range(30):
        J.append(dict(h="H2-shuffled", kind=TYPES6[i % 6], seed=300 + i, noise=1.0))
    for i, kd in enumerate(("affine", "affine", "affine", "xor", "xor", "counter", "counter", "table", "table", "table")):
        J.append(dict(h="H3", kind=kd, seed=400 + i, lineages=2, sizes=[100, 8], broken_last=True))
    for kd in TYPES6:
        for i in range(10):
            J.append(dict(h="H4-5pct", kind=kd, seed=500 + i, noise=0.05))
    for kd in TYPES6:
        for i in range(5):
            J.append(dict(h="H4-25pct", kind=kd, seed=600 + i, noise=0.25))
    return J


def one(j):
    R.set_variant(VARIANT[0])
    kw = {k: v for k, v in j.items() if k not in ("h", "kind", "seed")}
    views, intra, truth = synth.plant(j["kind"], j["seed"], **kw)
    t = time.time()
    rel = R.mine(views, intra)
    rec = any(synth.matches(r, truth) for r in rel)
    return dict(j, admitted=len(rel), recovered=rec, secs=round(time.time() - t, 1), extra=[(r["spec"]["type"], r["spec"]["target"]) for r in rel if not synth.matches(r, truth)][:3])


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--procs", type=int, default=4); ap.add_argument("--variant", default="registered"); ap.add_argument("--only", default=""); ap.add_argument("--seed-shift", type=int, default=0)
    a = ap.parse_args()
    VARIANT[0] = a.variant; R.set_variant(a.variant)
    J = [dict(j, seed=j["seed"] + a.seed_shift) for j in jobs() if not a.only or j["h"] in a.only.split(",")]
    with Pool(a.procs) as p:
        rows = p.map(one, J, chunksize=1)
    def cnt(h, f):
        r = [x for x in rows if x["h"] == h]
        return sum(1 for x in r if f(x)), len(r)
    S = {}
    S["H1_recovered_exact"] = cnt("H1", lambda x: x["recovered"])
    S["H1_by_type"] = {k: cnt("H1", lambda x, k=k: x["recovered"]) if False else (sum(1 for x in rows if x["h"] == "H1" and x["kind"] == k and x["recovered"]), sum(1 for x in rows if x["h"] == "H1" and x["kind"] == k)) for k in TYPES6}
    S["H1_echo_baseline"] = cnt("H1-echo", lambda x: x["recovered"])
    S["H2_admitted_total"] = (sum(x["admitted"] for x in rows if x["h"].startswith("H2")), sum(1 for x in rows if x["h"].startswith("H2")))
    S["H3_admitted_total"] = (sum(x["admitted"] for x in rows if x["h"] == "H3"), sum(1 for x in rows if x["h"] == "H3"))
    S["H4_5pct_recovered_by_type"] = {k: (sum(1 for x in rows if x["h"] == "H4-5pct" and x["kind"] == k and x["recovered"]), 10) for k in TYPES6}
    S["H4_25pct_admitted_matching"] = (sum(1 for x in rows if x["h"] == "H4-25pct" and x["recovered"]), sum(1 for x in rows if x["h"] == "H4-25pct"))
    S["verdicts"] = {"H1": S["H1_recovered_exact"][0] >= 54, "H2": S["H2_admitted_total"][0] <= 1, "H3": S["H3_admitted_total"][0] == 0,
                     "H4": all(v[0] >= 8 for v in S["H4_5pct_recovered_by_type"].values()) and S["H4_25pct_admitted_matching"][0] == 0}
    json.dump({"summary": S, "rows": rows}, open(a.out, "w"), indent=1)
    print(json.dumps(S, indent=1))


if __name__ == "__main__":
    main()
