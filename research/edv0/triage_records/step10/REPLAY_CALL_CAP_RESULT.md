# --replay-call-cap compared run: result (SELECTED-ON, dev, R)
Loop head e17076bf (logged). One run, C = 20 s, no second C. Inputs (not in this repository): run_e17076bf/off_run.jsonl, cap20_run.jsonl (1,324 records each), ledger.jsonl.

## Row diff (all fields except entry_sha256, prev, seconds in the replay_timeout record, charged_cpu_s, charged_elapsed_s, cpu_s, elapsed_s, wall_t, acquisition/discovery cpu, dataplane_perf, acquisition_cost)
- 1,324 vs 1,324 records. Exactly 1 differs: position 0 (run_start), by the key replay_call_cap_s (absent OFF, 20 in CAP20).
- Includes the 8 M1 observation charge rows: identical (8 vs 8).
- 8 attempts per arm, identical outcomes, checks and tallies; admitted [] in both; run_end identical (status complete, goal_met False).
- Closures: 0 vs 0.

## Timeouts
- replay_timeout records: 13 vs 13, all on one gap (replay_timeouts_by_item: that gap 13, the other 7 gaps 0). Same 13 (gap, candidate_id) pairs: OFF-only 0, ON-only 0.
- Candidate ids: the same 13 in both arms (not listed here; re-derive with the analysis script).
- Recorded seconds: 300 OFF, 20 CAP20.
- The mandatory 300 s false-timeout re-run was NOT needed: 0 ON-only timeouts, so no candidate to re-run.

## Prediction (fixed in the plan): same 13 ids, rows identical except time fields, closures 0 -> all three held.
## Time (descriptive, order of magnitude only, 2 loops concurrently)
- Wall (PI, from file mtime): CAP20 about 75 min, OFF about 134 min, both loops running concurrently until 09:10Z. Predicted saving 13 x 280 s = 3,640 s (~61 min); observed gap about 59 min. Consistent, but not a measured claim.
- Load (memlog, 142 samples, 07:50:59Z-10:12:01Z): load1 7.10 at start, 2.34 at end, max 30.1 (exceeds 2x between samples; both arms shared it, so the difference is not controlled); lowest MemAvailable 15,206,868 kB.

## Not claimed
No value claim: closures 0 in both, so the cap saves time only. It stays opt-in, default off. The arms-parity PR for the arms' dev_run is separate (protected; nothing stamped).
