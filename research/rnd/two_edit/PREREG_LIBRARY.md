# Prereg: cross-chain primitive library with a frequency prior (M12)

**FROZEN rev 1** (30 Nov 2026, math lane). This file and `library.py` are hashed in `PREREG_LIBRARY.sha256` and
committed before the run. Public demo pool only. No oracle, claims, index or sealed file is read.

## 1. Question
`RESULTS_SELF_DONOR.md`: every surviving donor cover comes from another chain. This run makes that the only source.
The library is every atom and rule in the engines of other chains, and the target's own chain is excluded
entirely. Two questions:
1. How many open demo tasks does cross-chain transfer alone close?
2. Does a cross-task frequency prior (an atom or rule seen in more chains goes first) find the fix sooner than the
   plain order? This is the M11 store-gain question asked of a library of primitives instead of a table of edits.

Known when this was written: the past-only run had 4 covers in its first 27 tasks, all from other chains (0 from
earlier stages), at 76 to 1,602 checks.

## 2. Predictions
- P1: the plain order covers (train and holdout) **at least 6** of the 68 open tasks.
- P2: on tasks both orders cover, the frequency order has a **median gain of at least 2 bits**.
- P3: the frequency order is better on **at least two thirds** of those tasks.
- P4: the frequency order covers at least as many tasks as the plain order.
- P5: holdout pass rate of plain training passes is at least 0.8.

## 3. What it would mean
P1: a learner that harvests primitives from unrelated tasks closes gaps its own grammar cannot. P2 and P3: how
common a primitive is across tasks is itself usable knowledge, and it lowers the search cost. Together they give a
concrete cumulative-knowledge mechanism for M2 and for the E-CUM chain: the store holds primitives with
cross-task counts. A miss on P2 or P3 says frequency is no prior here, and the order should come from elsewhere
(for example from the symptom).
