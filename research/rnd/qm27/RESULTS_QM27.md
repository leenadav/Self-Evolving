# Q-M-27 results, as pre-registered: **SUPPORTED**

Prereg `PREREG_QM27.md` rev 1 was committed in `0b5fc3b` at 21:09:53 UTC, with `qm27.py` and `weights.json` hashed,
before any test bundle existed. The test bundles (seeds 12, 13 and 14) were built afterwards, and the sidecar verified
OK before the run. LLM off, zero spend, no key, no oracle server. The generator's key directories were deleted unread.
The output is `results/test_eval.json`.

## Primary: LEARNED against RANDOM, 84 test tasks
Six tasks have no disagreeing passive label. They are excluded, as pre-registered.

| Arm | Mean rank of the first gap site | Ratio to RANDOM | Wins / losses vs RANDOM | Sign p (one-sided) |
|---|---|---|---|---|
| RANDOM, (H+1)/(g+1) | 24.13 | 1 | | |
| **LEARNED** | **12.68** | **0.525** | **72 / 12** | **< 1e-5** |
| HAND, ACQ-1's frozen pool prior | 21.39 | 0.887 | 45 / 36 | 0.19 |
| COUNT, Dirichlet shape counts as in #229 | 21.20 | 0.879 | 53 / 30 | 0.008 |
| Node-id order, no prior | 19.75 | 0.818 | 50 / 32 | 0.03 |

- LEARNED beats HAND on 64 tasks and loses on 14, and beats COUNT 58 to 15. Both one-sided sign tests give p < 1e-5.
- On LEARNED, the median H is 37 and the median rank is 6. The gap site is within the first 8 candidates on 60% of
  the tasks.
- The predicted ratio was 0.45 to 0.7, and the result is 0.525.

## What it means
- **A prior learned across tasks halves E[rank]** on fresh tasks of the same generator: about 0.53·(H+1)/2. By M09
  Prop 2, the break-even becomes ρ·H_eff ≈ 0.53 × 37 ≈ 19.5, against 1/β ≈ 42. This generator moves to the active
  side, but only with knowledge carried across tasks. That is the cumulative-learning claim in its smallest testable
  form.
- **ACQ-1's hand prior is no better than source order.** Its ratio is 0.887, against 0.818 for node-id order. On
  this generator, the hand-written gap-aligned ranking carries no information. The learned weights put most of their
  value on traffic mass and on whether ordinary inputs avoid the site. They also give weight to the operand type
  (Call and Name count against, BinOp:Add counts for).
- **The count prior over code shape alone gets little** (0.88). Shape counts only help when they are combined with
  the traffic statistics.

## Limits
- The sites come from the passive labels, not from the key.
- Rank is not calls. Site-level calls also depend on which value is queried first.
- It is a single generator, so this is not transfer.
- The end-to-end test is an ACQ-1-style run with the learned order against the frozen-A0 P arm. That needs its own
  prereg, on seeds that are not 11 and not 12 to 14.

## Site anchor, reconciled with the key holder (29 Nov, 22:10 UTC)
- **This file's anchor**, as PREREG_QM27 §2 states, is the gap site: T's decisive comparison (a comparison node id)
  on the labels.json entries whose label differs from T's. That is the passive-label view, with no key. On all 84
  test tasks it gives exactly one gap site. With this anchor, LEARNED ranks the gap site first on **13 of 84** and in
  the top 10 on **55 of 84**.
- **The key holder's anchor** is score.py's key_site: the modal decisive line over the key's gap inputs, matched by
  exact line. With that anchor, the same export (`learned_top10.jsonl`, 6291413e…) scores top-1 on **17 of 84** and
  top-10 on **62 of 84**. NOTRAFFIC scores 6 and 60.
- The two anchors differ in two ways:
  - (i) a passive label can hit a gap input whose decisive comparison is not the modal one;
  - (ii) line matching credits a different node on the same line.
  The passive anchor is the stricter of the two here. The mean-rank ratio of 0.525 and the sign test use the passive
  anchor and stand as pre-registered. Numbers that involve the key are the key holder's.
