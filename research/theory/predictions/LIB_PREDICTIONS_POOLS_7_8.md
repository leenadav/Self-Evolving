# Primitive library: why pools 5 and 6 differ, and dated predictions for sealed pools 7 and 8 (theorist)

**Record.** Written 2026-11-30 (UTC time in the sha message that carries this file's sha256). Written BEFORE the key holder reads any pool 7 or 8 output: the key holder reports that library_7.json and library_8.json (rev 2.1 step 3) finished at 11:38:47Z and 11:40:00Z and that no one has opened them. I have read no sealed task and no pool 7/8 result. Inputs: the released rev 2.1 §3 totals of pools 5 and 6 (key holder, 11:46Z) and the demo; code `lib_hetero.py` (sha256 d4e84337b3ac664ccc60eeaa631b1d76a8e46b4948973241c41a5ee1126eff1a). Predicts against `PREREG_LIBRARY_SEALED.md` rev 2.1 and Amendment A3 (steps 6 and 7).

## 1. What pools 5 and 6 show, and what they do not
Released totals (pool 5 / pool 6): n_open 74 / 69; covered 14 / 19 (0.19 / 0.28; demo 13 of 68 = 0.19); holdout rate all/train 14/15 and 19/21; frequency-better 12 / 12, frequency-worse 1 / 6; median gain 3.35 / 0.42 bit, mean 3.52 / 1.31; candidates evaluated 370584 / 300206 (about 5008 and 4351 per open task).
- **Coverage is homogeneous within noise.** Fisher exact for 14/74 vs 19/69: p = 0.24. A beta-binomial fit over demo, pool 5 and pool 6 puts the between-pool correlation at the grid floor (rho ≈ 0.005; likelihood ratio against plain binomial −0.4, no evidence of overdispersion). The coverage prediction of my earlier note (a property of the generator's mix, not of the library's size) was not contradicted.
- **The heterogeneity is in the GAIN, and it is not established.** better:worse 12:1 vs 12:6 gives Fisher p = 0.19. A median gain of 3.35 vs 0.42 bit cannot be tested from totals: it needs the per-task gain list, which was not released. The pooled frequency-better share is 24 of 33 covered (0.73, with two ties) or 24 of 31 on better+worse (0.77).
- **A missed claim, stated plainly.** The coordinator reports that my "≥ 80%" prediction missed at 73%. I cannot find a ≥ 80% frequency-better claim in my committed note (LIB_PREDICTIONS_POOLS_5_6.md, sha in main); that note predicted coverage, the gain median, and the verdict, and it listed pool-to-pool heterogeneity as limitation 1. If an 80% figure was attributed to me elsewhere, it was not in a dated theorist record, and the observed 0.73 / 0.77 would anyway sit below it.

## 2. Candidate explanations for the gain heterogeneity (hypotheses, none tested)
Gain per covered task is log2(plain rank / frequency rank), so it is bounded by log2(plain rank).
- **H-A: low plain headroom in pool 6.** If pool 6's winning fixes already sit early in the plain order, the frequency order cannot help much whatever it does. Supporting hint: fewer candidates evaluated per open task (4351 vs 5008). Test: plain ranks of covered tasks per pool.
- **H-B: rarer winning primitives in pool 6.** Pool 6 covers 19 vs 14 tasks; the five extra covers may come from lower-count primitives, whose frequency rank is poor. Test: the per-primitive chain counts of the 33 covered tasks.
- **H-C: sampling noise.** With 14 and 19 covered tasks and a heavy-tailed gain (demo 0.42 to 5.18), a median can move by 2 bits between samples (demo bootstrap interval for a median of 13: 2.4 to 4.6, so 0.42 is below it, but pool 6 has 6 frequency-worse tasks, so a distinct tail exists).
Which of the three holds is a question for the per-task gain list and the plain ranks, which I ask the PI to release without task ids. I do not assert any of them.

## 3. Predictions for pools 7 and 8 (intervals; free parameters named)
Model: coverage beta-binomial with mu 0.22 and rho 0.03 (rho floored above the MLE as a hedge), n_open uniform 60 to 80 per pool; gain by the three-pool spread. Both pools together unless stated.
1. n_open per pool: 60 to 80 (90%).
2. Coverage of the rev 2.1 library step per pool, 5/50/95%: 0.09 / 0.21 / 0.38; pooled over 7 and 8: 0.12 / 0.22 / 0.33. P(pooled ≥ 0.08) = 0.99; P(pooled in [0.10, 0.30]) = 0.88; P(pooled < 0.04) ≈ 0.
3. Holdout rate all/train pooled ≥ 0.85: probability 0.80 (pools 5 and 6: 0.93 and 0.90).
4. Pooled median gain of covered tasks: 90% interval 0.4 to 4.0 bit; P(≥ 2 bit) = 0.60 (Laplace on three pools); P(the two pools' medians differ by more than 1 bit) = 0.55.
5. Frequency-better share of (better + worse) pooled: median 0.77, 90% interval 0.60 to 0.95; P(≥ 0.80) = 0.40.
6. **Step 6 (replace-atom, lib_replace).** Input = tasks still open after the ladder, expected 35 to 55 per pool. Share covered of input pooled: median 0.13, 90% interval 0.04 to 0.30 (the demo's 8 of 33 = 0.24 was selected on the demo and is shrunk). A.6 reading: replicates 0.55, does not replicate 0.15, inconclusive 0.30 (the holdout-rate clause at the demo's 8/10 is the fragile one).
7. **Step 7 (shape transfer, lib_replace_t).** Input = tasks step 6 leaves uncovered, expected 30 to 50 per pool. Share covered pooled: median 0.10, 90% interval 0.02 to 0.28. Readings: replicates 0.50, does not replicate 0.20, inconclusive 0.30.
8. **Concentration (A.7).** P(one family covers ≥ 80%, i.e. a single-primitive effect): step 6: 0.25 (demo: 4 of 8 in one atom); step 7: 0.55 (demo: all 7 in one nibble relation).
9. Contamination: steps 6 and 7 never change steps 1 to 5.

## 4. What would make me wrong
Pools 7 and 8 drawn from a different generator mix; an atom pool that shares fewer primitives across chains (coverage falls toward the singleton rate, 0 by construction); a step 7 re-instantiation that is a tautology (training passes, holdout fails, as once on demo); and my coverage model's rho floor, which is a hedge and not an estimate.
