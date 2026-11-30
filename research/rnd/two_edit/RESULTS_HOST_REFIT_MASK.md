# Results: host-typed refit with a low-bit mask (M12)

Prereg: `PREREG_HOST_REFIT_MASK.md`, frozen and pushed at 12:31:52Z before the run (12:31:55Z). Exploratory. Public
demo pool only, **no library read**. Output `results/host_refit_mask.json`, log `results/host_refit_mask_log.txt`.

## Numbers (the 9 tasks with false negatives)

| Quantity | host_refit | host_refit_mask | label-decomposed replacement (borrowed) |
|---|---|---|---|
| Attempted | 2 | 6 | 9 |
| Covered | 2 | **6** | 5 |
| Holdout pass rate | 1.0 | **1.0** (6 of 6) | 0.71 (5 of 7) |
| Library read | no | no | yes |

The 4 new covers, each read off the host's own atom and the training probes:
- t614b4cf4bb72: `(_u16le(m, 4)) - len(m) & 16383 == 0` (a 14-bit length field; borrowed fix: `& 16383`, the same)
- t68f9f1e7cf22: `(_u16be(m, 4) + 6) - len(m) & 8191 == 0` (13 bits; borrowed: `& 8191`, the same)
- td73e9e529efc: `(_u16be(m, 4) + 6) - len(m) & 8191 == 0` (13 bits; borrowed: `& 4095`; both pass the holdout)
- tef9af5901a65: `(_u16be(m, 4) + 6) - len(m) & 4095 == 0` (12 bits). **This task was open after every earlier demo
  step, borrowing included.**

## Predictions
- P1 (the 2 host_refit covers reproduced): **HELD**.
- P2 (at least 2 of the 3 masked length tasks): **HELD**, 3 of 3.
- P3 (holdout at least 0.7): **HELD**, 1.0.
- P4 (guess: tef9af5901a65 covered): **HELD**.
- P5 (the 3 constant-right-side tasks still abstain): **HELD**.

## Reading
1. **Demo coverage 150 → 151 of 160** (tef9af5901a65), with no external knowledge.
2. **The mask was host knowledge all along.** The width of a length field is visible in the training probes: the
   differences between the field and the true length agree in their low k bits, and k is the field width. With the
   host's own atom as the type, the operator recovers the same masks the library supplied (2 of 3 exactly, the third
   one bit wider), and one more that no other chain held. Separated by source on the same 9 tasks: host only 6 at
   holdout 1.0; borrowed 5 at 0.71.
3. **Why it generalises.** The operator abstains unless the differences share at least 4 low zero bits; the evidence
   per probe is a k-bit agreement, so n probes give about n·k bits against chance. A tightest range has no such
   per-probe evidence (H-M-20).
4. **Caveat: designed after seeing the borrowed masks.** RESULTS_LIB_REPLACE_D.md showed that the missing operation
   was a mask; this operator was written to recover it. It is a demo result and needs a fresh pool (a candidate for
   a later amendment, beside C's step 9, to compare host-only and borrowed repair on the same tasks).
