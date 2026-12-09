#!/usr/bin/env python3
"""E10 summary: collision pairs per arm, P1/P2/P4 checks, shadow rates (P3)."""
import json, sys, collections

src = sys.argv[1] if len(sys.argv) > 1 else "results/e10_prec.jsonl"
rows, shadow, meta = [], [], None
for line in open(src):
    r = json.loads(line)
    if r.get("meta"):
        meta = r
    elif "shadow" in r:
        shadow.append(r)
    else:
        rows.append(r)

arms = ["R0", "R1", "R2", "K0", "K1", "Kw"]
pairs = {a: set() for a in arms}
wit = collections.Counter()
calls = collections.Counter()
first_calls = collections.defaultdict(list)
disp = collections.defaultdict(collections.Counter)
for r in rows:
    calls[r["arm"]] += r["calls"]
    if r["witnesses"] > 0:
        pr = tuple(sorted((r["a"], r["b"])))
        pairs[r["arm"]].add(pr)
        wit[r["arm"]] += r["witnesses"]
        first_calls[r["arm"]].append(r["first_call"])
        for k, v in r["dispatch"].items():
            disp[pr][k] += v

out = {"calls": dict(calls), "witnesses": dict(wit)}
out["pairs"] = {a: len(pairs[a]) for a in arms}
allp = set().union(*pairs.values())
out["pairs_union"] = len(allp)
best_ctrl = max(len(pairs[a]) for a in ("R1", "R2", "K0"))
out["P1_ratio_K1_over_best_ctrl"] = len(pairs["K1"]) / best_ctrl if best_ctrl else None
out["P1_K1_not_in_R0"] = len(pairs["K1"] - pairs["R0"])
out["P1"] = bool(best_ctrl and len(pairs["K1"]) >= 1.5 * best_ctrl and out["P1_K1_not_in_R0"] >= 2)
g1 = len(pairs["K1"]) - len(pairs["K0"])
gw = len(pairs["Kw"]) - len(pairs["K0"])
out["P2_gain_K1"], out["P2_gain_Kw"] = g1, gw
out["P2"] = gw <= g1 / 2 if g1 > 0 else None
out["P4_ntp_quic"] = {a: (("ntp", "quic") in pairs[a]) for a in arms}
out["only_in"] = {a: sorted("/".join(p) for p in pairs[a] - set().union(*(pairs[b] for b in arms if b != a))) for a in arms}
out["pair_dispatch"] = {"/".join(p): dict(disp[p]) for p in sorted(allp)}
out["pairs_by_arm"] = {a: sorted("/".join(p) for p in pairs[a]) for a in arms}
sh = {}
for s in shadow:
    F, k, d = s["shadow"], s["kept"], s["dispatch"]
    rate = 1 - d.get(F, 0) / k if k else None
    sh[F] = {"kept": k, "shadow_rate": rate, "dest": d, "fixtures": s["fixture_dispatch"]}
out["shadow"] = sh
shadowed = [F for F, v in sh.items() if v["shadow_rate"] is not None and v["shadow_rate"] >= 0.5]
out["shadowed"] = shadowed
# P3: a shadowed family's main non-self destination has a collision witness with it
p3 = []
for F in shadowed:
    dest = [k for k in sorted(sh[F]["dest"], key=lambda k: -sh[F]["dest"][k]) if k != F and k != "unknown"]
    p3.append((F, dest[:1], bool(dest and tuple(sorted((F, dest[0]))) in allp)))
out["P3_detail"] = p3
out["P3"] = any(x[2] for x in p3)
json.dump(out, open("results/e10_summary.json", "w"), indent=1)
for k in ("calls", "witnesses", "pairs", "pairs_union", "P1_ratio_K1_over_best_ctrl", "P1_K1_not_in_R0", "P1",
          "P2_gain_K1", "P2_gain_Kw", "P2", "P4_ntp_quic", "only_in", "shadowed", "P3_detail", "P3"):
    print(k, out[k])
for F, v in sorted(sh.items()):
    print(F, v["kept"], None if v["shadow_rate"] is None else round(v["shadow_rate"], 3), v["dest"], v["fixtures"])
