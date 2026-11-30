# PREREG_RULE_INDUCE: rule induction from the training probes (math lane, M12 follow-up)

Frozen 2026-11-30T09:49:02Z before any run. Script `rule_induce.py` sha256 `8b310e896bafa8c0b92e5be9f5becd01eb0c24f3db0c1b23c67d0149d2873425`. Public demo pool only. LLM off. No oracle, claims,
INDEX or sealed data. Holdout probes only score.

## Question
After the whole demo ladder (127 of 160 covered, all steps preregistered), 33 tasks stay open. Borrowing from other
chains closes none of them (RESULTS_LIB_LIFT.md). Eight of them are covered only by a whole rule copied from a LATER
stage of the task's own chain, which is a leak: t0e1d6f8d9432, t0eb1025b8570, t14b2009886e4, t2e855136c1cc,
t49dd0f76c29c, t8b2a357e53e2, tb40a700166c4 and tef9af5901a65. Can the missing rule be built from the task's own
labelled training probes, with no donor material at all? This is primitive discovery from data, not composition.

## Operator
See the docstring. Two modes:
- **minimal** (primary): a greedy set cover of the negatives, by byte-equality and length atoms;
- **specific** (secondary): every feature the positives have in common.
Each mode places the rule at the top of the engine, or else before its final return.

## Predictions (written before the run)
- P1: minimal covers (train and holdout) **at least 5** of the 33.
- P2: minimal covers **at least 4** of the 8 named rule-leak tasks.
- P3: minimal's holdout pass rate is **at least 0.7** among its training passes, if at least 3 pass.
- P4: specific covers **no more** tasks than minimal. Most-specific rules fail holdout positives whose free bytes
  vary.
Any missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
`python3 -B rule_induce.py run --pool /mnt/project-files/t_public/demo_pool --open-from results/lib_lift.json --out results/rule_induce.json`
