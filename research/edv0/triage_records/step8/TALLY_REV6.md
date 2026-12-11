# Lever-rule tally under addendum rev 6 (counts only; the lane makes no pick)
Tool output: harness/out/pooled_tally_rev6.txt (sha 067e7c1c), from `harness.py tally` with TALLY_SOURCES.json (rev 6; the rev 4/5
sources are kept as TALLY_SOURCES_rev4_5.json). Lever rule e0c57bc9 unchanged.
Disclosure: the tool's printout still says "Rows read (addendum rev 4)" and prints addendum_sha256 e8e70971 (rev 4), because both are
hard-coded constants in harness.py. The rows it read are the rev 6 sources listed below. No code was changed for this tally.

## Sources (rev 6)
- set1: dry run 4 rows (old head f10ae235, builtin knockouts) 3bdeec26.
- dk3: second run (OLD head a070d02c / tree f10ae235, declared) 8a401265.
- dk4: new head 81e043b8 / tree fd835a82, 8f3a5d49 (diff vs run 1 empty).
- dk2: first harness run, new head, a9109345 (replaces the step 7 dk2 rows, which stay unedited with a pointer).
- DK5: run 6, new head, 0a28df8b (replaces the pooled dk5@f10ae235 block, kept unedited with a pointer). k1-k5 classifier rows
  equal run 1; k6 was ERR in run 1 and is now scored.
- ERR rows: none.

## MAIN, by knockout (override | classifier stage), with M1 gap
| knockout | main (override) | classifier stage | gap |
|---|---|---|---|
| set1:k1 | closed | S2 localization | (set1 gaps) |
| set1:k2 | closed | budget/cap (S4a) | |
| set1:k3 | budget/cap | budget/cap (S4a) | |
| dk4:k1 | S1 floor | S1 floor | |
| dk3:k1 | budget/cap | budget/cap (S4a-sys) | |
| dk3:k2 | S3 operator | S3 operator | |
| dk2:k1 | S1 floor | S1 floor | |
| dk2:k2 | S1 floor | S1 floor | |
| dk5:k1 | S1 other | S1 other | g04 |
| dk5:k2 | S3 operator | S3 operator | g03 |
| dk5:k3 | budget/cap | budget/cap (S4a-sys) | g01 |
| dk5:k4 | budget/cap | budget/cap (S4a-sys) | g01 |
| dk5:k5 | budget/cap | budget/cap (S4a) | g02 |
| dk5:k6 | S2 localization | S2 localization | g05 |
DK5 closed column (first time measured): 0 of 6 closed. dk2: 0 of 2. dk4: 0 of 1. dk3: 0 of 2.

## Counts (knockout / by-gap connected components)
- MAIN override (the column the rule reads): budget/cap 5/4, S1 floor 3/3, S3 operator 2/2, closed 2/2, S2 localization 1/1,
  S1 other 1/1.
- MAIN classifier stage: S1 floor 3/3, budget/cap (S4a) 3/3, budget/cap (S4a-sys) 3/2, S2 localization 2/2, S3 operator 2/2,
  S1 other 1/1. (If S4a and S4a-sys are added together: 6/5.) Split as the tool prints it, this column has no single top value:
  S1 floor, S4a and S4a-sys are 3 each by knockout, and S1 floor and S4a are 3 each by gap. Read together, budget/cap is top in both columns.
  Which reading applies is not the lane's to say (rev 6: column disagreement -> PI with CF review).
- WITHHELD: S1 spec 14/13.
- AUGMENTED (FLOOR-1, kept on retired rows): S1 floor 1, S2 localization 2.
- Unscored: none.

## Timeout-charged checks (CF point 1)
DK5 run 6 supplied loop: 13 replay_timeout records, each 300 s (65 min of 149.3 min wall), each charged as one candidate_verified
check. These are charged checks, not stages. All 13 are on loop gap G6e9b0d4c78768505 = M1 gap g05, which holds dk5:k6 only
(row S2 localization). They are NOT on g01/g02, which hold dk5:k3/k4/k5. Count only, no conclusion.

## Tie check
MAIN override: top value budget/cap 5/4, next S1 floor 3/3. No floor/budget tie in the column the rule reads.
