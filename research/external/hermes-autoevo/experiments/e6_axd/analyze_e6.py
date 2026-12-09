#!/usr/bin/env python3
"""Analyse results/e6_eval.jsonl against the frozen PREREG predictions."""
import collections, json, math, pathlib, statistics as st

R = pathlib.Path(__file__).resolve().parents[2] / "results"
rows = [json.loads(l) for l in open(R / "e6_eval.jsonl")]
by = collections.defaultdict(list)
for r in rows:
    by[(r["engine"], r["arm"])].append(r)


def acc_at(r, q):
    for qq, a, _ in r["curve"]:
        if qq >= q:
            return a
    return r["curve"][-1][1]


def q99(r, cap):
    return r["q99"] if r["q99"] is not None else cap


out = {}
arms = ["random", "fixed", "qbc", "qbc-L0", "axd-fresh", "axd-exp", "axd-shuffled"]
for eng in ["D1", "D2", "V1", "V2", "V3", "V4"]:
    cap = 320 if eng in ("D1", "V1", "V4") else 160
    early = (80, 160) if cap == 320 else (8, 40)
    for a in arms:
        rs = by.get((eng, a))
        if not rs:
            continue
        cens = sum(r["q99"] is None for r in rs)
        comp = [r["compute"].get("atom_evals", 0) + r["compute"].get("split_evals", 0) + r["compute"].get("feature_evals", 0) + r["compute"].get("pred_atom", 0) for r in rs]
        adm = collections.Counter(tuple(e["admit"] for e in r["events"]) for r in rs)
        out[f"{eng}/{a}"] = dict(
            n=len(rs), q99_mean_censored=st.mean(q99(r, cap) for r in rs), censored=cens,
            acc_early=[round(st.mean(acc_at(r, q) for r in rs), 4) for q in early],
            acc_final=round(st.mean(r["final_bnd"] for r in rs), 4),
            acc_final_min=min(r["final_bnd"] for r in rs),
            uni_final=(round(st.mean(r["final_uni"] for r in rs), 4) if rs[0]["final_uni"] is not None else None),
            admitted=dict((str(k), v) for k, v in adm.items()),
            compute_ops_mean=int(st.mean(comp)), wall_mean=round(st.mean(r["wall"] for r in rs), 1),
            insufficient=sum((r["dl_model"] >= 0.5 * r["n_points"]) or r["residual"] > 0 for r in rs),
            residual_mean=st.mean(r["residual"] for r in rs), dl_mean=round(st.mean(r["dl_model"] for r in rs), 1),
            n_points=rs[0]["n_points"])
json.dump(out, open(R / "e6_summary.json", "w"), indent=1)
for k, v in out.items():
    print(k, v)
