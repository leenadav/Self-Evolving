# Why the library gain is bimodal, and a prediction for pools 9 and 10 (theorist, dated note)

**Record.** Written 2026-11-30 (UTC) before the key holder releases any pool 9 or 10 total. It uses only released totals of pools 5 to 8 (covered and frequency-better counts) and the CF-released sorted gain lists of pools 5 and 6. Code `predictions/lib_bimodal.py` (sha256 e7abc1d313cc0db62a4cf4317949c4d57d50a83811e208e426f5f51ee0bd8f07; run `python3 -B lib_bimodal.py`). No sealed task and no 9/10 output was read. The PI asked for it as a note; it is a hypothesis with a testable consequence, not a finding.

## 1. The model
A covered task's gain is log2(plain rank / frequency rank) of the winning candidate. The frequency order sorts candidates by (−count, plain position), so for the winner with count c_w:

r_f = r_p + U − D, where U = the number of higher-count candidates that were after it in plain order (they move ahead of it) and D = the number of lower-count candidates that were before it (they move behind it).

- **Popular winner** (an atom held by several other chains): D is large, U small, the gain is log2(r_p/(r_p − D)), large, up to log2 r_p (the pool 5 and 6 values 2.4 to 5.9).
- **Rare winner** (lowest-count class, a primitive held by one other chain): D = 0 and U ≥ 0, so r_f ≥ r_p and the gain is ≤ 0. It is tiny when U ≪ r_p, because only a few higher-count candidates sat after it in plain order. This is the near-zero cluster, including its slightly negative values.
- Gain is therefore a mixture of two clusters with a thin middle, and the PRIOR that helps is the frequency of the winner's atom, not the position: the frequency prior only helps when the task's needed atom is popular.

## 2. What the released data say about the model
- **No middle mass.** Of the 33 gains of pools 5 and 6, none lies between 0.7 and 2.3 bit: 13 are at or below 0.67 (2 in pool 5, 11 in pool 6) and 20 are at 2.4 or more (12 and 8). The script prints the empty window.
- **The negatives are small rank shifts, as the model needs.** The 7 negative gains imply r_f/r_p between 1.001 and 1.26 (largest loss 0.337 bit). A mixture where rare winners are pushed back by a few higher-count candidates fits; a model in which the frequency order often misleads by a large factor does not.
- **The pool difference is the mix, not the mechanism.** Share of covered tasks that are not frequency-better (worse plus ties), from the released totals: pool 5: 2 of 14; pool 6: 7 of 19; pool 7: 2 of 18; pool 8: 0 of 14. Pooled 11 of 65 = 0.17. Pool 6 is high (0.37) and pool 8 is zero; with one pool of four far out, the overdispersion is modest (moment estimate 0.07, floored at 0.10 here).
- The pool median falls below 1 bit when the low and middle shares together exceed one half: pool 6 only.
This model is consistent with the data. It is NOT tested against per-candidate ranks or counts, which were not released, and the two earlier readings (low plain headroom; rarer winning primitives in pool 6) are not separated by it either: the "rare winner" cluster is the second reading, stated as a mechanism. No new release is requested.

## 3. Prediction for pools 9 and 10 (testable from the released totals)
Quantity: the share of covered tasks that are not frequency-better, (covered_both − freq_better) / covered_both, pooled over 9 and 10, and per pool.
- Pooled share: median 0.16, 90% interval 0.03 to 0.37; P(pooled ≥ 0.25) = 0.22.
- Per pool: median 0.14, 90% interval 0.00 to 0.46; P(a pool has share ≥ 0.30) = 0.19.
- A pool's median gain below 1 bit: the model gives 0.06; pool 6 is 1 of 4 observed, so I record **0.15**.
- Consequence for the earlier file: the pooled frequency-better share (of better + worse) in the 9/10 file (median 0.85) and this note agree; this note does not change that file, which is scored as written.
- If the key holder also releases the share of gains below 0.2 bit, the same model predicts it at about 0.18 pooled (11 not-better plus about one tiny positive in 65 so far), 90% interval 0.04 to 0.40.
Scoring: after the 9/10 release, in a separate commit, with the same style table as for 7/8.

## 4. What would make this wrong
The need for a rare atom is not what makes a gain small (for example, plain rank 1 ties, which the data do not show: only 2 exact ties in 65); counts per atom not being the driver; the pool-6 excess being an artefact of that pool's chains; or pools 9 and 10 having a different atom-count profile.
