# Results: past-only cross-engine donors (leak check, M12)

Prereg: `PREREG_CROSS_DONOR_PAST.md`, committed in 04e6f40 at 07:54:10 UTC, before the run. The shas match
`PREREG_CROSS_DONOR_PAST.sha256`. The first launch hit the 30-minute background limit after 47 tasks. The remaining
21 were run by a driver that imports the frozen `cross_donor_past.run_task` unchanged and appends to the same log.
The summary formula is that of the frozen `main()`, and the json carries a `note` saying so. Public demo pool only.

## Numbers

| Quantity | Value |
|---|---|
| Open tasks | 68 (19 at stage 1 with no earlier stage) |
| Training passes | 14 |
| Covered | **13** |
| from earlier stages of the same chain | **0** |
| from other chains | 13 |
| with a helper the target lacked | 7 |
| Holdout pass rate | 0.93 |
| Capped | 0 |

Set comparison over the 68 tasks:
- full donors (any stage) cover 24, and past-only covers 13;
- past-only ⊂ full donors, with all 13 shared;
- 11 tasks are closed **only** with material from later stages of the task's own chain;
- the 13 past-only covers are exactly the 13 covers of the cross-chain library (`RESULTS_LIBRARY.md`).

## Predictions
- P1 (past-only covers at most half of full donors): **MISSED**, narrowly. It covers 13 of 24 (0.54).
- P2 (at least 3): **HELD**, with 13.
- P3 (at most 1 from other chains): **MISSED**, badly. All 13 come from other chains. I expected chain history to
  carry what survived, and it carried nothing.
- P4 (holdout at least 0.8): **HELD**, at 0.93.

## Decision (section 3 of the prereg)
13 of 24 lies between one half and 70 %, so the rule says the fresh-pool prereg uses past-only donors and the gap
is reported. The sealed prereg (`PREREG_LIBRARY_SEALED.md`) goes one step further and excludes the target's chain
entirely. On demo that loses nothing: the same 13 tasks are covered.

## Reading
- The 24 of `RESULTS_CROSS_DONOR.md` splits into 13 genuine covers (cross-chain primitives) and 11 future leaks.
- Earlier stages of one's own chain contribute **zero** covers, whether raw (here) or repaired (`RESULTS_SELF_DONOR.md`).
