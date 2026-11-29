#!/usr/bin/env python3
"""HC1 to HC4 of PREREG_CONDITIONING.md on planted synthetic data (seeds 800 and up). Development data only."""
import argparse, json, time
from multiprocessing import Pool
import synth, relation_learner as R, conditional as C

K4 = ("affine", "xor", "length", "checksum")


def jobs():
    J = []
    for kd in K4:
        for i in range(10):
            J.append(dict(h="HC1", kind=kd, seed=800 + i))
    for kd in K4:
        for i in range(5):
            J.append(dict(h="HC2", kind=kd, seed=900 + i, whole=True))
    for kd in K4:
        for i in range(10):
            J.append(dict(h="HC3", kind=kd, seed=1000 + i, null=True))
    for i in range(10):
        J.append(dict(h="HC4", kind=K4[i % 4], seed=1100 + i, one_lineage=True))
    return J


POST = [True]


def one(j):
    C.set_posthoc(POST[0])
    kw = {k: v for k, v in j.items() if k not in ("h", "kind", "seed")}
    views, intra, truth, cond = synth.plant_conditional(j["kind"], j["seed"], **kw)
    t = time.time()
    cr = [r for r in C.mine_conditional(views, intra) if r["status"] == "admitted"]
    inside = sum(1 for x in views if x[1][cond["selector_offset"]] in cond["values"])
    wk = [r for r in C.mine_conditional(views, intra, return_rejected=True) if r["status"] == "weak" and synth.matches_conditional(r, truth, cond)] if not any(synth.matches_conditional(r, truth, cond) for r in cr) else []
    row = dict(j, inside_views=inside, weak_by_guard=bool(wk), pairs_examined=(cr[0]["condition"]["selector_value_pairs_examined"] if cr else None), cond_admitted=len(cr), recovered=any(synth.matches_conditional(r, truth, cond) for r in cr), secs=round(time.time() - t, 1))
    if j["h"] == "HC2":
        ur = [r for r in R.mine(views, intra, types=C.COND_TYPES) if r["status"] == "admitted"]
        row["unconditional_recovered"] = any(synth.matches(r, truth) for r in ur)
    return row


def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--out", required=True); ap.add_argument("--procs", type=int, default=4); ap.add_argument("--registered-leak", action="store_true")
    a = ap.parse_args()
    POST[0] = not a.registered_leak; C.set_posthoc(POST[0])
    with Pool(a.procs) as p:
        rows = p.map(one, jobs(), chunksize=1)
    S = {"HC1_recovered": (sum(x["recovered"] for x in rows if x["h"] == "HC1"), 40),
         "HC1_by_type": {k: sum(x["recovered"] for x in rows if x["h"] == "HC1" and x["kind"] == k) for k in K4},
         "HC2_unconditional_found_and_no_conditional": (sum(1 for x in rows if x["h"] == "HC2" and x["unconditional_recovered"] and x["cond_admitted"] == 0), 20),
         "HC3_conditional_admitted_on_null": (sum(x["cond_admitted"] for x in rows if x["h"] == "HC3"), 40),
         "HC4_admitted_one_lineage": (sum(x["cond_admitted"] for x in rows if x["h"] == "HC4"), 10)}
    S["HC1_inside_views_min_median"] = (min(x["inside_views"] for x in rows if x["h"] == "HC1"), sorted(x["inside_views"] for x in rows if x["h"] == "HC1")[20])
    S["HC1_weak_by_guard"] = [(x["kind"], x["seed"], x["inside_views"]) for x in rows if x["h"] == "HC1" and x["weak_by_guard"]]
    S["HC1_pairs_examined_median"] = sorted(x["pairs_examined"] for x in rows if x["h"] == "HC1" and x["pairs_examined"])[len([1 for x in rows if x["h"] == "HC1" and x["pairs_examined"]]) // 2]
    S["verdicts"] = {"HC1": S["HC1_recovered"][0] >= 36, "HC2": S["HC2_unconditional_found_and_no_conditional"][0] == 20, "HC3": S["HC3_conditional_admitted_on_null"][0] == 0, "HC4": S["HC4_admitted_one_lineage"][0] == 0}
    json.dump({"summary": S, "rows": rows}, open(a.out, "w"), indent=1)
    print(json.dumps(S, indent=1))


if __name__ == "__main__":
    main()
