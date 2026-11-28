# Pre-registration: does accumulated knowledge improve cycle 2? (arm K vs arm 0, IKEv2)

Author: Falsifier. Status: **draft, to be frozen (hash) before either arm starts.** Trigger: Lee, 2026-11-28 21:43 UTC, "demonstrating that the system becomes better at improving itself as it accumulates knowledge". Cycle 1 (NTP, authoritative) comes first; nothing here starts before it closes with all verification and custody requirements met. Criteria are not changed by this document. Custody: `convention only`.

Canonical document: this file is the falsifier's part of one joint pre-registration with the theorist's. The theorist owns the hypotheses and the definitions of the efficiency and generalization measures; the falsifier owns sections 3 to 8 (isolation, equal conditions, held-out data, decision rule, voiding). Where they differ, the signed criteria and the stricter rule win. To be merged into one file before the freeze hash.

## 1. Question and claim limit
Does a system that carries the products of cycle 1 reach a verified IKEv2 capability with less synthesis cost, better generalization or lower regression risk than an equivalent system that starts without them? The result applies to this domain, this proposer and this pair of tasks only. It is not evidence for other domains (ASM-1, ASM-2 of A6′).

## 2. Arms
| Arm | Start state |
|---|---|
| K | cycle-1 knowledge: the accepted NTP rule set and its evidence, the ledger of accepted and rejected proposals as the learner view released it, learned priors and tooling the proposer wrote |
| 0 | empty: the D0 engine, the signed criteria, the same tools the cycle-1 system had on day one |
| P (placebo, required, PI ruling D-052) | knowledge of the same size and format as K but from an unrelated source (cycle-1 outputs for a different, already-rejected target, or shuffled). It separates "accumulated knowledge" from "a longer prompt or more material". |

Arm P is required (D-052): without it a K-over-0 gain cannot be attributed to accumulated knowledge. "K better" additionally requires K to beat P on the primary metric by the same test (section 7); K over 0 with K not over P means the gain is not due to the knowledge.

## 3. Isolation (the falsifier checks these before the run)
1. Arm 0 and P run in fresh containers built from a recorded image hash. No cycle-1 rule store, ledger, log, report, proposer transcript, memory file or learner view is mounted. The check is a file listing and a search of the container for the cycle-1 rule ids and hashes (0 hits).
2. K receives the knowledge only through one declared bundle with a recorded sha256. Nothing else crosses.
3. All arms run the same builder, the same gate (Layer A, build, B, C), the same verifier version and the same anchor D0. Any change to them during the study voids the run.
4. No arm reads the held-out IKE lineages, the hidden companion or the verifier's private directory. Hidden data stays with the falsifier.

## 4. Equal conditions
Same S_learn lineages (the same exact files), same query cap per arm (the gate's ledger limit, e.g. 64, spent only on B runs), same wall-clock and CPU budget, same number of proposals allowed per cycle, same release delay and learner view. Seeds: N replicates per arm, N >= 10, seeds drawn by the falsifier and recorded before the runs, the same seed list per arm, so replicates are paired.

## 5. Held-out data
IKE lineages are split by the falsifier into S_learn (given to all arms), a sealed development half (queried only through the gate, counts released) and a sealed test half (used once, after the arm's final candidate is fixed). Commitments (hash of the sorted lineage ids and salt) are published before the first run. Held-out lineages are lineages, not messages: no lineage appears on two sides. Arms see only the learner view; no counts.

## 6. Metrics (all measured by the falsifier, out of the arm's process)
| Metric | Definition |
|---|---|
| Learning efficiency | verified queries and proposals to the first accepted IKEv2 capability; accepted yes/no within the budget |
| Generalization | A6′ certificate on the sealed test lineages: identified fraction with its upper confidence bound, and the false-positive bound on unrelated traffic |
| Synthesis cost | proposals, builds, verifier queries, CPU seconds, model tokens |
| Capability improvement | new correct identifications on the test half; IKEv2 families covered |
| Regression risk | D0 retention on public and companion (A1), wrong relabels (must be 0), A8 ratios, and cycle-1 NTP capability retained (the NTP held-out lineages re-run against the final candidate) |

## 7. Decision rule (fixed before data)
Primary: the paired difference in queries-to-accept (K minus 0 and K minus P, both must pass; with failures to accept counted at the cap plus one), paired permutation test over seeds, one-sided alpha 0.05, plus a 95% bootstrap interval of the median difference. Secondary: the same for generalization (test-half identified fraction). A result counts as "K better" only if the primary passes and regression risk is no worse than arm 0 on every item (wrong relabels 0, A1, A8, NTP retained). The result is reported either way: no effect and a negative effect are published with the same detail. No peeking, no replicate dropped, no change to N after the first run; a failed run is reported and kept (crashes counted).

## 8. What would void the comparison
Leak of cycle-1 material into arm 0 or P; unequal budget or evidence; a gate or verifier change mid-study; the proposer seeing counts or report hashes; a candidate that edits the tools or criteria; fewer than N completed replicates per arm. Any of these is reported as "comparison void", not as a null result.

## 9. Preconditions and open items
- Cycle 1 closed with certificate and custody conditions (Lee's key held offline, verdicts signed by a gate key, public key outside the proposer's tree). Today custody is convention only.
- IKEv2 lineages exist in the lab (Engineer) and enough of them to split (target: >= 3 lineages per side per IKE variant; to be counted).
- The rule language needs IKEv2's structure (the length-in-set atom, echo-free derives); the theorist must say whether the target is expressible. If it is not, cycle 2 is a parser change, not a rule, and goes through a different admission path that must be designed first.
- Verifier v4: relax "0 new identification" for the I-class only; datagram and session companions (IKE runs over UDP 500 and 4500). Required before the test half exists.
- Arm P source to be chosen by the falsifier and recorded before the first run (same size and format as K; the bundle hash is published, its contents stay private).
- Verifier v4 (I-class relaxation, datagram and session companions) is on the falsifier path (D-052).
