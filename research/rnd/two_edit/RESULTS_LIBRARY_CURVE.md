# Results: learning curve of cross-chain primitive transfer (M12)

Prereg: `PREREG_LIBRARY_CURVE.md`, committed in 3c388a7 at 08:48:03 UTC, before the run. The shas match
`PREREG_LIBRARY_CURVE.sha256`. Public demo pool only. Output: `results/library_curve.json`, log
`results/library_curve_log.txt`.

## Numbers (68 open tasks; nested random libraries of k other-chain engines, seeded per task)

| k (tasks in the library) | Covered | Median candidates | Median rank of the fix (frequency order) |
|---|---|---|---|
| 5 | 2 | 494 | 439 |
| 10 | 7 | 969 | 613 |
| 20 | 10 | 1,645 | 619 |
| 40 | **13** | 2,911 | **108** |
| 80 | 13 | 4,315 | 117 |
| all ~156 (`RESULTS_LIBRARY.md`) | 13 | ~5,200 | 80 |

Every training pass also passed the holdout, at every k.

## Predictions
- P1 (non-decreasing, at most 13): **HELD**.
- P2 (between 5 and 11 at k = 20): **HELD**, at 10.
- P3 (at most 6 at k = 5): **HELD**, at 2.
- P4 (at least 10 at k = 40 and k = 80): **HELD**, at 13 and 13.
- P5 (the median rank grows with k, but more slowly than the candidate count): **MISSED**, in the useful direction.
  The rank rises from 439 to 619 for k up to 20, then **drops to 108** at k = 40, even though the candidate set doubles.

## Reading
1. **Coverage saturates at about 40 tasks.** Every cross-chain cover on demo is reachable from a random library of 40
   other tasks. That is the same order as the lane's ≥ 30-task bound for detecting self-improvement. An E-CUM chain of
   4 × 32 = 128 tasks is long enough for a primitive store to reach its ceiling, if the store is allowed to hold
   primitives (`plib/1`, and CF condition 2: its own log only).
2. **The frequency prior needs data before it pays.** Below 20 tasks, the cross-task counts are mostly 1, so the order
   is close to plain and the rank grows with the candidate set. At 40 tasks the counts separate the shared
   primitives, and the rank falls by a factor of 5.7 (2.5 bits) while the candidate set grows by 1.8. More knowledge
   finds the fix sooner in a larger space. That is the signature of cumulative knowledge, measured here at the
   operator level.
3. Coverage and ordering saturate at different points: coverage by about 40 tasks, ordering still improving at
   about 156 (rank 80). The two should be read separately in E-CUM's transfer ladder (S7).
