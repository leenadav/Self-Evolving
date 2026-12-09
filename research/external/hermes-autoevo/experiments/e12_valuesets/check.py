#!/usr/bin/env python3
"""E12 prediction check (P1-P5, falsifier) + exploratory falsification (not pre-registered):
(a) L without the closest sibling family (DNS-family overlap), (b) per-family winners, (c) cache with no exceptions."""
import sys, json, pathlib, collections
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parent))
import e12_eval as T

R = T.E.R
d = json.load(open(R / "e12_valuesets.json"))
M = d["macro_S_bits_per_S"]; TT = d["total_bits_per_off"]; F = d["per_family"]
fams = sorted(F)
chk = {}
chk["P1_L/A0"] = M["L"] / M["A0"]; chk["P1"] = chk["P1_L/A0"] <= 0.85
chk["P2_L/H"] = M["L"] / M["H"]; chk["P2"] = chk["P2_L/H"] <= 0.95
chk["P3_Wperm/A0"] = M["W-perm"] / M["A0"]
chk["P3_L<Wperm_fams"] = sum(F[f]["L"] < F[f]["W-perm"] for f in fams)
chk["P3"] = chk["P3_Wperm/A0"] >= 0.98 and chk["P3_L<Wperm_fams"] >= 0.6 * len(fams)
best = min(("A0", "H", "L", "LH"), key=lambda a: TT[a])
chk["P4_best"] = best; chk["P4"] = TT[best] < TT["D_lzma"]
sumL = sum(F[f]["L_sum"] for f in fams); sumA0 = sum(F[f]["A0_sum"] for f in fams)
chk["P5_L_net"] = d["L_vocab_desc_bits_mean"] + sumL; chk["P5_A0"] = sumA0; chk["P5"] = chk["P5_L_net"] < sumA0
bestS = min(("H", "L", "LH"), key=lambda a: M[a])
chk["falsifier_A0_share"] = (M["X"] - M["A0"]) / (M["X"] - M[bestS]); chk["falsifier_best"] = bestS
chk["falsifier_triggered"] = chk["falsifier_A0_share"] >= 0.8

# exploratory
S, nonS, offs, Xb = T.load()
allf = sorted(S)
sib = {"llmnr": {"dns", "mdns"}, "mdns": {"dns", "llmnr"}, "dns": {"llmnr", "mdns"}, "netbios-ns": {"dns", "llmnr", "mdns"}}
H = T.hand_vocab()
ex = {}
for f in fams:
    train = [g for g in allf if g != f and g not in sib.get(f, set())]
    L, _ = T.learned_vocab(S, train)
    nS = F[f]["nS"]
    ex[f] = {"L_nosib": sum(T.code_fixture(s, L, 3) for s in S[f]) / nS,
             "A0_cacheonly_exact": None}
macro_nosib = sum(ex[f]["L_nosib"] for f in fams) / len(fams)
gainL = {f: F[f]["A0"] - F[f]["L"] for f in fams}
top = sorted(gainL.items(), key=lambda x: -x[1] * F[x[0]]["nS"])[:6]
winners = collections.Counter(min(("A0", "H", "L"), key=lambda a: F[f][a]) for f in fams)
out = {"checks": chk, "explore": {"L_nosib_macro": macro_nosib, "L_macro": M["L"], "A0_macro": M["A0"],
       "top_L_gain_fams(bits_saved_total)": [(f, round(g * F[f]["nS"])) for f, g in top],
       "per_family_winner_A0_H_L": dict(winners),
       "L_nosib_per_family": {f: round(ex[f]["L_nosib"], 2) for f in fams}}}
json.dump(out, open(R / "e12_summary.json", "w"), indent=1)
print(json.dumps(out["checks"], indent=0)); print(json.dumps({k: v for k, v in out["explore"].items() if k != "L_nosib_per_family"}))
