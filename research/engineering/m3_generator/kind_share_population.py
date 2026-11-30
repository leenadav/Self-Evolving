#!/usr/bin/env python3
"""Population report of the independent kind-share mode (CF condition 3 of the revision): per beta, the refusal rate, whether tries_per_recipe is exhausted, the share profile of accepted
versus refused tasks, and the realised (key, recipe) of the independent mode against the legacy mode on the same draw indices.

  python3 -B kind_share_population.py [--n 400] [--seed 11] [--betas 0.002,0.005,0.01,0.02,0.05] [--out report.json]
"""
import argparse, collections, json, os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import generate as G
import m3_task as T


def mean(xs):
    return round(sum(xs) / float(len(xs)), 4) if xs else None


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--n", type=int, default=400)
    ap.add_argument("--seed", type=int, default=11)
    ap.add_argument("--betas", default="0.002,0.005,0.01,0.02,0.05")
    ap.add_argument("--out", default=None)
    a = ap.parse_args()
    kw = dict(relabel_share=0.4, decorrelate_dispatch=True)
    legacy = {}
    for i in range(a.n):
        try:
            t = G.draw("E1", 1, i, a.seed, "D", **kw)
            legacy[i] = (t.key, list(t.recipe))
        except T.Infeasible:
            legacy[i] = None
    report = {}
    for beta in [float(b) for b in a.betas.split(",")]:
        acc, ref, exhausted, mism, total_ref = [], [], 0, 0, 0
        fam_acc, fam_ref, key_acc, key_ref, rec_acc, rec_ref = (collections.Counter() for _ in range(6))
        for i in range(a.n):
            try:
                t = G.draw("E1", 1, i, a.seed, "D", kind_share_beta=beta, **kw)
            except T.Infeasible:
                exhausted += 1
                continue
            ks = t.kind_share
            acc.append({"n": ks["n_kinds"], "min": ks["min_share"]})
            fam_acc[t.family[0]] += 1; key_acc[t.key] += 1; rec_acc["%s/%s" % tuple(t.recipe)] += 1
            if legacy[i] is not None and legacy[i] != (t.key, list(t.recipe)):
                mism += 1
            total_ref += t.draw_info["kind_share_refusals"]   # ALL whole-task refusals of this draw: smallest share < beta, plus the gap-kind guard (q > 0.95 or no gap input in 800 draws)
            for p in t.draw_info["kind_share_refused_profiles"]:
                ref.append({"n": p["n_kinds"], "min": p["min_share"]})
        n_ref = sum(1 for _ in ref)
        report["%g" % beta] = {"draws": a.n, "accepted_n": len(acc), "refused_min_share_n": n_ref, "refused_total": total_ref, "refused_gap_kind_guard": total_ref - n_ref,
                               "refusal_rate": round(total_ref / float(total_ref + len(acc)), 4) if (total_ref + len(acc)) else None,
                               "refusal_rate_min_share_only": round(n_ref / float(n_ref + len(acc)), 4) if (n_ref + len(acc)) else None,
                               "tries_per_recipe_exhausted_draws": exhausted, "key_recipe_mismatch_vs_legacy": mism,
                               "accepted": {"tasks": len(acc), "mean_n_kinds": mean([x["n"] for x in acc]), "mean_min_share": mean([x["min"] for x in acc]), "layouts": dict(fam_acc), "keys": dict(sorted(key_acc.items()))},
                               "refused": {"tasks": n_ref, "mean_n_kinds": mean([x["n"] for x in ref]), "mean_min_share": mean([x["min"] for x in ref])}}
        print(json.dumps({"beta": beta, **report["%g" % beta]}, sort_keys=True), flush=True)
    if a.out:
        json.dump(report, open(a.out, "w"), indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
