# Prereg: does greedy two-edit search close the T space where single edits fall short? (math lane, M12)

**FROZEN rev 1** (30 Nov 2026, math lane). This file and `two_edit.py` are hashed in `PREREG_TWO_EDIT.sha256` and committed before any run. R&D under `research/rnd/`, not decisive, no change to the T grammar or to E-CUM. LLM off, zero spend. Input: the PUBLIC demo pool `/mnt/project-files/t_public/demo_pool` (MANIFEST.sha256 `1e598536…`; the engine, probe and task files verified against it). Never read: `oracle.py`, `claims.json`, `INDEX.json`, any sealed pool.

## 1. Question
T grammar rev 1 covers 61 of 160 demo tasks with one edit (train and holdout probes). On 108 tasks some single edit is a *clean partial*: it removes training disagreements and breaks no probe T already gets right. "Many demo gaps need two edits." The exhaustive two-edit space costs about N² ≈ 1.7·10⁶ checks per task at N ≈ 1,300. If the partial signal is monotone (the edits fix disjoint symptom sets), a greedy step costs about 2N. **Does it, and does it generalise to the holdout probes?**

## 2. Method
Per task (`two_edit.py`):
- step 1: the single-edit space of grammar rev 1, a full fix (zero training disagreements), or the clean partials, ranked by the training disagreements they leave (ties by space order);
- step 2, only without a full fix: rebuild the space on the engine edited by each of the best B = 5 partials in order, and stop at the first full fix.
- **greedy** = B = 1; **beam** = B = 5. Holdout probes only score a fix; they never choose one.

## 3. Readouts
Covered (train and holdout) under single, greedy and beam. Holdout pass rate of two-edit fixes that pass training. Checks used in step 1 and step 2.

## 4. Predictions (before any run)
- P1: single-edit coverage reproduces the rev-1 report: 61 of 160 (± 1, from the deterministic tie order).
- P2: greedy closes at least half of the tasks that have a clean partial but no full fix. The rev-1 report implies about 46 such tasks, so greedy reaches **at least 84 of 160** covered.
- P3: beam adds at most 6 more over greedy. The best partial is usually the right first edit.
- P4: the holdout pass rate of two-edit fixes that pass training is **at least 0.8**, against about 0.98 for single edits (61 of 62). The extra capacity overfits a little.
- P5: step 2 costs at most 5·N per task, so the total is under 10 % of the exhaustive N².

## 5. What it would mean
If P2 holds, the hypothesis space can be extended beyond one template edit at additive, not multiplicative, cost, using only the gate's graded signal on training probes. This bears on E-CUM's in-space coverage on T, and on R4/R5 of the research record. A miss on P4 would mean the extra capacity mostly fits the training probes.
