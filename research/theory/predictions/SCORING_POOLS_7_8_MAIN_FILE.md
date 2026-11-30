# Scoring note: LIB_PREDICTIONS_POOLS_7_8.md (sha256 d3fb0ef0ce10703d1c994709adfe41b55a80627097cbbc698b4d917d6ba47694, commit ba1c4ab0) against the released pools 7/8 primary totals

Totals as released by the key holder (message to the theorist, 2026-11-30 about 11:49Z; PI received them about 11:48:50Z): pools 7 / 8: n_open 74 / 74; plain_all 18 / 14 (plain_train 21 / 16); covered 18 / 14; frequency better 16 / 14; worse 2 / 0; median gain 3.11 / 4.51 bit, mean 2.71 / 4.03; pooled median 3.67 bit; frequency better 30 of 32; holdout 32 of 37. Only the main file is scored. The gain-list addendum is post-release and never scored. Steps 6 and 7 (items 6 to 8 of the main file) are not yet released and are not scored here.

| Item | Prediction (main file) | Observed | Result |
|---|---|---|---|
| 1 n_open per pool | 60 to 80 (90%) | 74 and 74 | inside |
| 2 coverage per pool | 5/50/95%: 0.09 / 0.21 / 0.38 | 18/74 = 0.243 and 14/74 = 0.189 | both inside, near the median |
| 2 pooled coverage | 0.12 / 0.22 / 0.33; P(≥ 0.08) = 0.99, P(in [0.10, 0.30]) = 0.88, P(< 0.04) ≈ 0 | 32/148 = 0.216 | inside; all three statements true |
| 3 pooled holdout rate all/train | ≥ 0.85 (P = 0.80) | 32/37 = 0.865 | true, narrowly (per pool 18/21 = 0.857 and 14/16 = 0.875) |
| 4 pooled median gain | 90% interval 0.4 to 4.0 bit; P(≥ 2 bit) = 0.60 | 3.67 | inside, near the upper end; the event "≥ 2" occurred |
| 4 pool medians differ by > 1 bit | P = 0.55 | 3.11 vs 4.51 = 1.40 | occurred |
| 5 frequency-better share of (better + worse) | median 0.77, 90% interval 0.60 to 0.95; P(≥ 0.80) = 0.40 | 30/32 = 0.94 | inside, at the top of the interval; "≥ 0.80" occurred |

Reading, plainly. Every scored item fell inside its stated interval, so the model of coverage as a property of the generator's mix and of overdispersion near zero was not contradicted a second time (pools 5 and 6, then 7 and 8). Two caveats. First, the intervals were wide, so six hits are weak evidence of calibration; the tight tests are items 3 and 5, which came out at 0.865 against 0.85 and 0.94 against an interval top of 0.95. Second, pool 8's median of 4.51 bit is above the 4.0 upper end of the pooled-median interval; the interval was for the pooled median, not per pool, and the per-pool spread (3.11 to 4.51 here, 0.42 to 3.35 before) is wider than I predicted. The pool 6 low-gain tail (8 of 19 below 0.2 bit) did not recur: frequency-worse was 2 of 32 in pools 7 and 8 against 7 of 33 in pools 5 and 6, so the heterogeneity between pools is real in this respect, and pool 6 looks like the outlier, not the rule. H-A (low plain headroom) vs H-B (rarer winning primitives) stays undecided until the per-task plain ranks are released after the CF audit of 7/8.

## Addendum: steps 6 and 7 scored (released 2026-11-30 by the key holder, record sha256 4f37c02b5d1494ccbc86e94f35b8e9f41565a7062e1c85c7d6c2ec8f6839de5f)

Released (pool 7 / pool 8; tasks, train, all, holdout): step 6 lib_replace 38, 15, 12, 0.80 / 37, 14, 9, 0.643 (one capped each); A.7 pooled 21 covered, 11 atoms, 6 families, top share 0.333. Step 7 lib_replace_t 26, 5, 5, 1.0 / 28, 4, 2, 0.5; A.7 pooled 7 covered, 1 family, share 1.0. The main file (d3fb0ef0, commit ba1c4ab0) is scored as written; its items 6 to 8:

| Item | Prediction (main file) | Observed | Result |
|---|---|---|---|
| 6 step 6 input per pool | 35 to 55 | 38 and 37 | inside |
| 6 step 6 share covered of input, pooled | median 0.13, 90% 0.04 to 0.30 | 21 of 75 = 0.28 | inside, near the top |
| 6 step 6 A.6 reading | replicates 0.55 / not 0.15 / inconclusive 0.30 | covers 0.28 ≥ 0.08, 21 ≥ 3, holdout all/train 21/29 = 0.72 ≥ 0.7: replicates | the 0.55 event occurred (holdout margin thin: pool 8 alone 0.643) |
| 7 step 7 input per pool | 30 to 50 | 26 and 28 | MISSED (below the interval) |
| 7 step 7 share covered of input, pooled | median 0.10, 90% 0.02 to 0.28 | 7 of 54 = 0.13 | inside |
| 7 step 7 A.6 reading | replicates 0.50 / not 0.20 / inconclusive 0.30 | covers 0.13, 7 ≥ 3, holdout 7/9 = 0.78: replicates | the 0.50 event occurred |
| 8 concentration, step 6 (one family ≥ 80%) | P = 0.25 | 6 families, top share 0.333: no | the 0.75 event occurred |
| 8 concentration, step 7 (one family ≥ 80%) | P = 0.55 | 1 family, share 1.0: single-primitive effect | the 0.55 event occurred |

Reading. One miss: the step 7 input was smaller than I expected (26 and 28 against 30 to 50), because step 6 covered more of the open tasks than the 0.13 median I predicted (0.28). That is a linked error, not an independent one: a higher step 6 cover leaves a smaller step 7 input. All covered-share predictions were inside their intervals, but the step 6 share sits near the top (0.28 against 0.30), so my shrinkage of the demo's 0.24 was too strong. Step 7 is a single-primitive effect (all 7 covers in one family), as the demo's 7 of 7 in one nibble relation suggested, and A.8 says to read it that way. The holdout margins on step 6 (0.72 pooled, 0.643 in pool 8) are thin: with 29 train-passing fixes one task moves the rate by 0.03.
