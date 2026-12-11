# R2 caveat addendum (records only; Engineer, 11 Dec 2026)

Updates point 2 of R2_RESULTS.md ("replay_stderr also returns empty on a 60 s timeout, so a timeout cannot be told apart"). Dev, R, counts only, no loop, no candidate check, no gate, no holdout read.

## What was run
PR A's instrument (merged #426, branch head f54822657304e19b82a22f2f44cff86b21271ad5, merge 1d8c1df2): `replay_stderr(..., status=)`. One run, on the R2 guard sets of two trees, with the R2 guards (step10/r2/dk5.json, dk3.json), the same probe edits, one probe build each, every dev input replayed alone at the 60 s default. Script and counts: `r2_status/r2s_run.py`, `r2_status/summary.json` (no names). Trees: DK5 0b52fb42 (the R2 tree, run 6), dk3 3bb8da0e (the R2 tree). The R2 empties reproduce exactly (2,035 and 1,809).

## Result
| set | tree | inputs | hit | no-hit | TIMEOUT | empties |
|---|---|---|---|---|---|---|
| DK5 | 0b52fb42 | 2,304 | 269 | 2,035 | 0 | 2,035 |
| dk3 | 3bb8da0e | 1,956 | 147 | 1,809 | 0 | 1,809 |
Every empty input of both sets is a no-hit (0 TIMEOUT), and the observed value sets per term are identical to R2's (dk3:k2's E value is still not observed).

## Updated caveat for R2_RESULTS
- DK5 and dk3: the timeout lower bound is dropped. On this run no replay timed out at 60 s, so the empties are not timeout artefacts. One run per tree, counts only.
- set1: NOT rerun; it keeps the original caveat (a timeout could not be told apart).
- Still open for all three: a non-zero replay exit with no hit is counted "no-hit" (the instrument does not read the return code), so a crash cannot be told from a no-hit. The status separates timeouts from no-hits only.
- A timeout other than 60 s (`--threshold-timeout`) would change what is observed and is a dev parameter, SELECTED-ON if chosen after counts.
