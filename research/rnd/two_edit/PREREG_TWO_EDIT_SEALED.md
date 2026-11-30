# Prereg: greedy two-edit closure on sealed T pools 1 and 2, run and scored blind by the key holder (M12 out of sample)

**FROZEN rev 2** (30 Nov 2026, math lane; rev 2 applies the contract falsifier's five fixes, before any sealed run). This file is hashed in `PREREG_TWO_EDIT_SEALED.sha256` and committed before any sealed run. The math lane never sees a sealed task, id or per-task result. Sealed pools 3 and 4 are E-CUM supply and are **not** used.

## 1. Frozen code
- `research/rnd/two_edit/two_edit.py`, sha256 `2b15ac2fb396195fe30b02741d5a0afe490c49b9cd47f173b4d2bbc7e8457e20`, run with `--beam 1`.
- T grammar rev 1: `t_adapter.py` `6b0dc4b2…ebe342` and `t_space.py` `a905a773…f9d0e` (research/rnd/t_space/GRAMMAR.sha256).
- Run as in `research/falsification/T_OOS_COMMITMENTS.md`: `env -i`, no network namespace, `-I -B`, on stripped copies of each pool (engine.py, probes_train.jsonl, probes_holdout.jsonl and task.json only).
- The clean-partial rule, the ranking and the stop rule are the code's, unchanged from #257. **Selection sees training probes only:** the clean-partial rule, the partial ranking and the stop rule read `probes_train.jsonl` alone; holdout probes only score a fix that has already been chosen.
- **Before the run, the key holder checks the sha256 of `two_edit.py`, `t_adapter.py` and `t_space.py` against this section and records the check with the result-file hash.**

## 2. Released (counts only, per pool)
- Covered, single edit and greedy. **"Covered" means the chosen fix agrees with every training AND every holdout probe, for both arms.** The gain is greedy-covered minus single-covered.
- **Totals only, until the E-CUM chain assembly is committed by hash.** The per-stage and per-MF9-level counts are released to the math lane only after that commit.
- Tasks with a clean partial but no full fix.
- The holdout pass rate of greedy fixes that pass training (numerator and denominator).
- Total checks, step 1 and step 2.
- The sha256 of the result file, kept in custody.

## 3. Predictions (before any run)
- The single-edit counts should reproduce T_OOS_COMMITMENTS: 65 (sealed 1) and 63 (sealed 2).
- In-sample, greedy closed 31 of the 99 open demo tasks (0.31, 95 % interval 0.22 to 0.41).
- Predicted greedy coverage:
  - **sealed 1: 65 + 29 = 94 of 160, interval 86 to 104;**
  - **sealed 2: 63 + 30 = 93 of 160, interval 84 to 103.**
- Holdout pass rate of greedy fixes that pass training: **≥ 0.85 pooled** (in-sample 31/31).
- **No L4 task becomes covered.** L4 is a new relation type, and composing rev-1 edits adds no relation.
- Step-2 checks stay under 0.6 × step-1 checks per pool (in-sample 0.35).

## 4. Decision
The holdout pass rate is (greedy fixes that pass training AND holdout) / (greedy fixes that pass training), pooled over both pools.
- **Denominator floor:** if fewer than 20 greedy fixes pass training, pooled, the rate clause is not evaluated and the verdict is **Inconclusive**.
- **Supported:** greedy − single ≥ 15 on each pool, and the pooled holdout pass rate ≥ 0.8.
- **Falsified:** greedy − single < 8 on both pools, or the pooled holdout pass rate < 0.6.
- **Inconclusive** otherwise.

The L4 and cost lines are reported against their predictions without a verdict.

## 5. What it would and would not mean
- Supported: graded composition extends T's hypothesis space out of sample, with fixes that generalise to held-out probes.
- It would not change E-CUM, which stays on rev 1 (PI, 30 Nov). Composition enters only as a separately preregistered grammar rev 2.
- **Contamination rule.** Sealed 1 and 2 are E-CUM decisive pools. After this run they count as *seen* for composition. No grammar rev 2, lifted primitive or other operator built from or after this result is ever evaluated as out-of-sample on sealed 1 or 2. E-CUM on rev 1 is unaffected, because this run changes nothing that E-CUM uses and releases totals only.
- The lifted-pair test needs **fresh** pools, for example sealed 5 and 6 from the key holder, under its own prereg. `PREREG_LIFTED.md` governs only the public demo run.
