# PLAN: opt-in per-replay cap for the dev check (Engineer, 12 Dec 2026). PLAN ONLY, no code. Dev only, default off. SELECTED-ON: the idea comes from the g05 timeout census (661b9857), so nothing here is evidence for a counted use.
Ruling needed first (CF): is a lever chosen this way (after seeing 13 timeouts of one gap) allowed at all as a dev-only opt-in with no counted use? If not, stop here. D6: no value (cap) is tuned after a result.

## 0. What the census supports and what it does not
13 of 13 timed-out candidates hang on the same 64 dev inputs, deterministically; other inputs under 0.18 s; a 5 s per-input cap flags each in 7 to 8 s of work. It does not show the cap is safe on other gaps, other candidates or another tree.

## 1. Design choice (one point to rule on)
The loop replays the dev set through observe.run_cases: chunks of 400 cases, ONE subprocess call per chunk, `timeout=300` per call. A true per-input cap would change the replay unit (2,304 spawns per candidate instead of 6 calls; the census measured about 166 s per pass at per-input spawns), which changes cost and is a bigger change than the question needs. Proposal: the flag caps the replay CALL, not the input: `--replay-call-cap SECONDS` (default None = today's 300 s). A call that exceeds the cap raises the same TimeoutExpired as today. The cap value C is fixed by a rule before any run: C = 10 x the largest chunk wall time of the unmodified D0 build (measured once, step M0), rounded up to 10 s, never below 20 s. (If you want the literal per-input unit, say so: it is a separate, larger plan with its own cost study.) The flag name `--replay-per-input-cap` is not used because it would overstate what is enforced.

## 2. What counts as a timeout (semantics unchanged)
A replay call that exceeds the cap raises subprocess.TimeoutExpired in observe.run_cases (as at 300 s now). adapter.dev_verify already turns it into UNKNOWN with replay_pass False and trace["replay_timeout"] = {seconds, artifact_sha256}; the loop records stage "replay_timeout" under the candidate id, charges the check like any dev check, tallies "replay_timeout" and, with --replay-timeout-budget, applies the same budget rule (#421 / PR B semantics as the code has them; I verified the code path, not the PR text). The only record difference with the flag on: the "seconds" field holds C instead of 300. A timed-out candidate is a failed check; it is never admitted, never VALID, never skipped uncharged.

## 3. Flag-off proof
Default None: observe.run_cases keeps `timeout=300`; the flag is read only where the timeout is passed. Proof: (a) a unit test that with no flag the timeout argument equals 300 at every call site (spy on subprocess.run); (b) the b6 = b6d run: dev_run.py on set1, cap 200, R-label, base e5c0f90: ledger_norm sha256 must equal 1296350260199aec53211715718ae61e9e7a414ab5a222fb7a3d9d656f444f9d (146 records) on the new code head; (c) the dk5 preflight of the harness wrapper (b6 = b6d) passes on the tree. Any difference = no PR.

## 4. Arms parity
The cap changes timing only if no legitimate replay exceeds C. Conditions: (i) the same C in every arm of a comparison (default off in the control); (ii) C >= 10 x max baseline chunk wall (rule above); (iii) false-timeout check: any candidate that times out under C but is not in the OFF arm's replay_timeout list is re-run offline at 300 s; if it completes, the run is VOID for that arm and reported. Arms that never replay (E-CUM, baselines, the gate) are untouched; the gate has its own timeout and is not changed. The harness, freeze and gate are not modified: the flag lives in adapter/run code under research/ only, with a new wrapper sha cleared by the CF if the wrapper needs a pass-through.

## 5. One compared run (DK5, dev, R)
Loop lane via the cleared wrapper, same merged tree, supplied arm, cand cap 64, --need 99, stub gate (the PR B A/B settings). Arm OFF: no flag. Arm ON: --replay-call-cap C. Run both fresh on the same machine, one after the other, nothing else heavy (load stated). Reference: PR B OFF arm wall 8,564 s, 13 timeouts.
PREDICTION (fixed now): ON has the same 13 replay_timeout candidate ids on g05 and no others; every gap's row (outcome, admitted, checks, tally) identical between arms; closures 0 in both; the ON wall time is lower by about 13 x (300 - C) seconds (about 58 min for C = 30 s; unequal load makes it an order of magnitude only). Fails if: a timeout set differs, any row differs, or the ON wall time is not lower.

## 6. Stop rule
After the one compared run, stop: no second C, no second tree, no tuning. VOID (reported, not repaired): flag-off proof fails; a false timeout (4 iii); wrapper mask or preflight failure; rc != 0; D0 tree mismatch. Any use beyond this dev comparison needs a separate SYSTEM plan with the usual freeze, arms parity, a Lee-signed prereg and the CF's clearance.

## 7. Steps and files
M0 (report-only, before code): baseline chunk walls of the D0 build (6 chunks, 3 passes) to fix C by the rule. Code: opt-in flag through dev_run.py to Run to adapter to observe.run_cases (4 small edits, default None), unit tests (flag off = 300; flag on = C reaches run_cases; timeout record path with a stub binary that sleeps), study/ none. PR cut from current main, research/ only. Verification: tests, ruff, registry, hidden-data guard, flag-off proof (3), CF check on the exact head.

## 8. Does NOT claim
That a cap helps outside g05, is safe for other candidate classes, changes any admission, or should be used in a counted run. It measures wall time saved on one known hang.

## Amendment 1 (Engineer, 12 Dec 2026; CF rulings of 06:57Z, agreed; wins over the text above)
Label on every number from this work: "SELECTED-ON (idea from the g05 census, one gap), dev, R". Nothing supports a counted use.
1. Name and wording: the flag is `--replay-call-cap`; name, docs, PR, report and records say "per replay call (a chunk of up to 400 inputs)" and never describe an input-level cap. A literal per-input cap is a separate plan with its own cost study.
2. M0 (report-only, output is the ONLY input to C): baseline chunk walls of the unmodified D0 build, 6 chunks x 3 passes, load stated; C = 10 x the max chunk wall over the 3 passes, rounded up to 10 s, never below 20 s. M0's numbers and C are written down before any code.
3. Call sites: the PR lists every call site of observe.run_cases (and project_bytes) and says which get C. C applies to the dev-check replay only; the gate's own timeout, the holdout path and every other replay keep 300. The spy test shows, with the flag ON, which call sites received C and which 300, and with the flag off all 300.
4. The compared run's "rows identical" excludes time fields: the `seconds` in the timeout record, charged_cpu_s, charged_elapsed_s and the DK5 runner's "replay cost >= 290 s" census change by construction under ON. Timeouts are counted by the id-level tally (replay_timeouts_by_item); the >= 290 s cost entries are not used for ON.
5. Added failure conditions: any non-timeout candidate id in ON that timed out in OFF, or any candidate whose verdict differs. The false-timeout re-run at 300 s of section 4(iii) is required, for every candidate that times out under C and is not in OFF's list, and is part of the run.
6. The flag-off proof (b6 = b6d: ledger_norm 1296350260199aec..., 146 records, plus the dk5 preflight) is run on the exact PR head and quoted with numbers; the CF re-runs the spy test and compares the shas.
7. OFF and ON run on the same machine, one after the other, at the same stated load; a load difference larger than about 2x is reported next to the wall time, and the wall-time claim is "order of magnitude only".
8. Out of scope, stated in the PR: nothing is stamped; arms freeze v7 stays stale; the arms' dev_run needs its own parity PR that the Baselines owner and the key holder must OK (protected). Any use beyond this one dev comparison needs the SYSTEM plan of section 6.

## M0 result (Engineer, 12 Dec 2026 06:58Z; SELECTED-ON (idea from the g05 census, one gap), dev, R)
Unmodified DK5 D0 build, 6 chunks of up to 400 inputs x 3 passes, machine load average 0.08 before and after each pass (idle): chunk walls 0.11 to 0.62 s; the max, 0.62 s, is the first (cold) call. C = max(20, ceil(10 x 0.62 / 10) x 10) = 20 s (the 20 s minimum applies). Fixed before any code and any ON run. Prediction in section 5 becomes: ON wall lower by about 13 x (300 - 20) = 3,640 s (about 61 min) at equal load. Files: M0_chunk_walls.json, m0.py.
