# Results: lifted library atoms on the 33 demo tasks still open (M12)

Prereg: `PREREG_LIB_LIFT.md`, frozen with a copy in the project files at 09:17:39 UTC, before the run, and committed in
cda419f (#289). Public demo pool only. Output: `results/lib_lift.json`, log `results/lib_lift_log.txt`.

## Numbers

| Quantity | Value |
|---|---|
| Tasks (open after the whole ladder, 127 of 160 covered) | 33 |
| Pass training | **0** |
| Covered (train and holdout) | **0** |
| Hit the cap of 30,000 checks | 12 |
| Searched to exhaustion | 21 |
| Checks, total | 579,983 |

## Predictions
- P1 (at least 3 covered): **MISSED**, 0.
- P2 (holdout at least 0.8, provided at least 3 pass training): **not applicable**. Nothing passed.
- P3 (at most 10 capped): **MISSED**, 12.

## Reading
1. **The lifted edit adds nothing beyond lib_lib on demo.** For 21 of the 33 tasks the search was exhaustive. No
   borrowed atom placed on any pair or triple of rules fixes them. For the other 12 the search was cut off at the cap.
2. **The lift was already found.** The sibling-rule lift is real: all 18 lib_lib fixes have that form. But on demo,
   partial-guided search already finds every instance of it. The direct operator only pays where it is cheaper, and
   it is not cheaper at triple scale. This prereg did not measure that cost for the 18; that is a separate question.
3. **What remains needs something not in the library.** After the full ladder, the 33 open tasks resist every operator
   built from rev-1 edits and from other chains' primitives. Of these 33, exactly 11 are covered by the cross-donor run
   (RESULTS_CROSS_DONOR.md), which may borrow from later stages of the task's own chain: the leak. On demo, then, 11
   tasks have a fix built from a **primitive that no other chain holds**, and only the future knows it. The other 22
   are not fixed by any donor material. The next question for M1/M2 is primitive discovery, not composition.
