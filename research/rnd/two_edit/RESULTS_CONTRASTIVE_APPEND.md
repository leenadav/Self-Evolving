# Results: contrastive tightening with abstention (M12)

Prereg: `PREREG_CONTRASTIVE_APPEND.md`, frozen and pushed at 12:07:17Z before the run. Exploratory. Public demo pool
only. Output `results/contrastive_append.json`, log `results/contrastive_append_log.txt`.

## Numbers (the 9 open tasks whose training errors are only false positives)

| Task | Appended atom(s) | Train | Holdout |
|---|---|---|---|
| t142961d38fb2 | aspen and flint `+= _u8(m, 12) == 102` | pass | **pass** |
| t8b6414649190 | peat `+= _u8(m, 13) == 91`, yarrow `+= _u8(m, 14) == 91` | pass | **pass** |
| t0a503a9d6b1a | zephyr `+= 0 <= _u8(m, 9) <= 4` | pass | fail |
| t1db603b0b542 | aspen `+= 0 <= _u8(m, 7) <= 4` | pass | fail |
| 5 others | abstain (0 consistent atoms for some label) | | |

Attempted 4, abstained 5, covered **2**, holdout 2 of 4.

## Predictions
- P1 (4 attempted, 5 abstain): **HELD**.
- P2 (all 4 attempted pass training): **HELD**.
- P3 (at least 2 of 4 pass the holdout): **HELD**, exactly 2.
- P4 (guess: t1db603b0b542 covered): **MISSED**.

## Reading
1. **Demo coverage: 148 → 150 of 160** (exploratory steps since 142).
2. **The atom's type decides, not only its uniqueness.** Both equality atoms generalise; both range atoms fail.
   An equality atom says that all ~20 correct probes share one byte value, which is strong evidence of a field
   constant. A tightest range `min..max` of the sample estimates a field's support from its sample extremes, which
   is biased inward (the classic support-estimation, "German tank", problem): with n draws the expected uncovered
   share of a uniform support is about 2/(n+1). Both failures are ranges 0..4 read off ~16 to 24 probes, a narrow
   count field whose true range is likely wider.
3. **Hypothesis H-M-19 (for a fresh pool, not testable here, since this holdout is now seen):** with ranges widened
   by the unbiased support estimate (max + (max - min)/(n - 1), and symmetric below), or with ranges dropped and only
   equality and small-set atoms kept, contrastive tightening keeps the 2 covers and avoids the 2 failures.
   Identifiability by count (exactly one consistent atom) is necessary but not sufficient: the evidence each atom
   type carries per probe differs.
