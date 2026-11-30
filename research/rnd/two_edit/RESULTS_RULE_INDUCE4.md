# Results: rule induction with a borrowed type prior (M12)

Prereg: `PREREG_RULE_INDUCE4.md` (sha b9f81ccb…), frozen with a copy in the project files before the run. This is an
exploratory step, as the prereg discloses. Public demo pool only. Output: `results/rule_induce4.json`, log
`results/rule_induce4_log.txt`. The error split comes from `holdout_errors.py` and is in
`results/rule_induce4_errors.txt`.

## Numbers (33 open tasks)

| Quantity | Value |
|---|---|
| Pass training | 13 |
| Covered (train and holdout) | **0** |
| Holdout FP / FN on the 13 tasks rule_induce3 full also fits: rule_induce3 | 43 / 30 |
| Same tasks, rule_induce4 | 40 / 29 |

## Predictions
- P1 (at least 1 covered): **MISSED**, 0.
- P2 (fewer false positives than rule_induce3 full on the common tasks): **HELD**, narrowly: 40 against 43.
- P3 (at most 5 covered): **HELD**, at 0.

## Reading
Keeping every borrowed relational atom that holds on the positives barely changes the errors. This is what M12 §4c
predicts once the unseen atoms are typed. In the near-miss table, the atoms with no training near-miss are **bit
fields and ranges over a named field**, for example jasper's `_u8(m, 3) & 32 == 0` and `110 <= _u8(m, 9) <= 144`.
They are not relations. A text library cannot lend them, because their constants are specific to the task. The prior
that M1 needs is therefore a prior over **field structure**: which bytes form a field, and of what kind (flag bits,
bounded integer, free payload). With such a prior, the positives fix the constants. Without one, every learner trades
false positives against false negatives. This closes the probe-only induction line on demo: four operators,
0 holdout covers.
