# Library: blind predictions for sealed pools 11 and 12 (Amendment D: host-only mask refit, placebo, borrowed arm) (theorist)

**Record.** Written before the key holder releases any pool 11 or 12 total, after Amendment D1 was merged in #314 (20167d8a). Inputs: the demo numbers quoted in D1 (9 demo tasks with false negatives that A's steps left open; D3-style mask refit covered 6, holdout 6/6; the borrowed operator covered 5, holdout 5/7; the label-shuffled placebo covered 0) and my own released-totals series for pools 5 to 10. I read no sealed task and no 11/12 output. D's own parameters (KMIN 4, the three-value limit) were set after seeing the demo masks, so the demo gain is shrunk hard below. Scored per item in a table after the release, in a later commit.

## 1. The comparison set F (tasks with at least one false negative, per D.5)
Demo: F was 9 of the 18 tasks open after A's steps. On pools the input (tasks A step 7 leaves uncovered) is expected at 30 to 45 per pool.
- F share of input: median 0.45, 90% interval 0.25 to 0.65.
- Pooled |F| over 11 and 12: median 28, 90% interval 14 to 50. P(pooled |F| < 8, so every D reading is Inconclusive by the floor) = 0.02.

## 2. Arms on F, pooled
- **D3 (host mask refit) covers (`all`):** median 5, 90% interval 1 to 15 (cover rate on F: median 0.18, 90% 0.04 to 0.40; demo 6 of 9 was tuned on the demo). P(D3 `all` ≥ 3) = 0.72.
- **D3 holdout pass rate (`all`/`train`) ≥ 0.7, given D3 `train` ≥ 3:** 0.65.
- **D4 (label-shuffled placebo) covers:** median 1, 90% interval 0 to 5. P(D4 `all` ≤ 1) = 0.60. The placebo is informative where a masked field is shared by all probes of a stage (D.1), so a placebo cover of 2 or more is not unlikely.
- **D2 restricted to F (borrowed arm) covers:** median 3, 90% interval 0 to 9 (demo 5 of 9).
- **D5 (host constant only, descriptive) covers fewer than D3:** P = 0.80.
- **D3 covers at least as many of F as D2 (`all`):** 0.55.

## 3. Readings (D.6)
- D3 replicates (H-M-21: `all` ≥ 3, holdout ≥ 0.7, and D4 `all` ≤ D3 `all` / 3): 0.33.
- D3 does not replicate (`train` ≥ 3 with holdout < 0.5, or D4 `all` ≥ D3 `all` with D3 `all` ≥ 1): 0.20.
- Inconclusive (including D3 `train` < 3): 0.47.
- Host versus borrowed (descriptive): "host-only matches borrowing" 0.50; "borrowing adds" (D2 only ≥ 2 and D2 only > D3 only) 0.25.
- Paired counts between D3 and D2 over F, pooled: both median 2, D3 only median 3, D2 only median 1, neither the rest.

## 4. What would make these wrong
A different generator mix in 11 and 12 (few false-negative tasks); masks that are shared by every probe of a stage, which lets the placebo cover as well as the real run (then D4 is high and H-M-21 fails on the placebo clause, not the host clause); KMIN 4 and the three-value limit failing out of sample, since they were set on the demo; very small counts, where one task moves a rate by 0.2 to 0.3.
