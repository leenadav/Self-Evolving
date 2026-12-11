# Step 9 budget census (report-only, dev, R; no new runs; knockout identity used offline for scoring only)
Units: the 5 MAIN budget/cap rows of the rev 6 tally: set1:k3, dk3:k1, dk5:k3, dk5:k4, dk5:k5. Sources: set1 dry run 4 and dk3 run 2
(BUDGET_CENSUS_PARTIAL.md/.json, old head, unchanged); DK5 run 6 (new head 81e043b8, tree fd835a82; BUDGET_CENSUS_DK5.json, from
budget_census.py). Gap labels only. Cap 64 checks per gap (1 m1_observation + candidates).

## First finding: the recorded runs already use dev-first order
The loop's run_start records witness_order "dev_first" (Option B, the default since #396) in dk3 run 2 and DK5 run 6. set1's dry-run 4
ledger is not in this container; its 0 witness rechecks over 62 INVALID checks are consistent with dev-first but NOT checked.
So the "dev-first (#395)" counterfactual is the observed run for these units, not a change. What dev-first still charges is the
reserve before submitting a dev-passer: snapshot witnesses (driver recheck) + current store witnesses (core recheck) + 1 submission
(run/edv0.py, valid_unaffordable). The column below "no witness recheck" removes that reserve (submission = 1 check).

## Per unit
| unit | classifier stage (why) | E position: classifier / loop order | loop checks: m1_obs / dev checks (verdicts) / witness rechecks / replay timeouts | loop outcome | what bound it |
|---|---|---|---|---|---|
| set1:k3 | S4a (E outside universe B and outside the cap walk) | 205 of 362 / not recorded here | 1 / 62 (62 INVALID) / 0 / 0 | dev:invalid at the cap | ordering: E beyond the cap |
| dk3:k1 | S4a-sys (outside B, inside SYSTEM's cap walk) | 49 of 3,615 / built at check 49 (id verified 7 Dec) | 1 / 48 (44 INVALID, 4 UNKNOWN) / 0 / 0 | budget:exhausted, valid_unaffordable | witness-recheck reserve: E passed the dev replay; 25 stored witnesses x2 + 1 did not fit in 15 left |
| dk5:k3 | S4a-sys | 11 of 1,955 / 12 (id o27162228bc7aef21, computed offline, gap g01) | 1 / 5 (4 INVALID, 1 dev-passer) / 0 / 0 | budget:exhausted, valid_unaffordable | witness-recheck reserve: a NON-E candidate (loop position 5) passed the dev replay at check 6; reserve 35 + 35 + 1 = 71 > 58 left, so the gap stopped. E never built. |
| dk5:k4 | S4a-sys | 49 of 1,955 / 50 (id o88bce74b664be29f, same gap g01) | same gap as dk5:k3 | same | same stop; E never built |
| dk5:k5 | S4a (outside B and outside the cap walk) | 295 of 3,860 / 296 in g02 (id o6113d419e2fef556) | 1 / 62 (62 INVALID) / 0 / 0 | dev:invalid at the cap | ordering: E beyond the cap |

- Positions: the DK5 loop positions are classifier position + 1 for all three; I have not reconciled the offset (index base or the
  m1_observation charge). E ids are "o" + sha256(adapter-format diff)[:16] of the knockout's inverse on the loop's D0 clone; found in the
  loop's recorded order, never charged.
- The dk5 g01 dev-passer's verdict is UNKNOWN with a clean dev replay (submittable; the tally's dev_unknown is 0, so it reached the
  reserve check). Whether it is a true fix, a tight bound or other is NOT known: it was never submitted, and no new run was made.
  The attempt's last_dev_trace is the FIRST non-passing trace (setdefault), not this candidate's.
- Free skips (not charged): dk5 g01 witness_duplicate 17, duplicate_skipped 0; g02 134 / 16. Builds acquired: 0 everywhere.
- The 13 replay timeouts of DK5 run 6 are all on g05 (dk5:k6, S2): not on any budget unit. A cost item for later, not part of this lever.

## Counterfactuals on the recorded rows (counts only; no new runs)
| unit | dev-first (#395) | no witness recheck (submission = 1 check) |
|---|---|---|
| set1:k3 | = observed (not reached) | not reached (E at 205 > cap walk) |
| dk3:k1 | = observed (E built, stopped by the reserve) | E submitted at check 50 (fits 64) |
| dk5:k3 | = observed (E not built) | the non-E dev-passer is submitted at check 7. If the stub gate accepts it, the gap ends there and E is not built; if it rejects it (after_reject = continue), E at loop position 12 is dev-checked at about check 14. The stub gate's answer is not recorded. |
| dk5:k4 | = observed | E at loop position 50 is within the 63 candidate checks only if the gap is not ended earlier (by an admission of the dev-passer or of k3's E); one attempt returns one candidate, so k3 and k4 cannot both close in one g01 attempt |
| dk5:k5 | = observed | not reached (E at 296) |

## Pooled (knockout / by-gap units)
- Ordering-bound (E beyond the cap walk, S4a): 2 / 2 (set1:k3, dk5:k5).
- Witness-recheck-reserve-bound (a dev-passer found, the reserve did not fit; S4a-sys): 3 / 2 (dk3:k1; dk5:k3+k4 share g01).
  Within these, E itself was the dev-passer in 1 (dk3:k1); in g01 a non-E candidate was.
- Under no-witness-recheck, E reaches submission in 1 unit for sure (dk3:k1), 1-2 more depending on the stub gate's unrecorded answer
  (dk5:k3, dk5:k4), 0 of the 2 ordering-bound units.
No lever is named here.

## Note added after the CF review (22:56Z); text above unchanged
- Offset reconciled (CF point 5): the classifier's position is a 0-based index into its ordered list (hc_cls.py:485,
  `ordered[pos]`); the loop positions above are 1-based. Same list, same place: dk5:k3 E is the 12th candidate (index 11), dk5:k4 the
  50th (index 49), dk5:k5 the 296th (index 295). dk3:k1 agrees: index 49 = 50th in order; charged at check 49 = 48th charged
  candidate after 2 duplicate skips + 1 m1_observation. No position is near 62-64.
- Wording (CF point 2): in the "no witness recheck" column, the dk5:k3/k4 result is UNKNOWN (it depends on the stub gate's unrecorded
  answer for the non-E dev-passer). The pooled line "1-2 more" is withdrawn; read it as "unknown". The column is arithmetic on recorded
  rows, not a measurement. dk5:k3+k4 are one unit (g01): at most one closes per attempt.
- The g01 dev-passer's nature is unknown (it could be a tight bound or another near-fix); any citation keeps this.
- A closure here means stub-gate admission on dev (R). E passing the dev replay (dk3:k1) does not show that the stub or real gate admits it.
- Witness rechecks are verification: a lever that skips them is a protected-component change (falsifier OK + prereg). Levers that keep
  the check and change its cost or order are in scope for a plan (CF point 3).
