# Arms parity for --replay-timeout-budget: DK5 OFF census for the 6 remaining arms (SELECTED-ON: N = 3 and DK5 chosen after run 6; dev, R, no counted use, no lever)
- Plan REMAINING_ARMS_PLAN fb39f9c8, part B. Runner arms_dk5_runs6.py 0410893b (CF-cleared). Ledger ledger6.jsonl, 3 dk5off6 lines, file sha 8d3bf701. Outs in out/dk5off6_<arm>.out.json.
- Head 035f8f77 (main). Provisional: it carries #444 and #445, which merged before the KH's falsifier OK. Void if the KH finds a defect.
- Setting as in DK5 (ac018e1e): harness mask, base e5c0f90, 6 knockout patches, expect_d0_tree 0b52fb42, d10 in-sample set-1 state, cap 64, --record-replay-timeouts, flag off. RECHECK-WITNESS also got --witnesses (v7 sha aed03c95).
- P1' rule file bbf0dcbf, mtime 11 Dec 22:15:20Z, before every launch, as logged. P1' was never evaluated: there was no n3 run.

## Launches (all PAIRED, 2 arms at once; void none in all 3)
| batch | window (12 Dec, UTC) | arms | load at start / end (1, 5, 15 min) |
|---|---|---|---|
| 1 | 02:46:16 – 03:50:46 | FRESH-M2, SPEC-FRESH | 0.9 8.3 11.1 / 4.0 10.8 13.6 |
| 2 | 03:51:57 – 04:56:57 | FRESH-STRONG, CONVENTIONAL-0u | 1.2 8.2 12.4 / 4.1 10.2 13.1 |
| 3 | 04:58:14 – 05:58:44 | CONVENTIONAL-FLAT, RECHECK-WITNESS | 1.1 7.6 11.9 / 1.6 6.4 11.1 (FLAT); 5.9 12.6 14.3 (RW, exited 05:52:14) |
- Custody on all 6 runs: rc 0, forbidden opens 0, survivors 0, mask confirmed, tree_check equal (run-6 D0).
- MemAvailable was logged each minute; its lowest value was 15.06 GB of 16.0. No container restart during part B.
- The 1-minute load stayed at about 13–25 with 2 runs, against 28–31 for the 4-run launches of part A and SET1ID.

## OFF census (three counts, as fixed in the runner)
| arm | PRIMARY replay_timeouts_by_item | UNKNOWN and not submittable | replay cost ≥ 290 s (run total) | admitted | N3 |
|---|---|---|---|---|---|
| FRESH-M2 | 0 / 0 / 0 / 0 | 1 / 2 / 1 / 1 | 0 | none | not exercised |
| SPEC-FRESH | 0 / 0 / 0 / 0 | 1 / 2 / 1 / 1 | 0 | none | not exercised |
| FRESH-STRONG | 0 / 0 / 0 / 0 | 1 / 1 / 1 / – | 0 | none | not exercised |
| CONVENTIONAL-0u | 0 / 0 / 0 / 0 | 1 / 2 / 1 / – | 0 | none | not exercised |
| CONVENTIONAL-FLAT | 0 / 0 / 0 / 0 | 1 / 2 / 1 / 1 | 0 | none | not exercised |
| RECHECK-WITNESS | **no candidate dev check ran** (witness reruns used the cap; not "0 timeouts") | none | 0 | none | not exercised: no candidate was dev-checked |
- Gap order in the columns: G4e01b53c6dd84d51, G6e9b0d4c78768505, Gac3b5e1adf74e99d, Gdc1c8915ecc51a93. "–" means the gap had no such event.
- **RECHECK-WITNESS:** on each of the 4 searched gaps, the witness reruns used the whole cap (252 witness events, abstain `budget` at gap_checks 64), so no candidate dev check ran. Witness reruns do not count toward N (plan §1), so the stop could not apply. This is what the frozen arm does at cap 64 with the in-sample set-1 witness set (d10, sha aed03c95); it is not a runner defect. It is descriptive only: not evidence that RECHECK-WITNESS has no slow candidates, not a lever, and not a claim about other sets or witness sets.
- **Wording limit (CF):** the result is "0 primary replay timeouts on the searched DK5 gaps in this run, at the logged load, dev, R". It is not a claim that these arms avoid the slow candidates in general.
- No arm has a gap at 3 or more PRIMARY timeouts, so none is eligible for N3 and nothing was substituted.
- With the earlier DK5 run (CONVENTIONAL 0 timeouts, not exercised; STATIC-SYSTEM-ORDER 9 on one gap, exercised), STATIC-SYSTEM-ORDER is the only one of the 8 searching arms whose DK5 OFF run reached the timeout path **in this run** (at the logged load, in-sample state, dev, R, 4 searched gaps). This does not say that only STATIC-SYSTEM-ORDER has slow candidates.
- The concurrency differs: the earlier DK5 OFF ran 2 arms at once, as here. Counts are reported side by side and not pooled.

## Not checked
- The stop on these 6 arms in a real run. Only the unit tests (toy golden) cover it.
- Any other N or set.
- Wall time as a claim.
- Withheld mode, and NULL (no search).

## CF
Accepted 12 Dec 06:00Z after re-deriving from the out files and ledger6 8d3bf701 (wording in this version follows the CF's notes).
