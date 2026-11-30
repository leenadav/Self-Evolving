# Prereg: lifted library atoms on the 33 demo tasks still open (M12)

**FROZEN rev 1** (30 Nov 2026, math lane). This file and `lib_lift.py` are hashed in `PREREG_LIB_LIFT.sha256` and
committed (locally, then pushed with the results PR) before the run. The commit time is the record. Public demo pool only.

## 1. Question
All 18 fixes in `RESULTS_LIB_LIB.md` had the form "one borrowed atom on two sibling rules". They were reached only when
the single-rule step was a clean partial. The direct operator adds a borrowed atom to every pair, then every triple,
of rules, with no partial needed. Does it close tasks that the partial-guided search missed?

## 2. Predictions
- P1: it covers **at least 3** of the 33 tasks still open (train and holdout).
- P2: the holdout pass rate is **at least 0.8**, provided at least 3 fixes pass training.
- P3: **at most 10** tasks hit the cap of 30,000 checks.

## 3. What it would mean
P1 would mean the lifted primitive is an operator in its own right and belongs in M2's space constructor beside
single edits. A miss on P1 would mean the remaining 33 need something other than borrowed trailer checks.
