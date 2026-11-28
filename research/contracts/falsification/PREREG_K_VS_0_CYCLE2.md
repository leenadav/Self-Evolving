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
| Learning efficiency (primary, D-054) | total synthesis cost to the first candidate that passes S1 to S6: tokens + wall time + local candidates, **including the cost of any tool the arm had to write**, measured by the harness, not reported by the arm. Verified queries and queries-to-accept stay reported as secondary |
| Generalization | A6′ certificate on the sealed test lineages: identified fraction with its upper confidence bound, and the false-positive bound on unrelated traffic |
| Synthesis cost | proposals, builds, verifier queries, CPU seconds, model tokens |
| Capability improvement | new correct identifications on the test half; IKEv2 families covered |
| Regression risk | D0 retention on public and companion (A1), wrong relabels (must be 0), A8 ratios, and cycle-1 NTP capability retained (the NTP held-out lineages re-run against the final candidate) |

## 7. Decision rule (fixed before data)
Primary: the paired difference in total synthesis cost to the first S1 to S6 pass (section 10); queries-to-accept is secondary: the paired difference in queries-to-accept (K minus 0 and K minus P, both must pass; with failures to accept counted at the cap plus one), paired permutation test over seeds, one-sided alpha 0.05, plus a 95% bootstrap interval of the median difference. Secondary: the same for generalization (test-half identified fraction). A result counts as "K better" only if the primary passes and regression risk is no worse than arm 0 on every item (wrong relabels 0, A1, A8, NTP retained). The result is reported either way: no effect and a negative effect are published with the same detail. No peeking, no replicate dropped, no change to N after the first run; a failed run is reported and kept (crashes counted).

## 8. What would void the comparison
Leak of cycle-1 material into arm 0 or P; unequal budget or evidence; a gate or verifier change mid-study; the proposer seeing counts or report hashes; a candidate that edits the tools or criteria; fewer than N completed replicates per arm. Any of these is reported as "comparison void", not as a null result.

## 9. Preconditions and open items
- Cycle 1 closed with certificate and custody conditions (Lee's key held offline, verdicts signed by a gate key, public key outside the proposer's tree). Today custody is convention only.
- IKEv2 lineages exist in the lab (Engineer) and enough of them to split (target: >= 3 lineages per side per IKE variant; to be counted).
- The rule language needs IKEv2's structure (the length-in-set atom, echo-free derives); the theorist must say whether the target is expressible. If it is not, cycle 2 is a parser change, not a rule, and goes through a different admission path that must be designed first.
- Verifier v4: relax "0 new identification" for the I-class only; datagram and session companions (IKE runs over UDP 500 and 4500). Required before the test half exists.
- Arm P source to be chosen by the falsifier and recorded before the first run (same size and format as K; the bundle hash is published, its contents stay private).
- Verifier v4 (I-class relaxation, datagram and session companions) is on the falsifier path (D-052).

## 10. D-054 additions (K bundle, headroom gate, cycle 3). Sources: `theory/CYCLE2_K_BUNDLE_AND_HEADROOM.md` (#66, 2689d39) for the definitions
1. **K bundle.** K1 (the proposer's own gap-localiser and its notes), K2 (site-order priors), K3 (template heuristics), K4 (query and evidence statistics), K5 (failure memory), exported at the cycle-1 close-out in a fixed manifest, hashed. Each item records its cycle-1 production cost; the **predicted saving is written from the manifest before cycle 2 and hashed**. K and P have the same size and format; P is the same items from another task or permuted.
2. **Independence of the falsifier's recorder.** The first-failure recorder used for G2, S4 and the admission checks is the falsifier's. **No arm receives it, its source or its output beyond the S_learn counts (B7).** The proposer builds its own localiser; that tool is K1 in K and must be rebuilt by arm 0 and P, and its cost is counted. If cycle 1 produced no K1, the K bundle is nearly empty for this pair and K versus 0 is not informative; that is reported, not hidden.
3. **Headroom gate.** Before any sealed query: the harness runs arm 0 on S_learn only, 3 seeds, same tools and budget, and records candidates and time to the first S1 to S6 pass and the oracle cost. If the median arm-0 cost is at most 3 candidates and at most 1 sealed query, the result is `INCONCLUSIVE (no headroom)`, never REFUTED, and no sealed data is spent on cycle 2. The pilot uses no held-out lineage and is run by the falsifier harness.
4. **Cycle 3 is the primary transfer test.** A second one-arm parser change in a different grammar, chosen from the P0 first-failure list (gaps with at least 3 lab lineages per side). **Its gap is preregistered by hash before any cycle-2 result is read.** The same gates S1 to S7, the same headroom gate, the same three arms (K carries NTP and IKE knowledge), a separate sealed split. Cycle 2 is reported as a one-point result.
5. **Multiplicity.** Two comparisons (cycle 2, cycle 3), each with alpha 0.05 against 0 and against P; no pooling. A learning curve over cycles 1, 2, 3 is descriptive. The claim "better at improving itself" needs cycle 3 K to beat both 0 and P with regression risk no worse; anything less is stated as less.
6. **Cost accounting.** Token counts, wall time and candidate counts come from the harness's own logs, outside the arm's write set; an arm's self-report is not used.
7. **Freeze.** The document is frozen (sha256 recorded) once the theorist pushes the D-054 text and merges sections 1 to 5 of their prereg into this file; nothing above changes after that.

## 11. Primary test, cycle-3 target rule and supply (from `theory/CYCLE2_K_BUNDLE_AND_HEADROOM.md` section 6, f11ab1a)
**Primary transfer test: cycle 3** (target chosen by the rule below), arms K (knowledge of cycles 1 and 2), 0 and P; cycle 2 is reported with its headroom pilot result. Primary metric: total synthesis cost to the first S1 to S6 pass including tool building. K1 is built by the proposer and checked against the falsifier's independent recorder (discrepancies logged; a wrong localisation is a K1 defect, not a gate failure). Held-out and sealed evidence as in Layer C, unchanged.

**Cycle-3 selection rule (frozen by hash before any cycle-2 result is read):** the gap (i) has a first failure at one site expressible by a generator, (ii) is in a different grammar from IKEv2, (iii) has at least 3 lab lineages per side (at least 2 held out; 5 for a significance claim), (iv) passes its own headroom pilot, (v) is not excluded by design (encrypted control channels, tls-crypt). Candidate: OpenVPN server first message; reserve: Memcached text. **Generator for a changed predicate:** a predicate change is admitted only in the monotone form `old || added`, where the added condition is built from a falsifier-owned template library and the S1 byte equality, S2 disjointness (the added condition false on everything the old predicate accepts) and S3 identity hold as for a notify arm. If the first failure is not at one site (it may be dispatch or the lab's first server message), the target is not eligible; use the reserve or stop. I write the generator only after the P0 first-failure result for the target.

**Supply.** `TRAFFIC_LAB_SKIPLIST_REVEAL.md`: IKE and OpenVPN each have one obtainable lineage, so nothing is held out, Layer C CAP is not evaluable and significance is impossible for either. I do not lower the Layer C criterion. Two outcomes are preregistered: (A) the lab builds at least 2 more lineages for the chosen target (OpenVPN 3 core, SoftEther OpenVPN mode; libreswan, OpenIKED), sealed before the freeze: full test; (B) not built: the pair is reported as a **mechanism and cost test with no held-out claim and no certificate**. The synthesis-cost comparison (primary metric) needs no held-out data, so it remains evaluable in (B); every capability and generalization statement is withheld.
