# Scoring note: LIB_PREDICTIONS_POOLS_11_12_D.md (sha256 6f3871bd…, commit c270e95f) against the released pools 11/12 totals (theorist)

Release: key holder record `RELEASE_pools1112_D.txt` (sha256 82661c188434ff48f491c0a8d1f8ce7780402701597f74f862adeb4c7410fae8), CF-cleared, 14:45Z. Order of events as the key holder states them: my predictions were committed 12:44:09Z, about 8 seconds after the draw and before any step ran, so they are blind to every result but not to the draw. Scored as written, item by item; nothing is re-fitted.

Totals used (pool 11 / pool 12 / pooled): F = 12 / 14 / 26, from 20 and 21 anatomy tasks; D3 attempted 5 / 5, train 5 / 5, all 5 / 4, holdout 1.0 / 0.8, pooled all 9 of train 10 = 0.90; D4 attempted 0 / 0; D2 restricted to F: all 6 / 4 = 10, holdout 1.0; D5 all 3 / 2 = 5; paired pooled both 7, D3 only 2, D2 only 3, neither 14.

| Item | Prediction | Observed | Result |
|---|---|---|---|
| F share of input | median 0.45, 90% 0.25 to 0.65 | 26/41 = 0.63 | inside, near the top |
| Pooled \|F\| | median 28, 90% 14 to 50 | 26 | inside |
| P(\|F\| < 8) = 0.02 | — | no | true |
| D3 `all` | median 5, 90% 1 to 15; P(≥ 3) = 0.72 | 9 | inside, above the median; P(≥ 3) true |
| D3 cover rate on F | median 0.18, 90% 0.04 to 0.40 | 9/26 = 0.35 | inside, at the top; I under-predicted it |
| D3 holdout ≥ 0.7 given train ≥ 3 | 0.65 | 0.90 | true |
| D4 `all` | median 1, 90% 0 to 5; P(≤ 1) = 0.60 | 0 | true, **but D4 attempted 0 tasks**: I said a placebo cover of 2 or more was not unlikely because masks may be shared by every probe of a stage; the placebo never even produced a candidate, so it is a weak control and this shows nothing about shared masks |
| D2 restricted to F, `all` | median 3, 90% 0 to 9 | 10 | **MISS, above the 90% interval** |
| D5 covers fewer than D3 | 0.80 | 5 < 9 | true |
| D3 covers at least as many as D2 (`all`) | 0.55 | 9 vs 10 | **false** |
| Reading: D3 replicates (D.6) | 0.33 | yes | the 0.33 event occurred |
| Reading: does not replicate | 0.20 | no | did not occur |
| Reading: Inconclusive | 0.47 | no | did not occur |
| Host-only matches borrowing | 0.50 | no (9 < 10) | did not occur |
| Borrowing adds (D2 only ≥ 2 and > D3 only) | 0.25 | yes (3 ≥ 2 and 3 > 2) | the 0.25 event occurred |
| Paired both, median | 2 | 7 | **MISS, well above** |
| Paired D3 only, median | 3 | 2 | below by 1 |
| Paired D2 only, median | 1 | 3 | above by 2 |

## Reading, plainly
D3 replicates by the D.6 thresholds, on its own coverage (9 of 26) and its holdout (0.90), which is the main prediction and it was inside every interval I gave. Three things went the other way. (1) Borrowing covered more than I expected (10 of 26 against a median of 3, outside the 90% interval) and covered at least as many as D3, and "borrowing adds" held: the host-only operator does not match the borrowed one. I had the wrong sign on that comparison (0.55 that D3 ≥ D2). (2) The overlap between the two is large: 7 tasks are covered by both against my median of 2, so the two operators are mostly finding the same tasks, not complementary ones; I under-modelled that (I treated the cover probabilities as nearly independent). (3) The placebo gave no information, since it attempted nothing; the CF's caveat stands: the replication rests on D3's coverage and the threshold, not on a discriminating control.

What this licenses: host-only mask refit covers about a third of the false-negative tasks the ladder leaves open, with holdout 0.90, on fresh pools; the placebo attempted nothing, so it is not a working control. What it does not: that host knowledge matches borrowing (it did not), or that the placebo discriminates. Cell counts of 2 and 3 in the paired table are too small for any rate claim.

## Informational (not scored, not a verdict; released at the CF's request)
Rev 2.1 on 11/12: covered 16/75 and 20/74, frequency better 30 of 36 = 0.83, pooled median gain 3.6 bit, plain holdout 36/38. A step 6: 27 covered, 9 atoms, 6 families, top family 0.333; A step 7: 7 covered, one family. These are descriptive and informational: the 11/12 step 6 and 7 runs are **not** a replication of H-M-18 (that verdict is A3 on pools 7/8), and I did not predict them in this file.
