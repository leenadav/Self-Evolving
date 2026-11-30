# Results: replace one atom by a library atom (M12)

Prereg: `PREREG_LIB_REPLACE.md` (sha 36ce2963…), frozen with a copy in the project files before the run. The step is
exploratory: its design used an analysis of the leaked rules, as the prereg discloses. Public demo pool only. The
frozen script ran on three disjoint shards of the 33 task ids. Tasks are independent, so the shards give the same
result as one run. Output: `results/lib_replace.json` (merged shards), log `results/lib_replace_log.txt`.

## Numbers (33 open tasks)

| Quantity | Value |
|---|---|
| Pass training | 10 |
| Covered (train and holdout) | **8** |
| Holdout pass rate | **0.80** (8 of 10) |
| Hit the cap of 60,000 checks | 1 |
| Checks, total | 925,722 |

Fixes, every one a single replaced atom:

| Task | Replaced by | Chains holding it | Rank | Holdout |
|---|---|---|---|---|
| t0e1d6f8d9432 (jasper) | `_u8(m, 1) & 127 == len(m) - 5` | 3 | 1,380 | pass |
| t8b2a357e53e2 (isle) | same | 3 | 980 | pass |
| tb40a700166c4 (umber) | same | 3 | 891 | pass |
| td6147d0b13a4 | same | 4 | 876 | pass |
| tdffd960be65f | `_u8(m, 1) == len(m) - 5` | 9 | 360 | pass |
| t49dd0f76c29c (eskar) | `_u16le(m, 4) & 16383 == len(m)` | 1 | 27,951 | pass |
| t189ad5a384d2 | `_u8(m, 12) & 15 == _u8(m, 10) >> 4` | 1 | 19,590 | pass |
| t9fbc75d274fc | `_u8(m, 11) & 15 == _u8(m, 9) >> 4` | 1 | 14,625 | pass |
| t2e855136c1cc (marl) | `_u8(m, 1) == len(m) - 5` (not the hidden atom) | 9 | 303 | **fail** |
| t1db603b0b542 | `_u8(m, 7) == _tlvcount(m, 8, len(m) - 1)` | 1 | 21,520 | **fail** |

## Predictions
- P1 (at least 4 of the 5 named tasks): **HELD**, 4. t2e855136c1cc passes training with a different atom and fails
  the holdout.
- P2 (at most 1 of the other 3 rule-leak tasks): **HELD**, 0.
- P3 (holdout at least 0.8): **HELD**, at 0.80.
- P4 (at least 5 of 33): **HELD**, 8.
- P5 (at most 25 capped): **HELD**, 1.

## Reading
1. **Loosening, not adding, was the missing edit.** Of the 8 tasks that looked like "a whole rule is missing" and were
   covered only by a leak, 4 are fixed by replacing one too-strict atom with an atom another chain already holds.
   So are 4 more open tasks. Demo coverage goes from 127 to **135 of 160**. Every earlier library operator only
   appended atoms, and so could never repair a rule that had become too strict.
2. **The three-chain length-with-flag atom fixes four tasks at rank under 1,400.** The frequency prior works as in
   RESULTS_LIB_NULL.md.
3. **Both holdout failures fit the lib_null pattern.** One uses a primitive held by a single chain (`_tlvcount`). The
   other is a common atom that passes training without being the hidden one. All 3 single-chain fixes that passed the
   holdout are relations with offsets: a nibble relation and a masked length.
4. **What the gain does and does not show.** Every replacement atom comes from the engines of other chains, and the
   operator reads no leaked rule. But the choice of a replace operator, and the expectation that the length-with-flag
   atom would fix the jasper-like tasks, came from inspecting the leaked rules. The demo gain is therefore motivation,
   not evidence.
5. **Exploratory.** The design followed a look at the leaked rules. Confirmation needs a fresh pool. The operator is
   a candidate for the next sealed prereg revision, beside the append-only library.
