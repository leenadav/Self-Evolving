# Library: blind predictions for sealed pools 13 and 14 (Amendment E: contrastive-guarded host refit vs unguarded vs random-contrast placebo) (theorist)

**Record.** Written before the key holder releases any pool 13 or 14 total, after Amendment E1 was merged in #318 (2a491c15). Inputs: the demo numbers quoted in E1 (E2 accepted 7, 6 right and 1 wrong; the guard E3 gave 6 covers and 0 wrong; the random-contrast placebo E4 accepted 0), my D predictions for |F| (pools 11/12), and the released-totals series for pools 5 to 10. I read no sealed task and no 13/14 output. CMIN 4 and RATE 1/16 were tuned on the demo, so the demo contrast is shrunk hard below. Scored per item after the release, in a later commit.

## 1. The comparison set F (tasks with a false negative)
- Pooled |F| over 13 and 14: median 28, 90% interval 14 to 50 (reused from D). P(pooled |F| < 8) = 0.02.

## 2. Arms on F, pooled
- **E2 (unguarded refit) accepted:** median 6, 90% interval 1 to 16.
- **E2 wrong** (train true, all false): median 1, 90% interval 0 to 5. **P(E2 wrong >= 2) = 0.40.** This is the main risk: the demo had 1 wrong in 7, and E.6 needs at least 2 wrong for any verdict other than Inconclusive.
- **E2 all (covers):** median 4, 90% interval 0 to 12.
- **E3 (guarded) accepted:** median 4, 90% interval 0 to 12. **E3 wrong:** median 0, P(E3 wrong = 0) = 0.65.
- **E3 wrong-refit rate (wrong / accepted) <= 0.1:** 0.60 (undefined, counted as met, if E3 accepts nothing: 0.04).
- **E3 keeps at least 75% of E2's covers:** 0.55 (demo 6 of 6, but CMIN 4 sheds tasks with a thin near-miss set C; I expect that loss to show up out of sample).
- **E4 (random-contrast placebo) accepted:** median 1, P(E4 accepted <= 1) = 0.70. E4 wrong rate is not predicted to be lower than E3's: P = 0.50.
- **Paired counts, pooled:** wrong removed by the guard median 1; covers lost to the guard median 1; E3 wrong median 0.

## 3. Readings (E.6)
- Replicates (E2 wrong >= 2, E3 wrong <= floor(E2 wrong / 2), E3 all >= 0.75 x E2 all): 0.22.
- Does not replicate (E2 wrong >= 2 and E3 wrong >= E2 wrong, or E3 all < 0.5 x E2 all with E2 all >= 4): 0.18.
- Inconclusive (including E2 wrong < 2 and pooled |F| < 8): 0.60.
- The pair is spent if E2 wrong < 2; I accept that the amendment has this power limit, and I put 0.55 on E2 wrong < 2 given the demo rate, in line with P(E2 wrong >= 2) = 0.40 plus the small-count noise.

## 4. What would make these wrong
Few false-negative tasks in 13/14; a generator mix where near-miss sets C are mostly under 4 (the guard then admits little and E3 all drops, a does-not-replicate by the cover clause); masks shared by every probe of a stage, where the placebo does as well as the guard; CMIN 4 and RATE 1/16 failing out of sample; counts so small that one task moves a rate by 0.2 to 0.3.
