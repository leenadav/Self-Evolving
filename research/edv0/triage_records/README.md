# EDv0 triage records, steps 8 to 10 (7 to 10 Dec 2026)

These are report-only records. They contain no code change, and every result is **dev, R, SELECTED-ON**: counts with n, never rates.
The files are copied byte-identical from the project's working folder. The sha256 prefixes are listed in the PR body.

| Step | File | What it records |
|---|---|---|
| 8 | TALLY_REV6.md | Pooled stage tally (rev 6) on the main arm |
| 8 | DK5_RESULTS.md | DK5 dev set results under the harness |
| 9 | BUDGET_CENSUS.md, BUDGET1_STEP0.md | Budget/cap census. BUDGET-1 STOPPED: the stub gate admitted a tight bound |
| 10 | FIXED_RULES*.md, LOC_SELECTION_RULE.md | Rules fixed with sha and clock time before any count was read |
| 10 | GATE_PROBE_REQUEST.md | Gate boundary probe request (result negative) |
| 10 | S3_CENSUS.md, VALUE_ORDER_CENSUS.md, R2_*.md | Value acquisition and order: no ordering R1-R4 brings E within 63 (n=3); R2 ordering NOT COMPUTED |
| 10 | LOC_RANGE_*.md | Localization range census; harm counts and recoveries are LOWER BOUNDS |
| 10 | WITHHELD_SIGNAL_CENSUS*.md | No D-only signal found in these recorded D0 replays (0 of 1,424 inputs) |
| 10 | ARMS_PARITY_PREP.md, SET1_K3_ARMS.md, HISTORY_FIXED_*.md | Arm positions; the live-history mechanism is not supported on the unit tested |

What stays out: internal-only diffs, observed values, per-input ledgers (*.jsonl) and all subdirectories.
Leak checks: the CF's dk3 token and constant scan passed; the key holder's custody name-token check passed (0 hits, attested).
The 3-digit numbers in ARMS_PARITY_PREP and LOC_RANGE_CENSUS are counts and positions, not protocol constants.
