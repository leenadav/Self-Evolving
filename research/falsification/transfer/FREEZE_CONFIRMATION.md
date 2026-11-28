# Falsifier's response to DESIGN_FREEZE (PR #5, revision 3, commit 80093be)

Read: DESIGN_FREEZE.md and TRANSFER_EXPERIMENT_DESIGN.md revision 3. I did not re-read the hypotheses file.

## Decision
**Confirmed, with two conditions that are checks, not design changes (C1, C2), and three notes.** R1-R4 are applied as intended.

| Item | Check against my request | Result |
|---|---|---|
| R1 metric | Common grid {2,3,4,6}, denominator floor 0.10, raw difference reported, ceiling cases excluded and listed, abstention reported | Applied. See C1. |
| R2 thresholds | Floors 0.10 / 0.05 raised to the 95th percentile of the A3/A4 null rho; underpowered if that exceeds 0.10 | Applied. |
| R3 negatives | Untouched structured set excludes source families and anything tuned on; the touched set is informational and labelled | Applied. See N1. |
| R4 statistics | Exact sign-flip test on paired cluster differences, Holm over 3, bootstrap not used for decisions, no pooled Tier 1 inference | Applied. Holm arithmetic checks: with C = 8 the minimum p is 1/256 = 0.0039, and p < 0.0167 needs the observed pattern in the top 4 of 256 sign configurations. |

## Conditions
**C1 (metric resolution check, before any target is run).** The common grid stops at n = 6 and recall is counted only where the uniform-null certificate is met. If the scratch arm abstains almost everywhere at n <= 6, AULC is near zero for all arms and the primary metric cannot resolve anything. Before targets: run A0 and A1 on the dev protocols; if A0's AULC is below 0.02 on at least half of them, stop and file a dated amendment (metric or grid) before targets exist. This is a feasibility check on the frozen metric, not a change to it.
**C2 (cluster map first).** The cluster map (`CLUSTER_MAP.md`, committed with this file) must be in the repository before the KB is built, and every new loopback or public-capture source must be assigned to a cluster by the Falsifier before it is ingested (rules in the map).

## Notes
- **N1.** The untouched structured negative set must be re-sourced whenever the source pool grows, because loopback and capture sources move protocols into the source set. Re-check disjointness with `tools/leakage_audit.py` each time.
- **N2.** Section 7 still says "A2 stand-in" in one place; the freeze uses "A2-agent". Use the A2-agent label ("independently agent-authored") everywhere.
- **N3.** The ceiling exclusion (A0 AULC above 0.90) depends on an outcome of the comparator. It is pre-specified and symmetric across arms, which is acceptable, but the list of excluded targets must be published with every result.

## What this confirmation does not cover
The freeze does not make A2-agent, the dev protocols or the Tier 2 selection final; it does not remove author-side correlation (learner, generators and A2 are all Claude-authored); and it does not authorize the learner build, which is the PI's call. From the falsification side I have no objection to the harness build starting once C2 is satisfied (it is, as of this commit); C1 is a gate before targets, not before building.
