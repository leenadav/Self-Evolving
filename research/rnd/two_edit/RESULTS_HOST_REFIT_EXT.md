# Results: host-typed refit extended to offset shifts and enum extensions (M12/M14)

Prereg: `PREREG_HOST_REFIT_EXT.md`, frozen and pushed at 12:54:09Z before the run. Exploratory. Demo only, no library.
Output `results/host_refit_ext.json`, log `results/host_refit_ext_log.txt`.

| Task (constant right side) | New refit | Train | Holdout |
|---|---|---|---|
| t2e855136c1cc (marl) | offset shift `_u8(m, 12) & 15 == 10` → `_u8(m, 15) & 15 == 10` | pass | **fail** |
| t4318b25fe890 (jasper) | abstain (unclean: the task also has a false positive of jasper) | | |
| ta5b03c9d93cf (garnet) | abstain (enum: 9 values, Good–Turing N₁/n = 0.21 > 0.05) | | |

Totals: 7 pass training, 6 covered, holdout 6/7. The 6 are host_refit_mask's.

## Predictions
- P1 (the 6 mask covers reproduced, same fixes): **HELD**.
- P2 (enum extension accepted on 0 of 3): **HELD**; the Good–Turing guard blocked the one case that reached it.
- P3 (offset shift covers at least 1 of 3): **MISSED**, 0.
- P4 (every accepted new refit passes the holdout): **MISSED**; the one offset shift fails.

## Why P4 failed, and the correction to M14
The shifted atom `_u8(m, 15) & 15 == 10` holds on all 17 marl positives, but also on 20 of the 36 other-label
training messages long enough to have byte 15. It is a near-constant of the protocol's framing, not a feature of
marl. M14's union bound treated agreement as independent draws at entropy H. For a framing constant, agreement is
not evidence at all: p₁ is close to 1 *within the protocol*, whatever the byte's nominal width. The demo nibble had
about 0.9 bits of empirical entropy across labels. Its true evidence about the change is near zero.

**Correction (M14 §5):** the evidence of a refit must be measured contrastively, by how often the new atom holds on
messages of the same protocol that are *not* labelled L. A refit is admissible only if that rate is small, for
example at most 2^(−H_min), and the union bound then uses this rate as p₁. This is the same lesson as H-M-20 in
another form: agreement with positives counts only in proportion to how much it excludes. A guarded offset shift is
a candidate for a later run, not a change to this one.
