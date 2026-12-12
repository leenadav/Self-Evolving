# HANG-1: why the DK5 g05 replay-timeout candidates hang (M1 lane, 12 Dec 2026)

Labels: dev, R, SELECTED-ON (the candidates were chosen because they timed out), n = 13, one gap, report-only, no lever.
The 13 are NOT 13 independent observations: they are 13 values at one edit line, with the same 64 hanging dev inputs in each cell.

Rules: `HANG_RULES.md` rev 2 (rev 0 and rev 1 stay in the project files). Rev 2 changed the H1 goroutine states after cell c01 was seen (CF-accepted): Go's SIGQUIT handler preempts a CPU-bound goroutine to print the stacks, so H1 accepts "running" or "runnable". c01's H5 under the unfixed parser was a tool defect (#454), not a finding. Classes were computed after the run with the merged tool (`research/edv0/tools/hang_census.py`, #451 and #454) and rules rev 2, from the saved dumps and each cell's measured values; nothing was rerun.

"H1" here means: no termination within 50 s, CPU share >= 0.8 in the probe window, and a detector goroutine with a frame in the edited function. It does not mean "infinite": the rules cannot tell an endless loop from a very long computation.

## Counts (HANG_1_RESULTS.json)
| class | H4 | H1 | H2 | H3 | H5 |
|---|---|---|---|---|---|
| candidates | 0 | 13 | 0 | 0 | 0 |

n candidates 13, n classified 13, not rebuilt 0, VOID cells 0. Class counts are not a ranking of causes.

## Descriptive columns
- Edit shape: operator one_atom_replace for all 13, at line offset 34 from the enclosing function's first line (the same line in all 13).
- Per probed input (39 = 13 x 3): no exit within 50 s; CPU share 1.00; D0 control at most 0.06 s; load at most 2.38 (threshold 3), no load-affected probe, no rerun. One detector goroutine per dump, state "runnable", in one file (opaque id f01), at offsets 3 to 33 from the function start.
- Every cell: 64 of 2,304 dev inputs over 5 s.
- L1 (edit on a for header) 0 of 13, L2 (inside a for body) 13 of 13, L3 (literal compared with a loop or index variable) 0 of 13. Descriptive only; with no negatives in scope they do not discriminate anything.

## Run
Masked, one cell at a time, 13:14:41Z to 14:35:35Z (about 6.2 min per cell), rc 0 for all 14 launcher steps (regen + 13 cells), 0 survivors, free GB 41 at every cell start (floor 40), load 0.45 to 1.17 at cell boundaries. Regeneration rebuilt 13 of 13 recorded candidates (D0 tree 0b52fb42).

File names, raw dumps, input ids and the opaque-id map stay in the project files (INTERNAL-ONLY). Files here: HANG_1_RESULTS.json, HANG_RULES.md (rev 2), hang_run.py, hang_report.py, launch.sh, SHA256SUMS.
