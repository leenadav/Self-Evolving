"""Scorer for B-V11 (the only code that reads the key). For each task: build the V5 site list from the oracle model, run b_v11 on the
task's own traffic and site list, then read the key for the gap site id, the stratum and M. Reports top-1 / top-10 recall for
ascending (primary) and the two labelled controls (descending, random), against chance 1/M and min(10, M)/M per task, with a
bootstrap by family (the generator family tuple), on all tasks and on the generator's own relabel stratum.
  python3 bv11_score.py --gen GEN_DIR --bundles ROOT --tasks tasks.json --out report.json
tasks.json: ["s12/E1-s1-i3", ...] (the 84 Q-M-27 test tasks)."""
import argparse
import hashlib
import json
import math
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
N_SALTS = 200
sys.path.insert(0, HERE)
import b_v11 as B  # noqa: E402
import b_v11g as BG  # noqa: E402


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


def paired(ts, rank_key, chance_fn, k, B_=2000):
    """The V11 statistic: per task d_i = hit_i - chance_i (hit_i = rank <= k; a rank of None is a miss), the 95% family-bootstrap interval of mean(d_i),
    the design effect and the number of tasks needed to exclude an excess of +0.10. FAIL when the lower bound is above 0."""
    hit = [1.0 if (r[rank_key] is not None and r[rank_key] <= k) else 0.0 for r in ts]
    d = [h - chance_fn(r, k) for h, r in zip(hit, ts)]
    ci = boot(d, [r["family"] for r in ts], B_=B_)
    md = sum(d) / len(d)
    var = sum((x - md) ** 2 for x in d) / (len(d) - 1) if len(d) > 1 else 0.0
    se_iid = (var / len(d)) ** 0.5
    deff = (((ci[1] - ci[0]) / 3.92 / se_iid) ** 2) if se_iid > 0 else 1.0
    gap = 0.10 - md
    n_needed = int(math.ceil((1.96 ** 2) * var * max(deff, 1.0) / (gap * gap))) if gap > 0 else None
    verdict = "FAIL" if ci[0] > 0 else ("NOT EXCLUDABLE" if md > 0.10 else "pass (no detectable excess)")
    return {"tasks": len(ts), "mean_hit": sum(hit) / len(hit), "mean_excess": md, "ci95_family_bootstrap": ci, "design_effect": deff,
            "n_tasks_to_exclude_plus_0.10": n_needed, "reading": verdict}


def chance_all(r, k):
    return min(k, r["M"]) / float(r["M"])


def chance_g(r, k):
    return min(k, r["n_g_sites"]) / float(r["n_g_sites"]) if r["n_g_sites"] else 0.0


def v11_reading(ts):
    """V11 on the given tasks: B-V11g against the g-site chance and B-V11 over all sites against the all-site chance, top-1 and top-10 each
    (4 tests). V11 FAILS if any of the four lower bounds is above 0 (about 10% false-fail rate over the 4 tests, on the conservative side)."""
    out = {"B-V11g": {}, "B-V11": {}}
    for k, name in ((1, "top1"), (10, "top10")):
        out["B-V11g"][name] = paired(ts, "asc_g_rank", chance_g, k)
        out["B-V11"][name] = paired(ts, "asc_rank", chance_all, k)
    reads = [out[b][t]["reading"] for b in out for t in out[b]]
    out["V11"] = "FAILS" if "FAIL" in reads else ("NOT EXCLUDABLE (an observed excess above +0.10)" if "NOT EXCLUDABLE" in reads else "PASSES (no detectable excess; read with n_tasks_to_exclude_plus_0.10)")
    return out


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
        rg = BG.rank_g(traffic, spec)
        row["asc_g_rank"] = BG.g_rank_of(rg["ranked"], key["gap_site_id"])
        ids = [x["id"] for x in spec["sites"]]
        gsites = [i for i in ids if ".g" in i]
        row["gap_is_g_site"] = ".g" in key["gap_site_id"]
        row["n_g_sites"] = len(gsites)
        # random control: the mean over N_SALTS salts, each a full re-rank by sha256(salt-i + site id); g-first control: g-sites first (each salt), then the rest
        rh, gh = {1: 0.0, 10: 0.0}, {1: 0.0, 10: 0.0}
        for si in range(N_SALTS):
            h = lambda i_: hashlib.sha256(("%s|rand|%d|%s" % (B.SALT, si, i_)).encode()).hexdigest()
            rr = sorted(ids, key=h).index(key["gap_site_id"]) + 1
            gg = sorted(ids, key=lambda i_: (0 if ".g" in i_ else 1, h(i_))).index(key["gap_site_id"]) + 1
            for k in (1, 10):
                rh[k] += (rr <= k) / float(N_SALTS)
                gh[k] += (gg <= k) / float(N_SALTS)
        row["random_salts_top1"], row["random_salts_top10"] = rh[1], rh[10]
        row["gfirst_top1"], row["gfirst_top10"] = gh[1], gh[10]
        row["gfirst_chance_top10"] = min(10, len(gsites)) / float(len(gsites)) if gsites else 0.0
        row["gfirst_chance_top1"] = 1.0 / len(gsites) if gsites else 0.0
        rows.append(row)

    def summ(sel, order):
        ts = [r for r in rows if sel(r)]
        if not ts:
            return None
        out = {"tasks": len(ts), "families": len({r["family"] for r in ts})}
        for k, name in ((1, "top1"), (10, "top10")):
            hit = [1.0 if r[order + "_rank"] <= k else 0.0 for r in ts]
            ch = [min(k, r["M"]) / float(r["M"]) for r in ts]
            ci = boot(hit, [r["family"] for r in ts])
            out[name] = {"recall": sum(hit) / len(ts), "ci95_family_bootstrap": ci, "upper95": ci[1], "chance_mean": sum(ch) / len(ts)}
            d = [h - c for h, c in zip(hit, ch)]
            md = sum(d) / len(d)
            var = sum((x - md) ** 2 for x in d) / (len(d) - 1) if len(d) > 1 else 0.0
            se_iid = (var / len(d)) ** 0.5
            se_b = (ci[1] - ci[0]) / 3.92
            deff = (se_b / se_iid) ** 2 if se_iid > 0 else 1.0
            out[name]["recall_minus_chance"] = md
            out[name]["design_effect"] = deff
            gap = 0.10 - md
            out[name]["n_tasks_to_exclude_plus_0.10"] = int(math.ceil((1.96 ** 2) * var * max(deff, 1.0) / (gap * gap))) if gap > 0 else None
        out["mean_rank"] = sum(r[order + "_rank"] for r in ts) / float(len(ts))
        out["mean_M"] = sum(r["M"] for r in ts) / float(len(ts))
        return out
    rep = {"schema": "b-v11-report/1", "b_v11_sha256": sha_file(os.path.join(HERE, "b_v11.py")), "scorer_sha256": sha_file(__file__), "tasks_list_sha256": sha_file(a.tasks),
           "generator": a.gen, "primary": "asc", "labelled_controls": ["desc", "random"], "gap_is_g_site_share": sum(r["gap_is_g_site"] for r in rows) / float(len(rows)), "n_salts": N_SALTS, "tie_share_mean": sum(r["tied_share"] for r in rows) / len(rows),
           "unknown_tag_messages_total": sum(r["unknown_tag_messages"] for r in rows), "strata": {}}
    def ctl(sel, name, k, ch):
        ts = [r for r in rows if sel(r)]
        v = [r[name] for r in ts]
        return {"recall": sum(v) / len(v), "ci95_family_bootstrap": boot(v, [r["family"] for r in ts]), "chance_mean": sum(r[ch] for r in ts) / len(ts)}
    for nm, sel in (("all", lambda r: True), ("relabel", lambda r: r["stratum"] == "relabel")):
        rep["strata"][nm] = {o: summ(sel, o) for o in ("asc", "desc", "random")}
        rep["strata"][nm]["random_mean_over_%d_salts" % N_SALTS] = {"top1": ctl(sel, "random_salts_top1", 1, "random_salts_top1"), "top10": ctl(sel, "random_salts_top10", 10, "random_salts_top10")}
        rep["strata"][nm]["g_first_then_hash_order_mean_over_salts"] = {"top1": ctl(sel, "gfirst_top1", 1, "gfirst_chance_top1"), "top10": ctl(sel, "gfirst_top10", 10, "gfirst_chance_top10")}
    rep["v11_reading"] = {nm: v11_reading([r for r in rows if sel(r)]) for nm, sel in (("relabel", lambda r: r["stratum"] == "relabel"), ("all", lambda r: True)) if any(sel(r) for r in rows)}
    rep["b_v11g_sha256"] = sha_file(os.path.join(HERE, "b_v11g.py"))
    rep["per_task"] = rows
    json.dump(rep, open(a.out, "w"), indent=1, sort_keys=True)
    print(json.dumps({k: rep["strata"]["all"]["asc"][k] for k in ("tasks", "top1", "top10", "mean_rank")}, sort_keys=True))


if __name__ == "__main__":
    main()
