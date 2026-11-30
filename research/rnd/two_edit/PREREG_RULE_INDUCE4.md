# PREREG_RULE_INDUCE4: rule induction with a borrowed type prior (math lane)

Frozen 2026-11-30T10:44:06Z before any run. Script `rule_induce4.py` sha256 `48695202f1a4068ae2794a3efc12f451be70897e3fb28a4953d543be9a3a1e43`. It imports rule_induce.py, rule_induce2.py and
rule_induce3.py unchanged. Public demo pool only. LLM off. No oracle, claims, INDEX or sealed data. Holdout probes only score.

## Disclosure
This is the fourth operator on the same 33 open demo tasks. Its design follows the near-miss analysis and M12 §4c,
both of which looked at three leaked rules for scoring. It is exploratory. Any positive result needs a fresh pool.

## Predictions (written before the run)
- P1: it covers **at least 1** of the 33 (train and holdout).
- P2: the holdout false-positive count, over training passes, is **lower** than rule_induce3 full's 70, compared on
  the tasks that pass training in both runs.
- P3: it covers **at most 5**. The type prior fixes only the relational atoms. The unseen bit-field and range atoms of
  §4c stay unidentifiable.
Any missed prediction is reported as missed. Nothing is re-run with other settings.

## Command
`python3 -B rule_induce4.py run --pool /mnt/project-files/t_public/demo_pool --open-from results/lib_lift.json --out results/rule_induce4.json`
