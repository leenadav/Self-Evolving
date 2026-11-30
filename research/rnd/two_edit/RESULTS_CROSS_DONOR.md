# Results: cross-engine donors on the open T demo tasks (M12)

Prereg: `PREREG_CROSS_DONOR.md`, committed in c8acfd3 at 07:49:57 UTC. The run started at 07:50:04 UTC and ended
at about 08:06 UTC. The code and prereg shas match `PREREG_CROSS_DONOR.sha256` (`cross_donor.py` `63169675…1e3e`).
Public demo pool only. Output: `results/cross_donor.json`, log `results/cross_donor_log.txt`.

## Numbers

| Quantity | Value |
|---|---|
| Open tasks | 68 |
| Fixes that pass training | 29 |
| Covered (train and holdout) | **24** |
| Covered by a fix that copies in a helper the target lacked | 10 |
| Covered from chain-mate donors | 22 (14 atom, 8 rule) |
| Covered from other chains | 2 (both atoms) |
| Holdout pass rate | 0.83 (24 of 29) |
| Capped | 0 |
| Checks, total | 229,929; median for a covered task about 90 |

Covered by stage (stage: covered of open): 1: 6 of 19; 2: 7 of 19; 3: 9 of 16; 4: 2 of 14.

## Predictions
- P1 (at least 8 covered): **HELD**, with 24.
- P2 (at least 3 copy in a new helper): **HELD**, with 10.
- P3 (chain-mates give at least 70 %): **HELD**, at 92 %.
- P4 (holdout at least 0.8): **HELD**, at 0.83.
- P5 (fewer than 10 capped): **HELD**, with 0.

## Caveat that changes the reading: donors from the future
Chain-mate donors here include **later** stages. Six covered stage-1 tasks have no earlier stage, so their fix came
from a later engine. A cumulative learner never holds those. Before reading 24 as a capability, two checks were
frozen:
- `PREREG_CROSS_DONOR_PAST.md` (07:54 UTC, before these totals were known): raw donors from earlier stages only;
- `PREREG_SELF_DONOR.md` (08:10 UTC, after these totals, which it states): the learner's own repaired engines
  of earlier stages as the only donors.

Until those report, 24 of 68 is an **upper bound that includes a leak from the future**, not evidence of
cumulative capability. Within that bound the mechanism is real: copying a helper the engine never used reaches
L4-type gaps that no rev-1 operator reached (greedy, net-greedy 1 and lifted 0).
