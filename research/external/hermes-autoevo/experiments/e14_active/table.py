#!/usr/bin/env python3
"""Print E14 table from results/e14_active.json."""
import json, pathlib
R = pathlib.Path(__file__).resolve().parents[2] / "results"
d = json.load(open(R / "e14_active.json"))
for a, v in d["arms"].items():
    print(f"{a:16s} R05={v['R@nm05']:.3f} R10={v['R@nm10']:.3f} AUC={v['AUC_pos_vs_nm']:.3f} "
          f"tau={v['tau_nm05']} famFPR={v['fpr_fam50@tau05']:.3f} macro={v['macro_recall@tau05']:.3f}")
import statistics as s
print({g: round(s.mean(a[g] for a in d["accept_rate"].values()), 3) for g in ["X", "M1", "RND"]})
for a, pf in d["per_family_R@nm05_own"].items():
    print(a, pf)
