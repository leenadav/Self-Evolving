# PREREG_PIPELINE_MATRIX: every repair operator on every open demo task, and three orders scored on it (M15 §4)

Frozen before the run. Math lane, 30 Nov 2026, at the PI's request (steps 1 and 2 of the pipeline plan; the amendment
waits for the B to E releases). **Demo pool only.** Every operator here was designed after looking at the demo, and the
M15 order was read off demo rates, so nothing here is evidence about fresh pools. It checks whether the routing in
M15 §4 is internally consistent, and it gives the Theorist per-task costs to score the c/p ordering.

## Frozen code

| File | sha256 |
|---|---|
| pipeline_matrix.py | 33ec05a0b4f77f88ead5f4eedda1a12d083aabf3e1413d07ceb300f6ba18709a |
| pipeline.py | 0f7b05fc9e658f0bfc321ba4b15644a7e239834df1801858b4c6ad73c5359bd3 |

Operators, run unchanged at their merged shas: library.py (frequency order), lib_compose.py, lib_lib.py,
lib_replace.py, lib_replace_sim.py, lib_replace_t2.py, lib_replace_d.py, host_refit_guard2.py,
contrastive_append_eq.py. Plus open_anatomy.py for routing.

Commands:
1. `python3 -B pipeline_matrix.py --pool /mnt/project-files/t_public/demo_pool --open-from results/net_greedy.json --out results/pipeline_matrix.json --jobs 4`
2. `python3 -B pipeline.py --matrix results/pipeline_matrix.json --out results/pipeline.json`

## Design

- **M** = the 67 tasks of `results/net_greedy.json` with `net_all` false, i.e. open after steps 1 and 2 (single
  edit and two-edit greedy). Every M15 order begins with those two steps, so they are a fixed prefix and are not scored.
- Each operator runs on each task as if it were first, with one-task inputs whose upstream `all` is false.
- **Cost** is the child's CPU seconds (user + sys). It is the one measure common to all operators. It includes each
  script's start-up (loading the 160 engines, about 4 to 12 s), which penalises cheap operators. The operators' own
  check counts are logged beside it where they exist. The host refit and contrastive tightening log none.
- A task is **claimed** by the first operator in an order whose fix passes training. A claim is a **cover** if its
  holdout passes, and a **wrong** claim otherwise. Orders are `ladder`, `pc`, `routed` and `measured`, as defined
  in pipeline.py's docstring. Mixed-anatomy tasks follow the pc order (a choice made here, since M15 §4 does not route
  them). `measured` is in-sample and is reported only as a reference.
- The smoke test on two tasks (te253fe94fe1b, t0a503a9d6b1a) was run before this prereg to check that every operator
  runs. Its rows are discarded; the full run recomputes them.

## Predictions

- **R1.** The union of all operators covers at least 50 of the 67 tasks.
- **R2.** routed covers at least 0.9 × ladder's covers.
- **R3.** routed costs at most 0.5 × ladder's total CPU.
- **R4.** routed has at most as many wrong claims as ladder.
- **R5.** pc covers at least as many as ladder, at lower total CPU.
- **R6 (the c/p ordering).** Among the operators of M15 §4's table, the measured p/c rank agrees with M15's on the
  top 2 (host_refit_guard2 and contrastive_eq, in either order) and on the bottom 1 (lib_replace_sim). This is scored
  on CPU cost.

Every miss is reported as a miss, and no order or operator is changed after the run. Operator errors (non-zero exit)
are reported per operator, and an errored cell counts as not claimed.
