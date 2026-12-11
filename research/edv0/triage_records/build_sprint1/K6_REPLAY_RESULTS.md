# dk5:k6 loop-replay under W2-30 and W2-60: results

Report-only. Dev, R, SELECTED-ON (dk5:k6 was picked because it is the S2 loss). n = 1 unit. No rule is chosen. Procedure: PROCEDURE.md 24207cf7, with PROCEDURE_CLARIFICATION.md edc19aaa, both written before the runs. Code: main 5b1dad99 `run/position_replay.py`, which uses the loop's own order and the ruling (a) ranks. Ledger: DK5 run 6 (cc4b8946). Gap: G6e9b0d4c78768505 = g05.

| Rule | Run (clock) | rc | E, full-list position (distinct) | Census K0 (lower bound) | List size | vs recorded order |
|---|---|---|---|---|---|---|
| none (control) | 08:29:54Z to 08:39:21Z | 0 | not generated | not covered | 2,553 | equal as a sequence |
| W2-30 | 08:39:21Z to 08:48:45Z | 0 | **10 (10)** | 10 | 3,190 | 0 missing, 637 added |
| W2-60 | 08:48:45Z to 08:58:15Z | 0 | **18 (18)** | 18 | 3,692 | 0 missing, 1,139 added |

- **Checks, all runs:** the D0 tree and the knowledge hash equal the recorded run, the round's gap is g05, each run has 0 survivors, and free disk was 41 GB at each start. The wall cap of 45 min was not reached.
- **Reading:** the distinct position is read against 63, as fixed in the procedure. Under W2-30 and W2-60, E is generated and sits within 63 (10 and 18). The full-list positions equal the K0 lower bounds exactly, so for this unit the lower bound was tight. The census prediction was "at or above"; the result is "equal".
- **Site list (clarification 4):** in the replay, the localize record for g05 has 3 family sites and 3 M1 sites, 6 in all. That matches run 6's recorded 6-site list, and widening started from it. The census rebuild used only the 3 family sites; the coverage verdict is the same.
- **E's identity:** E's diff, built as Run._unified builds it against the D0 file, applies and gives that file's text at base e5c0f90 (sha c1f462fa). ko-5-6 is the only DK5 knockout that touches the file.
- **What this does not show:** E is not built or checked: the scan is stubbed after the order record, so "within 63" is an ordering position, not a closure. Nothing is said about the gate, the holdout or any counted set.

Under LOC_SELECTION_RULE clause 7, dk5:k6's W2-30 and W2-60 rows are now loop-replay positions, not K0 lower bounds. Evidence in this folder: RUNS.jsonl, rc_*.txt, out_*.json and mask_*.json. The out_*.json files hold candidate ids only; E's diff stays in scratch (INTERNAL-ONLY).
