# Results: SHUFFLED placebo decomposition (independently agent-authored, not human-authored)

Prereg: `PREREG_PLACEBO_DECOMP.md` (written before the run). Code: `decomp.py` (sha256 in `results/decomp.json` header is the interleave pin, 6a0f711c; the first run at 70447cb0 gave identical numbers). Public M3 dev tasks only, seeds 5, 11, 17, conditions E1 to E4, cycles 2 to 4, 360 test tasks. Gain = log2(COLD rank / arm cost), uncharged, positive = cheaper than COLD. Bootstrap 95% CI over tasks (10000, seed 20261129).

## Headline (all 360 tasks)

| Arm | Mean gain (bits) | 95% CI |
|---|---|---|
| SELF | 1.315 | [1.096, 1.545] |
| SHUFFLED (mean of 20 shuffle seeds) | 0.455 | [0.309, 0.612] |
| INDEP (marginals only, the shuffle's expectation) | 0.623 | [0.439, 0.820] |
| IRRELEVANT (E5 chain, same size) | 0.052 | [0.016, 0.090] |
| EMPTY | 0 | exactly COLD |

- **Marginal part** = gain(INDEP) = 0.62 bits, 47% of SELF's gain. **Joint part** = SELF - INDEP = 0.69 bits [0.55, 0.84], 53%.
- SELF - SHUFFLED = 0.86 bits [0.70, 1.02]. SHUFFLED keeps 35% of SELF's gain.
- Pre-stated reading rules: gain(SHUFFLED) lower bound 0.31 > 0.1, so **SHUFFLED is not a neutral control**; gain(INDEP) lower bound 0.44 > 0, so **SELF - SHUFFLED understates what SELF learned** (it prices only the joint part, plus the shuffle's own noise cost).
- The production shuffle is a noisy version of INDEP: SHUFFLED - INDEP = -0.17 bits [-0.24, -0.10] (a random key permutation realises only part of the marginal signal); its spread over shuffle seeds is 0.76 bits per task, so a single shuffle seed is a very noisy placebo for any one task.
- The same ordering holds in every seed and condition: SELF - SHUFFLED is +0.62 to +0.99 by seed and +0.57 to +1.29 by condition; the marginal share of SELF's gain runs from 0.30 (E3) to 0.70 (E4).

## Per factor (the production score is template x vrule|key x off)

| Factor kept alone | SELF | INDEP |
|---|---|---|
| template (key x kind) | 0.370 [0.228, 0.513] | 0.290 [0.140, 0.451] |
| vrule given key | 0.455 [0.314, 0.606] | 0.098 [-0.000, 0.202] |
| off | 0.052 [0.016, 0.090] | n/a |

- The template factor is mostly marginal (key and kind frequencies). The vrule-given-key factor is mostly joint: the key-to-vrule link is where SELF beats the marginals.
- **The offset factor carries no information in M3 spaces**: every task has one offset value, so the factor is constant across candidates. Its 0.052 equals IRRELEVANT's gain to four decimals. That 0.05 is a **non-empty-store artifact**: any non-empty store switches on the add-one smoothing with the task's own per-key vocabulary sizes, which reorders candidates by vocabulary size without learning anything. FRESH (empty store) never gets it, so about 0.05 bits of SELF - FRESH, SHUFFLED - FRESH and IRRELEVANT - FRESH is free and carries no knowledge.

## Defect found on the way (reported to the IE)

In production `interleave.scores`, an empty template-count table (`n_all == 0`) returns the COLD order for the whole store. So a store that holds vrule or offset counts but no template counts is treated as empty. This cannot occur from `k_builder` (its counts always cover every entry), but any store built outside it, or any ablation, must keep a template total. My first run had vrule-only and offset-only ablations reading exactly 0 because of it; the table above is the corrected run (`keep()` keeps a flat dummy-template total).

## Limits

- Proxy chain: the true fix stands for the accepted candidate, cycles are generator stages, conditions E1 to E4 are drawn from related tables. This is a transfer-friendly setting, so SELF's absolute gain is probably an upper range; ratios and the marginal/joint split are the useful part. The IE's demo chain (T, 6 chains) is a separate and harsher sample: 7 of 24 tasks informative, SELF about equal to SHUFFLED there. That is consistent with a store that has mostly marginal content, but 7 informative tasks cannot separate the parts.
- Uncharged query cost only. The earlier +0.24 figure (guard audit, one chain trained on E1 and tested on E2 to E5) differs from 0.455 here because the training sets and the test conditions differ; the sign and the size order agree.
- SELF learned from true fixes only, so SELF's own noise (accepting a wrong-but-passing candidate) is not modelled.
