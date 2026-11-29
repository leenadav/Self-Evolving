# Joint-table store against the factorised store: results, as pre-registered: **SUPPORTED**

Prereg `PREREG_JVF.md` rev 1 and `jvf.py` were hashed (`PREREG_JVF.sha256`) and committed in `1ff5954` at 22:00 UTC, before `learn` and `eval` ran. The hashes still verify. LLM off, zero spend, public generator, no key, sealed table or `*.hidden` read. Learning: 800 true-fix components of E1, seed 11. Evaluation: #229's 100 tasks of seed 13.

| Condition | FACT gain | JOINT gain [one-sided 95 % bounds] | Δ = JOINT − FACT [one-sided 95 % bounds] |
|---|---|---|---|
| E3 (all recipe tables fresh) | +0.431 | **−0.449** [LB −0.906, UB +0.007] | **−0.880** [LB −1.157, UB −0.612] |
| E1 (same tables) | +2.266 | +2.713 [LB 2.255, UB 3.164] | **+0.447** [LB 0.243, UB 0.650] |

Bits of log2 rank of the true fix per task; positive means cheaper than COLD.

**All three SUPPORTED conditions hold:** the E3 upper bound of Δ is below 0, the mean JOINT gain on E3 is at most 0, and the E1 lower bound of Δ is above 0.

## Reading
- With the same 800 fixes, the joint recipe table buys 0.45 bits on E1 and costs 0.88 bits on E3, against the factorised store. On E3 it is worse than COLD (−0.45 bits), while the factorised store still gains (+0.43).
- The infinite-data references in M11 were +2.90 / −0.59 for JOINT and 2.38 / +0.41 for FACT. At 800 fixes both arms are already near those limits.
- So the robustness of the #229 K-prior under a table shift comes from its coarse representation. A richer store is better in distribution and harmful out of it.
- This is why E-CUM §10 needs a layer ablation and an applicability test for a K-typed arm.
- It says nothing about T, where no table is planted.

## Deviations
None. One wording point: the prereg's "81 to 93 %" for agreement between the true fix and the accepted fix should read 90.5 to 93 % of task-arm pairs (M11 section 1). The design and the decision were not affected.

## Files
`results/learn.json` (800 components) and `results/eval.json` (per task ranks and summaries); sha256 in `RESULTS_JVF.sha256`.
