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
Calls to the first correct site report, censored at 64, all work charged.
- **Primary comparator: policy A (abstention-first active), frozen now.** It was chosen on dev seed 5 only (below)
  and is not re-chosen on seed 11. A learned acquisition arm (ACQ-1) beats it only if its paired log2 call difference
  has a 95% bootstrap CI (10000 resamples) below 0; otherwise the fixed policy is the reference and no claim is made.
- **Sensitivity, labelled "sensitivity, not registered as primary":** on seed 11 the hindsight-best of L, A, M
  (lowest mean censored calls) is also reported. It never replaces A as the primary comparator.
- KL = 16 for M is a default, not tuned on seed 11 (or on seed 5).

## Frozen files and counted set
- sha256 `l5_arm.py` e737e13e6c85f5b7b71dbf8506ed07f0b575a1d8bdb05a0a18e016f338c9b0c4
- sha256 `dev_run.py` a7851109426a358c9dc1ed4d8efa24fb8d3d0f469bd78a818002c045de9a144c
- Counted task set: ACQ-1's, unfiltered (30 relabel tasks from 30 distinct development families, beta from
  `run_dev.py:beta_for` with seed 11, PREREG_ACQ1 section 2), so N = 30. This arm applies no beta or other filter to
  it (the beta filter in `dev_run.py` is for the seed-5 dev driver only).
- `relabel_share` = 1.0. Generator `m3_generator` at f099f71, command
  `discover.py --relabel-share 1.0 --traffic-n 2000 --with-labels --n-labels 128`, seed 11, part D, 30 tasks
  (E1 to E5 x stages 1 to 3 x indices 3 and 8), as in PREREG_ACQ1 rev 3 on main (relabel build merged in #220).

## Dev expectation (seed 5, 24 tasks after the beta filter, not counted)
Mean censored calls L 35.8, A 17.8, M 27.1; found within cap L 16/24, A 23/24, M 22/24. This is why A is the
frozen primary comparator; it is a development observation, not a result.
