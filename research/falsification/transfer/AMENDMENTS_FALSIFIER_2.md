# Falsifier-owned amendments, part 2 (F-4 to F-7)

Continues AMENDMENTS_FALSIFIER.md (F-1 to F-3). Each entry: date, what applies, approver. Full reasoning is in `C1_AUDIT_AND_NEGATIVE_SET.md` and `T1_REVIEW.md`.

| ID | Date (UTC) | Subject | Status | Approver |
|---|---|---|---|---|
| F-4 | 2026-11-28 | v2c selection ruling; positive control before any target; vacuity guard for non-inferiority and equivalence claims; v1 negative-transfer finding stays reported | In force | PI (via coordinator, 15:23Z) |
| F-5 | 2026-11-28 | Untouched structured-negative set and gate for H-X-06 and H-X-12 (at least 3000 first messages, at least 10 sources, look-alike classes, 1% upper-bound limit, fresh per round, non-regression tolerance 0.02) | In force; the limit values are as registered in the audit document | PI (via coordinator, 15:23Z) |
| F-6 | 2026-11-28 | Confirmatory family reduced to 2 contrasts | In force | PI (via coordinator, 15:23Z) |
| F-7 | 2026-11-28 | Conditions for releasing amendment T-1 (Experiment E, exploratory) | In force | PI (via coordinator, 15:23Z) |

## F-6 in force (power only; decided before any target data exists)
- H-X-01b (A1 vs A0 on unrelated clusters) is **exploratory**. It is reported descriptively and is not part of the confirmatory family. The reason is power alone: its stratum holds about 4 of the 8 clusters, and the exact sign-flip test cannot reach the Holm level there (minimum p = 1/16 = 0.0625). No result has been seen that motivated this.
- The **confirmatory family has 2 contrasts**: H-X-01a (A1 vs A0) and H-X-10 (A1 vs A2-agent). The decisive test stays the exact one-sided sign-flip randomisation test on paired cluster differences, with **Holm over 2**: the smaller p is compared with 0.025 and the larger with 0.05.
- Consequence for the size of the pool: with C target clusters the minimum exact p is 2^-C. For the smaller p to fall below 0.025, C >= 6 (p = 0.0156, all clusters positive); C = 8 allows the top 6 of 256 sign patterns (p <= 0.0234). With C < 6 the confirmatory family is recorded as not run. Thresholds, metric, grid, exclusions and gates are unchanged.
- The same rule applies to Experiment E: E-01b is exploratory, and its confirmatory family is E-01a and E-10 with Holm over 2.
- Vacuity guard (F-4) applies to H-X-10: no non-inferiority finding counts without a passing positive control.

## Conditions released with T-1 (F-7), restated
1. Experiment E is exploratory; v2c stays primary and is never pooled with it.
2. Cluster split by adjacency: tuning half {C-BER, C-SMB, C-TPKT, C-RPCIDL}; reporting half {C-DBWIRE, C-MBAP, C-OPCUA, C-SOCKS}; learner hash frozen before any KB arm run; one KB-arm run on the reporting half per hash; the Theorist re-registers P-E3..P-E8 for 4 clusters by a dated amendment before E code exists.
3. The H-X-06 gate (F-5) is built and its limit registered before E KB arms first run; the E certificate is validated by brute force and Monte Carlo (at least 1e7 strings per sampled template) first; an arm without a validated certificate abstains.
4. The Falsifier makes the A2 mapping table before any E run, with the A2 hash; borderline cases count as not mapped.
5. E-01b is exploratory (F-6).
6. The positive control runs for E; the vacuity guard applies.
7. P-E1 is judged on A0-expr vs A0 (v2c) on the tuning half only until the learner is frozen, then on both halves; abstention counts as recall 0 in both arms.
