#!/usr/bin/env python3
"""Effective-window table (tuning half, fixtures): what a window W actually covers. usage: effective_window.py CASES OUT_MD"""
import os, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
from transferx import data, run, split  # noqa: E402

WS = (24, 96, 192, 512, 2000)
fa = data.load_families(sys.argv[1])
cm, f2c = data.load_clusters()
tuning, _ = split.halves(f2c, fa)
rows = ["| family | messages | median length | shortest | W | byte share inside W | template length at n=4 (mean, = min(W, shortest sample)) | identical positions at n=4 (mean) |", "|---|---|---|---|---|---|---|---|"]
for f in tuning:
    m = fa[f]
    L = sorted(len(x) for x in m)
    for W in WS:
        share = sum(min(W, len(x)) for x in m) / float(sum(len(x) for x in m))
        ells, ids = [], []
        for j in range(run.N_RESAMPLE):
            tr, _ = run.split(m, f, 4, j)
            ell = min(W, min(len(s) for s in tr))
            ells.append(ell)
            ids.append(sum(1 for i in range(ell) if len({s[i] for s in tr}) == 1))
        rows.append("| %s | %d | %d | %d | %d | %.2f | %.1f | %.1f |" % (f, len(m), L[len(L) // 2], L[0], W, share,
                    sum(ells) / len(ells), sum(ids) / len(ids)))
open(sys.argv[2], "w").write("\n".join(rows) + "\n")
print("\n".join(rows))
