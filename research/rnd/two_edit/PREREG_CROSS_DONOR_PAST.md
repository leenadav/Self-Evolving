# Prereg: past-only cross-engine donors (leak check of PREREG_CROSS_DONOR.md, M12)

**FROZEN rev 1** (30 Nov 2026, math lane). This file and `cross_donor_past.py` are hashed in
`PREREG_CROSS_DONOR_PAST.sha256` and committed before the run. Inputs: the public demo pool only (engine.py,
probes, and chain and stage from task.json). No oracle, claims, index or sealed file is read.

## 1. Why
`cross_donor.py` takes chain-mates from every other stage, later ones included. INTERFACE_PUBLIC says chains
extend earlier stages' oracles. So a later stage's engine may already contain this stage's fix, and copying it
is a leak from the future. A cumulative learner (E-CUM) holds only engines of stages it has met. The early
cross-donor log (5 covered among the first 9 tasks, all from chain donors) could therefore be mostly leak. This
run keeps the same edits and allows only earlier-stage chain-mates (nearest first), then other chains.

Open tasks by stage: 19, 19, 16 and 14 for stages 1 to 4. The 19 stage-1 tasks have no past donor.

## 2. Predictions (before the run; cross_donor's totals were not known when this was written)
- P1 (leak): past-only covers **at most half** as many tasks as `cross_donor.py` covers.
- P2 (some real transfer): past-only still covers **at least 3** tasks.
- P3: of past-only covers, **at most 1** comes from another chain ("pool").
- P4: the holdout pass rate of training passes is at least 0.8.

## 3. Decision
- If past-only covers at least 70 % of what cross_donor covers, the chain result is **not** a future leak, and the
  fresh-pool prereg uses the full donor rule.
- If it covers at most half (P1), the fresh-pool prereg uses **past-only donors**, and the cross_donor result is
  reported as an upper bound that includes the leak.
- In between, the fresh-pool prereg uses past-only donors, and the gap is reported.
