# Results: a host site prior for one-atom replacement (M12)

Prereg: `PREREG_LIB_REPLACE_S.md`, frozen with a copy in the project files before the run. Exploratory. Public demo
pool only. Three disjoint shards ran the frozen script. Output: `results/lib_replace_s.json`, log
`results/lib_replace_s_log.txt`.

## Numbers (the same 33 tasks as lib_replace)

| Quantity | lib_replace | lib_replace_s |
|---|---|---|
| Covered | 8 | **8** (the same tasks and the same fixes) |
| Holdout pass rate | 0.80 | 0.80 |
| Checks, total | 925,722 | 925,622 |
| Median log2 gain in checks-to-fix, on the 10 tasks that pass training | — | **0.001 bits** |

## Predictions
- P1 (7 to 9 covered): **HELD**, 8.
- P2 (median gain at least 1 bit): **MISSED**, 0.001.
- P3 (holdout at least 0.8): **HELD**, 0.80.

## Reading
The site prior changes nothing because the site is not where the cost is. Library atoms form the outer loop, and the
fix's rank is roughly (library atoms ahead of the right one) × (number of sites). Reordering sites inside one library
atom saves at most one pass over the sites, about 50 checks against ranks of 300 to 28,000. The fixed sites are also
already early in source order (a1 or a2 in 6 of 10). For a host prior to pay, it has to act on the **library**
dimension, for example by ranking library atoms by their similarity to the atom they would replace (same readers,
same offsets). It can also act on a joint order. It cannot act on the site order alone. This is recorded for M2's
scheduler. No further demo run is planned.
