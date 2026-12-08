#!/usr/bin/env python3
"""E12 pre-freeze data check: counts only (S/R sizes, distinct sets). No arm evaluated."""
import sys, json, collections, pathlib
sys.path.insert(0, str(pathlib.Path(__file__).resolve().parents[1] / "e11_units"))
import e11_eval as E
n = collections.Counter(); sizes = collections.Counter(); distinct = set(); fams = collections.defaultdict(set)
for line in open(E.R / "e1_probe.jsonl"):
    r = json.loads(line); p = r["base"].split("|")[1]; acc = set()
    for k, bm in r["outcomes"].items():
        a, q, _ = k.split("|", 2)
        if a == "identified" and q == p: acc |= E.bits(bm)
    t = E.tokenize(acc, r["orig"])[0]
    n[t[0]] += 1
    if t == "S":
        sizes[min(len(acc) // 16 * 16, 256)] += 1; fs = frozenset(acc); distinct.add(fs); fams[fs].add(r["family"])
print(dict(n)); print(sorted(sizes.items())); print("distinct S", len(distinct),
  "shared by >=2 fams", sum(len(v) >= 2 for v in fams.values()))
