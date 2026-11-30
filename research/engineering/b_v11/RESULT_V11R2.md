# V11 rev 2 rerun on the independent kind-share mode: result (independently agent-authored, not human-authored)

Plan: `V11R2_SCORING_PLAN.md` (commit 22d2244, before any bundle was opened). Draw: Engineer, seeds 20001-20200, 200 accepted (log sha256 4ede3486…, ledger entry 14). Pin: #330 merge 0b79ae9d (ledger entry 13). Rule b6c14ad0, b_v11 35dc244f, b_v11g 62149978, scorer a02ac46f, unchanged; thin wrapper `bv11r2_score_ks.py` (sha256 656893f1…) adds `kind_share_beta=0.01` to the scorer's `G.draw` calls. One run, 3.6 minutes, no assertion failure (every rebuilt site count equalled the key's M). Report: `results/RESULT_V11R2.json`, sha256 cad1db225d102d208cd3fe19c343db0e934f9e8645eda20b3eaa7a7d8e22a895.

**Verdict line (the scorer's own): V11 PASSES (no detectable excess; read with n_tasks_to_exclude_plus_0.10).** The CF reads the verdict.

| Leg | Test | Hit rate | Excess over chance | 95% family bootstrap | Reading |
|---|---|---|---|---|---|
| B-V11g (g-site chance) | top-1 | 0.020 | -0.012 | [-0.028, 0.009] | pass |
| B-V11g | top-10 | 0.290 | -0.025 | [-0.089, 0.036] | pass |
| B-V11 (all sites) | top-1 | 0.005 | -0.019 | [-0.028, -0.005] | pass |
| B-V11 | top-10 | 0.185 | -0.051 | [-0.101, -0.001] | pass |

All four lower bounds are at or below 0 (fail needs one above 0); no point estimate is above chance. Tasks needed to exclude an excess of +0.10: 2, 7, 23 and 51 for the four rows. The relabel stratum equals the all-task block (every task is relabelled).

## Refusals
31 in-draw kind-share refusals occurred in 19 of the 200 draws. Per the Engineer, each refused whole task was followed by a redraw of family and task seed within the same seed, as `G.draw` does, and only the accepted bundle was kept; 0 draw-level refusals. The 200 scored bundles are all accepted bundles.

## Scope
This pass is on the independent kind-share mode (beta 0.01). It does not change the taskgen/1 V11 failure in #297. The wrapper is not frozen; its only change is the beta argument.

## Limits
- The pass is read with the CF's limit (ledger entry 13): the V12-ks control detects only strong leaks (a marker on every input), so the pass does not exclude weaker within-kind leaks.
- Power: the largest of the four needs is 51 tasks to exclude an excess of +0.10; 200 were scored and the largest upper bound is 0.036. That exclusion is for the scorer's chance model and the per-task excess it measures; a leak below +0.10 per task is not excluded.
