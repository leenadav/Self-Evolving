# E-FL-02: is the echo-null screen conditionally independent of the learner's training data (zero verifier lift)?

Status: **proposed** (no review, no approval). Source: FABLE-001, claim H3 (zero lift under conditional independence; lift <= sqrt(I/2) otherwise; replay against a reference the proposer can read certifies non-regression, not correctness). Maps to Q-FL-17, Q-FL-18 and the echo-null measurement.

**Hypothesis.** For a rule proposed by the echo-and-constant learner, acceptance by a null screen whose evidence is generated independently of the learner's training units gives zero lift: P(rule correct | learner state, accept) equals P(rule correct | learner state).
**Null.** The screen shares units, lineages or generation rules with the learner's training set, so acceptance carries a measurable lift.
**Prediction.** Registered before any run: lift of acceptance on rules from the pool of candidate rules is 0 within sampling error when the screen units are disjoint by lineage cluster from learner units, and is positive (at least the falsifier's threshold) when a planted overlap of known size is introduced. Thresholds from the falsifier.
**Gate.** Falsifier-owned; uses the released training clusters and the falsifier's hash-only held-out arrangement; no held-out data leaves custody; any code needs Lee's approval.
**Falsified by.** Nonzero lift at disjoint units, or zero lift with a planted overlap (the instrument insensitive; per the positive-control-first rule this is a stop, not a result).
**Custody.** No held-out content in the proposal; nothing shared with Fable beyond aggregate results already in committed documents.
