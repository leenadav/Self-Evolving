# Results: templated replacement without degenerate instances (M12)

Prereg: `PREREG_LIB_REPLACE_T2.md`, frozen and pushed (dea0e9d, 12:00:45Z) before the run started (12:00:51Z).
Exploratory. Public demo pool only. Three disjoint shards; output `results/lib_replace_t2.json`, log
`results/lib_replace_t2_log.txt`.

| Quantity | lib_replace_t | lib_replace_t2 |
|---|---|---|
| Input tasks | 25 | 25 |
| Pass training | 8 | 8 |
| Covered | 7 | **8** |
| Holdout pass rate | 0.875 | **1.0** |
| Checks, total | 42,951 | 42,665 |

## Predictions
- P1 (the 7 covers reproduced with the same fix text): **HELD**, 7 of 7 identical.
- P2 (holdout 1.0): **HELD**.
- P3 (no other task changes status): **HELD**; only t2e855136c1cc changed.
- P4 (guess: t2e855136c1cc stays open): **MISSED**. With the tautology `_u8(m, 12) == _u8(m, 12)` gone, the search
  went on to the nibble relation `_u8(m, 12) & 15 == _u8(m, 10) >> 4` (checks 1,790), which passes training and the
  holdout.

## Reading
Dropping instances whose comparison has equal sides is a pure gain here: one more cover, no loss, and the holdout
failure is gone. All 8 covers are now the same borrowed nibble form, so the single-primitive caveat of
RESULTS_LIB_REPLACE_T.md holds even more strongly. Amendment A step 7 stays frozen with the known failure mode; this
filter is a candidate for any later amendment.
