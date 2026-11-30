# Prereg: lifted pair edits on the T demo tasks left open by greedy closure (M12, H-M-13)

**FROZEN rev 1** (30 Nov 2026, math lane). This file and `lifted.py` are hashed in `PREREG_LIFTED.sha256` and committed before any run. Same inputs, exclusions and isolation as `PREREG_TWO_EDIT.md`.

## 1. Question
All 31 two-edit fixes found by greedy closure repeat one edit template (kind, value rule and, in 27 of 31, the offset) at two sites of the same form. A **lifted pair** applies one template at a site and then at a same-form sibling, with no requirement that either edit be clean on its own. Does it reach the 68 tasks greedy left open (52 with no clean partial, 15 partial but unclosed, 1 train-only)?

## 2. Method
For each open task: every single candidate except drop-atom, followed by the same (kind, value rule, offset) at each same-key sibling site, with the value recomputed on the once-edited engine. Stop at the first pair that agrees with every training probe. Cap: 20,000 pair checks per task. Holdout probes only score.

## 3. Predictions (before any run)
- P1: lifted pairs cover (train and holdout) **at least 5** of the 68 open tasks.
- P2: at least 3 of those are among the 52 tasks with no clean partial: the joint step reaches what greedy cannot.
- P3: holdout pass rate of lifted fixes that pass training **≥ 0.8**.
- P4: fewer than 10 tasks hit the cap.

## 4. What it would mean
P1 and P2 together say that a lifted primitive, a space operator built from the observed structure of accepted fixes (R5, anti-unification in its simplest form), reaches gaps that graded composition cannot. A miss on P1 says the remaining demo gaps need edits outside rev 1's kinds, and that is a grammar question, not a composition one.
