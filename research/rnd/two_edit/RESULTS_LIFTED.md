# Results: lifted-pair edits on the open T demo tasks (H-M-13, M12)

Prereg: `PREREG_LIFTED.md`, committed in 445e4b0 at 07:02:24 UTC. The first launch was at 07:02:41 UTC. A
container restart killed it, and it was relaunched at about 07:44 UTC with the same code, which is deterministic
and has the same sha (`lifted.py` `d212cf45…3120ba`, matching `PREREG_LIFTED.sha256`). Public demo pool only.
Output: `results/lifted.json`, log `results/lifted_log.txt`.

## Numbers

| Quantity | Value |
|---|---|
| Open tasks | 68 |
| Lifted fixes that pass training | 0 |
| Covered (train and holdout) | 0 |
| Capped | 0 |
| Checks, total | 63,661 |

## Predictions
- P1 (at least 5 covered): **MISSED**, with 0 covered.
- P2 (at least 3 with no clean partial): **MISSED**.
- P3 (holdout pass rate at least 0.8): undefined, because nothing passed training.
- P4 (fewer than 10 capped): held, with 0 capped.

**H-M-13 is falsified on the demo pool.** Applying the same (kind, value rule, offset) to a site and to its
same-key sibling covers none of the gaps that greedy composition leaves open.

## Reading
Per section 4 of the prereg, the remaining demo gaps need edits outside the kinds of rev 1. Net-greedy
(`RESULTS_NET_GREEDY.md`, 1 of 68 covered) reaches the same verdict on its own. Two different composition
operators inside rev 1 both fail, so the limit is the grammar, not composition. The fresh-pool prereg drops
lifted pairs and tests cross-engine donors instead (`PREREG_CROSS_DONOR.md`, `PREREG_CROSS_DONOR_PAST.md`).

P3 of `PREREG_NET_GREEDY.md` (overlap with lifted below half) is settled. Lifted covers nothing, so the
overlap is 0 of 1 and P3 holds trivially.
