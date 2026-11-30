# V11 on 200 development tasks: result (independently agent-authored, not human-authored)

**V11 FAILS.** Frozen rule rev 2 (`FREEZE_V11.json`, checked before scoring: rule b6c14ad0, b_v11 35dc244f, b_v11g 62149978, scorer a02ac46f), plan `V11_200_PLAN.md` committed with the 200 seeds (10001 to 10200) before any bundle was built; 200 of 200 bundles built, no exclusions, all 200 are in the relabel stratum (32 families). Both legs reported separately; the rule says V11 FAILS if either fails.

| Leg and test | hit rate | chance | excess (hit - chance) | 95% family bootstrap | design effect | n to exclude +0.10 | reading |
|---|---|---|---|---|---|---|---|
| B-V11g, top-1, g-site chance (1/G) | 0.090 | 0.033 | +0.057 | [+0.023, +0.095] | 0.85 | 169 | **FAIL** |
| B-V11g, top-10, g-site chance (min(10,G)/G) | 0.380 | 0.327 | +0.053 | [-0.026, +0.131] | 2.21 | 545 | pass (no detectable excess) |
| B-V11, top-1, all-site chance (1/M) | 0.065 | 0.025 | +0.040 | [+0.009, +0.076] | 0.96 | 66 | **FAIL** |
| B-V11, top-10, all-site chance (min(10,M)/M) | 0.350 | 0.245 | +0.105 | [+0.021, +0.191] | 2.36 | not reachable (excess is above +0.10) | **FAIL** |

What this means, stated plainly:
- A traffic-only ranker that never reads the engine, labels, spec or key finds the gap site at top-1 about 2 to 3 times as often as a uniformly random order, on both legs (B-V11g 0.090 against 0.033; B-V11 0.065 against 0.025), and at top-10 about 0.10 above chance over all sites. The tests are correlated and the rule's nominal false-fail rate is about 10% over the four, so three FAILs out of four is not a one-test accident, but the evidence is not large: the lower bounds are +0.023, +0.009 and +0.021.
- Per the rule and the CF's reading, a V11 FAIL means the generator leaks the gap through traffic statistics (the S-ref condition of the prereg), a finding about the generator and not a rule error. I did not change the rule, the code or the task set after seeing data.
- Not tested here, so not claimed: which traffic feature carries the signal (B-V11's score is a naive Bayes over length, byte histogram and field shape), and whether the leak is large enough to matter for any arm's score.
- The B-V11g top-10 leg passes with a wide interval (n needed 545), so it is read as "no detectable excess", not as evidence of none.

Files: `RESULT_V11_200.json` (the scorer's report with per-task rows), `tasks200.json`. Bundles were built at `/tmp/bv11_200` in this container (not committed: keys are inside); regenerate with `V11_200_PLAN.md`'s settings.
