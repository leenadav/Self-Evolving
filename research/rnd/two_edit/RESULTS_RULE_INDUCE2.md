# Results: rule induction with bit-mask, range and byte-relation features (M12)

Prereg: `PREREG_RULE_INDUCE2.md` (sha 03bbb501…), frozen with a copy in the project files before the run. The design
was informed by the rule_induce diagnosis, as the prereg discloses. Public demo pool only. Output:
`results/rule_induce2.json`, log `results/rule_induce2_log.txt`.

## Numbers (33 open tasks)

| Mode | Pass training | Covered (train and holdout) |
|---|---|---|
| minimal (primary) | **21** | **0** |
| specific | 21 | 0 |

Seven of the 8 rule-leak tasks pass training. None passes the holdout. The induced rules (minimal) make 72 holdout
false positives (another label's message accepted as the induced label) and 68 false negatives, across the 21.
Diagnosis: post-run, descriptive.

## Predictions
- P1 (at least 3 of the 8 rule-leak tasks covered): **MISSED**, 0.
- P2 (at least 4 of 33): **MISSED**, 0.
- P3 (holdout at least 0.6): **MISSED**, 0.0 (0 of 21).
- P4 (at least 1 of the 6 non-design rule-leak tasks): **MISSED**, 0.
- P5 (specific's holdout rate no higher than minimal's): **HELD**, trivially: both are 0.

## Reading
1. **Training fit is cheap and says nothing here.** A byte-level feature language fits 21 of 33 tasks from about
   300 training probes and generalises on none. This is the hypothesis-space capacity problem, measured: the
   training probes do not pin down the rule.
2. **Both error kinds occur.**
   - The false positives are holdout near-misses that the rule accepts. A relation the features cannot state
     separates them; the likely one is a checksum or another field.
   - The false negatives come from ranges and masks fitted to too few positives.
3. **Next:** add the library's relational atoms (checksums, XOR folds, TLV counts) as features. That is
   `PREREG_RULE_INDUCE3.md`: structure from data, relations borrowed.
