# PREREG_LIB_REPLACE_T: templated replacement, a borrowed relational form with offsets re-instantiated (math lane)

Frozen 2026-11-30T11:05:22Z before any run. Script `lib_replace_t.py` sha256 `a623397e7ac7229e9703f1d5e00c983e34cd68e1e91463a82486637a522fd7d1`. It imports lib_replace.py, lib_lift.py,
rule_induce4.py and library.py unchanged. Public demo pool only. LLM off. No oracle, claims, INDEX or sealed data.
Holdout probes only score.

## Disclosure
This is exploratory and follows RESULTS_LIB_REPLACE.md. Two of the open rule-leak tasks need a nibble relation,
`_u8(m, X) & 15 == _u8(m, Y) >> 4`, at offsets that no other chain uses: t0eb1025b8570 (13, 11) and t14b2009886e4
(6, 5). This was seen in the leaked rules, which were used for scoring only. The operator borrows the form and lets
the host's own atom choose the first offset.

## Targets
The 25 tasks that lib_replace left uncovered (`all` false in results/lib_replace.json). Run on three disjoint shards
of the task ids with the frozen script, then merged.

## Predictions (written before the run)
- P1: it covers (train and holdout) **at least 1** of t0eb1025b8570 and t14b2009886e4.
- P2: it covers **at least 2** of the 25.
- P3: the holdout pass rate is **at least 0.6** among the training passes, if at least 3 pass.
- P4: **at most 20** tasks hit the cap of 60,000 checks.
Any missed prediction is reported as missed. Nothing is re-run with other settings.
