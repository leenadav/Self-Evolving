# Results: no-LLM comparators for Amendments B and C on the demo pool (independently agent-authored, not human-authored)

Plan `PLAN_LIB_BASELINE_BC.md` (commit a32ce21, before any run). Code `lib_baseline_bc.py`. Demo pool only (seen data; the operators were designed on it), no sealed pool.
Reproduction precondition met: Part B ranks equal the committed `lib_replace.json` and `lib_replace_sim.json` checks on all 10 tasks (0 mismatches);
Part C `freq` mode reproduced `lib_replace_d.json` (checks, fixes, holdout) on all 7 non-stuck tasks.

## Part B: Jaccard similarity order (n = 10 tasks; k = 1 on 7, k > 1 on 3)
Gain of SIM (positive = SIM cheaper), bits per task, median over tasks, bootstrap 90 percent interval of the median (10000 resamples, seed 20261130):

| Comparator | Median | Mean | 90 percent interval |
|---|---|---|---|
| FREQ (frozen frequency order) | 4.16 | 4.22 | [3.34, 4.25] |
| RANDOM (expected, 5000 permutations) | 6.67 | 6.34 | [5.73, 7.70] |
| SIM-SHUFFLED placebo (Jaccard values permuted over candidates) | 6.31 | 6.12 | [5.84, 7.80] |
| SIM2 = difflib ratio instead of Jaccard (positive = Jaccard cheaper) | 2.68 | 2.31 | [2.14, 4.03] |

Also, FREQ over RANDOM (g_rf): median 3.72 bits.

Rule from the plan: SIM over RANDOM median >= 1 with lower bound > 0.5, and over SIM-SHUFFLED >= 1: **independently supported on demo** (6.67, lower 5.73; 6.31). The not-supported condition is not met.

**Robustness caveat (important).** SIM2 (difflib) is 2.68 bits **more** expensive than Jaccard (the last row: SIM is cheaper by that much). The gain is specific to the token-set
Jaccard definition (called function names and integer literals), not to similarity in general. Jaccard was chosen after seeing these tasks, so this gap is selection-exposed.
Amendment B tests Jaccard only, so a fresh-pool replication would still not license "similarity" generally.

## Part C: label-decomposed replacement, step 9 (18 tasks; 11 are stuck at their first label in every order because the candidate set was exhausted, capped = 0)
20 draws each (`Random("20261130:<tid>:<seed>:<mode>")`):

| Order | Covers of 18, mean (min-max) | Seeds with >= 5 covers | Train (of 18) | Holdout pass rate | log2(checks / FREQ checks), per-task median [90 percent] |
|---|---|---|---|---|---|
| FREQ (frozen) | 5 | n/a | 7 | 0.71 | 0 |
| RANDOM (pairs shuffled per label) | 4.75 (4-6) | 13 of 20 | 7.0 | 0.68 | -0.18 [-1.08, 4.01] |
| COUNT-SHUFFLED (atoms in random order) | 4.70 (4-6) | 13 of 20 | 7.0 | 0.67 | 0.31 [-0.77, 4.16] |

Rule from the plan: RANDOM mean covers >= 4, so **the coverage is attributable to the decomposition, not to the frequency order**. Frequency order is not needed for coverage, for
the training count (7 in every draw) or for the holdout rate, and it gives no reliable saving in checks on these 7 tasks (the interval spans zero; 7 task pairs).
The 5 covers are the 5 two-label tasks whose labels share one blocking length atom, so almost any order finds a clean per-label fix once the search is per label.

## Readings
1. B: against an uninformed order the Jaccard order is worth about 6.7 bits on demo, but only for Jaccard (difflib is 2.7 bits worse). Frequency alone is 3.7 bits better than random.
2. C: step 9's demo result is a property of decomposing the search by label. A sealed-pool replication of C step 9 should therefore not be read as evidence for the frequency order or for any
   library prior; it tests whether label-wise search closes tasks, and a random order is the right null for it. The expected RANDOM coverage on the demo is 4.75 of 18 against 5 (FREQ).
3. Limits: demo pool, 10 and 7 tasks, wide intervals; B's Jaccard was designed on these tasks; C's 11 stuck tasks are assumed open under every order because the first label's whole
   candidate set is exhausted; the 20-draw means are Monte Carlo estimates of an expectation over orders.
