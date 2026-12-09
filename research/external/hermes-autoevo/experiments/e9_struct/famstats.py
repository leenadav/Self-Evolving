#!/usr/bin/env python3
"""E9 pre-step: which families have Phase-1 (guided) lengths? Uses only Phase-1 data, no eval results."""
import sys, pathlib, json
HERE = pathlib.Path(__file__).resolve()
sys.path.insert(0, str(HERE.parents[1] / "e1_probe"))
sys.path.insert(0, str(HERE.parents[1] / "e8_nested"))
import analyze as A  # noqa
from e8_eval import load_phase1  # noqa

fam, _, lens, _ = A.load()
ph = load_phase1(A.R / "e8_guided.jsonl", "guided")
out = {}
for f in sorted(fam):
    ids = fam[f]
    if len(ids) < 4:
        continue
    w = sum(1 for i in ids if ph.get(i, (set(), {}))[0])
    out[f] = {"fixtures": len(ids), "with_lengths": w, "length_bytes": sum(len(ph.get(i, (set(), {}))[0]) for i in ids)}
    print(f, out[f])
Lset = sorted(f for f, v in out.items() if v["with_lengths"] * 2 >= v["fixtures"])
print("L-subset (>=50% fixtures with >=1 active length):", Lset)
json.dump({"families": out, "L_subset": Lset}, open(A.R / "e9_famstats.json", "w"), indent=1)
