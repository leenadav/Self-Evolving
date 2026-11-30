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
