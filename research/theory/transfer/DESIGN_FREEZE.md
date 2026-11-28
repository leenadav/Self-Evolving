# DESIGN FREEZE: transfer track experiment (Sonnet 1, 2026-11-28)

**Status:** frozen by the Theorist; the falsifier's confirmation that R1-R4 are applied as intended is **still awaited** (the falsifier accepted revision 2 conditionally on them; I applied them and have not been told they pass). Effective only on that confirmation.

**Frozen** is the content of `TRANSFER_EXPERIMENT_DESIGN.md` (revision 3), `TRANSFER_HYPOTHESES.md` (registry, revision 2 cards, P-S0-01) and `RESPONSE_TO_CHALLENGE.md` at the commit that adds this file
(the commit hash is reported in the PR thread; this file cannot contain its own hash). The falsifier accepted revision 2 conditionally on R1-R4 (`research/falsification/transfer/RESPONSE_REVIEW.md`); all four are applied.

## Frozen
Arms A0-A7 and the no-run-time-LLM rule; the source rule (engine families only, never a target generator, lineage-disjoint, certified before KB entry); primary metric (AULC on the common grid {2, 3, 4, 6}, rho with denominator floor 0.10, raw
difference reported); thresholds as floors 0.10 and 0.05 with the A3/A4 calibration rule; confirmatory contrasts H-X-01a, H-X-01b, H-X-10; safety gates H-X-06 (untouched structured negatives) and H-X-12; decisive inference
(exact sign-flip test on paired cluster differences, Holm over 3); exclusions (ceiling cases); inconclusive-not-supported rule; tiers and their claim limits.

## Not frozen, because they need an external input (the design does not proceed past these)
| Item | Owner | Status |
|---|---|---|
| A2 author | A fresh independent agent (Lee, 2026-11-28); labelled independently agent-authored, not human-authored; a human-authored A2-human may be added later | assigned; not yet built |
| Lineage and cluster map, committed before the KB is built | Falsifier | open |
| Sealed target commitments: v1 `e752164907388f093b6dfa01441bdcd3d8a14e6ebbada9f44c99a76d033f4adf`, v2 `e1b8ce141725a7ea98764969d152552efd6a608700e9f39dc645e7fe7b84acc2` (as reported by the falsifier; unverifiable from this repository) | Falsifier | committed; durable private location for the reveal is Lee's decision |
| Tier 2 targets (outside sources and their clusters) | Falsifier, approved by Lee | approved; targets not yet chosen |
| Loopback software (S2) and public captures (S4) as **sources** (`SOURCE_POOL_PROPOSAL.md`) | Lee | **approved** with separation, provenance and leakage checks; cluster map must be extended first |
| A3/A4 threshold calibration on dev protocols | Engineer, after the harness exists | by rule, value not yet known |
| Approval to build the learner and harness | PI | not requested; **nothing has been implemented** |

## Amendments
After this point a change needs a dated amendment below with its reason, the version it applies to and who approved it. No silent edits to thresholds, metric, grid or exclusions. Amendments:
1. 2026-11-28, Lee (via the coordinator): (a) A2 is authored by a fresh independent agent with no access to the learner, the theory's conclusions or held-out data, and labelled independently agent-authored, not human-authored (design 2.1); results previously labelled "agent stand-in" use this label. (b) Real client and server software in an isolated loopback environment and public sample captures are approved as training sources (design section 3, SOURCE_POOL_PROPOSAL.md), with strict separation of families, implementations, capture sessions and evaluation sources, the falsifier's exclusive control of held-out data, duplicate and leakage checks, and captures treated as untrusted input. Does not change the metric, thresholds, gates or statistics; those frozen items apply unchanged to the larger source pool.
2. 2026-11-28, **PROPOSED, not in force**: amendment T-1 (`AMENDMENT_T1_EXPRESSIVE_PRIMITIVES.md`): a separate, registered experiment with an expressive primitive class available to all arms. The frozen v2c arms remain the pre-registered result and are not replaced. Awaiting falsifier review and PI approval.
3. 2026-11-28: amendment T-1b (`AMENDMENT_T1B_REPORTING_HALF.md`): E predictions re-registered for the 4-cluster reporting half before any E code; the engineer's two implementation limits accepted with conditions; all E results descriptive (4 clusters cannot support a test). Records that the v2c confirmatory family is "not run: instrument insensitive" after its positive control failed.
4. 2026-11-28, **PROPOSED, not in force**: amendment T-2 (`AMENDMENT_T2_COMPLETE_MESSAGE_POOL.md`): a complete-message source pool from loopback daemons, with a pre-check (P0) that must pass before any arm runs. Goes to the falsifier first; frozen v2c ("not run: instrument insensitive") and E ("stopped: instrument limit") results are not replaced.
5. 2026-11-28, **accepted with conditions C1-C5 by the falsifier (F-11); learner renamed v5p; Stage A may start and Stage B is unlocked by the record in T-3 section 8**: amendment T-3 (`AMENDMENT_T3_VARIABILITY_PRIORS.md`): transfer through priors on field variability, with a scratch learner that has the same posterior-based likelihood, a learner-free Stage A mechanism check, positive controls and eleven registered predictions. T-2 stays shelved; frozen v2c and stopped E results are not replaced. Goes to the falsifier first.
6. 2026-11-28: Phase F review (`PHASE_F_REVIEW.md`): after three instrument-insensitive stops, each hypothesis is revised, narrowed, replaced or abandoned, and a headroom-first protocol (oracle check before any KB build) is proposed with seven candidate directions. Proposal for PI and falsifier decision; nothing built.
7. 2026-11-28: transfer track concluded as an instrument limit (`PHASE_F_REVIEW.md`, final): F8 vetoed (F-13), the transfer harness paused; surviving hypotheses named; future directions are headroom-first proposals, none approved. Open math questions contributed to the Fable handoff (`research/theory/transfer/FABLE_CONTRIBUTION_Q-FL-09-14.md` (for the exchange thread to quote in the next handoff)).
