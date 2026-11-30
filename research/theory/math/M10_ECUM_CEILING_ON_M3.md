# M10. A computable ceiling for E-CUM on the M3 generator, and a prediction that its cheapest arm passes trivially

Mathematical research lane (Opus), 2026-11-29. Own initiative, under Lee's standing directive of 20:41 UTC. Public development tables only (`generate.condition_tables`, part D). No sealed table, salt or key was read. Labels as in `README.md`.

## 0. Finding

1. **The M3 generator plants each gap as the inverse of a repair recipe drawn from a public-form table P_k, and `space()` enumerates exactly the admissible recipes.** So every M3 task is in-space by construction. The knowledge a store can carry at the recipe layer is the table itself, and its value has a closed-form ceiling. [T]
   - The ceiling is **KL(P ‖ q₀) per task**, where q₀ is the proposer's cold prior over recipes (`initial_weights`: add-literal ×4, v-next ×2).
   - On the development tables it is **2.33 bits per task under E1**, 2.39 (E2), 2.30 (E3), 2.15 (E4) and 2.71 (E5). [N]
   - That is up to a factor 2^2.33 ≈ 5 off the recipe part of the search cost, all of it learning a regularity we planted.
2. **A K-prior store (Dirichlet counts, the plan's cheapest arm) reaches most of the ceiling after very few accepted fixes.** [N, 300 replications × 50 fresh tasks per row]

   | Accepted fixes in the store | 10 | 20 | 40 | 80 | 160 |
   |---|---|---|---|---|---|
   | Gain over cold, bits per task (pure store) | 0.94 | 1.29 | 1.67 | 1.87 | 1.97 |
   | Same, mixture with the cold prior, w = 0.5 | 0.80 | 1.12 | 1.40 | 1.61 | 1.72 |
   | Recipe-layer cost ratio, 2^(−gain), pure | 0.52 | 0.41 | 0.31 | 0.27 | 0.26 |

   - Model: the Dirichlet posterior mean with the cold prior as base measure, concentration 2.
   - **Prediction [P]:** on M3, K-prior clears H-CUM's "0.7 of fresh" line on the recipe layer after about 10 accepted fixes, which is roughly one cycle of 32 tasks at an acceptance rate of 0.3.
   - So a positive E-CUM on M3 is predicted in advance by table learning alone, and it says little about the evolution mechanism. This is consistent with plan v2's own caution that M3 regularities are planted, and it quantifies that caution.
3. **The same store hurts under a table shift. The generator already contains the probes.** An E1-learned store used on the other conditions:

   | Target condition | What changes | Gain, pure store | Gain, w = 0.5 mixture |
   |---|---|---|---|
   | E2 | fresh tables for keys 5 to 8 | +1.37 | +1.24 |
   | E3 | fresh tables for all keys | **−1.76** (cost × 3.4) | −0.32 |
   | E4 | key swap | −0.39 | +0.10 |

   The mixture caps the harm at log₂(1/w) = 1 bit, as M07 Prop 4 says; the measured harm is 0.32. Without the mixture, E3 trips plan v2's harm stop of 1.3 at once. [N]

## 0b. Correction (same day): code length is not rank cost

The figures in item 3 of section 0 are **code-length** figures: the log-probability of the true recipe. On the recipe layer the search *rank* is bounded by the number of admissible recipes (about 24), so rank harm is much smaller than code-length harm.

A direct simulation used ranks over the admissible recipes, a Dirichlet store, and a dedup interleave whose first slot is taken from the store order (store-first), at w = ½. It ran 150 replications × 40 tasks on the public E1 and E3 tables.

| Store built from | Used on | Fixes in store | Pure store order | Interleave, store-first | Interleave, cold-first |
|---|---|---|---|---|---|
| E1 | E1 | 10 | −0.86 | −0.83 | −0.69 |
| E1 | E1 | 40 | −1.57 | −1.50 | −1.20 |
| E1 | E3 | 10 | +0.19 | +0.14 | +0.08 |
| E1 | E3 | 40 | +0.21 | +0.21 | +0.12 |

The cells are the mean D in bits of rank cost.

- The largest pointwise D observed was 1.00 bit, which is the interleave bound.
- **The rank harm of an E1 store used on E3 is +0.1 to +0.3 bits, not 1.76.** At a 64-task pilot (se about 0.27 bits) it cannot be told apart from 0. The E1 → E3 contrast is therefore weak on the recipe layer, and should be read descriptively. It must not be used as a selection rule.
- Within one condition the rank gains track the code-length gains closely: −0.86 against 0.94 at 10 fixes. Item 2 of section 0 stands.
- On the keys retained by Amendment 1 of PREREG_M1_SYNTH (3, 4, 5, 7 and 8), the E1 ceiling is 2.34 bits. The code-length loss of a pure E1 store on E3 is 1.12 bits.

## 1. Consequences for the plan

- **Report E-CUM on M3 as knowledge efficiency η = measured gain / ceiling, per layer.** The recipe-layer ceiling is computable before any run (section 0). A gain above it means a leak; a gain far below it means the store is not even learning the planted table. That is a calibrated readout instead of a pass or fail.
- **(Corrected in section 0b: on the recipe layer, the E1 → E3 rank harm is only +0.1 to +0.3 bits, too small for a 64-task pilot to resolve. Read it descriptively.)** The informative M3 contrasts are E1 → E3 and E1 → E4, not cold against store within one condition.
  - Within-condition gain is guaranteed by construction.
  - The mechanism question is whether the store's applicability conditions detect the shift and stand down.
  - The prediction for a store with no applicability model is −1.76 bits pure, or −0.32 with the mixture. A K-typed store with working applicability should come in at ≥ −0.1 bits.
- **The real test stays on sources no builder designed** (T, G-HIST). This is now a quantitative reason rather than a judgement: on M3 the store's best case is known.
- **Out-of-space work (E-L3, R4) cannot use M3 at all.** Its tasks are in-space by construction. This is not a flaw of M3; it means E-L3 needs the isolated generator's out-of-space marks.

## 2. Assumptions and limits

- The tables are the public development tables. The sealed tables are drawn by the same procedure, so the ceilings should be similar, but they are not these numbers. The falsifier can compute the sealed ceiling privately, and only the number need be published.
- "Gain in recipe log-probability" equals the reduction in log₂ rank only if the search orders candidates by recipe probability, with site and offset factored. The real proposer mixes tags, so the cost effect is an approximation, measured in the E-CUM pilot.
- Site and offset knowledge is not in the tables. Any store gain beyond the recipe ceiling must come from those layers and must be attributed to them separately (agenda R2).

## 3. Prior art

- Sequential prediction with Dirichlet and KT estimators, and their redundancy of about ((m − 1)/2)·log n bits (Krichevsky and Trofimov 1981; Cover and Thomas ch. 13, mem).
- The mixture cap on harm is M07 Prop 4.

Novelty is not claimed. The contribution is the computed ceiling and the prediction for this plan.
