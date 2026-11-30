# PREREG_RULE_INDUCE3: rule induction with borrowed relational primitives (math lane)

Frozen 2026-11-30T09:51:16Z before any run. Script `rule_induce3.py` sha256 `bedc7f0c1cb89b49f4fc0307ed250884a709f69b7ae8517474ce274567c7cba9`. It imports rule_induce.py (8b310e89…) and
rule_induce2.py (72f29c3d…) unchanged. Public demo pool only. LLM off. No oracle, claims, INDEX or sealed data.
Holdout probes only score.

## Disclosure
This design follows the rule_induce2 result and its holdout-error diagnosis (RESULTS_RULE_INDUCE2.md). Library
atoms come from OTHER chains only. This is an exploratory demo step; confirmation needs a fresh pool.

## Predictions (written before the run)
- P1: **full** covers (train and holdout) **at least 2** of the 33.
- P2: full's holdout pass rate is **at least 0.3** among its training passes, if at least 3 pass.
- P3: **norange** covers **at least as many** tasks as full.
- P4: **at least half** of full's training passes use at least one library atom.
Any missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
`python3 -B rule_induce3.py run --pool /mnt/project-files/t_public/demo_pool --open-from results/lib_lift.json --out results/rule_induce3.json`
