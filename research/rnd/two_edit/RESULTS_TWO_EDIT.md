# Greedy two-edit closure of the T space: results, as pre-registered

Prereg `PREREG_TWO_EDIT.md` rev 1 and `two_edit.py` were hashed and committed in `d3d35bd` before the run, and the hashes still verify. Input: the public demo pool, 160 tasks, with the files verified against MANIFEST.sha256 `1e598536…`. LLM off. No oracle, claims, index or sealed file was read. Output: `results/two_edit.json` and `results/run_log.txt`.

| Readout | Result | Prediction | |
|---|---|---|---|
| P1: single-edit coverage (train and holdout) | **61 / 160** | 61 ± 1 | holds |
| P2: greedy (B = 1) coverage | **92 / 160** (+31) | ≥ 84 | holds |
| Tasks with a clean partial but no full fix | 46; greedy closes 31 of them (67 %) | about 46; at least half | holds |
| P3: beam (B = 5) over greedy | +0 (every closing first edit was the top-ranked partial) | ≤ 6 | holds |
| P4: holdout pass rate of two-edit fixes that pass training | **31 / 31 = 1.00** | ≥ 0.8 | holds |
| P5: checks | step 1: 50,491 in all (median 314 distinct candidates per task); step 2: 17,773 in all, at most 1,136 per task | step 2 ≤ 5N per task, ≪ N² | holds |

Coverage by stage, single-edit → greedy: stage 1 14 → 21, stage 2 16 → 21, stage 3 15 → 24, stage 4 16 → 26.

## Observations (not preregistered)
- **Every one of the 31 two-edit fixes repeats one edit kind in two places.** The pairs are add-atom twice (15), relate-field twice (6), set-const twice (6) and mask-both twice (4). The planted gap is therefore a single change applied consistently across two rules: a *lifted* edit.
- 52 tasks have neither a full fix nor a clean partial, and 15 of the 46 partial tasks stay open after the beam.

## Reading
With the gate's graded signal on the training probes, the hypothesis space extends past one template edit at an additive cost. This run used 1.35 × the single-edit checks in total, against the multiplicative N² ≈ 10⁵ per task that exhaustive pairs would need. The extra fixes generalise to the holdout probes with no observed overfitting. The uniform-kind pattern suggests the next primitive: one edit lifted to every site of the same form. A lifted edit would reach these fixes in one step, and possibly some of the 52 tasks without a clean partial. That is a separate prereg.

This coverage is on the public demo pool, where grammar rev 1 was tuned, so it is an in-sample number. It does not change E-CUM's frozen rev-1 space.
