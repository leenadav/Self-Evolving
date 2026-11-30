# Library: blind predictions for sealed pools 9 and 10 (rev 2.1 primary, Amendment B, Amendment C) (theorist)

**Record.** Written before the key holder releases any pool 9 or 10 total (the PI's hold rule, as for 7/8). Inputs: the released totals of pools 5 to 8 (per-pool totals and, for pools 5 and 6, the gain lists), the demo numbers quoted in Amendments A, B and C (B1 and C1 as merged in #309), and `lib_hetero.py` / `lib_gain_shape.py` from the earlier notes. I have read no sealed task and no pool 9/10 output, and I have NOT seen the pool 7/8 results of steps 6 and 7 (they were pending when I last heard). Predicts against `PREREG_LIBRARY_SEALED.md` rev 2.1 plus A3, B1 and C1 as merged. Scored per item with a table afterwards, like `SCORING_POOLS_7_8_MAIN_FILE.md`.

## 1. Rev 2.1 primary (steps 1 to 5), pools 9 and 10
Four pools so far: covered 14/74, 19/69, 18/74, 14/74 = 65 of 291 (0.223); overdispersion near zero.
- n_open per pool: 65 to 85 (90%).
- Coverage per pool, 5/50/95%: 0.09 / 0.22 / 0.38; pooled over 9 and 10: 0.13 / 0.22 / 0.32. P(pooled ≥ 0.08) = 0.99; P(pooled in [0.10, 0.30]) = 0.90.
- Pooled holdout rate (all/train) ≥ 0.85: probability 0.75 (pools 5 to 8: 0.93, 0.90, 0.86, 0.88 on all/train).
- Gains are bimodal (a near-zero cluster and a cluster at 2.4 and above). Pool medians so far: 3.35, 0.42, 3.11, 4.51. Pooled median over 9 and 10: 90% interval 0.4 to 4.5 bit; P(≥ 2 bit) = 0.75; P(a given pool's median is below 1 bit) = 0.20.
- Frequency-better share of (better + worse), pooled: median 0.85, 90% interval 0.65 to 0.97; P(≥ 0.80) = 0.65 (pools 5 to 8 pooled 54 of 63).

## 2. Amendment B (steps 8 and 8b), pairs of tasks that both orders fit in training
Demo: 10 pairs, g_sf sorted 1.21 to 8.84, median 3.99, selected on the demo, so I shrink hard.
Identities: g_sr = g_sf − g_rf. Expected size: tasks open after the ladder about 35 to 55 per pool; ~30% fit in training under both orders, so n_pair pooled about 15 to 30; P(n_pair ≥ 5) = 0.95.
- Median g_sf (similarity vs frequency): median 2.8 bit, 90% interval 0.8 to 5.0.
- Median g_rf (random vs frequency): median −0.5 bit, 90% interval −2.5 to +1.5 (frequency may be a poor prior for replacement, since the cost lives in the library dimension; I expect random roughly no better than frequency). P(median g_rf ≥ 2.0) = 0.04.
- Median g_sr (similarity vs random) = g_sf − g_rf: median 3.3 bit, 90% interval 0.8 to 5.5; P(≥ 1.0) = 0.88.
- B.6 readings: replicates 0.58, does not replicate 0.14, inconclusive 0.28.
- Side readout: step 8's holdout pass rate below 0.5 (the warning): probability 0.12.

## 3. Amendment C (steps 9, 10, 10b)
Step 9 (label-decomposed replacement). Input (the tasks step 7 leaves uncovered) expected 30 to 45 per pool, pooled 60 to 90. Demo 5 of 18 was designed after a diagnosis of those same tasks, so I shrink.
- Share covered pooled: median 0.10, 90% interval 0.02 to 0.28. Holdout pass rate ≥ 0.7: probability 0.55. At least half the covers hold two or more labels, given ≥ 3 covers: 0.70.
- C.6 readings: replicates 0.35, does not replicate 0.25, inconclusive 0.40. One family ≥ 80% of covers (single-primitive effect): 0.40.
Step 10 (contrastive tightening, equality atoms). Attempted tasks pooled: median 4, 90% interval 0 to 10; P(≥ 3 attempted) = 0.60. Given ≥ 3 attempted, holdout rate ≥ 0.7: 0.55. Readings: replicates 0.33, does not replicate 0.12, inconclusive 0.55.
Step 10b, H-M-20. A reading other than Inconclusive needs ≥ 3 range-atom fixes and ≥ 3 step-10 fixes pooled: probability 0.25. If read, P(range-atom rate lower than equality rate, H-M-20 holds) = 0.70.

## 4. What would make these wrong
A different generator mix in 9/10; open counts far from 74; the three-rate model of B (g_rf near zero) failing because frequency is a strong prior (then g_sf is smaller and g_sr larger); step 9 and 10 numbers resting on a handful of tasks, so any single covered task moves a rate by 0.1; the B/C pair drawn before C merged (C then waits for a later pair).
