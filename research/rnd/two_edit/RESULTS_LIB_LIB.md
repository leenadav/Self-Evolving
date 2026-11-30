# Results: two library edits in sequence (M12)

Prereg: `PREREG_LIB_LIB.md`, committed in 1eaaa25 at 08:56:00 UTC and pushed before the run. The shas match
`PREREG_LIB_LIB.sha256`. Public demo pool only. Output: `results/lib_lib.json`, log `results/lib_lib_log.txt`.

## Numbers

| Quantity | Value |
|---|---|
| Tasks (open after greedy, the library and library-then-rev-1) | 51 |
| With a clean library partial | 22 |
| Covered (train and holdout) | **18** |
| Holdout pass rate | **1.00** (18 of 18) |
| Step-2 checks, total | 28,076 |

Every fix has the **same shape**: one borrowed trailer-check atom appended to **two sibling rules**, found at beam
rank 1. The atom is either a byte-sum checksum (`_u8(m, len(m) - k) == sum(_sl(m, 0, len(m) - k)) & 255`, 12 tasks)
or an XOR fold (`... == _xor8(m, 0, len(m) - k)`, 6 tasks), with k = 1, 2 or 3.

## Predictions
- P1 (at least 2 covered): **HELD**, with 18.
- P2 (holdout at least 0.8): **HELD**, at 1.00.
- P3 (step-2 checks under 400,000): **HELD**, at 28,076.

## Reading
1. **The lifted edit works at the primitive level.** H-M-13 (the same rev-1 edit on two sibling sites) closed 0 of 68.
   The same idea with a borrowed primitive (the same atom added to two rules) closes 18 of 51. What was missing was
   the primitive, not the lifting.
2. Demo coverage, every step preregistered:

   | Stage | Covered of 160 |
   |---|---|
   | single rev-1 edit | 61 |
   | greedy two-edit | 92 |
   | cross-chain library | 105 |
   | library then rev-1 | 109 |
   | **two library edits** | **127** |

   The holdout pass rate is at least 0.93 at every stage beyond rev 1.
3. **Caveats.**
   - This is the demo pool, and each operator was chosen after the previous one's demo result.
   - The library draws on the other chains of the same pool, which E-CUM's own-log rule (CF condition 2) does not
     allow. Those 18 tasks need a store that has seen trailer-check primitives on other tasks.
   - Out-of-sample evidence comes from the sealed prereg (pools 5 and 6), which as frozen tests the single library
     step only.
