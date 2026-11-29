# Q-M-27 refits: code-only and traffic-derived feature groups (prereg note)

Written and committed before either refit is run (29 Nov 2026, about 22:08 UTC). It is descriptive R&D, not decisive.
The method is the frozen `qm27.py`: same learner, same L2, epochs and rate, training seeds 5 to 7, test seeds 12 to
14 (84 tasks), and the same rank ratio against random.

| Refit | Features kept (plus bias) | Predicted ratio (math lane) |
|---|---|---|
| (a) code-only | the op=, opnd=, const= and loop= shape indicators, and pos | 0.85 to 0.9 |
| (b) traffic-derived | near, near_inf, depth | about 0.7 |

**Why.** `near` comes from the passing values in traffic.jsonl, so it reads the planted value recipe table
(v-next, v-sibling), and `depth` also comes from traffic. So the 0.682 "no traffic" refit was not code-only.

**Reading.**
- (a) near 1 means T's code alone carries little site information.
- (b) near 0.682 means that refit's gain came from near and depth, which are traffic-derived.

Both refits are reported whatever they show. Script: `refit_groups.py`.
