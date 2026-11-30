# Results: a library partial, then a grammar rev-1 edit (M12)

Prereg: `PREREG_LIB_COMPOSE.md`, committed in 5507fdc at 08:29:27 UTC, before the run. The shas match
`PREREG_LIB_COMPOSE.sha256`. Public demo pool only. Output: `results/lib_compose.json`, log
`results/lib_compose_log.txt`.

## Numbers

| Quantity | Value |
|---|---|
| Tasks (open after greedy and the library) | 55 |
| With at least one clean library partial | 26 |
| Covered (train and holdout) | **4** |
| Holdout pass rate | 1.00 (4 of 4) |
| Step-2 checks, total | 16,856 |

Fixes:
- `_csum16` atom, then `add-atom v-common`: two tasks.
- a nibble-relation atom, then `drop-atom`.
- one more borrowed atom with a local repair (see the json).

## Predictions
- P1 (at least 4 covered): **HELD**, exactly 4.
- P2 (at least 15 with a clean library partial): **HELD**, with 26.
- P3 (holdout at least 0.8): **HELD**, at 1.00.

## Reading
Operators compose across sources: a borrowed primitive plus a local grammar edit closes gaps that neither closes
alone. Demo coverage, with every step preregistered:
- 61 with a single rev-1 edit;
- 92 after greedy two-edit;
- 105 after the cross-chain library;
- **109 of 160** after library plus rev-1.

22 of the 26 tasks with a library partial still fail step 2. The remainder is outside both sources.
