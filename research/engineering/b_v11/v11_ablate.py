#!/usr/bin/env python3
"""EXPLORATORY diagnostic (independently agent-authored, not human-authored): which feature group of B-V11 carries the V11 excess?
Not a baseline, not part of the frozen V11 rule. Dev data only (the 200 bundles of RESULT_V11_200). Reads the key only through the scorer's convention.

B-V11's naive Bayes (b_v11.py, unchanged) uses ten surface features: F0 length class, F1..F8 byte-histogram buckets, F9 zero-shape of the first 6 body bytes.
This file repeats B-V11's ranking with a MASK that drops features from the likelihood and from nothing else (same tag fitting, same scores, same ties by the
same salted hash, same ascending order). Variants (7): FULL (all ten, must reproduce B-V11's stored ranks exactly); DROP_LEN, DROP_HIST, DROP_SHAPE
(leave one group out); ONLY_LEN, ONLY_HIST, ONLY_SHAPE (one group alone).
For every variant it reports the four V11 tests (g-site leg: ranks restricted to g-sites, chance 1/G and min(10,G)/G; all-site leg: chance 1/M and min(10,M)/M;
top-1 and top-10), with the scorer's paired statistic (family bootstrap, 2000 resamples). No verdicts are issued: 7 variants x 4 tests = 28 tests, uncorrected,
descriptive. A feature group is "carrying" only if its ONLY variant keeps most of FULL's excess AND its DROP variant loses most of it (both stated before the run).
  python3 -B v11_ablate.py --gen GEN_DIR --bundles ROOT --tasks tasks200.json --out out.json
"""
import argparse, json, math, os, sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import b_v11 as B  # noqa: E402
import b_v11g as BG  # noqa: E402
import bv11_score as S  # noqa: E402

GROUPS = {"LEN": [0], "HIST": list(range(1, 9)), "SHAPE": [9]}
VARIANTS = {"FULL": list(range(10)), "DROP_LEN": GROUPS["HIST"] + GROUPS["SHAPE"], "DROP_HIST": GROUPS["LEN"] + GROUPS["SHAPE"], "DROP_SHAPE": GROUPS["LEN"] + GROUPS["HIST"],
            "ONLY_LEN": GROUPS["LEN"], "ONLY_HIST": GROUPS["HIST"], "ONLY_SHAPE": GROUPS["SHAPE"]}


def rank_masked(traffic, spec, keep):
    """B-V11 ascending ranking (copy of b_v11.rank with a feature mask; the mask is the only change)."""
    import hashlib
    pos = B.TAG_POS[spec["layout"]]
    kind_of_tag, sites = {}, spec["sites"]
    for s in sites:
        for t in s["types"]:
            kind_of_tag[t] = s["kind_i"]
    kinds = sorted({s["kind_i"] for s in sites})
    xs = [bytes.fromhex(r["hex"]) for r in traffic]
    tags = [kind_of_tag.get(x[pos]) if len(x) > pos else None for x in xs]
    feats = [B.surface(x) for x in xs]
    n = {k: 0 for k in kinds}
    cnt = {k: [dict() for _ in B.DOMAIN] for k in kinds}
    for f, k in zip(feats, tags):
        if k is None:
            continue
        n[k] += 1
        for j in keep:
            cnt[k][j][f[j]] = cnt[k][j].get(f[j], 0) + 1
    N, K = sum(n.values()), len(kinds)
    logp = {k: math.log((n[k] + B.ALPHA) / (N + B.ALPHA * K)) for k in kinds}
    score = {k: 0.0 for k in kinds}
    for f in feats:
        ll = {k: logp[k] + sum(math.log((cnt[k][j].get(f[j], 0) + B.ALPHA) / (n[k] + B.ALPHA * B.DOMAIN[j])) for j in keep) for k in kinds}
        m = max(ll.values())
        z = sum(math.exp(l - m) for l in ll.values())
        for k in kinds:
            score[k] += math.exp(ll[k] - m) / z
    score = {k: v / len(xs) for k, v in score.items()}
    tie = lambda sid: hashlib.sha256((B.SALT + sid).encode()).hexdigest()
    by = {s["id"]: round(score[s["kind_i"]], 12) for s in sites}
    return sorted([s["id"] for s in sites], key=lambda i: (by[i], tie(i)))


def main():
    ap = argparse.ArgumentParser()
    for a in ("--gen", "--bundles", "--tasks", "--out"):
        ap.add_argument(a, required=True)
    a = ap.parse_args()
    sys.path.insert(0, a.gen)
    import generate as G  # noqa: E402
    import m3_task as T  # noqa: E402
    rows = {v: [] for v in VARIANTS}
    for tid in json.load(open(a.tasks)):
        s, name = tid.split("/")
        c, st, i = name.split("-")
        spec = S.site_list(G, T, c, int(st[1:]), int(i[1:]), int(s[1:]))
        b = os.path.join(a.bundles, s, name)
        traffic = [json.loads(x) for x in open(os.path.join(b, "inputs", "traffic.jsonl")) if x.strip()]
        key = json.load(open(b + ".hidden/key.json"))
        gap = key["gap_site_id"]
        ng = sum(1 for x in spec["sites"] if BG.is_g_site(x["id"]))
        for v, keep in VARIANTS.items():
            ranked = rank_masked(traffic, spec, keep)
            rg = [x for x in ranked if BG.is_g_site(x)]
            rows[v].append({"task": tid, "M": key["M"], "n_g_sites": ng, "family": "|".join(map(str, key["family"])), "asc_rank": ranked.index(gap) + 1, "asc_g_rank": BG.g_rank_of(rg, gap)})
    out = {"schema": "v11-ablate/1", "exploratory": True, "b_v11_sha256": S.sha_file(os.path.join(HERE, "b_v11.py")), "tests_note": "28 uncorrected descriptive tests; no V11 verdict", "variants": {}}
    for v, rs in rows.items():
        out["variants"][v] = {"g_site_leg": {t: S.paired(rs, "asc_g_rank", S.chance_g, k) for k, t in ((1, "top1"), (10, "top10"))},
                              "all_site_leg": {t: S.paired(rs, "asc_rank", S.chance_all, k) for k, t in ((1, "top1"), (10, "top10"))}}
    out["per_task"] = rows
    json.dump(out, open(a.out, "w"), sort_keys=True)
    full = json.load(open(os.path.join(HERE, "RESULT_V11_200.json")))["per_task"]
    assert [r["asc_rank"] for r in rows["FULL"]] == [r["asc_rank"] for r in full], "FULL does not reproduce B-V11's stored ranks"
    assert [r["asc_g_rank"] for r in rows["FULL"]] == [r["asc_g_rank"] for r in full], "FULL does not reproduce B-V11g's stored ranks"
    for v, d in out["variants"].items():
        print(v, " | ".join("%s %s %+.3f [%+.3f,%+.3f]" % (leg[:1], t, x["mean_excess"], x["ci95_family_bootstrap"][0], x["ci95_family_bootstrap"][1]) for leg in ("g_site_leg", "all_site_leg") for t, x in d[leg].items()))


if __name__ == "__main__":
    main()
