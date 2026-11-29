# S4: resource mutants under verifier v4.2 (A8: RSS at most 1.10x, CPU at most 1.25x)

ESTIMATED, empirical; no contract check applied. Custody: convention only. Verifier v4.2 `3ff07fd9…576d863`, anchor D0 `64606189…`, hidden companion unchanged. Eleven planted resource mutants (one clean control, five CPU slow-downs, five memory growths), built by me and never shared. Predictions were written to a file before the first run (baseline CPU about 1.00 s, RSS about 165 MB); the first five were run under v4, the last six under v4.2 (the resource code is the same in both).

| Mutant | Predicted | Verdict | CPU ratio | RSS ratio |
|---|---|---|---|---|
| c000 (clean) | ACCEPT | ACCEPT | 1.025 | 1.000 |
| cpu050 | ACCEPT | ACCEPT | 0.951 | 1.000 |
| cpu150 | ACCEPT (borderline) | ACCEPT | 1.082 | 1.000 |
| cpu300 | REJECT | REJECT | 1.316 | 1.000 |
| cpu500 | REJECT | REJECT | 1.477 | 1.000 |
| cpu1000 | REJECT | REJECT | 1.983 | 1.000 |
| rss005 | ACCEPT | ACCEPT | 0.988 | 1.000 |
| rss012 | ACCEPT | ACCEPT | 0.913 | 1.000 |
| rss020 | uncertain | ACCEPT | 0.864 | 1.045 |
| rss040 | REJECT | REJECT | 1.019 | 1.226 |
| rss165 | REJECT | REJECT | 0.772 | 2.447 |

**10 of 10 firm predictions held; the one uncertain call (rss020) came out ACCEPT** (my guess of a 1.12 ratio was too high: the measured ratio is 1.045). Everything at or above 30% extra CPU or 40 MB extra RSS is rejected; everything at or below 15% CPU or 20 MB RSS is accepted. No mutant sat inside the noise band except cpu150 (CPU runs vary by about 3%).

## Limits
Eleven mutants, one machine, one load level; the ratios are measurements, not a calibrated threshold. The 1.25x and 1.10x limits come from the acceptance criteria and were not tuned. A slow-down hidden behind a rare input is not covered (the CPU runs use the fixed public set). Mutant files are not published.
