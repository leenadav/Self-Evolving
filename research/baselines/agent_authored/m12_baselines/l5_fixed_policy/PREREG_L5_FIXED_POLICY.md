# L5 fixed-policy acquisition arm: preregistration (independently agent-authored, not human-authored)

Written before any counted run. Interface and cost units are those of ACQ-1 (loopback oracle, one JSON line
`{"hex":...}` per connection, 1 cost unit per answered query, cap 64, report `acq1-report/1`).

## Arm
`l5_arm.py`, three fixed policies, no learning across tasks, no LLM:
- L: labels only, passive traffic order (queries oracle on traffic items in arrival order).
- A: abstention-first active: queries the items on which the static reads abstain first.
- M: mixed, KL=16 label queries, then A.
Policy order and per-source budget are fixed in the code and are not tuned on the counted seed.

## Data and tuning
Tuning set: seed 5 only (public dev seed), beta in [0.01, 0.05]. Counted seed: 11, relabel tasks once the
Engineer's flag exists. No hidden, sealed, learner or held-out data was read. The scorer (`score.py`) is run by
the key holder; the dev driver uses a stand-in scorer (line within 3 of the decisive comparison) for seed 5 only.

## Readout and decision rule
Calls to the first correct site report, censored at 64, all work charged. The hindsight-best fixed policy on the
counted seed is the comparator named in advance: the policy with the lowest mean censored calls. A learned
acquisition arm (ACQ-1) beats the fixed comparator only if its paired log2 call difference has a 95% bootstrap CI
(10000 resamples) below 0. Otherwise the fixed policy is the reference and the claim is not made.

## Dev expectation (seed 5, 24 tasks, not counted)
Mean censored calls L 35.8, A 17.8, M 27.1; found within cap L 16/24, A 23/24, M 22/24. So A is the expected
comparator; this is a development observation, not a result.
