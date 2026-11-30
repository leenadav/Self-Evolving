"""Scorer for B-V11 (the only code that reads the key). For each task: build the V5 site list from the oracle model, run b_v11 on the
task's own traffic and site list, then read the key for the gap site id, the stratum and M. Reports top-1 / top-10 recall for
ascending (primary) and the two labelled controls (descending, random), against chance 1/M and min(10, M)/M per task, with a
bootstrap by family (the generator family tuple), on all tasks and on the generator's own relabel stratum.
  python3 bv11_score.py --gen GEN_DIR --bundles ROOT --tasks tasks.json --out report.json
tasks.json: ["s12/E1-s1-i3", ...] (the 84 Q-M-27 test tasks)."""
import argparse
import hashlib
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import b_v11 as B  # noqa: E402


def sha_file(p):
    return hashlib.sha256(open(p, "rb").read()).hexdigest()


def site_list(G, T, cond, stage, idx, seed):
    task = G.draw(cond, stage, idx, seed, "D", relabel_share=1.0, decorrelate_dispatch=True)
    kinds = {kd["i"]: kd["types"] for kd in task.mE["kinds"]}
    return {"layout": task.family[0], "sites": [{"id": s["id"], "kind_i": s["kind_i"], "types": list(kinds[s["kind_i"]])} for s in T.sites_of(task.mE)]}


def boot(vals, fam, B_=2000, seed=7):
    """95% interval of the mean of per-task 0/1 values, resampling families with their tasks."""
    byf = {}
    for v, f in zip(vals, fam):
        byf.setdefault(f, []).append(v)
    fs = sorted(byf)
    rng = random.Random(seed)
    ms = []
    for _ in range(B_):
        xs = [v for f in (rng.choice(fs) for _ in fs) for v in byf[f]]
        ms.append(sum(xs) / float(len(xs)))
    ms.sort()
    return [ms[int(0.025 * B_)], ms[int(0.975 * B_) - 1]]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--gen", required=True)
    ap.add_argument("--bundles", required=True)
    ap.add_argument("--tasks", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.gen)
    import generate as G  # noqa: E402
    import m3_task as T  # noqa: E402
    rows = []
    for tid in json.load(open(a.tasks)):
        s, name = tid.split("/")
        c, st, i = name.split("-")
        cond, stage, idx, seed = c, int(st[1:]), int(i[1:]), int(s[1:])
        b = os.path.join(a.bundles, s, name)
        spec = site_list(G, T, cond, stage, idx, seed)
        traffic = [json.loads(x) for x in open(os.path.join(b, "inputs", "traffic.jsonl")) if x.strip()]
        key = json.load(open(b + ".hidden/key.json"))
        assert len(spec["sites"]) == key["M"], (tid, len(spec["sites"]), key["M"])
        row = {"task": tid, "M": key["M"], "stratum": key["stratum"], "family": "|".join(map(str, key["family"])), "gap": key["gap_site_id"]}
        for order in ("asc", "desc", "random"):
            r = B.rank(traffic, spec, order)
            row[order + "_rank"] = r["ranked"].index(key["gap_site_id"]) + 1
            if order == "asc":
                row["tied_share"] = r["tied_share"]
                row["unknown_tag_messages"] = r["unknown_tag_messages"]
        rows.append(row)

    def summ(sel, order):
        ts = [r for r in rows if sel(r)]
        if not ts:
            return None
        out = {"tasks": len(ts), "families": len({r["family"] for r in ts})}
        for k, name in ((1, "top1"), (10, "top10")):
            hit = [1.0 if r[order + "_rank"] <= k else 0.0 for r in ts]
            ch = [min(k, r["M"]) / float(r["M"]) for r in ts]
            out[name] = {"recall": sum(hit) / len(ts), "ci95_family_bootstrap": boot(hit, [r["family"] for r in ts]), "chance_mean": sum(ch) / len(ts)}
        out["mean_rank"] = sum(r[order + "_rank"] for r in ts) / float(len(ts))
        out["mean_M"] = sum(r["M"] for r in ts) / float(len(ts))
        return out
    rep = {"schema": "b-v11-report/1", "b_v11_sha256": sha_file(os.path.join(HERE, "b_v11.py")), "scorer_sha256": sha_file(__file__), "tasks_list_sha256": sha_file(a.tasks),
           "generator": a.gen, "primary": "asc", "labelled_controls": ["desc", "random"], "tie_share_mean": sum(r["tied_share"] for r in rows) / len(rows),
           "unknown_tag_messages_total": sum(r["unknown_tag_messages"] for r in rows), "strata": {}}
    for nm, sel in (("all", lambda r: True), ("relabel", lambda r: r["stratum"] == "relabel")):
        rep["strata"][nm] = {o: summ(sel, o) for o in ("asc", "desc", "random")}
    rep["per_task"] = rows
    json.dump(rep, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps({k: rep["strata"]["all"]["asc"][k] for k in ("tasks", "top1", "top10", "mean_rank")}, sort_keys=True))


if __name__ == "__main__":
    main()
