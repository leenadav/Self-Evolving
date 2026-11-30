# PREREG_RULE_INDUCE2: rule induction with bit-mask, range and byte-relation features (math lane)

Frozen 2026-11-30T09:50:07Z before any run. Script `rule_induce2.py` sha256 `72f29c3d362ab721ef896992a839c9b8806a1e305b669520b77dfbfff3913cb2`. It imports `rule_induce.py` (sha 8b310e89…)
unchanged. Public demo pool only. LLM off. No oracle, claims, INDEX or sealed data. Holdout probes only score.

## Disclosure
The feature set was chosen after rule_induce.py covered 0 of 33. It follows a look at the training probes of three
of the eight rule-leak tasks (RESULTS_RULE_INDUCE.md, diagnosis). Two of those three tasks, t0e1d6f8d9432 and
t49dd0f76c29c, informed the design and are reported separately. This is an exploratory demo step. Only a fresh pool
can confirm it.

## Predictions (written before the run)
- P1: minimal covers (train and holdout) **at least 3** of the 8 rule-leak tasks named in PREREG_RULE_INDUCE.md.
- P2: minimal covers **at least 4** of all 33.
- P3: minimal's holdout pass rate is **at least 0.6** among its training passes, if at least 3 pass.
- P4: excluding the 2 design tasks, minimal covers **at least 1** of the other 6 rule-leak tasks.
- P5: specific's holdout pass rate is **no higher** than minimal's (range features overfit the positives).
Any missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
`python3 -B rule_induce2.py run --pool /mnt/project-files/t_public/demo_pool --open-from results/lib_lift.json --out results/rule_induce2.json`
