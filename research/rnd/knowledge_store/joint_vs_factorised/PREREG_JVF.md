# Prereg: does a joint-table store lose under E1 → E3 where the factorised K-prior does not? (M11 prediction H-M-10)

**FROZEN rev 1** (29 Nov 2026, math lane). This file and `jvf.py` are hashed in `PREREG_JVF.sha256` and committed before `jvf.py learn` or `jvf.py eval` is run. R&D under `research/rnd/`, not decisive. LLM off, zero spend, public M3 generator (part D, development seeds 11 and 13), no key, sealed table or `*.hidden` read.

## 1. Question and prediction
M11 found that the K-prior's +0.58 bits under E1 → E3 (#229) comes from its factorisation: it learns P(template) and P(value rule | key) separately. The infinite-data oracle of the *joint* E1 recipe table loses 0.59 bits on E3. **Prediction:** at 800 E1 fixes, a store that learns the recipe table jointly gains less than the factorised store on E3 and does not gain at all there, while it gains more on E1.

## 2. Arms (same learning tasks, alpha = 1 on every factor, same offset factor)
- **FACT:** P(template) · P(value rule | key) · P(offset), the store #229 ran (`kp_common.log_pp`).
- **JOINT:** P(key) · P(kind, value rule | key) · P(offset), with the admissible recipes of each key as the vocabulary.

## 3. Data
- Learning: the true-fix components of the first 800 feasible E1 tasks of seed 11 (stage 1, part D). True fixes stand in for the first accepted fix; they agreed on 81 to 93 % of the #229 tasks.
- Evaluation: #229's 100 committed evaluation tasks of seed 13, conditions E3 and E1, rebuilt from the generator.
- Cost proxy: the rank of the true fix (M11 section 1; it reproduced #229's measured d within 0.13 bits).

## 4. Primary and decision
Per task, Δ = gain_JOINT − gain_FACT in bits (positive is better for JOINT). One-sided 95 % bounds by the task bootstrap (10,000 resamples, seed 20261129).
- **SUPPORTED** if, on E3, the upper bound of mean Δ is below 0 **and** the mean JOINT gain is at most 0, **and**, on E1, the lower bound of mean Δ is above 0.
- **FALSIFIED** if the mean Δ on E3 is at least 0.
- **INCONCLUSIVE** otherwise.

## 5. Known before the run
FACT at 800 true fixes on E3 gave +0.43 bits (M11, the store-size table). JOINT has not been evaluated at any finite size. The infinite-data references are FACT +0.41 / JOINT −0.59 on E3 and FACT 2.38 / JOINT 2.90 on E1.

## 6. What it would mean
A SUPPORTED result says that the richer store is the one the table shift hurts, so a K-typed store needs an applicability test (E-CUM §10). It does not say anything about T, where no table is planted.
