# G-KO v3 supply risk: the chance of reaching 30 distinct clusters, when to call a shortfall, and power below 30

Mathematical research lane (Opus), 2026-11-29, written for the PI.

**Status.** This is a risk estimate only. It changes no preregistered rule, cap, quota, gate or criterion, and it cost no LLM spend.

**Inputs.**
- The aggregate counts the PI relayed.
- The public walk rules in `research/falsification/gko/PREREG_GKO_V3.md` (sections 2 and 3).
- The per-kind site counts in `INVENTORY_V3.md`.

No site identity, family name, key, cache row or per-site result was seen or sought.

**Method.** Labels are those of `README.md`. The numbers come from a Monte Carlo of the stated model, with 20,000 to 200,000 draws per row (Monte Carlo standard errors are given where a third decimal matters). They describe the model, not the lab.

## 0. Answer first

1. **P(v3 reaches ≥ 30 distinct clusters) is about 1 % to 13 %, with a central value near 5 %.** [N, model]
   - The spread comes almost entirely from the **prior over the kinds' yields**. With 9 kinds and 8 clusters, the prior's weight a + b is barely identified (section 2). At the plug-in empirical-Bayes point the answer is 1 %. Integrated over the hyperparameters it is 5 % under a log-uniform hyperprior on a + b and 13 % under Gelman's (a + b)^(−5/2) hyperprior. Dedupe losses (f = 0.85) lower these to 0.4 %, 3.6 % and 11 %.
   - The registered walk allows at most 426 tested sites in total (section 1). The interrupted run has used 216 of them. What remains is 60 phase-1 visits (K9, K10, K11) and a phase 2 of 150.
   - The expected final count is about 15 distinct clusters.
   - The only realistic route to 30 is an unexpectedly productive **K11**. K11 has 790 sites, a phase-1 quota of 6, and makes up 37 % of the phase-2 pool. With a per-visit yield of 0.15, P(≥ 30) is 0.09; with 0.20, 0.34. The prior chance that K11's yield exceeds 0.15 is 2.7 % at the plug-in point, 8 % (log-uniform) and 18 % (Gelman). This assumes K11 is exchangeable with the nine kinds already seen (R7); it is a new kind, so that is an assumption, not a fact.
   - Reaching 30 is necessary but not sufficient for the registered supply, which also needs at least 15 clusters in each stratum. So the probability of a full registered supply is at most these figures.
2. **A shortfall is likely (about 87 % to 99 %), and it becomes near-certain at one checkpoint, whatever the prior.**
   - **End of phase 1**, when K9, K10 and K11 finish phase 1 and every kind has had its share. **A total of 12 or fewer clusters gives P(≥ 30) ≲ 0.002 under every prior tried.** A total of 13 gives 0.02 to 0.08; 14 gives 0.1 to 0.66. So 12 is the line at which a shortfall can be called; at 13 or 14 it cannot.
   - **K11's own count** is the main driver of that total. Pooled over 2 or fewer K11 clusters in its phase-1 visits, P(≥ 30) ≲ 0.0015 under every prior. If phase 1 walks the kinds in order with K11 last, this is the same moment as the end of phase 1; the prereg fixes neither the kind order nor whether kinds run in parallel. The end-of-phase-1 total is the preferred reading, because it already contains K11's count.
   - In visits per kind, the decisive checkpoint is **K11's phase-1 visits, at most 30**. Phase 1 is at most 30 visits per kind, and phase 2 is a single pooled order, so "visits per kind" has no meaning beyond that. (Table 3) [N]
3. **If v3 ends at N < 30, the decisive comparison loses most of its power.** At M05's reference effect of 0.357 σ (α = 0.05, one-sided):

   | N | Power, normal approximation | Approximate upper bound on power (M05 Thm 4, to O(μ³)) | Smallest effect detectable at 80 % (σ) | Same, in bits, at a judgement σ of 2 to 3 bits |
   |---|---|---|---|---|
   | 15 | 0.40 | 0.54 | 0.64 | 1.3 to 1.9 |
   | 20 | 0.48 | 0.64 | 0.56 | 1.1 to 1.7 |
   | 25 | 0.55 | 0.72 | 0.50 | 1.0 to 1.5 |
   | 30 | 0.62 | 0.80 | 0.45 | 0.9 to 1.4 |

   This table is descriptive only. It does not propose lowering the preregistered N. G-KO's N = 30 comes from v2's stopping rule (30 clusters, strata of 15), not from M05; M05's "about 30" is used here only as the reference effect at which 30 tasks give 80 %. G-KO's primary estimand is recall; see section 4 for the recall picture of #204. [P, K]
4. **Comparison with the theorist's #204** (`GKO_FALLBACK_OPTIONS.md`, P(≥ 30) about 4 % to 10 %). Once the hyperparameter uncertainty is integrated, the two notes **overlap**. The remaining differences are:
   - #204 uses 480 tested sites (11 × 30 + 150). Four kinds have fewer than 30 sites (accept-arm 13, K4 26, K8 5, K10 22), so the cap that binds is 426, and only 210 of those visits remain. This lowers the probability here.
   - #204 uses one pooled rate. Here each kind has its own rate. On a like-for-like cluster basis, #204's pooled rate is about 0.041 × 0.85 ≈ 0.035 per visit and the phase-2 yield here is about 0.033, so the *mean* rates hardly differ. What differs is the spread: per-kind heterogeneity puts weight on a productive K11, which raises the probability here as the prior widens.
   - #204 reads the relayed counts as passes and applies v2's passes-to-clusters ratio. This note reads them as distinct clusters (R3). Both are readings of the same relayed numbers; neither is established.

   Both notes agree on the substance: short supply is the likely outcome. #204's fallback order is unaffected, and committing its decision table before the count remains the right move.

## 1. The registered walk, and the reading of the counts

**Walk** (PREREG_GKO_V3 sections 2 and 3, as the PI pointed out).
- **Phase 1** walks each kind in its own seeded order until that kind's quota of passing, family-capped, distinct-cluster sites is met. It tests at most 30 sites per kind, and never more than the kind has.
- **Phase 2** walks one seeded order over all unvisited sites of all kinds, never skipping a passing site, until abstain 15, relabel 15 and a total of 30 are met. It tests at most 150 sites **in total**.
- A cap reached before a quota is met is reported short, never padded.
- Quotas: accept-arm 8, range-relax 10, enum-add 12, K4 5, K5 8, K6 6, K7 6, K8 2, K9 4, K10 3, K11 6.

**Sites** (INVENTORY_V3; the v2 pool is 628): K6 446, K7 428, K8 5, K9 36, K10 22, K11 790.

| Kind | Sites | Interrupted run: clusters / visits | Phase-1 visits possible | Remaining after phase 1 (to the phase-2 pool) |
|---|---|---|---|---|
| accept-arm | 13 | 2 / 13 | done (exhausted) | 0 |
| range-relax | 499 shared with enum-add and K5 (split unknown) | 4 / 30 | done (cap) | about 166 |
| enum-add | (same) | 1 / 30 | done (cap) | about 166 |
| K4 | 26 | 0 / 26 | done (exhausted) | 0 |
| K5 | (same) | 1 / 30 | done (cap) | about 167 |
| K6 | 446 | 0 / 30 | done (cap) | 416 |
| K7 | 428 | 0 / 30 | done (cap) | 398 |
| K8 | 5 | 0 / 5 | done (exhausted) | 0 |
| K9 | 36 | 0 / 22 | 8 more | 6 |
| K10 | 22 | not visited | 22 | 0 |
| K11 | 790 | not visited | 30 | 760 |

Totals: Σ min(30, sites) = 276 phase-1 visits, plus 150 in phase 2, gives **426**. The v2 kinds account for 628 − 13 − 26 = 589 sites; 90 were visited, leaving 499.

**Assumptions.**
- **R1. Order.** Within a kind, the seeded order is unrelated to whether a site passes, so visits are exchangeable. Phase 2 draws without replacement from the pooled unvisited sites. Its kind mix is therefore set by the remaining counts.
- **R2. The v2 split.** The 499 remaining v2-kind sites are split evenly among range-relax, enum-add and K5. Sensitivity: all 499 in range-relax, the most productive kind (P = 1.8 % at the plug-in prior), or only 100 in range-relax (P = 0.9 %).
- **R3. Counts are distinct clusters (an assumption).** The relayed per-kind counts are read as distinct, family-capped clusters. The prereg's "8 passing" admits the other reading, that they are passes; per-kind pass counts would also sum to 8. Under the passes reading the 8 old ones are thinned by f as well, which lowers every probability here. Cross-kind dedupe on *future* clusters is a sensitivity: each new cluster survives with probability f = 0.85, v2's ratio of 29 clusters to 34 passes.
- **R4. Hang rule.** It can only reject. Under the same seed, the restarted run's first 216 visits yield **at most** 8 clusters. Sensitivity: each cluster, old or new, survives with probability 1 − h, with h = 0.1.
- **R5. Family cap.** The cap of 6 per family is not modelled, because I have no family structure. It can only lower counts, so every probability here is an upper bound with respect to it.
- **R6. Strata.** Strata are not modelled. Reaching 30 is necessary for the registered supply. A short relabel stratum makes the registered supply rarer still (#204: v2's relabel stratum was empty).
- **R7. Exchangeable kinds.** The unvisited kinds K10 and K11 draw their yields from the same population as the nine kinds seen. K11 is a new kind, so this is a modelling assumption; a K11 built to be more productive would break it in the direction of more supply.

## 2. Model

- **Yields.** Kind k yields a new distinct cluster on a visit with probability λ_k.
- **Prior over kinds.** λ_k ~ Beta(a, b), with (a, b) given a hyperprior and updated on the nine observed kinds by the beta-binomial likelihood.
  - **Plug-in point.** The maximum-likelihood (empirical-Bayes) prior is Beta(0.763, 19.19): mean 0.038, weight a + b ≈ 20. It beats the no-heterogeneity limit by 1.2 in log-likelihood.
  - **Why the plug-in point is not enough.** The profile log-likelihood in a + b is flat: it falls by only 0.14 at a + b = 10, 0.61 at 5 and 1.63 at 2, all inside the 95 % profile interval (a fall of 1.92). Smaller a + b means more spread between kinds, and so a fatter tail for K11's unknown yield.
  - **Integrated.** The hyperparameters are integrated over a grid (mean 0.0025 to 0.15, a + b 0.5 to 560) under two hyperpriors: flat in the mean and in log(a + b) (posterior a + b: median 16, 90 % range 1.8 to 250), and Gelman's p(a, b) ∝ (a + b)^(−5/2) (median 1.8, 90 % range 0.6 to 11). Each Monte Carlo draw first draws (a, b), then the λ's.
- **Posteriors.** For a kind with c_k clusters in v_k visits, λ_k ~ Beta(a + c_k, b + v_k − c_k). K10 and K11 get the prior.
- **Simulation.**
  - Phase 1 is completed for K9, K10 and K11, each up to its quota, 30 visits or its supply.
  - Phase 2 is a shuffled order over every unvisited site, stopping at 150 visits or at a total of 30.
  - Each visit yields with probability λ_kind·f·(1 − h).

**Posterior mean yield per visit, and the expected contribution, at the plug-in point (f = 1, h = 0):**

| Kind | Mean λ | Expected clusters, phase 1 | Share of the phase-2 pool |
|---|---|---|---|
| range-relax | 0.095 | 4 (done) | 8 % |
| enum-add, K5 | 0.035 | 1 each (done) | 8 % each |
| accept-arm | 0.084 | 2 (done, exhausted) | 0 |
| K6, K7 | 0.015 | 0 (done) | 20 %, 19 % |
| K9 | 0.018 | 0.15 more | 0.3 % |
| K10 | 0.038 (prior) | 0.8 | 0 |
| K11 | 0.038 (prior) | 1.1 | 37 % |

- The phase-2 yield per visit is about 0.033, so 150 visits add about 5.
- The expected count at the end of phase 1 is 10.0, and the expected final count about 15.

## 3. Results

**Table 1: P(final ≥ 30)** [N; plug-in rows 40,000 draws, integrated rows 60,000 to 100,000 draws, MC standard error ≤ 0.0013]

| Setting | Plug-in Beta(0.763, 19.19) | Integrated, log-uniform | Integrated, Gelman |
|---|---|---|---|
| Base (f = 1, h = 0, even v2 split) | **0.010** | **0.053** | **0.133** |
| Dedupe f = 0.85 | 0.004 | 0.036 | 0.107 |
| Hang loss h = 0.1 | 0.004 | | |
| Both | 0.002 | | |
| All 499 v2 sites in range-relax | 0.018 | | |
| Only 100 v2 sites in range-relax | 0.009 | | |
| Prior P(λ_K11 > 0.15) | 0.027 | 0.078 | 0.175 |

At fixed points of a + b (the referee's independent implementation, mean profiled): 0.010 at 20, 0.033 at 10, 0.074 at 5 and 0.14 at 2.

**Table 2: what K11 would need** [N, 20,000 draws per row; plug-in prior for the other kinds, with K11's yield fixed]

| K11 yield per visit | 0.05 | 0.10 | 0.15 | 0.20 | 0.30 |
|---|---|---|---|---|---|
| P(≥ 30) | 0.000 | 0.008 | 0.091 | 0.336 | 0.863 |
| Plug-in prior P(K11's yield is above it) | | 0.085 | 0.027 | 0.008 | |

For comparison, the best kind observed so far, range-relax, yields 0.13 per visit (posterior mean 0.095). Table 2 is the prior-free part of the answer: whatever the prior, v3 reaches 30 only if K11 yields well above every kind seen except range-relax.

**Table 3: P(≥ 30) at the checkpoints** [N; plug-in 200,000 draws, integrated 100,000 draws]

| Checkpoint, observed count | Plug-in | Integrated, log-uniform | Integrated, Gelman |
|---|---|---|---|
| End of phase 1, total ≤ 12 | ≈ 0.001 | 0.0018 | 0.0023 |
| End of phase 1, total = 12 | ≈ 0.005 | 0.011 | 0.022 |
| End of phase 1, total = 13 | 0.02 | 0.037 | 0.079 |
| End of phase 1, total = 14 | 0.09 | 0.34 | 0.66 |
| K11 phase-1 clusters ≤ 2 (pooled) | 0.0003 | 0.0013 | 0.0007 |
| K11 phase-1 clusters = 6 (quota met) | 0.25 | 0.63 | 0.80 |

At the plug-in point the K11 row by single value is 0 → 0.000, 1 → 0.000, 2 → 0.0014, 3 → 0.007, 4 → 0.026, 5 → 0.074, 6 → 0.25. Single-cell values in the third decimal carry a Monte Carlo standard error of about 0.0005 to 0.0007.

**Reading.**
- The base model is the favourable case **with respect to f, h and the family cap only**: each of those can only lower counts. It is not favourable with respect to the prior (Table 1) or to K11's exchangeability (R7).
- **Proposed monitoring rule** (descriptive; it changes no registered rule). At the end of phase 1, report the total. If it is **12 or fewer**, the shortfall is near-certain under every prior tried (P ≲ 0.002), and #204's decision table can be applied with no further compute. K11's own count of 2 or fewer gives the same conclusion (P ≲ 0.0015).
- At 13 or 14 the call depends on the prior, and phase 2 should run. If K11 meets its quota of 6, the chance rises to about 0.25 to 0.8, and running phase 2 is clearly worth it.

**What could make this wrong.**
- (a) Visits are not exchangeable within K11. For example, the seeded order might sort by file in a way correlated with passing, though section 2 of the prereg shuffles after sorting.
- (b) The v2-kind split differs strongly from even. Table 1 brackets this at the plug-in point.
- (c) The relayed counts are passes, not distinct clusters (R3). Then the model above is optimistic.
- (d) K11 is not like the observed kinds (R7). Table 2 gives the answer for any fixed K11 yield.

## 4. Power at N < 30 (descriptive alternative only)

**The reference effect.** M05 Theorem 4 gives the necessary sample size n ≳ 2σ²·d(β ‖ 1 − α)/μ² for a one-sided test at level α with power 1 − β. This is exact for Gaussian scores and holds approximately for bounded scores via an exponential tilt, with an O(μ³) term that M05 itself calls not negligible at μ/σ ≈ 0.36. At α = 0.05 and β = 0.2, 2·d = 3.81, so n = 30 matches an effect μ/σ = 0.357.

**At smaller N, with the same effect:**
- The normal approximation gives power Φ(√N·0.357 − 1.645).
- The KL bound caps the power of any test, approximately, at the largest 1 − β with d(β ‖ 1 − α) ≤ N·0.357²/2.
- The smallest effect detectable at 80 % power is 2.486/√N by the normal approximation, and at least about √(3.81/N) by the KL bound. In bits, at M04's σ of 2 to 3 bits (judgement values, G until a pilot measures them), see the table in section 0.

**What it means.**
- At N = 15 to 20, a null result says little about effects below about 1.1 to 1.9 bits.
- A positive result at α = 0.05 keeps its level at any N.
- The theorist's #204 gives the matching picture for recall, G-KO's primary estimand. Power 0.71 at N = 30 for recall 0.6 against a bar of 0.4, and about 0.37 to 0.49 at N = 18 to 24. A *negative* stop (recall below 0.4 for every arm) stays reliable down to N ≈ 12.
- The two tables answer different estimands: a paired per-task cost difference here, binomial recall in #204. They agree that below 30, only large effects or the stop direction can be read.

No change to the preregistered N, α or stopping rule is proposed.

## 5. Corrections from my first draft

The first draft, sent to the PI as preliminary numbers and never merged, assumed a phase-2 cap of 150 *per kind* and used guessed supplies. It gave P(≥ 30) between 0.07 and 0.91. The PI pointed to the registered single phase-2 cap of 150 in total, and to the inventory counts. The preliminary numbers should not be cited.

## 6. Review

A fresh referee checked the second draft. It found no bug in the simulation and reproduced the walk model, the cap arithmetic (426; 210 visits left), the plug-in P(≥ 30) = 0.010, Table 3 within Monte Carlo noise, the EB fit and the power table. Its eight points and what changed:

1. **Error.** The headline was a plug-in empirical-Bayes figure and ignored hyperparameter uncertainty, which is the largest source of spread. **Fixed:** section 2 integrates over (a, b) under two hyperpriors; the headline is now 1 % to 13 %, central about 5 %, and overlaps #204.
2. **Overclaim.** "The base model is the favourable case" held only for f, h and the family cap. **Fixed:** restricted, and R7 (K11 exchangeable with the observed kinds) added.
3. **Missing hypothesis.** The counts-as-clusters reading was presented as a fact. **Fixed:** R3 is an assumption, and the #204 comparison calls it a different reading.
4. **MC noise.** Third decimals in Table 3 were unstable, and the K11 ≤ 2 claim held only pooled. **Fixed:** standard errors stated, values rounded, the rule worded as pooled.
5. **Checkpoints may coincide.** **Fixed:** said so; the end-of-phase-1 total is the preferred reading.
6. **KL column label.** **Fixed:** "approximate upper bound (M05 Thm 4, to O(μ³))".
7. **σ provenance and estimand.** **Fixed:** σ marked as judgement values; G-KO's N = 30 attributed to v2's stopping rule and recall named as the primary estimand.
8. **0.033 vs 0.041 compared unlike rates.** **Fixed:** compared on a cluster basis (0.035 vs 0.033); the difference is in the spread, not the mean.

## References

- `research/falsification/gko/PREREG_GKO_V3.md` (sections 2 and 3);
- `INVENTORY_V3.md`;
- `research/theory/GKO_FALLBACK_OPTIONS.md` (#204);
- M04 and M05 Theorem 4 of this lane;
- beta-binomial hierarchical models, and the (a + b)^(−5/2) hyperprior (Gelman et al., *Bayesian Data Analysis*, ch. 5).
