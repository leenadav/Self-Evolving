# EDv0 triage records, steps 8 to 10 and build sprint 1 (7 to 11 Dec 2026)

These are report-only records. They contain no code change, and every result is **dev, R, SELECTED-ON**: counts with n, never rates.
The files are copied byte-identical from the project's working folder. The sha256 prefixes are listed in the PR body.

| Step | File | What it records |
|---|---|---|
| 8 | TALLY_REV6.md | Pooled stage tally (rev 6) on the main arm |
| 8 | DK5_RESULTS.md | DK5 dev set results under the harness |
| 9 | BUDGET_CENSUS.md, BUDGET1_STEP0.md | Budget/cap census. BUDGET-1 STOPPED: the stub gate admitted a tight bound |
| 10 | FIXED_RULES*.md, LOC_SELECTION_RULE.md | Rules fixed with sha and clock time before any count was read, except the withheld-signal rule (disclosed in that file) |
| 10 | GATE_PROBE_REQUEST.md | Gate boundary probe request only |
| 10 | S3_CENSUS.md, VALUE_ORDER_CENSUS.md, R2_*.md | Value acquisition and order: R1, R3 and R4 do not bring E within 63 (n = 3 units). R2 as fixed changes only which values are generated, so it does not test an ordering; one post-hoc rank-scored variant also put none within 63 |
| 10 | LOC_RANGE_*.md | Localization range census; harm counts and recoveries are LOWER BOUNDS. Since PR C (#427) the dk3:k1, dk5:k3 and dk5:k4 rows under W2-30 and W2-60 are measured on the loop's full list (table in the #427 body) |
| 10 | WITHHELD_SIGNAL_CENSUS*.md | No D-only signal found in these recorded D0 replays (0 of 1,424 inputs) |
| 10 | ARMS_PARITY_PREP.md, SET1_K3_ARMS.md, HISTORY_FIXED_*.md, CORRECTION_ARM_POSITIONS_CONVENTIONAL.md | Arm positions; the live-history mechanism is not supported on the unit tested (n = 1, lane-reported). The CONVENTIONAL arm's positions were corrected after a v2 re-run (set1:k3 85, dk5:k5 1,000); SET1_K3_ARMS and VALUE_ORDER_CENSUS carry the correction |
| 10 | R2_CAVEAT_ADDENDUM.md | Caveat to R2_RESULTS: with the TIMEOUT status, none of the R2 empties were timeouts (0 of 2,035 DK5, 0 of 1,809 dk3). The addendum predates #429; since #429, CRASH is counted separately: 0 on DK5 and dk3 |
| BS1 | build_sprint1/POSITION_REPLAY_SUMMARY.md, build_sprint1/K6_REPLAY_RESULTS.md | Fix positions on the loop's full list under W2-30 and W2-60 for 4 dev units (dk3:k1, dk5:k3, dk5:k4, dk5:k6). Each equals the census K0 figure. Dev, R, SELECTED-ON, no rule chosen |
| 10 | GUARD_CENSUS.md, GUARD_CENSUS_RULES.md | The 3 DK5 guard terms no dev input reached (n = 3, all in one gap, 2 enclosing functions that 143 and 4 dev inputs reach): 0 of 294 distinct len/pad/splice mutants reached a guard line. Not a reachability claim, no lever; lane-reported, CF-accepted (cbd3f03e). The run folder (script, summary, ledger) stays in the project files |
| BS1 | build_sprint1/PRB_AB_REPORT.md, build_sprint1/prb_ab_rows.py | PR B (#425) dev A/B on DK5, flag off vs --replay-timeout-budget 3, run concurrently on one tree: N3 52.0 min less wall (142.7 vs 90.7; OFF ran alone after N3 ended), closures 0 = 0, 7 of 7 non-g05 rows identical, g05 stopped as TIMEOUT_BUDGET after 3 charged timeouts (OFF: 13). Dev, R, SELECTED-ON N = 3, no counted use. Copies of the project folder build_sprint1/prB/ files (AB_REPORT.md, ab_rows.py); the run ledger stays there |
| 10 | VALUE_SOURCE.md | Value-source meter (rule ba109a10, CF-cleared): per guard literal, how many library values the operator emits at cap 8 versus where the dev-observed values sit. DK5 (3 + 10 literals) and dk3 (17, pooled): of 154 observed non-current values 19 are emitted, 118 are in the library beyond the cap, 16 are in neither. LIB counts describe the rebuilt D0 tree, not the loop's run; OBS is a lower bound. No lever; lane-reported, CF-accepted (86ea75fa, report text amended to 88b6d18e with one provenance line). The run folder stays in the project files |
| BS1 | build_sprint1/arms_rtb/ (DK5_REPORT.md, SET1ID_REPORT.md, P1_PREFIX_RULE.md, ARMS_PARITY_PLAN_RTB.md, arms_dk5_runs.py, arms_rtb_runs.py) | Arms parity for --replay-timeout-budget (#443). set1 flag-off identity: CONVENTIONAL and STATIC events equal, 0 replay timeouts. DK5 compared run: CONVENTIONAL not exercised (0 timeouts); STATIC-SYSTEM-ORDER at N = 3 stops one gap at gap_checks 32 against OFF's 63, no closure lost. Runner compare() P1 NOT DETERMINED; P1' (declared after OFF, before n3) NOT PASS on acquisition_cpu_s only; PASS with that key dropped (R, chosen after seeing the result). Dev, R, SELECTED-ON (N = 3, DK5 chosen after run 6), no counted use, no lever. CF accepted |

What stays out: internal-only diffs, observed values, per-input ledgers (*.jsonl) and the project folder's run subdirectories. K6_REPLAY_RESULTS.md is a byte-identical copy, so its "this folder" means the project folder (`build_sprint1/k6_replay/`).
Leak checks: the CF's scan covers the dk3 tokens and constants derived from #401 and #415 only. dk4 and DK5 family names rest on the key holder's custody name-token check (0 hits; attested, not verified by the CF).
The 3-digit numbers in ARMS_PARITY_PREP and LOC_RANGE_CENSUS are counts and positions, not protocol constants.
