#!/usr/bin/env python3
"""E7 Part D1: why operator-weight experience failed to transfer (E6 data only; no new runs)."""
import itertools, json, pathlib, statistics as st

R = pathlib.Path(__file__).resolve().parents[2] / "results"
rows = [json.loads(l) for l in open(R / "e6_eval.jsonl")]


def rank(d):
    ks = sorted(d, key=lambda k: d[k])
    return {k: i for i, k in enumerate(ks)}


def spearman(a, b):
    ks = sorted(a)
    ra, rb = rank(a), rank(b)
    n = len(ks)
    return 1 - 6 * sum((ra[k] - rb[k]) ** 2 for k in ks) / (n * (n * n - 1))


out = {}
for kind, engines in (("vector", ["V1", "V4"]), ("sequence", ["V2", "V3"])):
    per = {e: [r["ops"] for r in rows if r["engine"] == e and r["arm"] == "axd-fresh"] for e in engines}
    within = {e: st.mean(spearman(a, b) for a, b in itertools.combinations(v, 2)) for e, v in per.items()}
    means = {e: {o: st.mean(r[o] for r in v) for o in v[0]} for e, v in per.items()}
    across = spearman(means[engines[0]], means[engines[1]])
    spread = {e: round(max(m.values()) - min(m.values()), 3) for e, m in means.items()}
    out[kind] = dict(within_engine_reliability={e: round(v, 3) for e, v in within.items()},
                     across_engine_correlation=round(across, 3), mean_success=means, max_minus_min=spread)
json.dump(out, open(R / "e7d.json", "w"), indent=1)
print(json.dumps(out, indent=1))
