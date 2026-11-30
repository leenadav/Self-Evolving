# RESULTS_PIPELINE_MATRIX: every repair operator on every open demo task, and three orders (M15 §4)

Prereg: PREREG_PIPELINE_MATRIX.md, pushed at 13:55:18Z (cd0f607, merged as #336). The run's output files were created
at 13:55:27.01Z (`results/pipeline_matrix_run.txt`) and 13:55:27.05Z (`results/pipeline_matrix.json.log`), after the
push. The run finished at 15:07:34Z. **Demo pool only.** The operators and the M15 order were designed on the demo, so
nothing here is evidence for a fresh pool, and no sealed pool was touched. Errored cells: 0 for every operator.

## Per operator, each run as if it were first on all 67 tasks

**Mean CPU s** = the mean over the 67 tasks of the child CPU (user + sys) of that operator's per-task subprocess, start-up
included. Each cell is its own process, so start-up is paid once per task. Its size depends on the script: the library
operators (library, lib_compose, lib_lib) and one-atom replacement (lib_replace, lib_replace_sim) load the engines of
other chains, the 4 to 12 s the prereg mentions. host_refit_guard2 and contrastive_eq read only the task and its
anatomy, so their start-up is a few tens of milliseconds. The prereg's sentence on start-up overstated it for those two.

| Operator | covers (all) | p | wrong | mean CPU s | p/c |
|---|---|---|---|---|---|
| host_refit_guard2 | 8 | 0.12 | 0 | 0.05 | 2.45 |
| contrastive_eq | 2 | 0.03 | 0 | 0.04 | 0.72 |
| **lib_replace_d** | **46** | **0.69** | 2 | 8.5 | 0.081 |
| lib_replace_t2 | 16 | 0.24 | 0 | 5.1 | 0.047 |
| lib_lib | 22 | 0.33 | 0 | 21.7 | 0.015 |
| library | 13 | 0.19 | 1 | 13.7 | 0.014 |
| lib_replace_sim | 22 | 0.33 | 1 | 65.5 | 0.005 |
| lib_replace | 21 | 0.31 | 2 | 67.7 | 0.005 |
| lib_compose | 4 | 0.06 | 0 | 17.4 | 0.003 |

Union: 58 of 67.

## Orders (claim = first training pass; cover = claim whose holdout passes)

| Order | claimed | covered | wrong | total CPU s |
|---|---|---|---|---|
| ladder (sealed order) | 59 | 57 | 2 | 5,515 |
| pc (M15 demo p/c) | 59 | 58 | 1 | 2,980 |
| **routed (M15 anatomy routing)** | 59 | **58** | **1** | **2,405** |
| measured (in-sample reference only) | 59 | 57 | 2 | 2,124 |

Routing branches: 17 tasks had false negatives only, 43 false positives only, and 7 were mixed.

## Predictions

| | Prediction | Outcome |
|---|---|---|
| R1 | union ≥ 50 of 67 | **Hit** (58) |
| R2 | routed covers ≥ 0.9 × ladder | **Hit** (58 vs 57) |
| R3 | routed CPU ≤ 0.5 × ladder | **Hit** (0.44). CPU includes each script's start-up, which penalises cheap operators, so the true check-count ratio is likely smaller still. |
| R4 | routed wrong ≤ ladder wrong | **Hit** (1 vs 2) |
| R5 | pc covers ≥ ladder, at lower CPU | **Hit** (58 vs 57; 2,980 vs 5,515) |
| R6 | measured p/c: top 2 are host_refit_guard2 and contrastive_eq, bottom is lib_replace_sim | **Miss**. The top 2 hold, but the bottom is lib_compose, and lib_replace_sim is 7th of 9. The ranking is on CPU, which includes start-up, the caveat stated in R3. |

## Reading

1. **Ordering by M15's p/c and routing by anatomy both halve the cost at equal quality.** On demo the routed order
   uses 0.44 of the ladder's CPU. It covers one more task and makes one fewer wrong claim, but differences of one
   task are within noise. The cost ratio (0.44) is the only separation, and it is a demo check of an order designed
   on the demo, not a fresh-pool result.
2. **The surprise is label-decomposed replacement.** Run as the last step of the ladder, M15's table gave it
   p = 5/18 and ranked it near the bottom. Run first, it covers **46 of 67** (holdout 46/48) at 8.5 CPU s per task,
   the largest single operator by far. It is third by p/c. Every task it covers, some other operator also covers.
3. **The method lesson.** M15 §4's p and c were measured on each operator's *residual* input, the tasks that earlier
   steps had left. Those are the hard tasks, so the rates are conditional on order. Simon–Kadane needs each operator's
   rate on the same input, which only a matrix like this one gives. Any pipeline amendment must take its priors from
   unconditional rates, or state that they are conditional. On fresh pools only the ladder's conditional rates exist
   so far.
4. The in-sample `measured` order is the cheapest (2,124) but makes 2 wrong claims, through lib_replace_d's 2 wrong.
   It is a reference, not a candidate.
