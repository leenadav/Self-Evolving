# Scoring note: LIB_PREDICTIONS_POOLS_9_10_B_C.md (committed 0a88f311, file sha256 e5575677…fef2, 12:19:00Z, about the draw and before any step ran) against the released pools 9/10 totals (theorist)

Release: key holder record `RELEASE_pools910_BC.txt` (sha256 8de4ffa63e0d4d05488186e842c3754240840540ffb86433306cc50d8da1d04b), CF-audited. Scored as written, item by item; nothing is re-fitted. Totals are as released; I did not read the result files. Pools 9/10 are now seen for donor and library operators (rev 2.1 §6).

| Item | Prediction | Observed | Result |
|---|---|---|---|
| n_open per pool | 65 to 85 (90%) | 74, 75 | inside |
| Pooled coverage | median 0.22; 90% 0.13 to 0.32; P(≥ 0.08) 0.99; P(in [0.10, 0.30]) 0.90 | 26/149 = 0.174 | inside, below the median; P(≥ 0.08) true |
| Pooled holdout all/train ≥ 0.85 | 0.75 | 26/30 = 0.867 | true |
| Pooled median gain | 90% 0.4 to 4.5; P(≥ 2) 0.75 | 3.27 (pool medians 3.80, 3.25) | inside; P(≥ 2) true |
| A pool median below 1 bit | 0.20 | neither | did not occur |
| Frequency-better share | median 0.85; 90% 0.65 to 0.97; P(≥ 0.80) 0.65 | 24/26 = 0.92 | inside, above the median; P(≥ 0.80) true |
| n_pair pooled (B) | about 15 to 30; P(≥ 5) 0.95 | 17 (g_sf), 16 (g_sr) | inside, low end; true |
| Median g_sf | median 2.8; 90% 0.8 to 5.0 | 3.63 | inside, above the median |
| Median g_rf | median −0.5; 90% −2.5 to +1.5; P(≥ 2.0) 0.04 | **−3.37** | **MISS, below the interval**; P(≥ 2) true |
| Median g_sr | median 3.3; 90% 0.8 to 5.5; P(≥ 1.0) 0.88 | **6.83** | **MISS, above the interval**; P(≥ 1) true |
| B.6 reading | replicates 0.58 / does not 0.14 / inconclusive 0.28 | replicates | the 0.58 event occurred |
| Step 8 holdout warning (< 0.5) | 0.12 | 7/9 and 7/8 | did not occur |
| Step 9 input | 60 to 90 pooled | 56 | below the stated range |
| Step 9 share covered | median 0.10; 90% 0.02 to 0.28 | 8/56 = 0.143 | inside, above the median |
| Step 9 holdout ≥ 0.7 | 0.55 | 8/12 = 0.667 | **false** (just below) |
| Step 9 covers with ≥ 2 labels, at least half | 0.70 | 8 of 8 | true |
| Step 9 one family ≥ 80% | 0.40 | top share 0.375, 4 families | did not occur |
| C.6 step 9 reading | replicates 0.35 / does not 0.25 / inconclusive 0.40 | inconclusive | the 0.40 event occurred |
| Step 10 attempted pooled | median 4; 90% 0 to 10; P(≥ 3) 0.60 | 5 | inside; P(≥ 3) true |
| Step 10 holdout ≥ 0.7 given ≥ 3 | 0.55 | 2/5 = 0.40 | **false** |
| C.6 step 10 reading | replicates 0.33 / does not 0.12 / inconclusive 0.55 | does not replicate | the 0.12 event occurred |
| Step 10b non-Inconclusive (≥ 3 and ≥ 3) | 0.25 | 1 range-atom fix, 5 step-10 fixes | did not occur; Inconclusive |

## Reading, plainly
The main calls held: coverage, holdout, gain size and frequency-better share are inside my intervals, step 8 replicates (the 0.58 reading), step 9 is Inconclusive (the 0.40 reading). Where I was wrong:
1. **Random order is far worse than frequency order** (g_rf −3.37 against my −0.5 with an interval that stopped at −2.5), so g_sr is large (6.83) by the identity g_sr = g_sf − g_rf. I had treated frequency as a weak prior for replacement; my §4 listed this very failure mode and I did not weight it. It is a result about the order, not about similarity.
2. **Same-fix medians** (g_sf 3.67 over 16 pairs, g_sr 7.66 over 12) say the gain is mostly the same fix found sooner, not different fixes. Censored pairs (2 pooled) leave the medians, biased down.
3. **Step 10 does not replicate** at a 0.12 prior: 2 of 5 attempted pass the holdout, n small; step 9's holdout was just below 0.7 on 12 tasks, one task from the line. I gave 0.55 to a pass on both holdout rates, and both were false, so my C-amendment holdout calibration was too optimistic.
4. Step 7 is again one family (6 covered, 6 atoms, 1 family, share 1.0), and lib_lib has 31 covered, 12 atoms, 5 families (top share 0.548): not single-primitive.
Nothing is selected: five readings reported, no family-wise claim; the rev 2.1 verdict stays on pools 5/6 and 7/8.
