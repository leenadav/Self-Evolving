# Falsification Report: Cross-Protocol Knowledge Transfer and Compositional Learning (CPKT)

Status: Phase A, independent pass. Written WITHOUT reading the Theorist's transfer or theory outputs. Evidence level is stated per objection; web-search evidence is abstract-level only (full texts not read) and is marked as such.

Claim family under review: a detector that has accumulated knowledge from learned protocols (K) discovers unseen protocols with (a) fewer observations, (b) less synthesis time/compute, (c) better generalization to unseen implementations, (d) better reliability without more false positives, (e) reusable structural primitives across unrelated families, versus an identical learner from scratch.

Format per objection: Claim, Evidence, Counterexample, Severity, Falsification experiment, Survival conditions, Status.

## FX-01 Novelty: transfer for protocol/traffic inference already exists
- Claim: CPKT as a general idea is novel.
- Evidence: TransRE (FSE 2026, deep transfer from standardized protocols to reverse-engineer proprietary ones, source selection by domain distance); few-shot/meta-learning for encrypted traffic (Guarino et al. 2305.12432; CL-MetaFlow 2025; POPNet 2020; GETA 2026); DreamCoder-style library learning in program synthesis. See PRIOR_ART_ANALYSIS.md.
- Counterexample: n/a (prior art).
- Severity: High for any novelty claim; Low for feasibility.
- Experiment: none; literature gap check (patents not yet searched, see PRIOR_ART_ANALYSIS.md).
- Survives if: the claim is narrowed to the combination of (symbolic, interpretable primitives) + (compiled detection modules) + (non-regression guarantee on a production detector). I found no source combining these, but absence in one search session is weak evidence.
- Status: OPEN, partially refuted as stated.

## FX-02 Transfer is not free: relatedness is an assumption, not a property
- Claim: knowledge from known protocols helps unseen ones.
- Evidence: transfer bounds (Ben-David-style, task-diversity bounds of Tripuraneni, Jin, Jordan) help only under relatedness/shared-representation assumptions; Zhang et al. survey defines negative transfer as target error with source minus without source greater than 0 and notes theory is thin.
- Counterexample: a protocol whose structure shares no primitive with K (e.g. a purely ASCII line protocol when K is all TLV-binary) can only gain from K if K contains the right primitive; otherwise the prior adds hypothesis-space size and mass on wrong structure.
- Severity: High.
- Experiment: E1 (negative-transfer sweep, see INDEPENDENT_EVALUATION.md): vary overlap between K and target from 0 to full; require the gain curve to be reported including at zero overlap, where the sign must be >= 0 within CI.
- Survives if: a measurable positive gain exists at moderate overlap AND the gain at zero overlap is not significantly negative.
- Status: OPEN.

## FX-03 Passive observation can make priors the only information source (unidentifiability)
- Claim: priors reduce required observations.
- Evidence: standard learning-theory point; if the likelihood does not distinguish models (observational equivalence, encrypted payloads), the posterior equals the prior, so output reflects K, not the traffic.
- Counterexample: two protocols with identical observable first-N-byte statistics but different internal framing; a learner with a prior will deterministically pick the more K-familiar one and appear "efficient" while being wrong.
- Severity: High.
- Experiment: E2 (observational-equivalence pairs): report accuracy against ground truth, not agreement with the prior; also measure calibration (does posterior confidence drop when data is uninformative?).
- Survives if: the learner abstains or reports wide uncertainty on equivalence pairs.
- Status: OPEN.

## FX-04 Sample-efficiency gains may be an artifact of a bigger hypothesis library, not of learning
- Claim: fewer observations needed after accumulation.
- Evidence: a hand-built primitive library (length prefixes, TLV, varints, CRC fields, magic constants) given to a scratch learner may match K-learner gains.
- Counterexample: "Scratch+hand-library" baseline closes the gap, so accumulated knowledge is just a library that engineers could write in a day.
- Severity: High (decides commercial meaning).
- Experiment: E3 (strong-baseline ladder): scratch; scratch + engineer-written primitive library; accumulated K (frozen); accumulated K + adaptation. Claim survives only if accumulated K beats scratch + hand-library by a pre-registered margin.
- Survives if: accumulated primitives include ones engineers did not enumerate and these account for measurable gain (ablate per primitive).
- Status: OPEN.

## FX-05 Compute/time savings are confounded by compute accounting
- Claim: reduced synthesis time/complexity.
- Evidence: DreamCoder-type systems pay large amortized training cost (the sleep phases); gains are quoted at solve time.
- Counterexample: total cost (curriculum learning + library maintenance + target) exceeds from-scratch cost for any realistic number of targets.
- Severity: Medium.
- Experiment: E4: report amortized cost = (cost to build K)/(number of targets served) + target cost; report break-even N*. Measure in CPU-seconds and bytes, not wall clock.
- Survives if: N* is small relative to how many new protocols a deployment realistically sees.
- Status: OPEN.

## FX-06 Leakage via the LLM / tooling prior ("unseen" is not unseen)
- Claim: held-out protocols are truly unseen.
- Evidence: any LLM-based component has pretrained knowledge of RFC-documented protocols (LLM protocol-inference papers work from RFCs or code, and none controls for memorization in the abstracts I read). A "from scratch" learner using an LLM is not from scratch.
- Counterexample: held-out = MQTT/CoAP: both learners succeed instantly because the LLM knows them; transfer gain is measured as zero or noise, or spuriously attributed.
- Severity: High.
- Experiment: E5 (closed-book probe + synthetic held-out): (a) probe the LLM with prefixes of held-out message formats; (b) hold out only protocols that are synthetic (generated, never published) or private. Public protocols may be used only as a labeled secondary set with the probe result attached.
- Survives if: transfer gains persist on synthetic/private held-out protocols.
- Status: OPEN; mitigation prepared (see INDEPENDENT_EVALUATION.md, commitment hash).

## FX-07 Leakage via curriculum/held-out implementation sharing
- Claim: generalization to unseen implementations.
- Evidence: families share codebases and libraries (e.g. many servers embed the same parser; HTTP/1.1 variants; RTSP vs HTTP both text/CRLF/header-style). Similarity by construction, not by discovered transfer.
- Counterexample: curriculum has HTTP; held-out is RTSP; gain reflects near-identical grammar, not abstraction.
- Severity: High.
- Experiment: E6: define family distance a priori (byte-grammar edit distance computed by the Falsifier before the run); stratify results by distance; require gain at distance bands the Engineer did not design for.
- Survives if: gain is positive in the far band.
- Status: OPEN.

## FX-08 False-positive and non-regression risk of accumulated primitives
- Claim: reliability improves without more false positives.
- Evidence: general primitives (length-prefix + magic) match a large share of random binary traffic; precision of generalized detectors degrades on contaminated or look-alike traffic.
- Counterexample: a learned "length-prefixed frame" primitive fires on benign traffic of unrelated protocols, raising FP at fixed recall.
- Severity: High (hard constraint in the brief).
- Experiment: E7: FP rate on a large negative corpus of non-target traffic, fixed-recall operating point, with the detector-gate non-regression check on the existing engine's labeled data. Claim survives only if FP upper confidence bound (Clopper-Pearson) stays under the pre-registered limit.
- Status: OPEN.

## FX-09 Mathematical framing: MDL makes transfer look principled but is prior-dependent
- Claim: MDL selects models that generalize, and accumulated primitives are "compressive".
- Evidence: MDL code length depends on the description language; a library chosen on the curriculum lowers L(M) only for models expressible in it, and invariance theorem constants can dominate at small samples.
- Counterexample: the choice of library/code makes the target model cheap by construction; compression gain is not generalization gain.
- Severity: Medium.
- Experiment: E8: report held-out detection accuracy, never compression ratio alone; compare MDL selection to cross-validation and a simple heuristic selector.
- Status: OPEN.

## FX-10 Catastrophic forgetting and maintainability of the accumulated knowledge base
- Claim: knowledge accumulates progressively.
- Evidence: library learning must refactor over time; a primitive revised for protocol N+1 can change detection on protocols 1..N.
- Counterexample: adding the 10th protocol lowers the F1 on the 2nd.
- Severity: Medium-High.
- Experiment: E9: after each addition, re-run frozen regression suite on all earlier protocols; require monotone non-regression or documented reversal.
- Status: OPEN.

## Overall Phase A verdict (provisional)
No objection is yet fatal; FX-01 forces a narrower novelty claim; FX-04, FX-06, FX-07 are the three that most likely turn an apparent positive result into an artifact and must be controlled before any result is believed. If E3 shows scratch+hand-library matches accumulated K, the commercial claim fails even if the transfer effect is real.

Caveat on my own evidence: my literature results come from search summaries, not full-paper reads; numbers quoted by those papers were not verified.
