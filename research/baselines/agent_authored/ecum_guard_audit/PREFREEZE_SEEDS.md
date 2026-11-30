# Pre-freeze gate: seeds fixed before the pilot's pick is known (30 Nov 2026)

**Audit seed 41; decomposition seeds 41, 42, 43.** Committed here before the IE names the representation, so the choice cannot depend on the pick.

Why not 31, which the PI offered: the registry `m3_generator/results/v12_seeds_used.jsonl` lists seed 31 as "discovery pilot", so tasks drawn with it have been seen by an earlier pipeline. 41, 42 and 43 appear nowhere in that registry or in the V11 plan (10001 to 10200), are not 5, 11 or 17 (the earlier audit and decomposition; `prefreeze_gate.py` refuses those), and were chosen as the next unused round numbers. If the IE reports that any of them was used in the E-CUM representation pilot, the gate uses 51 and 51, 52, 53 instead; that alternative is also fixed now.

Command: `python3 -B prefreeze_gate.py --rep <picked> --audit-seed 41 --decomp-seeds 41,42,43 --out DIR`.
