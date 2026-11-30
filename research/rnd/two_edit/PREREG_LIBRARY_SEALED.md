# Prereg: cross-chain primitive library with a frequency prior on fresh sealed T pools 5 and 6, run blind by the key holder (M12 out of sample)

**FROZEN rev 1** (30 Nov 2026, math lane). This file is hashed in `PREREG_LIBRARY_SEALED.sha256` and committed
before any sealed run. The math lane never sees a sealed task, id or per-task result. Pools 1 and 2 are seen for
composition, and pools 3 and 4 are E-CUM supply, so neither pair is used. **Pools 5 and 6 must be fresh**: drawn
by the key holder and never released to any builder or operator run.

Why fresh pools: the operator was designed after the demo leak checks pointed to it (`RESULTS_SELF_DONOR.md`).
The demo result (`RESULTS_LIBRARY.md`) is therefore in-sample. H-M-13 (lifted pairs) is not tested here, because it
was falsified on demo with 0 of 68.

## 1. Frozen code (the key holder checks every sha before the run and records the check)
- `two_edit.py` `2b15ac2fb396195fe30b02741d5a0afe490c49b9cd47f173b4d2bbc7e8457e20`
- `cross_donor.py` `63169675db8bf00c483f83445b3dbf06ef6d7e3d3bdfd70fc23e571894871e3e`
- `library.py` `e29a56e69289022ffe29472119bd22e4b68d3d89d9d14a9f091e05c3ce688c9c`
- `t_adapter.py` `6b0dc4b2dbb369d771cc02c9a17810a26ddb7891f9243ede3ab98f0997ebe342`
- `t_space.py` `a905a773b364e9980d4131e5ff15a9c91268f1b92855e7c9441dcb56e72f9d0e`

## 2. Procedure, per pool P in {5, 6}
1. Run as in `research/falsification/T_OOS_COMMITMENTS.md`: `env -i`, no network namespace, `-I -B`, on a stripped
   copy of the pool (engine.py, probes_train.jsonl, probes_holdout.jsonl and task.json only).
2. `python3 -I -B two_edit.py run --pool P --out two_edit_P.json` (default beam 5, as on demo). This defines
   the **open tasks**: those that neither a single edit nor greedy two-edit covers.
3. `python3 -I -B library.py run --pool P --prior two_edit_P.json --out library_P.json`.
4. Selection reads training probes only, and holdout probes only score a chosen fix, as in the code. The library
   for a task holds only engines of other chains in the same pool. The run may be split by task if a time limit
   needs it, provided `run_task` is called unchanged.

## 3. Released (totals only, per pool, until the E-CUM chain assembly is committed by hash)
- the number of open tasks (after step 2);
- `plain_all`, `freq_all`, `plain_train`, `freq_train` and `covered_both`;
- the median and mean gain in bits, `freq_better` and `freq_worse`;
- the sha256 of both result files, kept in custody.

## 4. Predictions (from the demo: 13 of 68 open covered, 0.19, Wilson 95 % 0.11 to 0.30; gain median 3.36 bits, 13 of 13 better; holdout 13/14)
- Coverage: plain covers **0.10 to 0.30 of the open tasks** on each pool.
- Gain: pooled median **at least 2 bits**, and frequency better on **at least 80 %** of covered-both tasks.
- Frequency covers at least as many as plain, on each pool.
- Pooled holdout pass rate of plain training passes: **at least 0.85**.

## 5. Decision (pooled over both pools unless stated)
- **Floors:** if fewer than 8 tasks are covered-both, the gain clauses are not evaluated. If fewer than 10 plain
  fixes pass training, the holdout clause is not evaluated. Any clause not evaluated makes the verdict
  **Inconclusive** unless a Falsified clause already holds.
- **Supported:** plain covers at least 0.08 of the open tasks on **each** pool; the pooled median gain is at least
  1.5 bits; frequency is better on at least two thirds of covered-both; and the holdout pass rate is at least 0.8.
- **Falsified:** plain covers less than 0.04 of the open tasks pooled; or the pooled median gain is at most 0.5 bits;
  or the holdout pass rate is below 0.6.
- **Inconclusive** otherwise.

## 6. What it would and would not mean
- Supported: primitives harvested from unrelated tasks, ordered by how many tasks share them, close gaps beyond
  the grammar out of sample. That is a measured cumulative-knowledge mechanism for M2's store, at the operator level.
- It changes neither E-CUM rev 1 nor any frozen arm. A store with a primitive layer enters only through its own
  preregistered arm.
- Contamination rule: after this run, pools 5 and 6 count as seen for donor and library operators.
