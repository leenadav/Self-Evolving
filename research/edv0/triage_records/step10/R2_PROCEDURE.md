# R2 instrument replay: procedure (M1 lane, written 2026-12-09T17:57:18Z, before any run or position read)
Report-only, dev, R, SELECTED-ON. Mapping: FIXED_RULES_ADDENDUM1.md 5417fbca ("R2 literal -> field mapping"), unchanged.

## Instrument, mode, head
- Code: run/threshold.py at head 81e043b8 (edv0 worktree of that commit), functions guards(), probe_edits(), replay_stderr(),
  parse_hits() called directly. All loop flags OFF; no loop, no candidate check, no gate. Adapter ProtocolAdapter(D0 clone,
  work, [the set's dev traffic], m1_arm="R-label"), build by ad.build(probe diff). PYTHONHASHSEED=0, GOPROXY=off,
  GOTOOLCHAIN=local, under mask_exec (list sha 7275647f), detached, one run at a time, disk >= 40 GB before start.
- Guards instrumented: every eligible rejecting-guard term (guards()) on the unit gap's recorded localize sites (the same
  site list the loop used; recorded 'localize' record), per D0 tree, up to the instrument's own 64 cap (search() rule).
- Inputs replayed: EVERY input of the set's dev traffic file (not positives only), each alone (replay_stderr). Holdout never read.
- D0 trees: rebuilt fresh (e5c0f90 + the set's knockouts, as dev_run does) and checked against the recorded run_start tree:
  dk3 (dk3 rows' run), DK5 (run 6, 0b52fb42...), set1 (dry run 4, f3af5ac9...). A mismatch = that set NOT RUN, reported.

## Units
In scope: dk3:k2, dk5:k2, dk5:k5 (one-constant E). set1:k3 out of scope (not a constant edit).
Harm rows (reported FIRST): DK5 g01 tight dev-passer, dk5:k3 E, dk5:k4 E, dk3:k1 E, set1 admitted A.
The unit's literal = the one literal that differs between D0 and E (or the recorded candidate) on the changed line.

## R2 values and order (fixed)
- A literal's term = the guards() term whose lit is that literal on that line. Not covered by guards(), or covered with 0
  hits over the dev traffic = "not observable" (counted, never filled by hand).
- R2 values of a term = distinct operand values the probe printed for that term over all dev inputs, ordered by count
  descending, ties by value ascending, the current constant left out; formatted with operators.fmt_like (same as R1).
- Position model (vo.py, same model as the census): R2 replaces R1's knowledge values for every literal whose term is
  observable; unobservable literals keep R1's knowledge values; then library values; cap 8 each (as R1). Also reported:
  uncapped R2 (no cap on the R2 list). Tier first, then score, then generation order; vacuous edits left out.
- Reported per unit: covered y/n, n hits, n distinct values, E value in R2 list y/n and its R2 rank, model position under
  R2 (cap 8) and R2 uncapped, vs 63; R1 model position for comparison. Counts only, no constants or family names in text.
- Harm: (a) in-cap fixes under R1 pushed beyond 63 or out of the order under R2; (b) model position change vs R1.

Addendum (after the run, CF 18:14Z item a): the dk3 recorded D0 tree is 3bb8da0e (run_start of dk3 run 2, old head); the fresh tree matched.
