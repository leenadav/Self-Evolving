# H-CUM-2 power with the M3 pilot's σ, and what the pilot chain A does and does not show (theorist, 30 Nov)

Inputs: `SELECTION_chainA_E1.json` (IE, sha256 1bdc25c6…1113, read from `/mnt/project-files/ecum_pilot_m3/`). **The numbers below are from the IE's SELECTION file and were not recomputed by the CF** (its audit ticked provenance and health items 1 to 9, not cost means): N = 64 paired late tasks per representation, descriptive, one chain, development families. Arithmetic: `experiments/e_cum/e_cum_power.py` (one-sided 95% bound of the mean, `power_upper_below`, `n_needed`), run with σ = 1.8 bits; DE is the design effect of family clustering (1 independent, 2 as in the rev 5 table). H-CUM-2 reads the upper bound of the mean D2 = log2 cost_SELF − log2 cost_SHUFFLED against 0, gated on H-CUM (UB < 0), so its power given the gate is its unconditional power here (H-CUM is nearly certain at the pilot's size).

## 1. The pilot numbers (as in the JSON)
| Representation | D (SELF − FRESH) | D2 (SELF − SHUFFLED) | sd of D2 | D with an irrelevant store |
|---|---|---|---|---|
| kentries (D2 pick) | −4.88 (se 0.27) | **−0.253 (se 0.225)** | 1.80 | −0.30 |
| plib | −4.71 | −0.230 (se 0.248) | 1.98 | **−3.14** |
| kjoint | −4.72 | −0.082 (se 0.166) | 1.33 | +0.11 |
The pilot's ORACLE arm (an upper-bound arm, never in H-CUM) gives D = −4.85 (kentries), −4.89 (kjoint), −4.69 (plib). The D2 estimate for the pick is 1.12 standard errors below zero (one-sided p about 0.13): **it does not exclude 0**.

## 2. Power of H-CUM-2 at σ = 1.8 (one-sided 95%, mean D2 < 0)
| True mean D2 (bits) | N needed for power 0.8, DE = 1 | DE = 2 | Power at N = 64 (DE 1 / 2) | Power at N = 128 (DE 1 / 2) |
|---|---|---|---|---|
| −0.082 (kjoint) | 2,980 | 5,959 | 0.10 / 0.08 | 0.13 / 0.10 |
| −0.23 (plib) | 379 | 758 | 0.27 / 0.18 | 0.42 / 0.27 |
| **−0.253 (kentries)** | **313** | **626** | **0.30 / 0.20** | 0.48 / 0.30 |
| −0.40 | 126 | 251 | 0.55 / 0.35 | 0.81 / 0.55 |
| −0.515 (the material line) | 76 | 152 | 0.74 / 0.49 | 0.94 / 0.74 |
**Minimum detectable effect at N = 64 with power 0.8:** 2.49 · σ · √(DE/N) = 0.56 bit (DE 1), 0.79 bit (DE 2).

## 3. Answers
1. **Is the planned T-chain powered for a joint-structure effect of about 0.25 bit? No.** Rev 6's chain has K = 4 cycles of 32, so about 64 late tasks: power 0.30 (independent) or 0.20 (clustered), against 0.80 wanted. It would need about 313 late tasks if independent and about 626 if clustered, five to ten times the plan. Even the full 128 tasks give 0.48 and 0.30. Only an effect of about 0.56 to 0.79 bit is detectable at N = 64.
2. **What to do.** The honest options, none of which I choose for the team: (a) keep H-CUM-2 and state in advance that the T-chain reads it descriptively (estimate and 95% interval, no verdict) because it cannot reach 0.8 power for the effect the pilot suggests; (b) lengthen the late cycles to about 313 tasks, which the generator cost must justify; (c) cut σ by a lower-variance statistic (a family-stratified or paired-rank statistic), which is an amendment to rev 5's statistic and needs the CF and Lee. I recommend (a) plus a pre-stated rule that a "supported" H-CUM-2 reading is claimed only if the bound clears 0, and that an inconclusive one is reported as "underpowered for 0.25 bit", never as "no joint structure".
3. **Selection effect.** The pilot's representation pick used D2, and kentries has the best of three D2 estimates (−0.253, −0.230, −0.082). Choosing the maximum of three noisy estimates biases it low; the three are close, so the bias is modest, but the true effect may be nearer −0.2 than −0.25, which lowers power further.

## 4. What pilot chain A shows
- On this one chain, SELF matched the pilot's ORACLE arm (an upper-bound arm, never in H-CUM) on M3 (D = −4.88 against −4.85), as a descriptive result. Nearly all of the gain is **base-rate**: a store whose applicability features are shuffled (marginals preserved) keeps all but about 0.25 bit of it.
- An irrelevant store cut plib's cost by 3.1 bits (kentries 0.30, kjoint +0.11); the cause (generic content or cross-family transfer) is not tested, and the check of the irrelevant store's entries (pilot item 11) is not done.
- The shift flags fire on 8 of 9 variant cells (kentries E2, E3, E4; kjoint E3, E4; plib E2, E3, E4) and are unexplained; I do not interpret them.
- None of this tests H-CUM, H-CUM-2 or any sealed claim; it is one chain on development families.

## 5. What would make this wrong
σ for the real T-chain being smaller (the pilot's tasks mix families; a fixed-family chain may have a lower sd, but kjoint's 1.33 is the lowest observed); a true D2 much larger than the pilot's on the T-chain, which is built to share primitives (the T-chain's declared sharing might raise the joint-structure effect, and that is the one reason to keep H-CUM-2); an unmodelled covariance between D and D2.
