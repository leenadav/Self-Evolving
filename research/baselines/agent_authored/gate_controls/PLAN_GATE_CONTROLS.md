# Plan: no-LLM controls for the pre-freeze gate's SELF - SHUFFLED gap (independently agent-authored, not human-authored)

Written and committed before any run. Coordinator ask (30 Nov): how much of the gate's SELF - SHUFFLED (about 0.88 bits) survives a simple control, and a frequency-only floor ready for the taskgen/2 structure tier.

## Setting
Same as `ecum_guard_audit/prefreeze_gate.py` step 2 (`decomp_rep.run` chains): public M3 dev tasks only, decomposition seeds 41, 42, 43 (fixed in `PREFREEZE_SEEDS.md` before the pilot pick), conditions E1 to E4, stages 1 to 4, indices 0 to 9, test cycles 2 to 4, store for cycle j = the true fixes of stages < j of the same chain. Order = production `representations.arm_order` (interleave pinned 6a0f711c) so every arm has the guard (cost <= 2r). Gain = log2(COLD rank / arm cost), bits. No sealed data, no LLM, no capture.

## Arms (per test task)
- SELF, SHUFFLED (mean of 20 production shuffle seeds): as the gate, reproduced for each of the 3 representations, to check the 0.88.
- FREQ-FLAT: a frequency-only store. Candidates scored by (n_kind + 1)(n_vrule + 1)(n_off + 1) from the training fixes, no shape key, no conditioning, ties in COLD order; then the production interleave. It uses no joint structure and no representation.
- RAND-ORDER: the store side is a uniformly random permutation of the candidates (20 seeds per task, mean), through the production interleave. This is the random-structure control: what the interleave alone gives with no information.
- FREQ-SHUFFLED: FREQ-FLAT with the training fixes' feature values permuted across entries (kind, vrule, off each shuffled independently, 20 seeds). Equals FREQ-FLAT in expectation for marginal scores; reported as a check that it is order-invariant (exactly equal).

## Reported
Per representation and pooled: mean gain with a bootstrap 90% interval over tasks (10000, seed 20261130) for each arm, and the contrasts SELF - SHUFFLED, SELF - FREQ-FLAT, SHUFFLED - RAND-ORDER, FREQ-FLAT - RAND-ORDER, FREQ-FLAT - SHUFFLED. Reading, fixed now: "survives" = SELF - FREQ-FLAT lower bound > 0 means the store's structure beats frequency alone; if FREQ-FLAT >= SHUFFLED + 0.5 * (SELF - SHUFFLED) the SELF - SHUFFLED gap is mostly marginal frequency, not joint structure. Only the numbers are reported; no threshold decides anything.

## Floor for taskgen/2
`floor_order(train_feature_sets, cand_feature_sets)` in the same file: frequency of each declared feature value among the earlier tasks' fixes, score = product of (count + 1), ties in COLD order, then the production interleave. Same code runs unchanged when the features are declared primitive ids. Self-tested on a toy; not run on any taskgen/2 data (none exists).

## Not in scope
Production files unchanged. Public dev tasks only.
