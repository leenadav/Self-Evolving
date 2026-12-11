# EDv0 triage records, steps 8 to 10 (7 to 10 Dec 2026)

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
| 10 | LOC_RANGE_*.md | Localization range census; harm counts and recoveries are LOWER BOUNDS |
| 10 | WITHHELD_SIGNAL_CENSUS*.md | No D-only signal found in these recorded D0 replays (0 of 1,424 inputs) |
| 10 | ARMS_PARITY_PREP.md, SET1_K3_ARMS.md, HISTORY_FIXED_*.md | Arm positions; the live-history mechanism is not supported on the unit tested (n = 1, lane-reported) |

What stays out: internal-only diffs, observed values, per-input ledgers (*.jsonl) and all subdirectories.
Leak checks: the CF's scan covers the dk3 tokens and constants derived from #401 and #415 only. dk4 and DK5 family names rest on the key holder's custody name-token check (0 hits; attested, not verified by the CF).
The 3-digit numbers in ARMS_PARITY_PREP and LOC_RANGE_CENSUS are counts and positions, not protocol constants.
