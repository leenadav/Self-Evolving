# RESULTS_CARRYOVER: carry-over of promoted host-refit atoms (demo pool, mechanism check)

Prereg: PREREG_CARRYOVER.md, pushed at 13:31:49Z (ba1fdbe3) before the run. Output: results/carryover.json and
results/carryover_log.txt. Demo pool only. This is a mechanism check and not evidence of generalisation.

## Summary (cycles 2 to 4)

| Arm | Correct uses (holdout pass) | Wrong uses (training pass, holdout fail) | Candidates checked |
|---|---|---|---|
| Carry (guarded) | 2 | 1 | 198 |
| Unguarded | 2 | 1 | 198 |
| Placebo | 0 | 0 | 214 |
| Base | 0 | 0 | 0 |

Uses:
- Cycle 3, te253fe94fe1b: correct. The cycle-1 mask atom `(_u16be(m, 4) + 6) - len(m) & 8191 == 0`, promoted from
  td73, was placed on both labels (flint and garnet). This task is open under the frozen ladder.
- Cycle 4, t68f9f1e7cf22: correct. The same atom was placed on both labels (cobalt and cedar). This is the use that
  disclosure 1 predicted.
- Cycle 3, t2e855136c1cc: **wrong**. The cycle-2 atom `_u8(m, 1) - (len(m) - 5) in (0, 128)` passes training and fails
  the holdout.

## Predictions

| | Prediction | Outcome |
|---|---|---|
| P1 | Carry ≥ 1 use in cycles 2–4, including t68f in cycle 4 | **Hit** (2 correct uses, t68f included) |
| P2 | Carry 0 wrong uses | **Miss** (1, t2e855136c1cc) |
| P3 | Unguarded wrong ≥ Carry wrong | Hit, but vacuous: the two arms promoted identical atoms in every cycle |
| P4 | Placebo 0 uses | Hit (disclosure 3 did not apply: the permuted atoms differ from the originals) |

## Reading

1. **Carry-over works as a mechanism.** An atom learned in cycle 1 fixed two later tasks in other chains, and both
   fixes hold out. The task where it went right, te253, was not predicted.
2. **The near-miss guard did nothing here.** On these blocks, E3 and E2 promoted the same five atoms, so the guard
   cannot be credited or blamed for anything in this run.
3. **The wrong use is a transfer error, not a promotion error.** The `in (0, 128)` atom was admissible where it was
   learned. It is wrong on t2e, a different task. The guard tests an atom against the *source* task's near-misses.
   Nothing tests it against the *target's* near-misses. Post hoc hypothesis for a fresh pool (H-M-22, not tested
   here): re-apply the guard at use time, admitting a carried atom on a target label only if the target's contrast
   set has |C| ≥ 4 and the atom accepts at most 1/16 of it. A use-time guard would need its own prereg. It must not
   be fitted to this one wrong case.
