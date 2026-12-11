# DK5 results (harness rerun, 7 Dec 01:31-03:00Z)

Label: DK5 is VC only, from 5 burned families. n is at most 8 sites drawn and 6 kept. Dev, R, record-only, stub gate. It is never blind for
any later hidden use. Knockout identity is used offline only. Gap labels only.

## Run record
- Head a070d02c, edv0 tree f10ae235. Flag-off b6 = b6d at preflight. All opt-ins off, cap 64, stub gate, both label arms.
- Harness: run and records on 42aceefc. Earlier sha pair: 89b876ac vs ba0ea5da (custody text only).
- Logged reason: "void: ENOSPC from concurrent dk3 run, infra only". Run 1 is VOID (supplied dev_run rc 1, ENOSPC).
  - No stage, row or count of run 1 was read or scored, from any arm. Only its run record and the error tail of one log were read, to
    find the cause.
  - Its two large working dirs were deleted in the ENOSPC cleanup and cannot be archived. Its other files are archived unopened
    (archive/void_dk5_run1/).
  - The cleanup ran only in the session scratch dir. The ledger, state/ and the dry-run records were not touched. Ledger sha c6b14a01,
    10 lines, before this rerun; there is no sha from before the cleanup.
- Draw (KH README, counts only, not verified by the lane): 8 sites drawn, 2 excluded at the floors (0 of 40 cells each), not replaced;
  6 kept.
- rc: supplied classifier 0, supplied dev_run 0, withheld classifier 0, withheld dev_run 0. No void.
- Custody line: scratch free at start 55.6 GB (min 40).
  - Custody by prevention: 13 masked dirs (list sha 7275647f), confirmed in 4 of 4 processes (canary unreadable, every masked path
    unreadable).
  - Listing sha b75e13f8; matching names not masked 0. Python audit hook forbidden opens 0. strace not used.
  - Coverage: file reads through the mount namespace for the listed dirs. NOT CHECKED: network, /proc tricks, and any path outside the
    listed dirs.
- Name-blind scan (harness/name_blind_scan.py; names taken from the ledgers and every traffic label): 0 hits in the rows, the pooled
  table, the tally and the run record. The scan covers 83 names and 106 tokens.

## Rows (both MAIN columns, CF requirement A)
| knockout | MAIN (closure override) | MAIN classifier stage | WITHHELD |
|---|---|---|---|
| dk5:k1 | S1 other | S1 other | S1 spec |
| dk5:k2 | S3 operator | S3 operator | S1 spec |
| dk5:k3 | budget/cap | S4a-sys | S1 spec |
| dk5:k4 | budget/cap | S4a-sys | S1 spec |
| dk5:k5 | budget/cap | S4a | S1 spec |
| dk5:k6 | ERR | ERR | S1 spec |

Notes. These are facts from the records, not interpretation, and none is repaired.
- k1 "S1 other": its 14 changed inputs form one M1 gap (spec_supports true, 14 samples), but triage labelled it intentional_limitation.
  So the loss is neither the floor nor the spec. This is the first S1 loss of this kind in the pooled table.
- k2 S3: E is not in the candidate list (2,232 candidates), although localisation covers the site (rank 2).
- k3 and k4 share one M1 gap (37 inputs; 18 and 19 changed inputs). Each true fix is outside universe B, but SYSTEM's own cap walk
  reaches it (positions 11 and 49 of 1,955). The classifier found a dev-equivalent in the walk, but the loop admitted no gap holding
  their changed inputs, so they are not closed.
- k5 S4a: E is at position 295 of 3,860, outside universe B.
- k6 ERR: in the classifier's simulated walk, one candidate build's replay timed out (300 s), so no stage was recorded. This is a
  classifier robustness bug (a hanging candidate is not charged as a failure). It is reported, not fixed in this run.
- The loop (supplied arm) admitted 1 gap. No admitted gap holds a changed input of any knockout: closures 0, closures on 1 input 0,
  unmapped admissions 0.
- WITHHELD: 6 of 6 are S1 spec. This is the known withheld-arm limit.
- S3 is a new stage value; earlier sets were not scored with it.

## Pooled tally (harness tally; prints counts, never picks)
MAIN (override): S1 floor 3, budget/cap 3, budget/cap or dev check 2 (dk3, inferred), closed 2 (set1, inferred), S2 1, S1 other 1,
S3 1, ERR 1.
MAIN classifier stage: the same, except the 2 closed set1 rows show "not recorded (closed)".
WITHHELD: S1 spec 14. Augmented: S1 floor 1, S2 2.
For the reader, not a pick. The step 7 block still holds inferred rows for set1 and dk3; dk3's 2 rows are ambiguous between budget/cap
and dev check; and the mapped set1 rows (dry run 2/4) would move set1:k3 to budget/cap. How the tie or ambiguity is read is for the PI,
with the CF's review, under the rule-only file e0c57bc9 and addendum rev 3 5745261e.
