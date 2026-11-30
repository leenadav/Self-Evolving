# Results: Amendment A3 on fresh pools 7 and 8 (math lane, M12)

The key holder ran these steps on pools 7 and 8, and the CF audited the totals. The record sha256 is
`4f37c02b5d1494ccbc86e94f35b8e9f41565a7062e1c85c7d6c2ec8f6839de5f`. Only totals are released (A.5), and the readings
follow A.6 and A.7 as frozen. All of this is secondary: none of it is part of the rev 2.1 verdict.

## Totals (pool 7 / pool 8; tasks, train, all, holdout pass rate)

| Step | Pool 7 | Pool 8 | Pooled covered / input | Pooled holdout |
|---|---|---|---|---|
| rev 2.1 lib_compose | 56, 6, 6, 1.0 | 60, 9, 9, 1.0 | — | — |
| rev 2.1 lib_lib | 50, 12, 12, 1.0 | 51, 14, 14, 1.0 | 26 covered | 26/26 |
| **A step 6** (one-atom replacement) | 38, 15, 12, 0.80 (1 capped) | 37, 14, 9, 0.643 (1 capped) | **21 / 75 = 0.28** | **21/29 = 0.72** |
| **A step 7** (templated replacement) | 26, 5, 5, 1.0 | 28, 4, 2, 0.5 | **7 / 54 = 0.13** | **7/9 = 0.78** |

Concentration (A.7, covered tasks only, pooled):
- lib_lib: 7 atoms or rules, 3 families, top family 0.577.
- step 6: 11 atoms, 6 families, top family **0.333**.
- step 7: 1 family, top family **1.0**.

## Readings (A.6, A.7)
- **Step 6: REPLICATES.** The prediction was 0.05 to 0.35 of the input, and the result is 0.28. The replication
  thresholds were at least 0.08, at least 3 tasks and a holdout pass rate of at least 0.7; the result is 0.28, 21
  tasks and 0.72. The top family is 0.333, well below 0.8, so this is **not a single-primitive effect**. Demo was 8 of
  33 (0.24) with holdout 0.80; the fresh pools give 0.28 with holdout 0.72.
- **Step 7: meets the replication thresholds, and is read as a SINGLE-PRIMITIVE EFFECT.** Coverage is 0.13 (≥ 0.08),
  7 tasks (≥ 3), holdout 0.78 (≥ 0.7). But one family covers 100 % (≥ 80 %), and A.6 says the concentration readout
  decides the reading. All 7 covers are one re-instantiated relational form, which on demo was the nibble relation.
  This is a property of the generator's vocabulary, not a general borrowing mechanism.

## What it means
H-M-18 is now supported **out of sample**. A stage that makes one atom too strict is repaired by replacing that atom
with an atom borrowed from unrelated chains. On fresh pools this covers about a quarter of what the ladder leaves
open, across 6 families. That gives M2's space constructor a replace operator beside append, as A.8 says. Templated
replacement adds covers, but only through one primitive, so it is not evidence that relational forms transfer in
general. Neither step changes E-CUM or any frozen arm.
