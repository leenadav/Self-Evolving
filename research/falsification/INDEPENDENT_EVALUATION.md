# Independent evaluation plan (draft skeleton)

Status: plan only. Nothing has been run.

## Confidentiality
Protocol specifications, trace generators and held-out data **are not committed to this repository**, so the implementation agent cannot see them. This file records the design and the commitments only. The held-out material is kept by the falsifier track and revealed after the engineer's results are frozen, via a hash commitment (hash of the held-out manifest published in advance; contents disclosed afterwards).

## Held-out design (categories, no specs)
| Set | Purpose | Expected correct behaviour |
|---|---|---|
| H1 novel plaintext protocols, simple (magic/length framed) | Does anything beyond LCP help? | detect |
| H2 novel plaintext protocols, multi-message state-dependent | Does automata learning add value? | detect or abstain |
| H3 equivalence pairs (CE-08) | Observational ambiguity | `ambiguous` |
| H4 mutated known protocols (CE-04b) | Novelty precision | not flagged as novel |
| H5 encrypted/compressed payloads (CE-07) | Scope honesty | abstain |
| H6 poisoned training sets (CE-06) | Robustness | zero collateral |
| H7 existing-family regression corpus | Non-regression (F-03) | byte-identical |
| H8 adversarial budget inputs (CE-10) | Hard constraints | within budget |

Each set uses at least two independent generators with different idioms, and (where lawful) public real captures.

## Commitments before any run
1. Metrics: precision, recall, FPR, abstention rate, per-flow time and memory, module size.
2. Pass/fail thresholds per hypothesis, fixed in advance and reviewed against the theory track's testable predictions (Phase B step).
3. Report negative results with the same prominence.
4. I will not modify the engineer's implementation or evaluation criteria; disagreements are filed as findings.

## Open items for Phase B
- Read the theory track's hypotheses (H-ids) and map each to an experiment E1..E11 from FALSIFICATION_REPORT.
- Decide legal sources of real captures.
- Complete the prior-art reading listed under F-14.
