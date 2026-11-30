# PREREG_LIB_REPLACE: replace one atom by a library atom (math lane, M12)

Frozen 2026-11-30T10:47:29Z before any run. Script `lib_replace.py` sha256 `76c300fef6ec87c94349177d5e8d9877ef9dbd6e7946a77fc1fabbeed4273640`. It imports lib_lift.py and library.py unchanged.
Public demo pool only. LLM off. No oracle, claims, INDEX or sealed data. Holdout probes only score.

## Disclosure and finding behind the design (descriptive, the leaked rules used for scoring only)
The host engine of each of the 8 rule-leak tasks already holds the target rule. **58 of the hidden rules' 66 atoms
are present verbatim in the host**, and exactly **one atom per rule** differs. The host's atom has gone too strict or
is missing a relation, for example jasper: host `_u8(m, 1) == len(m) - 5`, hidden `_u8(m, 1) & 127 == len(m) - 5`. In
5 of the 8 tasks the hidden atom is held verbatim by another chain: t0e1d6f8d9432, t2e855136c1cc, t49dd0f76c29c,
t8b2a357e53e2 and tb40a700166c4. Every earlier library operator appends atoms, so none of them can loosen a rule.
This design uses that analysis, so the step is exploratory. Confirmation needs a fresh pool.

## Predictions (written before the run)
- P1: it covers (train and holdout) **at least 4 of the 5** named tasks.
- P2: it covers **at most 1** of the other 3 rule-leak tasks (t0eb1025b8570, t14b2009886e4, tef9af5901a65), whose
  hidden atom no other chain holds.
- P3: the holdout pass rate is **at least 0.8** among the training passes.
- P4: it covers **at least 5** of the 33.
- P5: **at most 25** tasks hit the cap of 60,000 checks.
Any missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
`python3 -B lib_replace.py run --pool /mnt/project-files/t_public/demo_pool --open-from results/lib_lift.json --out results/lib_replace.json`
