# PR B dev A/B on DK5: result (dev, R, SELECTED-ON N = 3, no counted use)
Run: loop_ab.py af1c6dcf, RUN_NOTE 23bd1c7d, main 41f452d3 (merge of #425), edv0 tree 6b6bf7eb; ledger.jsonl (one line).
Custody: rc 0 both arms, void none, survivors 0, tree check equal (run 6 D0 0b52fb427a60c8b8) both, forbidden opens 0 both,
mask confirmed both (13 masked, canary unreadable).
Mask listing note: the ledger's mask_listing counts 12 matching top-level project folders (0 unmasked); the 13th masked path
is the harness's own canary directory, which is not a top-level folder (13 masked = 12 listed + 1 canary). Free GB 56.2 at start, 49.0 at end. Wrapper clock 07:49:31Z to 10:20:11Z.

## Wall time (from each loop ledger, first to last wall_t; compared between the arms only)
- OFF: 8,564.2 s (142.7 min). N3: 5,444.6 s (90.7 min). Difference: 3,119.6 s (52.0 min) less for N3; an order of magnitude only, since the arms did not share the same load (see caveat).
- Premise check: OFF hit 13 replay timeouts, all on g05 (as in run 6), so the premise of the "~50 min" prediction was met.
- Caveat: the arms ran concurrently until N3 ended (~09:30Z); OFF then ran alone, so the two arms did not see the same load.

## Rows (per gap, from attempt records; n = 8 gaps per arm)
| M1 gap | OFF outcome, checks, timeouts | N3 outcome, checks, timeouts | identical |
|---|---|---|---|
| g01 | budget:exhausted, 6, 0 | budget:exhausted, 6, 0 | yes |
| g02 | dev:invalid, 63, 0 | dev:invalid, 63, 0 | yes |
| g03 | dev:invalid, 63, 0 | dev:invalid, 63, 0 | yes |
| g04 | triage:intentional_limitation, 1, 0 | same | yes |
| g05 | dev:invalid, 63, 13 | **timeout_budget (status TIMEOUT_BUDGET), 12, 3** | no (outcome, checks, timeouts, tally) |
| g06 | triage:insufficient_evidence, 1, 0 | same | yes |
| g07 | triage:insufficient_evidence, 1, 0 | same | yes |
| g08 | triage:insufficient_evidence, 1, 0 | same | yes |
"identical" compares outcome, admitted, checks, timeouts and the attempt tally.

## Against the prediction (PLAN d4926986)
- Wall time about 50 min less: observed 52.0 min less (order of magnitude, unequal load; premise met: 13 timeouts in OFF).
- Closures unchanged at 0: OFF 0 of 8, N3 0 of 8.
- Every other gap's row identical: 7 of 7 non-g05 rows identical; only g05 changed (the stopped gap, no closure).
- g05 under N3: 3 timeouts charged as candidate_verified, 12 checks in all, 1 timeout_budget record; never admitted.
SELECTED-ON: N = 3 and this set were chosen after run 6. Not evidence for any other set or N. No lever chosen.
