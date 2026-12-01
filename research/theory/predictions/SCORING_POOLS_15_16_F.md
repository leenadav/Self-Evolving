# Scoring: pools 15/16, Amendment F (use-time guard), theorist

**Record.** Scored after the key holder's release `RELEASE_pools1516_F_20261201.txt` (sha256 d2d326f2…, CF audit CLEARED for aggregate counts only; chain record 6118d2b2…). The totals rest on the key holder's computation; I did not recompute them. My F predictions are in `research/theory/USE_TIME_GUARD_AND_IDENTIFIABILITY.md` §3a at commit f2f6d585 (14:24:19Z 30 Nov), committed before the draw (18:40:31Z) and before any step ran, so they are blind. Disclosures in the release: a container reclaim killed both two_edit steps (rerun from scratch, identical inputs); the old run_chain.sh is gone, so "step commands unchanged" is NOT VERIFIABLE; only the key holder read totals before the CF audit.

## 1. What was released (cycles 2 to 4, pools 15 and 16)
Sample: 2 admitted guard uses (pool 15: 1 with |C_t| = 20; pool 16: 1 with |C_t| = 8), 1 correct use lost (pool 15), 0 wrong removed, 0 wrong added, no placebo_g use. Carry: pool 15 1 correct / 0 wrong (309 candidates), pool 16 0 / 1 (133). carry_g: pool 15 0 / 0 (320), pool 16 0 / 1 (133). Guard evaluations 3 (p15: 2, p16: 1); rejected by size 1 (p15); by zero-accept 0; by rate 0. No claim is made that the guard has or lacks value.

## 2. Blind set (f2f6d585)
| Item | Prediction | Released | Result |
|---|---|---|---|
| carry wrong ≥ 2 (pooled) | 0.35 | 1 | no (the 0.65 side) |
| carry correct ≥ 2 | 0.60 | 1 | **miss** (the 0.60 event did not happen) |
| median \|C_t\| of admitted uses | 8, 90% 4 to 16 | 20 and 8 (median 14) | 20 is **outside** the interval; n = 2 |
| any admitted \|C_t\| ≥ 16 | 0.10 | yes (20) | **the 0.10 event happened** |
| rejected by size ≥ one third of evaluations | 0.45 | 1 of 3 | met, exactly at the line |
| at least one rejection by rate | 0.20 | 0 | no |
| at least one rejection with \|C_t\| ≥ 16 | 0.04 | 0 | no (the rate parameter was not tested) |
| wrong among admitted guard uses ≤ 0.1 | 0.75 | 1 of 2 (pool 16 admitted use was the wrong one) | **miss** |
| reading (F.6, pooled) | Supports 0.13; Does not 0.07; Inconclusive 0.80 | **Inconclusive** by the "carry wrong < 2" condition quoted in my file (the formal F.6 verdict is the key holder's and the CF's) | realised at 0.80 |

Not scored: I1 and I2 (no step output in this aggregate; the steps' own results are outside what I was given), I3 (no per-stratum release for F).

## 3. Reading
- The Inconclusive branch happened, as the largest prior mass said. The sample is two admitted uses, so every line above is a count, not a rate.
- Two misses of note: carry produced 1 correct use against my 0.60 for at least 2 (the pair was thinner than the demo suggested), and the one admitted wrong use (pool 16, |C_t| = 8) is the case Claim 2(a) says a zero-accept test at small m can let through (admission probability 0.43 at ρ_t = 0.10, m = 8). One admitted use is not evidence of a rate.
- The 0.10 event (an admitted |C_t| ≥ 16) occurred once, but no rejection by rate happened, so "the rate parameter 1/16 is tested" is still not licensed (the 0.04 I gave it did not happen).
- The loss of one correct use (pool 15, |C_t| = 20, rejected by size on the other evaluation) is, with the 13/14 result, the guard's recurring cost; with 0 wrong removed in this pair there is no net-benefit wording. Over pools 13 to 16 pooled: wrong removed 1, correct lost 3 (descriptive, from the two releases; not a registered pooled statistic).
