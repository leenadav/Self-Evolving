# Results: rule induction from the training probes, constant-byte features (M12)

Prereg: `PREREG_RULE_INDUCE.md` (sha c87df24f…), frozen with a copy in the project files before the run. Public demo
pool only. Output: `results/rule_induce.json`, log `results/rule_induce_log.txt`.

## Numbers (33 open tasks)

| Mode | Pass training | Covered (train and holdout) |
|---|---|---|
| minimal (primary) | 1 | **0** |
| specific | 1 | 0 |

On 32 of 33 tasks, neither mode found a rule consistent with the training negatives. The one training pass
(t0a503a9d6b1a, `m[12] == 252`) fails the holdout.

## Predictions
- P1 (at least 5 covered): **MISSED**, 0.
- P2 (at least 4 of the 8 rule-leak tasks): **MISSED**, 0.
- P3 (holdout at least 0.7, if at least 3 pass training): **not applicable**. Only 1 passed.
- P4 (specific covers no more than minimal): **HELD**, trivially: both covered 0.

## Diagnosis (done after the run; descriptive)
On three rule-leak tasks, the training negatives contain **near-misses**: messages labelled `unknown` or another
label that share every constant byte of the positives. They differ in a field whose positive values vary but
share bits. On jasper, byte 1 is in {9, 137}, which share the low 7 bits; the near-misses have 0x99 and 0x0b. On
eskar, byte 5 is in {0, 64, 128, 192} and byte 6 is in 96..99. The probe generator plants these on purpose, so
constant bytes cannot express the rule. The next operator adds bit-mask, range and byte-relation features
(`PREREG_RULE_INDUCE2.md`). Its design used this diagnosis, and that prereg says so.
