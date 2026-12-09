#!/usr/bin/env python3
"""E11 prediction check from results/e11_units.json."""
import json, pathlib
R = pathlib.Path(__file__).resolve().parents[2] / "results"
S = json.load(open(R / "e11_units.json"))
F, M = S["families"], S["macro"]
out = {"macro": M}
u1, u2, u3 = M["U1"], M["U2"], M["U3"]
out["P1"] = {"U2/U1": u2 / u1, "U3/U2": u3 / u2, "holds": u2 <= 0.9 * u1 and u3 <= 0.95 * u2}
best = min(u1, u2, u3); bestname = min(["U1", "U2", "U3"], key=lambda a: M[a])
best_total = M[bestname] + M["params_per_off"]
out["P2"] = {"best": bestname, "best/min(A0,A1)": best / min(M["A0"], M["A1"]),
             "best_total/D": best_total / M["D_total"],
             "holds": best <= 0.75 * min(M["A0"], M["A1"]) and best_total <= 0.75 * M["D_total"]}
out["P3"] = {"Wshuf/U1": M["W-shuf"] / u1, "Wperm>A0": M["W-perm"] > M["A0"],
             "Wshuf/U3": M["W-shuf"] / u3,
             "holds": M["W-shuf"] >= 0.98 * u1 and M["W-perm"] > M["A0"]}
wins = [f for f in F if F[f]["U3"] < F[f]["U1"]]
out["P4"] = {"U3<U1 families": len(wins), "of": len(F), "holds": len(wins) >= 0.6 * len(F)}
net = {a: F[next(iter(F))]["lexbits"][a] + sum(F[f]["cold_bits_sum"][a] for f in F) for a in ["U1", "U2", "U3", "U3-run", "W-shuf"]}
# lexicon bits differ per fold; use mean over folds
lexmean = {a: sum(F[f]["lexbits"][a] for f in F) / len(F) for a in ["U1", "U2", "U3", "U3-run", "W-shuf"]}
net = {a: lexmean[a] + sum(F[f]["cold_bits_sum"][a] for f in F) for a in lexmean}
out["P5"] = {"net_bits": net, "lexbits_mean": lexmean, "holds": net["U3"] < net["U1"]}
g3 = u1 - u3; gr = u1 - M["U3-run"]
out["Falsifier"] = {"U3_gain": g3, "run_gain": gr, "run_share": gr / g3 if g3 else None,
                    "triggered": g3 > 0 and gr >= 0.8 * g3}
out["per_family"] = {f: {a: round(F[f][a], 3) for a in ["A0", "A1", "U1", "U2", "U3", "U3-run", "W-shuf", "W-perm"]}
                     for f in sorted(F)}
json.dump(out, open(R / "e11_summary.json", "w"), indent=1)
for k in ["P1", "P2", "P3", "P4", "P5", "Falsifier"]:
    print(k, out[k])
print({k: round(v, 3) for k, v in M.items()})
for f in sorted(F):
    print("%-17s" % f, " ".join("%s=%.2f" % (a, v) for a, v in out["per_family"][f].items()))
