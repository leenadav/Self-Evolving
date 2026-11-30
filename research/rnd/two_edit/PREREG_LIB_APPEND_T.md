# PREREG_LIB_APPEND_T: templated append (math lane, M12)

Frozen 2026-11-30T11:07:59Z before any run. Script `lib_append_t.py` sha256 `70bb1579fea4c8376db24e3f195b9843d1baafa566da3e422c13c27aecc786c6`. It imports lib_replace_t.py (a623397e…),
lib_lift.py, rule_induce4.py and library.py unchanged. Public demo pool only. LLM off. No oracle, claims, INDEX or
sealed data. Holdout probes only score.

## Disclosure
This is exploratory: the sixth operator on the shrinking set of open demo tasks. Its design follows
RESULTS_LIB_REPLACE_T.md, and no further look at the leaked rules informed it.

## Targets
The 18 tasks that lib_replace_t left uncovered. It is run on three disjoint shards with the frozen script, then merged.

## Predictions (written before the run)
- P1: covers (train and holdout) **at least 1** of the 18.
- P2: covers **at most 6**. The remaining tasks are mostly not missing a relation.
- P3: holdout pass rate **at least 0.6** among training passes, if at least 3 pass.
- P4: **at most 15** capped.
Any missed prediction is reported as missed. Nothing is re-run with other settings.
