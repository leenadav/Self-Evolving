# Prereg: cross-engine donors on the open T demo tasks (M12; new primitives from other tasks)

**FROZEN rev 1** (30 Nov 2026, math lane). This file and `cross_donor.py` are hashed in `PREREG_CROSS_DONOR.sha256` and committed before any run. The inputs are the public demo pool only: each task's engine.py and probes, and the chain id from task.json. No oracle, claims, index or sealed file is read. Holdout probes only score.

## 1. Question
Grammar rev 1 builds every edit from the target engine alone. All 40 L4 demo tasks are out of space, because L4 needs "a dependency type the engine never uses". Can the material for a fix come from **other engines of the same pool** (unlabelled code, which a deployed engine would also have, for example other versions)? The method appends a donor atom to a rule, or inserts a donor rule, and copies in any helper function the target lacks.

INTERFACE_PUBLIC states that chains extend earlier stages' oracles, so chain-mates are tried first. That exploits a stated property of the source, and it is reported separately from donors elsewhere in the pool.

## 2. Predictions (before any run)
- P1: covers (train and holdout) **at least 8** of the 68 tasks that #257 left open.
- P2: **at least 3** of the covered fixes copy in a helper the target lacked. That is a new dependency type, the L4 situation.
- P3: chain-mate donors give **at least 70 %** of the covered fixes.
- P4: the holdout pass rate of fixes that pass training is **at least 0.8**.
- P5: fewer than 10 tasks hit the cap of 30,000 checks.

## 3. What it would mean
P1 and P2 together say a store of code harvested from other engines supplies primitives the target lacks. That would be the first measured route past L3 here, and it is cumulative knowledge in Lee's sense (structure from earlier tasks). P3 qualifies it: if chain-mates carry most of the gain, the result leans on the chain property and says less about unrelated engines.
