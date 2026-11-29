# G-KO v3: walk result (counts only)

Status: **INCONCLUSIVE (supply, visit cap)**. The walk ran to its pre-registered caps; no test, quota, threshold or cap was changed after seeing counts, and the caps are final. WALK_CONFIG sha256 dff62d2e8dc63871cb8bcebdf1a99b8b00a29bf8a76f0f9f87256d4ea50b11d7; code at main 06b576e; seed sha256("GKO-v2" + A0 pipeline 4d17b18b... + salt) (salt hash 719ae5f2...); walk start 18:32:18Z, end about 20:28Z (three chunks, the first two stopped at the 6,600 s timeout and resumed from the cache). Visit log sha256 (ordered list of site-key hashes with outcome pass, fail, hang or rejected): 88adfafb6315dc029655a559846cffa6b64bbf3263cb3e287f4c64d86fd27e97.

## Visits and passes per kind (424 sites tested; 424 = 274 phase 1 + 150 phase 2)
| kind | tested | passing | hang |
|---|---|---|---|
| accept-arm | 13 (pool exhausted) | 2 | 0 |
| range-relax | 30 | 4 | 0 |
| enum-add | 41 | 1 | 0 |
| K4 arm removal | 26 (pool exhausted) | 0 | 0 |
| K5 label swap | 47 | 1 | 0 |
| K6 bound tighten | 64 | 4 | 0 |
| K7 disjunct drop | 65 | 1 | 0 |
| K8 dispatch entry drop | 5 (pool exhausted) | 0 | 0 |
| K9 refinement skip | 30 | 0 | 1 |
| K10 reject-arm drop | 20 | 0 | 0 |
| K11 table value drop | 83 | 1 | 0 |
| total | 424 | 14 | 1 |

Of the core-passing sites, T_ext was run on 19 and rejected 5 (K8 3, K11 1, K7 1); no subtest failure occurred. Two of the 14 passing sites were not chosen: a passing site that duplicates a chosen cluster (T6) or exceeds the family cap is not chosen.

## Chosen set and strata (the walk's output; the sites stay private)
chosen 12 (accept-arm 2, range-relax 4, enum-add 1, K5 1, K6 3, K7 1); effect typing: abstain 6, relabel 0, mixed 6.
Strata: abstain 6 (< 15, visit cap), relabel 0 (< 15, visit cap), total 12 (< 30, visit cap). The decisive G-KO v3 set is not formed. The 12 may be used as a descriptive set only, never as a decisive result. No key, salted hash or companion set has been created from them.
