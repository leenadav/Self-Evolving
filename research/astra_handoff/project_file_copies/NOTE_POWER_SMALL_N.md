# E2E-1 at n = 4 to 6 remaining gaps: what k of n can and cannot support (math lane, 1 Dec 2026)

**Setting.** The exclusion rule keeps a gap only if it is observable (n_trig ≥ 8 unique arm-visible triggering inputs)
and reachable (the true fix ranks ≤ 200 in the shared M2 list). At least 4 gaps across at least 3 families must
remain. Every arm runs on the same n gaps, so arm comparisons are **paired**. Exact computations, no normal
approximation. No hidden data was used.

## 1. One arm, k of n solved: exact 95% Clopper–Pearson intervals

| k \ n | 4 | 5 | 6 |
|---|---|---|---|
| 0 | 0 – 0.60 | 0 – 0.52 | 0 – 0.46 |
| 1 | 0.01 – 0.81 | 0.01 – 0.72 | 0.00 – 0.64 |
| 2 | 0.07 – 0.93 | 0.05 – 0.85 | 0.04 – 0.78 |
| 3 | 0.19 – 0.99 | 0.15 – 0.95 | 0.12 – 0.88 |
| 4 | 0.40 – 1 | 0.28 – 1.00 | 0.22 – 0.96 |
| 5 | | 0.48 – 1 | 0.36 – 1.00 |
| 6 | | | 0.54 – 1 |

**Reading.** Every interval is at least about 0.45 wide. Even n of n solved bounds the rate only above 0.40
(n = 4) to 0.54 (n = 6). So k of n is a **count on this environment**, not a rate. This agrees with v9 §10: "any
rate" is not licensed. The count statement ("closed X of n gaps") is exact and needs no interval.

## 2. SYSTEM minus a baseline at n = 6 (paired, the same gaps)
The exact test is the sign (McNemar) test on discordant gaps: gaps one arm closed and the other did not. Concordant
gaps carry no information. Let b be the gaps SYSTEM closed and the baseline did not, and c the reverse.

| Discordant, all one way (b, c = 0) | One-sided p | Two-sided p |
|---|---|---|
| 4 | 0.0625 | 0.125 |
| 5 | **0.031** | 0.0625 |
| 6 | 0.016 | **0.031** |

**Smallest distinguishable difference at n = 6:**
- One-sided 5%: SYSTEM closes at least 5 gaps that the baseline misses, with none the other way. That is a
  difference of at least 5/6 ≈ 0.83 in closed share, for example 5 of 6 against 0 of 6.
- Two-sided 5%: 6 of 6 against 0 of 6, a difference of 1.0.
- Any single gap the other way (c ≥ 1) puts both out of reach at n = 6.

For comparison, an unpaired Fisher test, which would be the wrong analysis here, would need 4 vs 0 one-sided
(p = 0.030). The paired test is stricter because concordant gaps drop out.

**At n = 4 or 5 no one-sided 5% paired difference is reachable** except 5 of 5 against 0 of 5 (p = 0.031).
At n = 4 even 4 against 0 gives p = 0.0625.

**Multiplicity.** SYSTEM is compared with 5 or more baselines. Bonferroni at 0.05/5 = 0.01 needs 7 discordant
gaps one way (0.5^7 = 0.0078), which is more than n = 6. **No SYSTEM-vs-each-baseline claim survives correction at
n ≤ 6.** Only a pre-named single comparison, the strongest baseline in P4, can reach 5% at all, and only at
5–6 vs 0.

## 3. What the remaining set can and cannot support

| Can support | Cannot support |
|---|---|
| Exact counts per arm ("closed 3 of 5, from 3 families, 0 wrong admissions") | Any closed-rate estimate narrower than ±0.45 |
| A single pre-named contrast vs the strongest baseline, only if 5–6 gaps are discordant and all favour SYSTEM | "SYSTEM is better than baseline X" for X among several baselines |
| Falsifying "SYSTEM never closes a gap" (any k ≥ 1) | "not worse than the baseline" as evidence of equivalence: at n = 6 a true deficit of 0.5 is not detectable (a 3-vs-0 deficit has one-sided p = 0.125) |
| Wrong admissions as counts (0 of D decoys) | A wrong-admission rate: 0 of 6 decoys bounds the rate only below 0.46 |

**Consequences for the prereg (proposals only).**
- P4's "not worse" should be read as "no significant deficit at n", with the sentence that a deficit of up to
  about 4 of 6 gaps would not be detected.
- The superiority label should name one contrast in advance and state the 5-of-6 threshold.
- The report should give k of n per arm with the Clopper–Pearson interval beside it, and never a rate in the
  headline.
