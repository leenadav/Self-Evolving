# V11 diagnostic ablation: result (EXPLORATORY, dev data only; independently agent-authored, not human-authored)

Plan and code `V11_ABLATE_PLAN.md`, `v11_ablate.py`, committed before the run (c972991). Same 200 bundles as `RESULT_V11_200` (seeds 10001 to 10200). FULL reproduced the stored B-V11 and B-V11g ranks exactly (asserted). No verdicts; nothing here changes V11's FAIL or becomes a baseline.

Paired excess over chance, 95% family bootstrap (g = B-V11g leg, a = all-site leg):

| Variant | g top-1 | g top-10 | a top-1 | a top-10 |
|---|---|---|---|---|
| FULL (B-V11) | +0.057 [+0.023, +0.095] | +0.053 [-0.026, +0.131] | +0.040 [+0.009, +0.076] | +0.105 [+0.021, +0.191] |
| DROP_LEN | +0.062 | +0.058 | +0.040 | +0.110 |
| DROP_HIST | +0.072 | +0.068 | +0.045 | +0.115 |
| DROP_SHAPE | +0.057 | +0.053 | +0.040 | +0.095 |
| ONLY_LEN | +0.072 | +0.068 | +0.045 | +0.115 |
| ONLY_HIST | +0.062 | +0.048 | +0.040 | +0.105 |
| ONLY_SHAPE | +0.072 | +0.068 | +0.045 | +0.115 |
| *post hoc, not in the plan:* NO features (kind prior only) | +0.072 [+0.027, +0.124] | +0.068 [-0.010, +0.146] | +0.045 [+0.009, +0.086] | +0.115 [+0.034, +0.199] |

Reading under the rule fixed before the run: **no single feature group carries the excess in the sense of the plan** (every ONLY variant keeps all of it, and no DROP variant loses any of it). The stronger statement the table supports is that **none of the three surface-feature groups contributes anything**: ONLY_LEN, ONLY_SHAPE, DROP_HIST and the post-hoc variant with no surface features at all give identical numbers. With uninformative features B-V11's score reduces to the kind's share of the tagged traffic, so **the excess comes from the traffic frequency of each site's kind (rare kinds ranked first), not from length, histogram or shape**. The gap kind is rarer in the traffic than the average kind, which is a property the task design can produce directly (the gap's mass is set by beta, with kinds fitted from the dispatch tag), so whether this is "a leak" or a consequence of how beta is set is a question for the CF and the generator's owner; this diagnostic does not decide it.

Limits: the post-hoc row was added after the main table was seen (it is flagged); 28 plan tests plus 4 are uncorrected; the finding concerns B-V11's own fitting (kinds defined by the tag byte) on these 200 bundles only. It must not be turned into a frozen baseline after the fact; a new named baseline would need to be defined before anything is scored against it, on fresh seeds.
