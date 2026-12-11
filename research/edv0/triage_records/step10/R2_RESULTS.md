# R2 instrument replay: results (M1 lane, PI 17:48Z follow-up 2). Report-only, dev, R, SELECTED-ON. Counts only.
Procedure fixed first: R2_PROCEDURE.md sha 9bcb0f30, written 17:57:18Z, before the run and before any position was read.
Mapping: FIXED_RULES_ADDENDUM1.md 5417fbca, unchanged. Evidence: step10/r2/ (SHA256SUMS; rows.json and the per-set files are
INTERNAL-ONLY because they hold source lines and observed values).

## Run
- 18:15:26Z (clock at launch) to 18:18:49Z (mtime of the last output; the 18:18:55Z poll found it ended). rc NOT captured: clean by
  output lines and 0 survivors only, weaker than the harness rule (rc 0). One detached process (setsid nohup) under mask_exec (list 7275647f, 13 masked, canary
  unreadable, 17 needed paths ok), 43 GB free at start. Code: run/threshold.py guards/probe_edits/replay_stderr/parse_hits at
  head 81e043b8, every loop flag off, no loop, no candidate check, no gate, holdout not read. Script r2/r2_run.py 4a725d63.
- Fresh D0 trees, each equal to the recorded run_start tree: DK5 0b52fb42 (run 6), dk3 3bb8da0e (dk3 run 2), set1 f3af5ac9 (dry run 4).
- Guards: eligible rejecting-guard terms on the recorded localize sites of the listed gaps. DK5 13 (10 with hits), dk3 17 (17),
  set1 10 (10). One probe build per tree (artifacts 9522998d, 215b55ec, 6262223d).
- Inputs replayed, each alone: every dev input the adapter holds (DK5 2,304, dk3 1,956, set1 1,980). Inputs with no probe output:
  2,035 / 1,809 / 1,941 (most inputs never reach these guards; replay_stderr also returns empty on a 60 s timeout, so a timeout
  cannot be told apart here).

## Harm rows first (in-cap fixes under R1; model positions, R1 / R2 cap 8 / R2 uncapped)
| fix | R2 term | hits / distinct values | fix value in R2 list (rank) | R1 | R2 | R2 uncapped |
|---|---|---|---|---|---|---|
| DK5 g01 tight dev-passer | observable | 74 / 6 | no | 5 | 5 | 5 |
| dk5:k3 E (g01) | observable | 74 / 6 | yes (2) | 12 | 12 | 12 |
| dk5:k4 E (g01) | not covered | - | - | 50 | 50 | 50 |
| dk3:k1 E (g01) | observable | 16 / 1 | yes (1) | 48 | 48 | 48 |
| set1 admitted A | observable | 39 / 11 | no | 2 | 2 | 2 |
(a) pushed beyond 63 or out of the order under R2: 0 of 5. (b) position change vs R1: 0 for all 5.
R1 model positions equal the census's (calibration unchanged: recorded 5, 12, 50, 50, 3).

## Units
| unit | R2 term | hits / distinct values | E value in R2 list (rank) | R1 | R2 | R2 uncapped | within 63 |
|---|---|---|---|---|---|---|---|
| dk3:k2 | observable | 31 / 18 | no | not generated | not generated | not generated | no |
| dk5:k2 | observable | 70 / 5 | yes (2) | not generated | ~303 | ~303 | no |
| dk5:k5 | observable | 61 / 7 | yes (1) | ~208 (recorded 296) | ~194 | ~194 | no |
set1:k3 out of scope (not a constant edit). Literals on the units' sites: observable 6 to 7 per unit, the rest not covered (41 to
226) or covered with 0 hits (0 to 3); unobservable literals keep R1's values, as fixed.

## Note on the score (disclosure)
The procedure fixed "tier, then score, then generation order" and "same model as the census" without naming the score. The primary
table uses R1's score (library frequency, as the census modelled R1 and R4), so R2 changes only WHICH values are generated, not
their place. After reading the primary positions, the lane also computed a POST-HOC variant with score = minus the value's rank
(as the census modelled R3), script r2/r2_model_rank.py. It is not the fixed rule:
| row | R1 | R2 rank-scored |
|---|---|---|
| DK5 g01 tight passer | 5 | 42 |
| dk5:k3 E | 12 | 14 |
| dk5:k4 E | 50 | 66 (beyond 63) |
| dk3:k1 E | 48 | 3 |
| set1 admitted A | 2 | 92 (beyond 63) |
| dk3:k2 | not generated | not generated |
| dk5:k2 | not generated | ~177 |
| dk5:k5 | ~208 | ~184 |
Variant harm: 2 of 5 in-cap fixes pushed beyond 63; no unit within 63.

## Reading (CF wording, 18:21Z; counts only, n = 3 in scope)
Under R2 as fixed, and under one post-hoc rank-scored variant, no in-scope E comes within 63 (n = 3). R2 as fixed does not test the
ordering: with R1's library-frequency score it changes only WHICH values are generated, so "0 of 5 harmed" is close to true by
construction (dk5:k4's term is not covered, so it cannot move). The post-hoc variant was chosen after seeing the primary positions,
so it is not a result for or against R2. In the sense of the original question (does observed-frequency order help), R2 is NOT
COMPUTED; what is reported is "R2 value set only, no benefit within 63".
- Lower bounds: replay_stderr returns empty on a 60 s timeout, so no-hit cannot be told from a timeout (2,035 / 2,304, 1,809 / 1,956,
  1,941 / 1,980 inputs had no probe output). Observed values, and so the R2 lists, are LOWER BOUNDS. dk3:k2 "E value not observed"
  may be a hit that timed out; it does not mean the value is absent from the traffic.
- dk3:k2: not generated under R1, R2 and R2 uncapped; under R4 generated at about 446 (census). Unchanged.
- dk5:k5: R1 model ~208 vs recorded 296 is a calibration miss (88 low), so its R2 ~194 is not a measure of improvement.
- m1_arm R-label on dev only; not a withheld-arm result.
