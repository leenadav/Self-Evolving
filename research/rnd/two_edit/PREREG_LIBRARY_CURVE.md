# Prereg: learning curve of cross-chain primitive transfer (M12)

**FROZEN rev 1** (30 Nov 2026, math lane). This file and `library_curve.py` are hashed in
`PREREG_LIBRARY_CURVE.sha256` and committed before the run. Public demo pool only.

## 1. Question
`RESULTS_LIBRARY.md` used every other-chain engine in the pool (about 156). How many tasks must a learner have seen
before cross-task transfer pays? For each of the 68 open tasks, take nested random libraries of k = 5, 10, 20, 40 and 80
other-chain engines (seeded per task). Use the frequency order with counts over those k engines only. Record coverage
and the rank of the fix. This is the operator-level version of the "≥ about 30 tasks" bound (M-lane, Thm 10).

## 2. Model and predictions [T, then P]
If a gap's primitive occurs in a fraction q of other tasks, a library of k tasks holds it with probability
1 − (1 − q)^k. In `RESULTS_LIBRARY.md`, the winning primitive occurs in 2 to 5 of 39 other chains. With about 4
engines per chain this means q ≈ 0.05 to 0.13, median about 0.1.
- P1: coverage is non-decreasing in k: 13 at k ≈ 156, at most 13 at every k here.
- P2: at k = 20, coverage is between **5 and 11** (model: 1 − 0.9^20 = 0.88 of 13 would be about 11, but
  q has a long low tail).
- P3: at k = 5, coverage is **at most 6**.
- P4: at k = 40 and 80, coverage is **at least 10**.
- P5: the median rank of covered fixes grows with k, because the candidate set grows, but more slowly than the
  candidate count.

## 3. What it would mean
P2 to P4 together: cross-task transfer pays after a few tens of tasks, the same order as the ≥ 30 bound for
detecting self-improvement. A primitive store is then worth building into E-CUM-scale chains of 4 × 32 = 128 tasks.
A miss on P3 (high coverage at k = 5): a few common primitives do most of the work, and a small fixed library would
suffice. A miss on P4: transfer needs most of the pool, and E-CUM-scale stores will not see it.
