# M11. What the measured K-prior transfer (#229) and the learned site prior (#234) actually show

Mathematical research lane (Opus), 2026-11-29, at the PI's request. Public development data only: the committed rows of #229 (`research/rnd/knowledge_store/kprior/results/rows*.json`), its store, the public generator tables, and the committed results of #234. No sealed table, salt, key or `*.hidden` directory was read. Zero LLM spend. Labels as in `README.md`. Scripts: `scripts/m11/oracle.py` (the ceilings), `abl.py` (the layer ablation and interleave) and `inf.py` (the infinite-data stores).

## 0. Answer first

**Part A, the K-prior (#229).**

1. **M10's shift predictions were wrong because M10 modelled one layer of a three-layer store.** The store is P(template) · P(value rule | key) · P(offset). On E3 the offset layer and the key marginal do not shift; only the recipe layer does. A factor ablation on the committed E3 rows decomposes the measured +0.58 bits as follows. [N, 100 tasks, rank of the true fix as the proxy; it reproduces the measured d within 0.13 bits in every condition]

   | Layers used from the E1 store | E1 | E2 | E3 | E4 |
   |---|---|---|---|---|
   | All (the K-prior as run) | +1.98 | +1.66 | +0.52 | +0.39 |
   | Measured d(COLD, KPRIOR), check calls | +2.105 | +1.764 | +0.580 | +0.514 |
   | Offset only | +0.25 | +0.35 | +0.29 | +0.27 |
   | Key marginal only | +0.18 | +0.11 | +0.20 | +0.30 |
   | Key + offset (the invariant layers) | +0.41 | +0.46 | **+0.48** | **+0.57** |
   | Recipe layers only (kind given key, value rule) | +1.45 | +1.02 | **−0.15** | **−0.20** |

   Bits per task, positive = cheaper than COLD, se 0.05 to 0.33. **The E3 and E4 gains are entirely the invariant layers. The shifted recipe layer is net zero to slightly harmful.** The PI's post-hoc reading in RESULTS_KPRIOR is confirmed.

2. **The robustness belongs to the factorisation, not to small-sample smoothing.** Grown on more E1 tasks, the store's E3 gain stays flat: +0.34 (200 true fixes), +0.43 (800), +0.41 (the store's infinite-data limit). A store of the *joint* recipe table (kind and value rule together, which is what M10 modelled) would lose on E3 at infinite data: **−0.59 bits** (recipe joint alone −1.11).
   - The price is on E1: the factorised store's limit is 2.38 bits, against 2.90 for the joint table layers.
   - **So the coarse store gives up about 0.5 bits in-distribution and gains about 1.0 bit of shift robustness.** The richer, K-typed store that plan v2 wants is exactly the one that the shift test will hurt. [N, T]
3. **Ruling 1 (stand-down rule): replace "stands down under shift" by "no harm under shift", tested per layer.**
   - E3 is not a "nothing transfers" condition. It changes one layer of three, and the generator has no condition that changes all of them: E5 changes the keys, but offsets stay invariant.
   - The rule I recommend:
     - **(a) Harm.** Under each shift condition, the interleaved store's one-sided upper bound of harm relative to COLD is below 1 bit (the interleave bound, M07 Prop 4). It is supported when the point estimate is ≥ −0.1.
     - **(b) Attribution.** A layer ablation is reported for every shift condition. A shifted layer whose ablated gain is significantly negative is flagged. That is the applicability test that matters: does the store use a layer that no longer applies?
   - The "stand-down" reading, a store that measurably declines to use the shifted layer, needs an applicability model. The K-prior has none and should not be expected to pass it.
4. **Ruling 2 (η and the leak rule): η > 1 on the recipe-only ceiling is possible without a leak, and was nearly reached.**
   - In rank units the recipe-only ceiling on E1 is 1.90 bits, and the K-prior measured 2.105. **The ratio, 1.11, is already above 1 with no leak.** The gain comes from the offset and key layers.
   - The A1 code-length ratio of 0.94 would cross 1 with more fixes, for the same reason.
   - **The leak rule must use the all-table-layer ceiling.** Computed before any run from the public tables and the offset law (96 % offset 0), it is **2.90 (E1), 2.81 (E2), 2.85 (E3) and 2.89 (E4) bits** per task, in rank units on these tasks. Against it, the K-prior's η is 0.73 on E1, and 0.82 against its own factorised limit (2.38).
   - **The site layer has no table ceiling.** A store with a site factor can legitimately exceed 2.90. Its excess must be attributed to the site layer by ablation before it is read as a leak.
   - So the rule fires on a **layer**: η_layer > 1 + 2 se, where η_layer is the ablated gain of that layer over that layer's own ceiling.
5. **Ruling 3 (mixture): confirmed. A sampled mixture bounds nothing in rank. The guard must be the deterministic interleave with COLD's order.**
   - #229's MIXTURE sampled from w·P_K + (1 − w)·uniform, so its order is close to random. It lost 0.475 bits on E3, as Thm 9b allows.
   - The store-first interleave with COLD's order, on the same rows:

     | | E1 | E2 | E3 | E4 |
     |---|---|---|---|---|
     | Gain | +1.59 | +1.42 | +0.25 | +0.62 |
     | Worst task | −1.00 | −1.00 | −1.00 | −1.00 |

     The worst task sits at the 1-bit bound in every condition. Its price on E1 is 0.4 bits of the store's gain.
6. **The E1 "inconsistent" line was a comparison at the wrong store size.** M10 predicted 1.97 bits at 160 fixes and about 2.2 at 1,000, against a measured 2.105 at 200. M10 is consistent on E1 and wrong on E3 and E4, for the reason in item 1.

**Part B, the learned site prior (#234), the PI's two questions.**

7. **(1) Yes, in large part the learned prior re-encodes the generator's injection law.** [T, G; a test is proposed in section 3]
   - "mass" is the number of distinct traffic values at a site. "ord" counts the site's cells that `ordinary.jsonl` reaches, and that file is labelled as traffic the engine handles correctly.
   - In the discovery mixture, traffic = (1 − β)·D + β·G, where G is drawn from the gap's own region. Ordinary inputs come from D, filtered to agree.
   - So a site that traffic reaches with many values while the ordinary sample never reaches it is a site in supp(G) \ supp(D). That is the mixture's planted component, found by a two-sample difference, with no label of the test task.
   - The weights say so: mass +0.89, ord0 +0.86, ord −0.57.
   - On a real engine, gaps usually lie inside D's support, and a known-correct sample is rarely available. Neither feature then carries this signal.
   - **This is also a V11 item.** The learned order is label-free on the test task, and it puts the gap site first on 13 of 84 tasks (15 %) against about 3.5 % for random (the mean of 1/H). That is a no-reference localiser well above random, which is what V11 exists to catch. I recommend the falsifier score LEARNED's top-k against V11's floor before ACQ-1's end-to-end test is read.
8. **(2) On this generator, the binding term is not ρ but π: the probability that the first input queried at the gap site is a gap input.**
   - A site-level policy that queries one input per site misses the gap when its first value at the gap site is ordinary. Then
     - E[calls]_active ≤ ρ·(H + 1)/2 + H·(1 − π)/π;
     - E[calls]_passive = 1/β.
     - The break-even is **ρ\* = 2·(1/β − H·(1 − π)/π)/(H + 1)**. [T, an upper bound: later sweeps cost at most H each]
   - The ACQ-1 measurement (A-rand median 47 calls, H about 37, 1/β about 42) implies π ≈ 0.57. At that π, ρ\* ≈ 0.74. The measured ρ = 0.525 then predicts about 38 calls against 42: **a marginal win of about 0.15 bits, not the factor of 2 that ρ alone suggests.**
   - The leverage is a value prior inside the site. At π = 0.9, the same ρ gives about 14 calls.
   - **On T,** ρ\* ≥ 1 whenever 1/β ≫ H/π. At β ≤ 10⁻³ and H ≤ 300, any order beats passive. There the question is not ρ but whether the traffic pool holds a test input for the gap at all (Q-pool against Q-craft, M09).

   | β | H | π = 1 | π = 0.5 |
   |---|---|---|---|
   | 0.024 | 37 | ≥ 1 | 0.25 |
   | 0.024 | 100 | 0.83 | none |
   | 10⁻² | 300 | 0.66 | none |
   | 10⁻³ | ≤ 300 | ≥ 1 | ≥ 1 |

   The cells give ρ\*, the largest site-rank ratio at which active still wins in expectation. "None" means active cannot win at that π.
9. **The end-to-end test, ready for a prereg:** section 3.

## 1. Part A details

**Proxy.** The cost is the rank of the true fix in each order. It equals the measured check calls on 181 of 200 task-arm pairs on E1 and 186 of 200 on E3 (COLD and KPRIOR); on the others an equivalent fix was accepted first. The proxy reproduces d(COLD, KPRIOR) at 1.98, 1.66, 0.52 and 0.39, against measured 2.105, 1.764, 0.580 and 0.514.

**Ceiling oracles (computable before any run).** Candidates are ordered by log PI(key) + log P_cond(kind, value rule | key) + log P(offset), with ties in COLD's order. Ordering by decreasing true probability minimises E f(rank) for every increasing f, among orders that see only these layers. So it is the per-layer rank ceiling with the site layer left cold.

| Oracle ordering | E1 | E2 | E3 | E4 |
|---|---|---|---|---|
| All table layers, own tables | 2.90 | 2.81 | 2.85 | 2.89 |
| Recipe only, own tables | 1.90 | 1.85 | 2.26 | 2.23 |
| Key + offset | 0.11 | 0.38 | 0.46 | 0.51 |
| Joint E1 tables used on this condition (infinite-data joint store) | 2.90 | 2.25 | **−0.59** | 0.46 |
| Factorised E1 store, infinite data | 2.38 | n/a | +0.41 | +0.12 |
| Factorised store of the condition's own tables, infinite data | 2.38 | n/a | 2.72 | 2.69 |

**Store size** (E3, true-fix components of E1 learning tasks, seed 11, prefixes):

| Store | 200 (as run, accepted fixes) | 200 (true fixes) | 800 | infinite |
|---|---|---|---|---|
| Pure gain on E3 | +0.52 | +0.34 | +0.43 | +0.41 |
| Interleave gain | +0.25 | +0.10 | +0.19 | +0.14 |

**Why the factorisation transfers.** P(template) · P(value rule | key) keeps only the two marginals of each key's recipe table. E3 redraws the joint tables. The marginals of a fresh draw are closer to the old marginals than the joint is to the old joint, because each marginal averages over the other coordinate. This is the usual bias-variance trade between model classes, applied to shift: a coarser class is less wrong out of distribution. The quantitative trade on M3 is −0.52 bits on E1 for +1.00 bit on E3.

## 2. Consequences for the plan

- **E-CUM's shift readout must be per layer.** A store-level "no harm" can hide a harmful layer behind an invariant one, as on E3, where −0.15 sits behind +0.48. The layer ablation is cheap: no gate calls, only re-ranking with the rows already recorded.
- **The K-typed store (plan v2) needs the applicability test more than the K-prior did.** At infinite data a joint-table store loses 0.59 bits on E3, against +0.41 for the factorised one. Predict, before it runs: a K-typed store without an applicability model will be net harmful on E3 at ≥ 800 fixes. With the interleave it is bounded at 1 bit.
- **The leak rule fires per layer, against the all-table-layer ceiling.** The site layer is reported as a separate excess, never as a leak.
- **The MIXTURE arm should be replaced** by the store-first deterministic interleave with COLD's order.

## 3. Part B: the end-to-end calls test (proposal; thresholds [G])

- **Seeds.** Fresh development seeds, neither 11 (ACQ-1) nor 12 to 14 (Q-M-27), for example 15 to 17. Use the same 30-task grid per seed, 90 tasks, at least 30 families.
- **Arms at equal oracle budget k ∈ {1, 2, 4, 8, 16, 32, 64, 128}:**
  - P, frozen A0 R-label;
  - A-learned, with the frozen `weights.json` site order and the ACQ-1 planner's value order and depth layers;
  - A-nid, node-id order (the placebo for the learned weights);
  - A-rand.
- **Primary.** Calls to the first disagreeing label, censored at 128. Use a paired log₂(calls_P / calls_A-learned) and a one-sided sign test.
- **Secondary.** P(first disagreement within k = 8), A-learned against P, by exact McNemar.
- **Predictions, frozen before the bundles exist:**
  - ρ̂ and π̂ are measured on training seeds 5 to 7 with labels.
  - Predicted mean calls: A-learned ≤ ρ̂·(H + 1)/2 + H·(1 − π̂)/π̂, per task; P = 1/β.
  - At ρ̂ = 0.525 and π̂ ≈ 0.57, the expected gain is about 0.15 bits. **That is below what 90 tasks can detect (se about 0.2 bits). So the honest preregistered prediction is "no detectable end-to-end gain from the site prior alone".**
  - A detectable gain needs π̂ ≥ 0.8. Fit a value-level prior on the same seeds, and register its π̂ before the test.
- **Decision.**
  - Supported: sign p < 0.05 and the McNemar difference at k = 8 is positive.
  - Falsified: A-learned ≤ P at k = 8.
  - Calibration: the observed mean calls of A-learned fall inside the predicted band [ρ̂·(H + 1)/2, the bound above]. That checks the theory, not the arm.
- **V11 line.** Score A-learned's label-free top-1 and top-10 site hits against the V11 floor. If it exceeds the floor, the generator leaks through the traffic-minus-ordinary difference, and ACQ-1's end-to-end result is void on this build.
- **The signature test for item 7.** Refit on seeds 5 to 7 without mass, ord and ord0, and score on 12 to 14.
  - The prediction is a ratio of 0.71 to 0.79, the prereg's code-only ablation.
  - Then build a control in which the gap region overlaps D's support at the site, so that ordinary traffic reaches the gap site at other values. Predict the full model's ratio rises toward the code-only figure.
  - Both use public development seeds only.

## 4. Assumptions and limits

- The rank proxy ignores equivalent fixes. It moves d by at most 0.13 bits here.
- The ceilings are computed on these 100 evaluation tasks. Their se is 0.24 to 0.29 bits.
- The offset law of 96 % at offset 0 is read from the 200 learning accepts. All 400 evaluation true fixes are at offset 0, so the true law may be more concentrated. The oracle would then gain slightly more.
- Part B's π is inferred from medians of one ACQ-1 run (30 tasks), so it is a rough figure. Measure it directly before freezing section 3.
- Prior art (status "mem"): optimal ordering under a known distribution (the guessing literature: Massey 1994; Arikan 1996); robustness of coarser model classes under covariate and label shift (Quiñonero-Candela et al. 2009, survey); two-sample detection of a mixture component (the PU-learning literature, Elkan and Noto 2008). Novelty is not claimed. The contribution is the decomposition and the rulings for this plan.
