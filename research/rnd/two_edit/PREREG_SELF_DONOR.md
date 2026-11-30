# Prereg: self-acquired donors (the E-CUM reading of cross-engine donors, M12)

**FROZEN rev 1** (30 Nov 2026, math lane). This file and `self_donor.py` are hashed in `PREREG_SELF_DONOR.sha256`
and committed before the run. Inputs: the public demo pool only. No oracle, claims, index or sealed file is read.

## 1. Question
`RESULTS_CROSS_DONOR.md` found that full chain donors close 24 of the 68 open tasks, but they include later-stage
engines, which is material from the future. A cumulative learner holds something different: its **own repaired
engines** of the earlier stages it met. Chains extend earlier oracles, so a repaired stage-(k−1) engine is closer to
oracle k−1 than the raw stage-(k−1) engine is. Does the learner's own past work, used as the only donor, close
stage-k gaps? This is cumulative self-acquired knowledge in the sense of E-CUM, measured on one operator.

Replay: chains in order, stages ascending. A task closed by #257 stores its repaired engine (training pass only).
An open task is attacked with the cross-donor edits from the stored repaired engines of earlier stages of its
own chain, nearest first. A training pass is stored too. No raw engine of another task and no other chain is used.

What was known when this was written:
- full cross-donor: 24 of 68 covered overall, and 18 among the 49 open tasks at stage 2 or above;
- the past-only raw-donor run (`PREREG_CROSS_DONOR_PAST.md`) was still running, with 3 covered among its first
  19 tasks, against 8 for full donors on the same tasks.

## 2. Predictions
- P1: self-acquired donors cover **at least 10** of the 49 open tasks at stage 2 or above.
- P2: they cover **more** of those 49 than past-only raw donors do (the final count of `RESULTS_CROSS_DONOR_PAST.md`).
- P3: they cover **at most 18** of those 49, the bound set by full donors that include the future.
- P4: the holdout pass rate of training passes is at least 0.8.
- The 19 stage-1 open tasks have an empty store by construction, and they are reported but not predicted.

## 3. What it would mean
P1 and P2: repairing a task produces knowledge that repairs the next task of the chain better than the raw past
code does. That is the cumulative effect E-CUM looks for, shown at the operator level on the demo pool. A miss on
P2: what the learner adds by repairing is worth no more than the raw code it already had, and the cross-donor
gain comes from the chain's raw structure (or from the future).
