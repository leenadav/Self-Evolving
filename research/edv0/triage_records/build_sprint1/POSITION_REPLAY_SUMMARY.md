# Position replay summary: four dev units under W2-30 and W2-60 (11 Dec 2026)

Report-only. **Dev, R, SELECTED-ON. No rule is chosen.** The positions are those of the target fix E on the loop's own FULL candidate list. Each comes from `run/position_replay.py` (#427, which uses the loop's order with widened family-site ranks per ruling (a)). Each run was masked, had rc 0, and its D0 tree and knowledge hash equal the recorded run. Nothing was built or checked: these are ordering positions, not closures.

The distinct position is the one read against the 63-check budget, because the loop skips duplicate ids without charging a check. The census figures (LOC_RANGE_CENSUS / LOC_RANGE_ADDENDUM_ORDER) are K0 operator-subset ranks, which are LOWER BOUNDS.

| Unit | none: replayed (recorded) | W2-30: position (distinct) | W2-30 census K0 | W2-60: position (distinct) | W2-60 census K0 | Source |
|---|---|---|---|---|---|---|
| dk3:k1 | 50 (50) | 106 (69) | 69 | 189 (97) | 97 | #427 body table, run on f40b4cb |
| dk5:k3 | 12 (12) | 25 (25) | 25 | 29 (29) | 29 | #427 body table, run on f40b4cb |
| dk5:k4 | 50 (50) | 128 (128) | 128 | 173 (173) | 173 | #427 body table, run on f40b4cb |
| dk5:k6 | not generated (S2 loss) | 10 (10) | 10 | 18 (18) | 18 | K6_REPLAY_RESULTS.md, run on main 5b1dad99 |

- In every cell, the distinct position equals the census K0 figure. For dk3:k1, the full list sits further down because of duplicate ids.
- Within 63 (distinct), counting units:
  - W2-30 and W2-60 bring dk5:k6 within 63 (it is not covered without widening).
  - They push dk3:k1 and dk5:k4 past 63.
  - dk5:k3 stays within 63.
  - The tight dev-passer at DK5 g01 moves from 5 to 9 under both rules.
- The units were selected: dk5:k6 is the S2 loss, and the other three are the units with recorded positions. n = 4. The rule's dev clause, and its use with the key holder's counts, are the PI's to apply, and the CF checks that application.

Sources: DK5 run 6 ledger (sha256 prefix cc4b8946) for the dk5 units; the dk3 dev run for dk3:k1, recorded at a070d02, which the replay reproduced exactly. The procedures and run files are in the project folder (`build_sprint1/prC/position_replay_check/`, `build_sprint1/k6_replay/`).
