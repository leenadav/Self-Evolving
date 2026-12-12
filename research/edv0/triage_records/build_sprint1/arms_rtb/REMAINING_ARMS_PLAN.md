# Arms parity for `--replay-timeout-budget`: the arm/mode pairs not yet checked. Plan only, no code, nothing run

Written by the Loop lane on 11 Dec, about 23:30Z, at the PI's request, after DK5_REPORT ed133331 (CF-accepted) and records PR #446. Dev only, R. Nothing here is counted use, and no lever is chosen. No run starts until the CF has seen this plan.

## What is open (from the CF's acceptance note and DK5_REPORT "Not checked")
- **A. Real flag-off identity on set 1, for the 6 arms that were not run.** These are FRESH-M2, SPEC-FRESH, FRESH-STRONG, CONVENTIONAL-0u, CONVENTIONAL-FLAT and RECHECK-WITNESS. Today they rest only on the toy golden (tests/golden_rtb_off.json). SET1ID covered only CONVENTIONAL and STATIC-SYSTEM-ORDER.
- **B. DK5 census for those 6 arms.** The DK5 compared run (plan §3) ran only CONVENTIONAL (not exercised, 0 timeouts) and STATIC-SYSTEM-ORDER.
- NULL does no search, so there is nothing to check for it.
- All 8 searching arms are deterministic: no LLM, no network (arm_runner docstring). So every pair can run at zero spend.

## A. set1 flag-off identity, 6 arms
- **Runner.** The CF-cleared arms_rtb_runs.py (5173c28d), set1id mode, with its ARMS tuple widened to the 6 arms.
  - The widening is a one-line change, so it gets a new sha, and the CF clears it before the run.
  - Same setting as SET1ID: dev set 1, frozen counted setting, stub gate, harness mask, flag absent.
- **Heads.**
  - Pre-change: e391f2c4 (wt_old, as in SET1ID).
  - New: current main. That is 035f8f77, or #446's merge commit, which is identical for the arms code because #446 is records only.
  - The new head also carries #444 and #445. Those add flags only when given, and none is given here.
- **Pass rule, unchanged from SET1ID.** For each arm, the out.json ledgers are byte-equal after the fixed normalisation (cpu_s, elapsed_s and gate_cpu_s dropped). The events and the search_log are compared, and the replay-timeout census is reported.
- **Declared now:** `acquisition_cpu_s` is NOT added to the normalisation. If it is the only differing key, the report says so, side by side, as in DK5.
- **Runs.** 12 (6 arms × 2 heads), in 3 batches of 4 processes (4 cores).

## B. DK5 census, then conditional N3
- **Runner.** The CF-cleared arms_dk5_runs.py (ac018e1e), with the same one-line ARMS widening, CF-cleared again.
  - Same setting as DK5: harness mask, base e5c0f90, the 6 knockout patches, `--expect-d0-tree 0b52fb42`, d10 in-sample set-1 state, cap 64, `--record-replay-timeouts`, flag off.
- **Rule, as in Addendum 1 point 3, fixed now.**
  - An arm's N3 run starts only if its OFF run has a gap with 3 or more PRIMARY timeouts. Otherwise the row is "not exercised".
  - No arm is substituted after the counts are seen.
  - The compare uses P1, P2 and P3 as in the runner, plus P1' with its current text (bbf0dcbf). That text is fixed before the OFF run here, not after.
- **Prediction, not a pass condition.**
  - The 3 CONVENTIONAL variants likely follow CONVENTIONAL (0 timeouts): they search the same lists, and only the order differs.
  - The FRESH arms and RECHECK-WITNESS may reach the slow candidates. Their order differs.
  - Only charged dev checks count. RECHECK-WITNESS's witness reruns do not, which DK5 would exercise only if one times out.
- **Runs.** 6 OFF runs, in 3 batches of 2. Then up to 6 N3 runs, 2 at a time.

## Cost estimate (from the measured walls on this machine: 4 cores, load about 28 to 31 during runs)
| part | runs | measured basis | wall estimate |
|---|---|---|---|
| A set1id | 12 | 4 runs in 50 min (SET1ID) | about 2.5 h |
| B OFF | 6 | CONVENTIONAL 62 min, STATIC 105 min, with 2 running at once | about 3 to 5 h |
| B N3 (conditional) | 0 to 6 | STATIC N3 53 min | 0 to 3 h |
| total | 18 to 24 | | about 6 to 10 h of wall time, all CPU, zero spend |

- The wall cap per run is 8 h, as before. A capped run is VOID and is never repaired.
- **Disk.** Free space is about 41 GB, and the runner's disk check refuses a launch under 40 GB. Each DK5 batch's work dirs are deleted once their out.json files and the ledger line are saved, as was done before the N3 run.
  - Without that deletion, B cannot run 2 at a time.
- **Tokens.** About one Loop poll every 10 minutes during runs, plus 3 short reports (A, B-OFF, B-N3). No subagents.
- **Order.** A first, since it is cheaper and is the plain flag-off identity. Then B-OFF, then B-N3.
  - A and B are not run concurrently: the load would push DK5 replays near the 300 s timeout and change the census.

## Labels for every result
- dev, R, SELECTED-ON (N = 3 and DK5 chosen after run 6), no counted use, no lever.
- These runs use main with #444 and #445, which merged before the KH's falsifier OK. They are provisional, and void if the KH finds a defect.
- Records go out only after the KH name check passes, as the PI asked.

## Not in scope
- Any other N or set.
- Wall time as a win.
- A re-freeze of the arms or of SYSTEM.
- Any change to the arms code: only the runners' arm list changes.
