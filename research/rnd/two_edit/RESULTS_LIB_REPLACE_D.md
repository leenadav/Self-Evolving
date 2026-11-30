# Results: label-decomposed replacement (M12)

Prereg: `PREREG_LIB_REPLACE_D.md`, frozen and pushed (8e99004, 12:02:34Z) before the run started (12:02:36Z).
Exploratory; its motivation came from a training-only diagnosis of the open tasks (disclosed in the prereg). Public
demo pool only. Three disjoint shards; output `results/lib_replace_d.json`, log `results/lib_replace_d_log.txt`.

## Numbers (the 18 tasks lib_replace_t left uncovered)

| Quantity | Value |
|---|---|
| Pass training | 7 |
| Covered (train and holdout) | **5** |
| Holdout pass rate | **0.71** (5 of 7) |
| Capped | 0 |
| Checks, total | 119,113 |

The 5 covers are exactly the 5 "length" tasks of the diagnosis. In each, one search per label fixed the same atom in
two rules, with the same borrowed atom in both:

| Task | Borrowed atom (both rules) | Checks |
|---|---|---|
| te253fe94fe1b | `_u16be(m, 4) + 6 == len(m)` (was `+ 7`) | 75 |
| t3ec6f18d1272 | `_u8(m, 1) & 127 == len(m) - 5` | 382 |
| t68f9f1e7cf22 | `(_u16be(m, 4) & 8191) + 6 == len(m)` | 7,341 |
| td73e9e529efc | `(_u16be(m, 4) & 4095) + 6 == len(m)` | 10,947 |
| t614b4cf4bb72 | `_u16le(m, 4) & 16383 == len(m)` | 13,712 |

The 2 holdout failures are single-label tasks (t2e855136c1cc, t1db603b0b542) where the first training pass is the
same wrong fix lib_replace already found. The 3 two-label false-positive tasks and the 8 other single-label tasks
stay open.

## Predictions
- P1 (at least 2 of the 8 two-label tasks covered): **HELD**, 5.
- P2 (the 10 one-label tasks stay open): **HELD**, none covered; 2 pass training and fail the holdout, as under
  lib_replace.
- P3 (holdout at least 0.7): **HELD**, 0.71, narrowly.
- P4 (at least 1 length task fixed by a verbatim length relation with another constant): **HELD**, te253fe94fe1b.

## Reading
1. **Demo coverage: 142 → 148 of 160** counting this run and RESULTS_LIB_REPLACE_T2.md (t2e855136c1cc); both are
   exploratory and not a preregistered ladder step.
2. **The search factors when the errors factor by label.** A joint two-site search over library atoms would cost the
   product of the per-site searches (about 10^7 to 10^8 checks here); the decomposed search cost 75 to 13,712.
   Each per-label fix must be clean (it may add no new training error), which is what lets the parts compose.
3. **This is again one primitive family.** 4 of 5 covers use a masked length field (`& 2^k - 1`), the family A.1
   already named; the fifth is a length constant. The diagnosis behind this operator was done on the demo, so a
   fresh pool is needed before any claim beyond the demo generator.
4. **False positives do not yield to replacement.** All 9 false-positive tasks stay open: a rule that says its label
   too often needs a new, stricter atom the library does not hold at the right place. That is the next gap.
