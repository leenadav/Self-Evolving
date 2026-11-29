# Relation experiment: results (as pre-registered; prereg sha256 50a93ed9…661b)

Run: 100 E1 development tasks (seed 7, none skipped), 3 probe seeds, zero LLM spend, no hidden data read by the program. `results/rows.json` (sha256 `c5e81eb6e0bb87b56a0f9263dd2220aef5655cc4e5a18d2a86b9f58eda91ecef`), `results/analysis.txt` is the output of `analyse.py`.

**Verdict (primary, the 40 tasks whose layout has an admitted relation): NO DETECTABLE EFFECT.** B (learned relations) versus A (raw probes): paired difference -0.013 bits of log2 check calls, 95 % CI [-0.040, 0.000]; both conditions reach the first accepted candidate in a median of 1 check call. The sample could have detected about 0.03 bits. Secondary (all 100 tasks): -0.005 bits, CI [-0.016, 0.000], also no effect.

| Condition | mean log2 checks (primary) | median checks | coverage within 100 checks | mean harm |
|---|---|---|---|---|
| C0 reference, space order | 8.77 | 502 | 0.125 | 0.00003 |
| A, raw neighbour probes | 0.18 | 1 | 1.000 | 0.00003 |
| B, learned relations | 0.19 | 1 | 1.000 | 0.00003 |
| P, shuffled relations | 3.28 | 103 | 0.675 | 0.00003 |

Reading it:
- The probe construction itself is worth about 8.6 bits over the space order (C0 to A), but the learned relations add nothing on top of it: A is already at the floor of 1 check, so there is no room (the ceiling the prereg warned about). The probe score is partly a surrogate for local gate S4, and that is why A is so cheap; the probe evaluations (about 385,000 per task) are local work that the check-call count does not charge, so the 8.6 bits are not a free gain.
- Wrong relations hurt: P is 3.09 bits costlier than B (CI [2.17, 4.07]), because a wrong length window makes every probe malformed and the score carries no information. So a relation has to be right to avoid harm, and it is not needed to reach the floor here.
- Space size (N median 1206) and the number of locally passing candidates (median 2) are the same in every condition; harm is identical to four decimals in every condition.
- The decision rule's conditions for HELP (difference at least 0.5 bits) were not met by a wide margin; the CI for A minus B reaches 0, never above it.

Limits: both learned relations are length relations, and mutated probes keep most inputs well formed even without repair, so this task family gives relations little to do; it does not show that relations never help a repair. A different use (as value constraints, or on tasks built around length or checksum dependence) was not tested.
