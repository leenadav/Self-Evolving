# Results: exact random-order null for the frequency prior (M12)

Prereg: `PREREG_LIB_NULL.md` (sha 3b9cbc46…), frozen with a copy in the project files at 09:24:35 UTC, before the run.
Public demo pool only. Output: `results/lib_null.json`, log `results/lib_null_log.txt`. 69,821 candidates evaluated.

## Numbers (the 14 tasks the frequency order covered in training)

| Quantity | Value |
|---|---|
| Training-passing candidates per task | **exactly 1 in all 14** (of 3,072 to 8,473) |
| Frequency rank < uniform expected rank | **14 of 14** |
| Median gain over a uniform random order | **5.0 bits** (expected rank ~2,300 → median rank ~85) |
| Frequency with random tie-breaks ≤ uniform | 13 of 14; median gain 5.08 bits |
| Median AUC of the key (other chains holding the primitive) for passing | **0.985** |
| Holdout of the passing candidate | 13 of 14 |

## Predictions
- P1 (freq < uniform in ≥ 11 of 14): **HELD**, 14 of 14.
- P2 (median gain ≥ 2 bits): **HELD**, 5.0.
- P3 (tie-random ≤ uniform in ≥ 12 of 14): **HELD**, 13 of 14.
- P4 (an arbitrary passing fix generalises worse than the frequency-first one, pooled < 13/14): **MISSED**. Each task has
  exactly one passing candidate, so the two coincide at 13/14. The prediction assumed several passing fixes; there are none.
- P5 (median AUC ≥ 0.7): **HELD**, 0.985.

## Reading
1. **The fix is unique.** Among about 5,000 borrowed edits per task, exactly one passes the training probes. The search
   problem is a needle, and the prior's job is pure ordering; there is no choice among fixes for it to make.
2. **The prior is worth 5 bits against chance**, more than the 3.36 bits measured against the plain order: the plain
   (first-appearance) order was itself about 1.6 bits better than random, so the earlier figure understated the prior.
3. **The one exception is the one bad fix.** On t1db603b0b542 the fix is a TLV-count atom held by a single other chain;
   its AUC is 0.47, the prior ranks it worse than chance (2,592 against 4,237 tie-random), and it is the only fix that
   fails the holdout. Every primitive held by ≥ 2 chains generalised. Post hoc and n = 1, but it fits the Bayes reading:
   a primitive seen once carries little evidence that it belongs to the shared vocabulary.
