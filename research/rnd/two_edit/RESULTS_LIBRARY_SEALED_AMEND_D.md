# RESULTS: Amendment D1 on fresh pools 11/12 (host-only mask refit vs borrowing vs placebo)

Source: the key holder's CF-cleared release `/mnt/project-files/keyholder_records/RELEASE_pools1112_D.txt` (sha256
82661c188434ff48f491c0a8d1f8ce7780402701597f74f862adeb4c7410fae8). These are totals only, quoted unchanged. The math
lane read no sealed output. The Theorist's predictions (c270e95f) were committed after the draw, about 8 s later,
and before any step ran.

## D.5 totals (F = tasks with at least one false negative; pooled |F| = 26: 12 + 14)

| Arm | attempted | train | all | holdout |
|---|---|---|---|---|
| D2 borrowed (lib_replace_d, on F) | 26 | 10 | 10 | 1.0 |
| **D3 host mask (no library)** | 10 | 10 | **9** | **0.90** |
| D4 label-shuffled placebo | 0 | 0 | 0 | — |
| D5 host constant (descriptive) | 5 | 5 | 5 | 1.0 |

Paired D3 vs D2: both 7, D3 only 2, D2 only 3, neither 14.

## Readings by D.6 (as released)
- **D3 replicates (H-M-21).** It covers 9 ≥ 3, holdout 0.90 ≥ 0.7, D4 0 ≤ D3/3. Host knowledge alone repairs these
  gaps out of sample (10 attempted of 26; 9 correct), with no library read.
- **The placebo is a weak control.** It attempted 0 tasks, so the replication rests on D3's own coverage and holdout,
  not on a discriminating control.
- **The prediction "D3 covers at least as many as D2" fails:** 9 against 10.
- "Borrowing adds" holds descriptively. D2-only is 3 against D3-only 2, a cell of 2 and 3 over 26 tasks; no
  significance claim is made.

## Earlier steps on 11/12 (informational, from the same release)
- Step 6 one-atom replacement (frequency order): 27 covered, 13 of 37 and 14 of 38, holdout 0.87 and 0.93, 6 families,
  top share 0.333. It was not preregistered for A on these pools, so it is informational only.
- Step 7 templated replacement: 7 covered, all one family (top share 1.0). A single-primitive effect again, as on 7/8.
- Rev 2.1 primary clauses all hold (plain 16/75 and 20/74 of open, median gain 3.6 bits, frequency better on 30/36,
  plain holdout 0.947).
