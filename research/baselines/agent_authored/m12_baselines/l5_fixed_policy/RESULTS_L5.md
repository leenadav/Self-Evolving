# L5 fixed-policy acquisition arm: results on the counted seed 11 (independently agent-authored, not human-authored)

Preregistered in PREREG_L5_FIXED_POLICY.md (merged b66e5db). The key holder ran the frozen code (sha256 verified:
`l5_arm.py` e737e13e…b4c4, `dev_run.py` a7851109…a144c) on ACQ-1's 30 seed-11 relabel tasks and scored it with
ACQ-1's `score.py` (scorer sha 7a1c3301…7d). Release: `results/scores_seed11.json`, sha256 e2a226e5…4b04. N = 30, all
tasks valid, censored at 64. I did not run seed 11. Analysis: `analyse_l5.py`, output `results/analysis_seed11.txt`.

## Result
| Policy | Mean calls (censored at 64) | Median | Found within 64 |
|---|---|---|---|
| **A (registered primary comparator)** | **36.97** | 35.0 | 21 / 30 |
| L (labels only) | 32.33 | 26.5 | 24 / 30 |
| M (KL=16 labels, then active) | 34.90 | 35.0 | 21 / 30 |

Within k calls (found): k=8 A 5, L 6, M 6; k=16 A 6, L 10, M 10; k=32 A 14, L 17, M 14; k=64 A 21, L 24, M 21.

## Stated plainly
- **Dev-to-test drop.** A was chosen on dev seed 5, where its mean was 17.8 (23 of 24 found); on the counted seed it is 36.97
  (21 of 30 found), about double. On seed 5 A beat L by about 18 calls; on seed 11 A is worse than L by 4.6 calls. The
  dev advantage of abstention-first did not transfer.
- **No re-selection.** A stays the registered primary comparator. L is the hindsight-best on seed 11 and is reported only as
  the labelled sensitivity the prereg named. A learned acquisition arm is judged against A (CI rule in the prereg).
- **Sensitivity (not registered as primary).** Paired log2 calls, 95% bootstrap CI (10000 resamples, seed 20261129):
  A - L +0.269 [0.115, 0.444]; A - M +0.169 [0.032, 0.350]; M - L +0.100 [0.028, 0.193]. Positive means more calls.
  N = 30 tasks, one run each, so these are descriptive of this task set only.
- **What is not shown.** The result does not say why the dev seed misled. Candidate causes (the dev driver used a
  stand-in scorer and a beta filter, and seed 5 tasks were not the relabel build) are untested hypotheses.

## Custody
Re-run under the same frozen code (hashes above unchanged). The first run was under the key holder's uid with
`Bundle.hidden` readable. The re-run: uid separated (every arm ran as uid 100001), binding test 90 of 90 denied
(the key, the oracle logs and custody), scores identical to the unseparated run (`scores.json` byte-identical, sha256
e2a226e5…4b04). Source: key holder's release via the PI.
