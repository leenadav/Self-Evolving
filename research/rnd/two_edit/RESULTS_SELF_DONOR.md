# Results: self-acquired donors (M12)

Prereg: `PREREG_SELF_DONOR.md`, committed in 025448f at 08:10:11 UTC. The run started right after and ended
within minutes. The shas match `PREREG_SELF_DONOR.sha256`. Public demo pool only. Output:
`results/self_donor.json`, log `results/self_donor_log.txt`.

## Numbers

| Quantity | Value |
|---|---|
| Open tasks | 68 (49 at stage 2 or above) |
| Open tasks with an empty store (no repaired earlier stage in the chain) | 29 |
| Fixes that pass training | 0 |
| Covered | **0** |
| Rebuild failures of stored #257 fixes | 0 |
| Checks, total | 3,983 |

## Predictions
- P1 (at least 10 of the 49 at stage 2 or above): **MISSED**, with 0.
- P2 (more than past-only raw donors): **MISSED**. Past-only covers are all from other chains, below.
- P3 (at most 18): held trivially.
- P4: undefined, because nothing passed training.

## Reading, together with the leak check so far
In the past-only run (`PREREG_CROSS_DONOR_PAST.md`, still running, 27 of 68 tasks at this point), **every** cover
comes from **another chain**, and none from an earlier stage of the same chain. Examples: `_xor8`, `_csum16`, and a
byte-sum checksum atom. Together with 0 covers here:

1. The 22 chain-mate covers of `RESULTS_CROSS_DONOR.md` came from **later** stages. They were a leak from the
   future, not cumulative knowledge.
2. A learner's own repaired past engines of the same chain do not close the next stage's gap on this pool. The new
   rule of stage k is not in any earlier stage, repaired or raw.
3. What does transfer is a **library of primitives harvested across unrelated tasks** (checksum and XOR helpers
   with the atoms that use them). That is knowledge acquired from other tasks, not from one's own history.

This reverses the reading suggested by the cross-donor totals. The fresh-pool prereg tests cross-chain primitive
transfer, not chain history.
