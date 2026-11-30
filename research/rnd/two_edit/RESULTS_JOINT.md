# RESULTS_JOINT: joint versus label-decomposed search (demo pool, M15 Proposition 1)

Prereg: PREREG_JOINT.md, frozen at 13:29:01Z before the runs. Outputs: results/joint_<task>.json and their logs.

| Task | Decomposed (Σr checks) | Predicted joint checks | Joint result |
|---|---|---|---|
| te253fe94fe1b | 75 | 238,040 | capped, not covered |
| t3ec6f18d1272 | 382 | 1,509,551 | capped, not covered |
| t68f9f1e7cf22 | 7,341 | ~27.2 million | capped, not covered |
| td73e9e529efc | 10,947 | ~32.8 million | capped, not covered |
| t614b4cf4bb72 | 13,712 | ~50.7 million | capped, not covered |

**P1 hit.** The joint search covers 0 of 5, and all 5 hit the cap. The per-label search covers all 5 with at most
13,712 checks. P2 is checked only through P1, as preregistered: no pair passed training before the cap.

Recording detail: each run logs 120,001 checks. The cap test fires on the check after the 120,000th. This does not
affect any reading.

Reading: on the demo's two-label tasks, partial credit per label turns a product-sized search (2×10⁵ to 5×10⁷) into a
sum-sized one (75 to 13,712). That is a difference of 3 to 4 orders of magnitude, consistent with M15 Proposition 1.
It is a demo check of a textbook argument, not evidence about fresh pools.
