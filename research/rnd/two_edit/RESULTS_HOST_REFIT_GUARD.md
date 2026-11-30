# Results: host-typed refit with a contrastive guard (M14 §5)

Prereg: `PREREG_HOST_REFIT_GUARD.md`, frozen and pushed at 12:55:45Z before the run. Exploratory. Demo only, no
library. Output `results/host_refit_guard.json`, log `results/host_refit_guard_log.txt`.

## The contrast sets (near-misses: other-label training probes that pass every other atom of the rule)

| Refit | Near-misses \|C\| | Accepted by the new atom | Holdout |
|---|---|---|---|
| 11 refits of the 6 covered tasks (constant, flag bit, masks) | 4 to 16 each | **0 in every case** | pass |
| t2e855136c1cc, offset shift `_u8(m, 15) & 15 == 10` | **0** | 0 | **fail** |
| t4318b25fe890, offset shift `_u8(m, 4) & 15 == 7` | 1 | 1 | (rejected by the guard) |

Totals: 7 pass training, 6 covered, holdout 6/7. The guard rejected one refit (t4318b25fe890) that the unguarded
run had already lost to the cleanliness check.

## Predictions
- P1 (the 6 covers kept, same fixes): **HELD**.
- P2 (the t2e855136c1cc shift is rejected, or its contrast set is empty, and in either case it is not a holdout
  failure): **MISSED**. Its contrast set is empty, my rule admitted |C| = 0 as rate 0, and it fails the holdout.
- P3 (holdout 1.0): **MISSED**, 6/7.

## Reading
1. **The guard's numbers separate right from wrong cleanly, but my admission rule was wrong.** Every correct refit
   was tested against 4 to 16 near-misses and excluded all of them. The one wrong refit had **no** near-misses to
   exclude. Under M14 §5, zero near-misses is zero contrastive evidence, so it should abstain. The prereg admitted
   it. That was an error in the rule I wrote, not in the theory, and it is reported as a miss. The rule is not
   changed after the fact.
2. **The rule this suggests for a fresh pool:** admit a refit only if |C| ≥ 4 and it accepts at most 1/16 of C. On
   this demo it would keep all 11 correct refits and reject both offset shifts. That claim is post hoc here and needs
   a fresh pool.
3. **Why near-misses are the right contrast.** A near-miss differs from a positive only where the blocking atom
   looks. Excluding it is direct evidence that the refit encodes the label's distinction. A framing constant (the
   nibble at 15) has no near-misses because the rest of the rule already excludes every other message: the refit is
   then free, and so it is unidentified.
