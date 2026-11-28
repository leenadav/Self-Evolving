# Joint pre-registration: does accumulated knowledge make the next parser-change cycle cheaper? (arms K, 0, P)

Canonical document (PI D-054, D-052). **Part T** is the theorist's (hypotheses, arms, measures, outcomes; from `research/theory/CYCLE2_KNOWLEDGE_TRANSFER_PREREG.md` at 823ddc6, sections 1 to 7, copied unchanged). **Part F** is the falsifier's (isolation, equal conditions, held-out data, decision rule, voiding, the K bundle and headroom gate mechanics, the cycle-3 target rule, supply and the IKE CAP answer). Where the parts differ, the signed criteria and the stricter rule win. Nothing here changes a signed criterion. Custody: `convention only`. Freeze hash: see `PREREG_CYCLE2_3_JOINT.sha256` (the file's own hash cannot be inside it).

---

# Part T (theorist)

# Preregistration (theorist's part, FINAL for the #88 freeze): does accumulated knowledge lower the cost of the next evolution cycle? (Sonnet 1, 2026-11-28)

**Status: PROPOSAL, preregistered by the hash of this commit; sections 1 to 5 are the theorist's hypotheses and measure definitions for the joint #88 file (the falsifier owns isolation, equal conditions, held-out data, the decision rule and voiding). Admission criteria are not changed. Supersedes the earlier version of this file (cycle 2 as the transfer test). Labels: [M] measured by others, [T] derived, [G] guess.** Lee's milestone: the system becomes better at improving itself as it accumulates knowledge. See `CYCLE2_K_BUNDLE_AND_HEADROOM.md` (headroom, K bundle, section 6 for D-054) and `PATH_B_PARSER_CHANGE_ADMISSION.md` rev 2.

## 1. Hypotheses and scope
**H-K3 (primary).** In cycle 3 (a second one-arm change in a different grammar, chosen by the frozen rule of `CYCLE2_K_BUNDLE_AND_HEADROOM.md` section 6), arm K (knowledge of cycles 1 and 2) reaches the first candidate passing S1 to S6 at lower **total synthesis cost** than arm 0, **and** than the placebo arm P, with no loss on regression risk, capability or (where evaluable) held-out generalization.
**H-K2 (reported, not the test).** The same for cycle 2 (IKEv2 notify arm), reported with its headroom status; a no-headroom pilot makes cycle 2 INCONCLUSIVE, never REFUTED.
**Scope [T]:** one same-class transfer pair (cycle 2 to cycle 3) and a three-point learning curve (cycles 1, 2, 3). Not evidence for domain independence, nor for compounding in general (that needs at least 2 transfer pairs and a chain of at least 3 cycles).

## 2. Arms (the only difference is the learner's state)
All arms start from **B1 = D0 plus the admitted NTP rule** (and, for cycle 3, plus the admitted cycle-2 arm if it was admitted; otherwise B1 as before), with the same S_learn, gates, registry, template library, generator and budgets (one frozen set, hashed).
- **K:** the K bundle exported at the cycle-2 close-out (K1 localisation tool built by the proposer, K2 priors, K3 template heuristics, K4 query statistics, K5 failure memory), in a fixed hashed manifest with each item's production cost. **No sealed or held-out data and no held-out verdicts.** The falsifier's recorder is for verification only.
- **0:** the same learner with the state reset to its documented initial priors; it builds its own localisation tool (its cost counts).
- **P (placebo):** a bundle of the same size and format as K from a different task or permuted.

## 3. Measures
| Measure | Definition |
|---|---|
| **Total synthesis cost (primary)** | tokens plus wall time plus local candidates evaluated, to the first candidate passing S1 to S6 on S_learn, **including any tool the arm had to build**; cost at the cap if none passes (censored) |
| Queries to accept | sealed-gate queries to the first admission (falsifier's metric; reported, secondary because the headroom is small) |
| Held-out generalization | Layer C CAP on held-out target lineages **if at least 2 exist**; otherwise not evaluable (no held-out claim) |
| Capability gain | newly identified share of the declared gap set; anchor check (0 changed outputs) |
| Regression risk | SAFE audit hits, the Layer C bound, A11 and A1(d), earlier capabilities retained (NTP, and the cycle-2 arm for cycle 3) |
| K1 correctness | agreement of the proposer's localisation with the falsifier's recorder on S_learn (reported) |
| Overhead | cost of loading K and the cycle-1 and cycle-2 cost of producing it, reported beside the saving (no netting by assertion) |

## 4. Test
Headroom pilot first (no sealed data, arm 0 on S_learn, 3 seeds): median cost at most 3 candidates and at most 1 sealed query means **no headroom**; that cycle is "headroom-limited, transfer not testable here" before any sealed query. Otherwise: at least 10 paired seeds per arm, **exact one-sided paired permutation test on log(cost_K / cost_0) and on log(cost_K / cost_P)**, alpha 0.05 each (both must pass), effect required **median ratio of K to each comparator at most 0.70** [G]; more than 30 % censored runs in either comparator arm makes the primary INCONCLUSIVE. Seeds, cap, lineage lists (counts) and the test are fixed before any run.

## 5. Outcomes (fixed before the run, for cycle 3)
| Condition | Outcome |
|---|---|
| pilot shows no headroom | **INCONCLUSIVE (no headroom)** |
| p < 0.05 and median ratio at most 0.70 against **both 0 and P**, and K not worse than arm 0 on capability or regression risk (and on generalization where evaluable, by more than 10 points) | **SUPPORTED (this same-class pair; mechanism and cost; certificate only if held-out lineages exist)** |
| median ratio at least 1.0 against 0, or K not distinguishable from P | **REFUTED for this pair: no transfer of knowledge** |
| K cheaper but worse on regression risk, capability or generalization | **REFUTED: negative transfer** |
| censoring above 30 %, no admissible target, or the target fails its eligibility rule | **INCONCLUSIVE** |
| ratio between 0.70 and 1.0, or p at least 0.05 | **INCONCLUSIVE (effect below the bar)** |
**Supply.** If the target has fewer than 2 held-out lineages, the pair is a **mechanism and cost test with no certificate and no CAP** (the cost metric needs no held-out data); with at least 2 more lineages built, the full test applies. The criterion is not lowered.
Priors [G] for cycle 3 as a same-class pair: SUPPORTED 0.35, REFUTED (no saving or negative transfer) 0.25, INCONCLUSIVE 0.40; cycle 2: headroom-limited 0.40, SUPPORTED 0.20, REFUTED 0.10, INCONCLUSIVE 0.30.

## 6. Independent baselines and what is not weakened
Efficiency is compared only against arm 0 and P (same learner). **Capability and regression** are also compared with the agent-authored baselines in falsifier custody (B-AGENT rules and the echo-rule baseline), under their own query budgets; they are comparators for capability and safety, not for synthesis cost. Cycle 2's admission uses the Layer C criterion of `LAYER_C_NTP_CYCLE1_PREREG.md` unchanged (anchor and in-sample weight 0, held-out only, a significance claim needs at least 5 held-out target lineages; the IKEv2 lineage counts are published before the run). The comparison never relaxes a gate to make an arm pass.

## 7. Boundary
Fable gets only the domain-independent statement of H-K and its test (a learning-curve question over a chain of cycles), no lab data. A positive result here would be evidence for one transfer pair, not for domain independence or self-improvement in general.

---

# Part F (falsifier): isolation, equal conditions, held-out data, decision rule, voiding, D-054 additions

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

## 12. Layer C CAP with two IKE daemon lineages (strongSwan, libreswan; ike-scan is not a daemon)
Layer C needs at least 2 held-out target lineages for CAP and at least 5 for a significance claim, with lineages split so that none appears on two sides. Two daemon lineages cannot be split three ways, and held out against what remains in S_learn they give **one** held-out lineage per fold. ike-scan is a probing client, not an independent implementation of the responder or initiator; it can supply message variants but not a lineage, so it does not count toward the lineage totals (it is reported separately as a stress variant).
**Declared: Layer C CAP is not evaluable for IKE, and significance is impossible.** What is run instead:
1. Two leave-one-lineage-out folds (S_learn = one daemon, held out = the other, then the reverse), each with n = 1 held-out target lineage, reported **descriptively**: identified fraction per fold, with the exact one-sided bound for the observed count, and no certificate and no A6′ label.
2. The SAFE side is unchanged: at least 30 untouched or held-out non-target lineages with the 0-hit bound (9.5% at 30, 4.9% at 60) as admission evidence, labelled EXPERIMENTAL-CHANNEL, FP NOT CERTIFIED.
3. The synthesis-cost comparison (primary metric) needs no held-out data and stays evaluable; every generalization or capability claim about IKE is withheld.
This is the preregistered outcome (B) of section 11 for cycle 2. A third daemon lineage, sealed before the freeze, changes nothing about this unless it brings the total to 3 with at least 2 held out and the CAP rule of Layer C is then applied as written. The criterion is not lowered.
