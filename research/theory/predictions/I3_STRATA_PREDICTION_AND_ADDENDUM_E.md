# I3: wrong refits by near-miss stratum, pools 13/14 (theorist prediction and draft addendum text for Amendment E)

Written after the CF's ruling on I3 (relayed by the PI, 14:26Z): no sorted (|C|, wrong) release; allowed is, per pool and pooled, counts of (tasks, wrong) in two strata, |C| < 4 and |C| ≥ 4, and nothing else; the addendum must be merged before the key holder reads the E outputs, and this prediction committed by hash first. Secondary, non-verdict. I read no sealed output. **Scope:** pools 13/14 only. Pools 11/12 (D) did not compute C, and E1's anatomy is not a frozen step on them, so I3 there would need a new step and is post-hoc; I do not request it.

## 1. Draft addendum text (for the math lane to merge into Amendment E; I do not edit the prereg)
> **E.8 (stratified anatomy, secondary).** For each pool and pooled, over the tasks where E2 (unguarded refit) accepts a refit, the key holder releases four integers per stratum: stratum S0 is |C| < 4 and stratum S1 is |C| ≥ 4 (C as E.1 defines it); for each stratum: accepted (E2) and wrong (train true, all false). No other per-task value, no sorted list, no |C| values. If a stratum has fewer than 2 accepted over both pools, its counts are released as "<2". The release is computed before any E total is read and its sha256 recorded in the custody record. It is not part of any E verdict. Reading: see the Theorist's file `predictions/I3_STRATA_PREDICTION_AND_ADDENDUM_E.md` §2.

## 2. Prediction (to be hashed before the key holder reads the E outputs)
Model: a refit's wrong-use probability is 1 − (1 − ρ)^{n_h} with ρ the atom's false-accept rate on the task's near-misses; with |C| < 4 the contrast sample cannot expose a loose atom, so refits accepted there are not filtered by evidence the way those with |C| ≥ 4 are (at |C| ≥ 4 E2 itself does not use C, but tasks with more near-misses also give the refit's constants more identifying data; both effects point the same way). See `theory/USE_TIME_GUARD_AND_IDENTIFIABILITY.md` §2.
- Pooled E2 accepted: S0 median 2 (90% 0–6); S1 median 4 (90% 1–11).
- P(wrong in S0 ≥ wrong in S1, given pooled wrong ≥ 1) = 0.65.
- P(wrong rate in S0 ≥ 2 × wrong rate in S1, with each stratum ≥ 2 accepted and ≥ 1 wrong in S0) = 0.25.
- P(wrong rate in S1 > wrong rate in S0, with each stratum ≥ 2 accepted) = 0.12.
- P(a stratum has < 2 accepted over both pools, so the reading is not available) = 0.40.
Readings (descriptive, no threshold changes anything): **supports** the ratio event above; **against** the reverse event; **not available** otherwise. I expect "not available" to be the most likely outcome (0.55 or so), because E2's wrong count is itself likely under 2 (P(E2 wrong ≥ 2) = 0.40 in #321).

## 3. What would make this wrong
E2 accepting almost only in one stratum; wrong refits concentrated where |C| ≥ 4 because loose atoms also draw more near-misses; counts of 0 or 1 in a cell, where one task flips the comparison.
