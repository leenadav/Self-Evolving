# Results: no-LLM controls for the gate's SELF - SHUFFLED gap (independently agent-authored, not human-authored)

Plan: `PLAN_GATE_CONTROLS.md` (commit 9e049c2, before any run). Code: `gate_controls.py` (sha in `results/gate_controls_41_43.json`). Public M3 dev tasks, decomposition seeds 41, 42, 43, 360 test tasks, production interleave pinned 6a0f711c. Bits against COLD, bootstrap 90% interval over tasks (10000, seed 20261130). Run time 17.5 minutes.

| Arm | kentries/1 | kjoint/1 | plib/1 |
|---|---|---|---|
| SELF | 1.390 [1.18, 1.60] | 1.352 [1.14, 1.56] | 1.440 [1.22, 1.66] |
| SHUFFLED (20 seeds) | 0.512 [0.39, 0.63] | 0.602 [0.47, 0.74] | 0.508 [0.38, 0.63] |
| FREQ-FLAT (frequency only, no shape key) | 0.684 [0.55, 0.82] | same | same |
| RAND-ORDER (random store order, 20 seeds) | -0.322 [-0.38, -0.27] | same | same |
| SELF - SHUFFLED | 0.878 [0.74, 1.02] | 0.751 [0.62, 0.88] | 0.933 [0.78, 1.09] |
| SELF - FREQ-FLAT | 0.706 [0.54, 0.87] | 0.668 [0.50, 0.84] | 0.756 [0.59, 0.92] |
| FREQ-FLAT - SHUFFLED | 0.173 [0.10, 0.25] | 0.083 [-0.02, 0.19] | 0.177 [0.12, 0.23] |

FREQ-FLAT and RAND-ORDER do not depend on the representation, so those columns are identical. FREQ-FLAT equals its label-shuffled version exactly (a frequency score ignores order), so that check is trivially met.

## Note on FREQ-KEY
The production scorer for kentries/1 is already a key-conditioned frequency store: score = P(template = key.kind) x P(vrule | key) x P(off), all add-one counts from the accepted fixes (`interleave.scores`). So SELF on kentries/1 is the FREQ-KEY arm, and SELF(kentries/1) - FREQ-FLAT = 0.71 is the key-conditioning gain. What kjoint/1 and plib/1 add over it is -0.04 and +0.05 bits (1.352 and 1.440 against 1.390), inside the intervals, so on these tasks no joint interaction beyond key-conditioning is separated. This reads off the table above; no extra run was made.

## Status
Post hoc and exploratory: the plan was written after the gate result (0.88, 16:18Z) was known. These controls are not evidence for H-CUM-2, and the gate's number stays a diagnostic.

## Reading (rules fixed in the plan)
- The gate's 0.88 reproduces for kentries/1 (0.878); the other two give 0.75 and 0.93.
- A frequency-only store, with no shape key, gets 0.68 bits, about half of SELF (0.48 to 0.51 of it). SELF still beats it by 0.67 to 0.76 bits with an interval above zero in all three, so SELF gains beyond a flat frequency store. That gain includes conditioning on the shape key (a first-order, single-feature association: kind, vrule given key); a key-conditioned frequency arm (FREQ-KEY) was not run, so nothing here separates key-conditioning from any joint interaction.
- The share of the SELF - SHUFFLED gap that frequency alone explains is small: FREQ-FLAT exceeds SHUFFLED by 0.17 bits (kentries/1, plib/1) and 0.08 (kjoint/1, interval includes 0), that is 11% to 20% of the gap. By the plan's rule (frequency would explain the gap only if FREQ-FLAT >= SHUFFLED + half the gap), it does not.
- **So most of the 0.88 survives the simple control, but the control reframes it.** SHUFFLED is not a frequency store: it is worse than plain frequency, because a permuted shape key mis-conditions the vrule score. SELF - SHUFFLED therefore mixes two things, the gain over a flat frequency store, which includes key-conditioning (SELF - FREQ-FLAT, 0.7), and the cost of a wrong key (FREQ-FLAT - SHUFFLED, 0.1 to 0.2).
- RAND-ORDER is -0.32 bits: with no information the interleave itself costs about a third of a bit against COLD (the guard's price). Any gain read against COLD includes that; a store must first recover it. FREQ-FLAT's 0.68 is therefore 1.0 bit above a random store.

## taskgen/2 floor
`floor_order(train_feature_sets, cand_feature_sets)` is the frequency-only floor, representation-free: score = product over feature slots of (count among earlier fixes + 1), ties in COLD order, then the production interleave. For taskgen/2 the feature slots would be the declared primitive ids. It is self-tested on a toy only; no taskgen/2 data exists to run it on. Use FREQ-FLAT and RAND-ORDER as the two floors beside SELF and ORACLE. On tier S, single-feature conditionals carry no information by design, so a flat floor is the right one there; on M3 it is not the right floor, because key-conditioning carries gain (a FREQ-KEY floor is needed there).

## Limits
Proxy chains (true fix stands for the accepted candidate), same as the earlier decomposition; transfer-friendly conditions, so absolute gains are an upper range. The M3 offset factor is constant, so FREQ-FLAT's offset slot carries nothing. The feature slots used (kind, vrule, offset) are the ones the stores use; a frequency floor over other features was not tried. Public dev data only.
