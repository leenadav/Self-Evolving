# Plan: no-LLM random-order and alternative-metric comparators for Amendment F (carry-over with the use-time guard) and the self-only mask operator (151 of 160)

Independently agent-authored, not human-authored. Written and committed before any run. Public demo pool only (`/mnt/project-files/t_public/demo_pool`); no oracle, claims,
INDEX, library or sealed file; no sealed pool; zero LLM spend. The frozen scripts (`carryover.py`, `carryover_usetime.py`, `host_refit*.py`, `lib_replace_d.py`) are imported unchanged.
All of it is demo (seen) data; the operators and the guard were designed on it, so this is a reference level, not evidence for the sealed readings.

## Part F: carry-over across cycles (PR #328 / Amendment F1) and the use-time guard H-M-23
Inputs: the promoted atom lists per cycle, rebuilt exactly as `carryover.py` does (E3 promotion, `host_refit_guard2.py`; must equal the lists in `results/carryover_hm22_log.txt`, else void) and
the open tasks per block (`results/carryover_hm22.json`, `blocks`). A use of cycle k >= 2 targets the open tasks of block k with the atoms promoted in cycles < k.
The frozen order is the promotion order; the frozen outcome is 2 correct uses and 1 wrong use without the guard, 2 and 0 with it (reproduced first).
- **RANDOM ORDER.** The same use step with the carried atom list shuffled, 2000 draws (`Random("20261130:F:<draw>")`, one shuffle per cycle). Per draw: correct uses, wrong uses, with no guard and with the frozen guard (CMIN 4, RATE 1/16).
  Reported: mean and 90 percent range of correct and wrong per arm, and the fraction of draws in which the guard removes at least one wrong use and loses no correct use.
- **RANDOM-REJECT guard.** Reject each use that the order produced independently with the frozen guard's own rejection fraction per draw's use set (the same number of rejections, chosen uniformly): the probability that it removes every wrong use and keeps every correct one, computed exactly per draw and averaged. This is the null for "the guard separates wrong from correct".
- **ALTERNATIVE METRICS** for the same uses, reported as sensitivity, never as a new rule: size-only (|C_t| >= 4), rate-only (hit/|C_t| <= 1/16, admit when |C_t| = 0), CMIN in {1, 2, 4, 8} with RATE 1/16, and RATE in {0, 1/16, 1/8, 1/4} with CMIN 4.
Readings, fixed now: the guard's demo gain **survives a random-order baseline** if, in at least 90 percent of the draws that produce at least one wrong use, the guard removes it without losing a correct use; it **survives the random-reject null**
if the mean exact probability is below 0.5 (with 3 uses and one rejection the null is 1/3, so the demo cannot beat it at 0.05 whatever happens, and that is reported). The size-versus-rate attribution is read from the alternative metrics
(if size-only reproduces every guard outcome, the rate condition is untested, as F.6 already says).

## Part M: the self-only mask operator (`host_refit_mask.py`, 151 of 160; 6 of 9 covered, holdout 1.0)
For the 9 demo tasks with false negatives (`open_anatomy.json`, `fn` true): the operator's width k is the smallest number of trailing zero bits of the differences minus the smallest one, abstaining below 4.
- **Table of all widths.** For each task and each fixed width k in 1..16, the same pipeline with the mask width forced to k for every label (training-clean required, `host_refit.run_task`'s own criterion), recording train and holdout.
  From it, per task: the set of widths that are training-clean, the set that also pass holdout, and the operator's own k.
- **RANDOM WIDTH:** the exact expectation over a uniform choice among the training-clean widths of the task: expected holdout pass, and the expected number of covered tasks over the 9 (sum of per-task probabilities).
- **MIN-WIDTH and MAX-WIDTH** (alternative metrics): the smallest and the largest training-clean width, per task: covered at holdout.
- **NO-ABSTAIN:** the operator's k with the KMIN = 4 floor removed (k >= 1), to test whether abstention does work.
Readings, fixed now: the operator's width choice **survives the random-width baseline** if its holdout covers (6) exceed the random-width expected covers by at least 1.5 tasks. If most training-clean widths also pass holdout (random-width expectation within 1 of 6),
the width inference carries no information on demo and the operator's value is only in knowing when to attempt. The abstention matters if NO-ABSTAIN has holdout failures that the floor avoids.
The 2 non-mask covers of the 6 (`host_refit.py`'s <= 3-value rule) are reported separately from the 4 mask covers.

## Limits
Demo pool; n of 3 uses (F) and 9 tasks (M); the draws estimate an expectation over orders, not new data. No threshold above is a significance claim.
