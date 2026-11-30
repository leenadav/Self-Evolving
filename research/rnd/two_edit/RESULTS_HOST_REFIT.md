# Results: host-typed refit of a blocking atom (M12)

Prereg: `PREREG_HOST_REFIT.md`, frozen and pushed at 12:30:52Z before the run (12:30:57Z). Exploratory. Public demo
pool only, no library read. Output `results/host_refit.json`, log `results/host_refit_log.txt`.

## Numbers (the 9 tasks with false negatives)

| Quantity | Value |
|---|---|
| Attempted | 2 (7 abstain: the refit needs 4 to 9 values, above the cap of 3) |
| Pass training | 2 |
| Covered | **2** (t3ec6f18d1272, te253fe94fe1b) |
| Holdout pass rate | **1.0** |

The two fixes: `(_u8(m, 1)) - (len(m) - 5) in (0, 128)`, a one-bit flag on top of a length byte (label-decomposed
replacement borrowed the equivalent `_u8(m, 1) & 127 == len(m) - 5`); and `(_u16be(m, 4) + 7) - len(m) == 1`, a
length constant moved by one (the borrowed fix was `+ 6`).

## Predictions
- P1 (at least 5 attempted): **MISSED**, 2.
- P2 (holdout at least 0.7): **HELD**, 1.0.
- P3 (at least 1 of the 3 tasks open after every step covered): **MISSED**, 0.
- P4 (at least 3 of the 5 length tasks covered): **MISSED**, 2.

## Reading
1. **Host knowledge alone repairs what a constant can express.** Both covers are a moved constant or a single flag
   bit; both generalise. The masked length fields (the 3 other length tasks) give 4 to 7 values of the difference:
   the change is a new operation (a mask), not a new constant, and only the borrowed atoms supplied it.
2. **This separates host and external knowledge on the same gaps.** Of the 5 length tasks, host typing alone covers 2
   and borrowing covers 5. The external part is exactly the mask operation.
3. **A next, host-only step is visible in the numbers.** The differences of a masked length field are flags times a
   power of two, so they share low zero bits. A refit that keeps the host's form and requires only that the
   difference vanish in its low k bits would express the mask without borrowing it. That is a new operator, tested
   next under its own prereg.
