# Results: random-order and alternative-metric comparators for Amendment F and the mask operator (demo pool; independently agent-authored, not human-authored)

Plan `PLAN_CLAIMS_BASELINE.md` (commit 52a4ed1, before any run). Code `claims_baseline.py`. Demo pool only (seen data), no sealed pool, frozen M12 scripts imported unchanged.
Preconditions met: Part F reproduced the frozen order exactly (no guard 2 correct / 1 wrong; frozen guard 2 / 0) and the promotion lists equal the frozen run's; Part M reproduced `host_refit_mask.json` (6 of 9 covered, train/holdout per task identical).
**Deviations from the plan, disclosed:** Part F used **300 random draws, not 2000** (the frozen use step is slow; a 1000-draw run was stopped unfinished at draw 850 after the 300-draw result made it redundant: every draw gave the identical outcome);
run command `env -i /usr/local/bin/python3 -B` (the frozen `carryover.promote` starts a subprocess from `sys.executable`, which is empty under `env -i python3`).

## Part F: carry-over and the use-time guard H-M-23

| Guard variant (same carried atoms, 300 shuffled atom orders) | Correct uses (mean) | Wrong uses (mean) | Draws removing every wrong use without losing a correct one (of 300) |
|---|---|---|---|
| none (carry) | 2.0 | 1.0 | n/a |
| frozen (CMIN 4, RATE 1/16) | 2.0 | 0.0 | 300 |
| size-only (|C_t| >= 4) | 2.0 | 0.0 | 300 |
| rate-only (admit when |C_t| = 0) | 2.0 | 1.0 | **0** |
| CMIN 1 / CMIN 2 (RATE 1/16) | 2.0 / 2.0 | 0.0 / 0.0 | 300 / 300 |
| **CMIN 8** | **1.0** | 0.0 | **0** (loses a correct use) |
| RATE 0 / 1/8 / 1/4 (CMIN 4) | 2.0 | 0.0 | 300 each |

Readings:
1. **The random-order baseline is vacuous on the demo.** All 300 shuffled orders give the same 2 correct and 1 wrong use. Each target has exactly one admissible carried atom, so the atom order never changes which fix is found. The gain does not depend on order, but the order test has no power here.
2. **The guard's demo gain survives every alternative metric except two.** Size-only, any CMIN in {1, 2, 4} and any RATE in {0, 1/16, 1/8, 1/4} all remove the wrong use and keep both correct ones. Rate-only does not (the wrong use has |C_t| = 0, so it passes the rate condition vacuously). CMIN 8 loses a correct use (a correct use sits at |C_t| = 4).
   So the demo effect is entirely the **|C_t| = 0 abstention**; the rate condition is untested, as F.6 and the demo results already say, and CMIN 4 is not tuned but it also is not binding: CMIN anywhere from 1 to 4 behaves the same, and 8 is the first value that fails.
3. **Random-reject null: exact probability 1/3.** With 3 uses and one rejection, a random rejection removes exactly the wrong use with probability 1/3 (mean over draws 0.333). The guard achieves it in every draw, but with n = 3 uses no outcome can beat the null at 0.05, so the demo cannot distinguish the guard from chance rejection. F's fresh pair is the only test.
4. Rule from the plan: the guard "survives the random-order baseline" (300 of 300 draws with a wrong use are cleaned without loss) and the exact null is 0.333 < 0.5 (not a significant separation at n = 3, as pre-stated).

## Part M: self-only mask operator (`host_refit_mask.py`, demo 151 of 160)
The 9 tasks with false negatives; 4 are mask tasks, 2 more are covered by the <= 3-value rule (not mask), 3 abstain.

| Quantity | Value |
|---|---|
| Operator covers (holdout) | 6 of 9 tasks; 4 of the 4 mask tasks |
| RANDOM WIDTH, exact expectation over training-clean widths | 5.44 of 9 covers; 3.44 of the 4 mask tasks |
| MIN-WIDTH covers / MAX-WIDTH covers | 5 / 6 |
| NO-ABSTAIN (floor KMIN 4 removed): trained / covered / holdout failures | 6 / 6 / 0 |

Per mask task, the number of training-clean widths that pass holdout: t614b4cf4bb72 3 of 3, t68f9f1e7cf22 3 of 3, td73e9e529efc 3 of 3, tef9af5901a65 4 of 9.

Readings:
1. **The width inference carries little on demo.** Choosing a training-clean width at random expects 3.44 of the 4 mask covers, against 4 for the operator: the operator's advantage is 0.56 of a task, below the plan's 1.5-task bar. Three of the four mask tasks have only 3 training-clean widths and all pass the holdout; only tef9af5901a65 discriminates
   (4 of 9 clean widths pass, min-width fails it, max-width passes). The coverage comes from allowing a masked-difference atom type (host knowledge of the atom's form), not from reading k off the training probes.
2. **The abstention floor does no work on demo.** With the floor removed, the same 6 tasks are covered and the 3 abstaining tasks still have no training-clean width, so there are 0 holdout failures to avoid. The floor is a guard against a case this demo does not contain.
3. Alternative metrics: max-width covers 6 and min-width covers 5; the operator's smallest-trailing-zero rule is not better than "largest clean width" on these tasks.
4. Limits: demo pool; 9 tasks, 4 mask tasks; the operator was designed after seeing the borrowed masks (M12 reading 4). Not evidence for the fresh-pool D reading.
