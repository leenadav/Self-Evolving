# Prior art analysis

Question: does the proposed contribution (automata learning + MDL + constrained synthesis, closing the loop into a DPI engine's own detectors) already exist?

Short answer: every *component* exists. I found no source (in a limited search) that combines all of them into a closed loop that proposes verified detector modules to a production-style DPI engine. That absence is weak evidence, not proof: the search was a handful of web queries, patents were barely covered, and several tools returned no hits at all.

## 1. Message-format inference from traces

| Work | What it does | Relevance | Evidence |
|---|---|---|---|
| Discoverer (Cui et al., USENIX Sec 2007) | Infers message formats from traces without protocol knowledge, using recursive clustering and common idioms; leaves state machine to future work | Format half of the idea is 19 years old | [V] [MSR page](https://www.microsoft.com/en-us/research/publication/discoverer-automatic-protocol-reverse-engineering-from-network-traces/) |
| Netzob | Byte-wise sequence alignment, hierarchical clustering of messages into types | Open-source baseline; also models state machines (active) | [V] alignment/clustering described in search result; state-machine part [B] |
| FieldHunter (Bermudez et al., IMC 2012) | Statistical field inference (length, host-ID, session-ID, counters, etc.) from traces | Heuristic baseline; one DYNPRE-paper number of 0.83 message-type V-measure | [V] number via [NDSS 2024 paper](https://www.ndss-symposium.org/wp-content/uploads/2024-83-paper.pdf) |
| NEMESYS (Kleber et al., WOOT 2018) | Single-message syntax inference via intra-message statistics (bit congruence); introduces Format Match Score | Shows per-message inference works without alignment | [V] [WOOT 18](https://www.usenix.org/conference/woot18/presentation/kleber) |
| BinaryInferno (NDSS 2023) | Ensemble of field detectors for binary formats | Modern strong baseline | [V] [paper](https://www.ndss-symposium.org/wp-content/uploads/2023-131-paper.pdf) |
| DYNPRE (NDSS 2024) | Dynamic inference; compares against Netzob, Netplier, FieldHunter, BinaryInferno, NEMESYS | Current benchmark leader on message-type inference; defines the comparison table we would have to beat | [V] [paper](https://www.ndss-symposium.org/wp-content/uploads/2024-83-paper.pdf) |
| Message-type / field-type clustering (Kleber et al., 2020/2023) | Continuous segment similarity; field type clustering | Same family | [V] [arXiv 2002.03391](https://arxiv.org/pdf/2002.03391), [arXiv 2301.03584](https://ar5iv.labs.arxiv.org/html/2301.03584) |
| ProDecoder, ProParser | n-gram extraction, keyword inference, clustering, signature generation from traces | **Closest to "synthesize a signature from traces"**; ProDecoder specifically was not found by search [U]; ProParser described in a search snippet | ProParser [V-snippet], ProDecoder [B] |
| Surveys (Narayan 2016 ACM CSUR; Duchene 2018) | State of the art | Starting bibliography | [V] [HAL](https://hal-univ-tlse3.archives-ouvertes.fr/hal-01496958) |

## 2. State machine inference

| Work | Relevance | Evidence |
|---|---|---|
| Prospex (Comparetti et al., S&P 2009) | Traces -> message clustering -> state machine (EDSM-style merging) -> fuzzing use | [V-partial] listed as a passive-trace example in a [fuzzing survey](https://arxiv.org/pdf/2401.01568); details [B] |
| ScriptGen (Leita, Mermoud, Dacier; ACSAC 2005, RAID 2006) | **Most direct precedent**: learns an FSM and message regions from honeypot traffic, builds emulators automatically, protocol-agnostic, unencrypted only, ~50 samples sufficed for a script | [V] [Eurecom](https://www.eurecom.fr/fr/publication/2023) |
| Veritas, PRISMA (Markov/state inference from real traces) | Passive state-machine inference | [V-snippet] |
| Passive vs active automata learning (Aichernig et al.) | Passive can learn from fewer samples but only covers observed behaviour; random data costly | [V-snippet] [arXiv 2209.14031](https://arxiv.org/pdf/2209.14031.pdf) |
| Active learning of QUIC / TLS / SSH models (L*, TTT, LearnLib) | Needs a live oracle; the engine here is passive so this is a different regime | [V-partial] [QUIC](https://arxiv.org/pdf/1903.04384); rest [B] |
| LLM-based state machine inference from source code (2024) | Uses RFC/source, not traces | [V] [arXiv 2405.00393](https://arxiv.org/html/2405.00393v4) |

Implication: automata + clustering from traces was published 2005 to 2009. MDL has been used in grammar induction and EDSM-like state merging in general [B]; whether any protocol-RE paper uses an explicit two-part code was not found [U]. If the novelty claim is "MDL", it needs a targeted search before it is made.

## 3. Production DPI and open-set

- nDPI and libprotoident: signature + heuristics, plus encrypted-traffic analysis from handshake metadata and behaviour; libprotoident inspects only a small prefix; accuracy bounded by signature scope. [V] [TU Berlin 2022](https://www.tkn.tu-berlin.de/bib/doroud2022encrypted/doroud2022encrypted.pdf), [ntop slides](https://luca.ntop.org/Netdev_0x1A.pdf). No head-to-head numbers found [U].
- Obfuscation (XOR wrappers, padding) breaks static signatures [V-snippet]. It would also break any learned model that trains on the plaintext structure.
- Open-set traffic classification: the search returned nothing usable (only [arXiv 2203.15501](https://arxiv.org/pdf/2203.15501) on unknown-data detection, content not read). Open-set recognition (OpenMax, energy/Mahalanobis scores) is [B]. **This is a gap in my search, not evidence of absence.**
- Automatic worm/IDS signature generation (Autograph, Polygraph, Hamsa) [B]; search returned nothing.
- Rule synthesis: RuleAutoPilot (arXiv 2609.16231) claims deployable Suricata rules from traffic. [V-snippet only; I did not read it. Needs reading before any novelty claim.](https://arxiv.org/pdf/2609.16231)
- Patents: surfaced "Iterative development of protocol parsers" (US 11777832, 12166656) and "Identification of a protocol of a data stream" (US 11265372). Not read. Freedom-to-operate and novelty both **unassessed**.

## 4. Assessment of novelty claims

| Claim | Status |
|---|---|
| Learn message formats from traces | Not novel (2007 onward) |
| Learn state machines passively from traces | Not novel (2005-2009) |
| Turn learned model into a detector/emulator | Partly precedented (ScriptGen emulators, ProParser signatures) |
| MDL as model-selection criterion for protocol models | Unclear; needs targeted search |
| Engine detects its own knowledge gap (open-set) with calibrated guarantee | Components known; protocol-specific application unclear |
| Closed loop that proposes *verified* modules to a DPI engine without regression | No precedent found; also **no evidence it works** (see FALSIFICATION_REPORT) |

The defensible research claim is therefore the *verification-gated loop and its measured regression safety*, not the inference algorithms.

## 5. Search limitations

Standard-mode web search, one session. ProDecoder, Polygraph/Autograph/Hamsa, RFSM and open-set traffic returned no hits. Google Scholar, patent full-text, and the cited papers' own related-work sections were not read. Phase B should do that before any novelty statement is published.
