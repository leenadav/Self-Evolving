# LITERATURE REVIEW (Sonnet 1, Phase A)

## 0. Provenance and reliability: read first

- Sources: my own knowledge of the literature (training data, cutoff mid-2026) plus **three shallow web searches** run
  in this session (results cited as "[web]" with URLs in §8). No PDFs were read in full. **Patents were not searched**
  (Sonnet 2 owns prior art).
- Confidence tags: **[H]** I am confident the work exists and the claim made about it is right; **[M]** exists, the
  details (venue/year/claim) may be slightly off; **[L]** recalled vaguely, verify before citing. Year and venue
  fields can be wrong even for [H] items. Nothing here should be copied into a paper without checking.
- I did not look at `research/falsification/` (the falsifier's independence is preserved).

## 1. Learning from observations: the formal base

| Work | Relevance | Tag |
|---|---|---|
| Gold 1967, *Language identification in the limit* | Positive-only identification is impossible for superfinite classes: foundation of L-01. | H |
| Gold 1978, *Complexity of automaton identification from given data*; Pitt & Warmuth 1993 | Minimal consistent DFA is NP-hard and inapproximable: L-02. | H |
| Angluin 1980, *Inductive inference of formal languages from positive data* | Pattern languages are learnable in the limit; tell-tale sets. | H |
| Angluin 1987, *Learning regular sets from queries and counterexamples* (L*) | Active learning requires membership queries: excluded by A-08. | H |
| Biermann & Feldman 1972 (k-tails); Oncina & García 1992 (RPNI); Lang, Pearlmutter & Price 1998 (EDSM/Abbadingo) | Passive state-merging family. | H/M |
| Carrasco & Oncina 1994 (ALERGIA); Stolcke & Omohundro 1994 (Bayesian model merging) | Probabilistic automata learning with statistical/Bayesian-MDL merge criteria. | H/M |
| de la Higuera 2010, *Grammatical Inference* | Standard text; includes identification, complexity, MDL-flavoured criteria. | H |
| Heule & Verwer 2010 (SAT DFA); Verwer & Hammerschmidt (flexfringe) | Modern exact/heuristic passive learners. | M |
| Vaandrager 2017, *Model learning* (CACM); Isberner et al. 2014 (TTT/LearnLib) | Active model learning of protocol implementations. | M |
| de Ruiter & Poll 2015 (TLS state fuzzing); Fiterău-Broştean, Janssen & Vaandrager 2016 (TCP) | Success of *active* learning on protocol state machines. Requires interactive access; not our setting. | M |
| Blumer, Ehrenfeucht, Haussler & Warmuth 1987, *Occam's razor*; Valiant 1984 | PAC–Occam: description length ⇒ generalization (MATH §8). | H |
| Good 1953; McAllester & Schapire 2000; Orlitsky & Suresh 2015 | Missing mass / Good–Turing (Lemma 6). | H/M |

## 2. MDL, Bayesian and compression-based inference

- Rissanen 1978 (MDL), 1996 (NML); Barron, Rissanen & Yu 1998; Grünwald 2007 *The Minimum Description Length
  Principle* **[H]**. Source of the no-hypercompression inequality and the BIC relationship. **Key caveat from this
  literature: MDL is a *family* of principles; the code is the prior; two-part codes are generally not
  asymptotically optimal and refined (NML) codes are often intractable for structured classes.**
- Solomonoff 1964; Li & Vitányi, *An Introduction to Kolmogorov Complexity* **[H]**; Wallace & Boulton 1968 (MML) **[M]**;
  Schwarz 1978 (BIC) **[H]**.
- Cilibrasi & Vitányi 2005, *Clustering by compression* **[H]**: compression distance for unlabeled data; a baseline
  for clustering messages without a model.
- Vreeken, van Leeuwen & Siebes 2011, *Krimp: mining itemsets that compress* **[H]**: MDL for selecting a small set
  of patterns, closest "mine a *set* of patterns by compression" analogue.
- Nevill-Manning & Witten 1997 (Sequitur) **[M]**: grammar compression. Ellis et al. 2021 (DreamCoder) **[M]**: library
  learning with a compression/MDL-style objective, relevant to program-synthesis-with-MDL framing.
- Evidence on practice: MDL ≈ BIC for regular models, differs for non-regular/structural classes; no general proof
  MDL beats cross-validation. This underlies H-T-02 (expected null).
- Protocol-RE use of MDL: a 2023 NDSS poster describes an ensemble keyword-field identifier whose scoring includes a
  minimum-description-length compression-gain criterion for candidate message groups [web, M]. I found **no**
  paper whose main contribution is "MDL over a template class to synthesize detection rules" in this shallow
  search; absence of evidence only (see H-T-13).

## 3. Protocol reverse engineering and format inference (network-trace-only branch)

| Work | Idea | Tag |
|---|---|---|
| Beddoe 2004 (Protocol Informatics Project) | Sequence alignment (Needleman–Wunsch/UPGMA) of messages. | M |
| Cui, Kannan & Wang, *Discoverer*, USENIX Sec 2007 | Token/ field discovery and clustering from traces; length-field detection [web]. | H |
| Cui et al., *Tupni* (CCS 2008) | Input-format RE; needs execution traces. | M |
| Caballero et al., *Polyglot* (CCS 2007); Lin et al., *AutoFormat* (NDSS 2008); Wondracek et al. (NDSS 2008); Comparetti et al., *Prospex* (S&P 2009) | **Dynamic binary analysis** approaches. Need the program: out of scope for passive traces. | H/M |
| Bossert, Guihéry & Hiet 2014, *Netzob* | Open-source trace-based clustering + field + automata inference. | M |
| Bermudez et al. 2015 (field inference); Trifilò et al. 2009 | Field inference baselines. | L/M |
| Kleber, Kopp & Kargl, *NEMESYS* (WOOT 2018), and NEMETYL (INFOCOM 2020) | Intrinsic per-message structure analysis; message-type clustering by segment similarity [web, M]. | M |
| Ye et al., *NetPlier* (NDSS 2021) | Multiple sequence alignment + probabilistic inference of keyword fields; reported 100 % homogeneity / 97.9 % completeness vs. ~92 % / 52.3 % for prior art [web, author-reported]. | H |
| Chandler, Wick & Fisher, *BinaryInferno* (NDSS 2023) | Ensemble of detectors for field boundaries, tuned for high-confidence true positives, few FPs [web]. | H |
| *DynPRE* (NDSS 2024) | Benchmark comparisons; reports low message-type scores for several tools [web, author-reported, unverified]. | M |
| Narayan, Shukla & Clancy 2016 (ACM CSUR survey); Duchêne et al. 2018 (survey); github.com/techge/PRE-list | Surveys/catalogues of tools. | M |
| *SEMPRE* (arXiv, semantic-aware PRE) [web] | Recent direction: semantics + joint optimization. Not evaluated by me. | L |

**Synthesis.** Format inference from traces (alignment, keyword fields, field boundaries) is well developed, with
active evaluation disputes (metrics, ground truth). It is *not* the same objective as detection: PRE scores are
usually homogeneity/completeness/field-boundary F1; **specificity against unrelated traffic and cost in a matching
engine are rarely reported**. That is the gap this project's hypotheses target; whether it is real is H-T-13.

## 4. Automatic signature generation (detection-oriented)

- Kreibich & Crowcroft 2004 (Honeycomb) **[M]** (common substrings from honeypot sessions) [web mentions Honeycomb].
- Singh, Estan, Varghese & Savage, *Earlybird* (OSDI 2004); Kim & Karp, *Autograph* (USENIX Sec 2004) **[H]**:
  content prevalence/dispersion, single-substring signatures.
- Newsome, Karp & Song, *Polygraph* (S&P 2005) **[H]**: conjunction/token-subsequence/Bayes signatures for polymorphic
  worms. Li et al., *Hamsa* (S&P 2006) **[H]**: fast, noise-tolerant token-set signatures with bounds.
- **Attacks:** Perdisci et al., *Misleading worm signature generators using deliberate noise injection* (S&P 2006);
  Newsome, Karp & Song, *Paragraph* (RAID 2006) **[H]**: precisely the contamination threat of A-14/H-T-09.
- Traffic-classification signature mining: Haffner et al., *ACAS* (2005) **[M]**; Ma et al., *Unexpected means of protocol
  inference* (IMC 2006) **[H]**: unsupervised protocol inference from payload statistics; Finamore et al., *KISS*
  (2010) **[M]** UDP statistical payload inspection; Karagiannis et al., *BLINC* (2005) **[H]** behavioural (non-payload).
- Industrial DPI: nDPI, libprotoident, Wireshark heuristics, commercial App-ID; Bujlow, Carela-Español & Barlet-Ros 2015
  (independent comparison of DPI tools) **[M]** documents *accuracy/ground-truth* problems the project's
  CORPUS-EVALUATION already acknowledges.
- Automatic Snort/Suricata rule generation: a long applied literature [web] (Szabó & Turányi on application
  signatures; SARG; Honeycomb). Recent **LLM-based** generation: Hex2Sign (PCAP→Suricata) and GenTI (2026 benchmark for
  autonomous IDPS rule generation for unseen attacks) [web, L–M]. These are candidate baselines B6 and competing prior
  art for the "autonomous synthesis" claim; the GenTI authors state that payload-level rule synthesis with released
  corpora is thin [web].

## 5. Open-set recognition, anomaly detection, drift

- Scheirer et al. 2013, *Toward open set recognition* (TPAMI); Bendale & Boult 2016 (OpenMax); Geng, Huang & Chen 2020
  (survey); Hendrycks & Gimpel 2017 (max-softmax baseline) **[H/M]**. Takeaway: simple score thresholds are strong
  baselines; sophisticated open-set methods give modest gains: relevant to H-T-12.
- One-class payload anomaly detection: Wang & Stolfo 2004 (PAYL), Perdisci et al. 2009 (McPAD) **[M]** (B3).
- Change detection: Page 1954; Lorden 1971; Basseville & Nikiforov 1993; Adams & MacKay 2007 (BOCPD); Kifer, Ben-David &
  Gehrke 2004; Gama et al. 2014 (concept-drift survey) **[H/M]**.
- Divergences: Lin 1991 (Jensen–Shannon); Endres & Schindelin 2003 (√JS is a metric) **[H]**.
- Conformal: Vovk, Gammerman & Shafer 2005; Lei et al. 2018 (distribution-free predictive inference, split conformal);
  Angelopoulos & Bates 2021 (tutorial); Barber et al. 2023 (beyond exchangeability) **[H/M]**.

## 6. Program synthesis and verification

- Gulwani, Polozov & Singh 2017 (*Program Synthesis*); Solar-Lezama 2008 (Sketch/CEGIS); Alur et al. 2013 (SyGuS)
  **[H/M]**. Constrained synthesis from examples over a *restricted DSL* is the established pattern; our DSL is the
  engine's signature language.
- Regex learning from examples: Bartoli et al. 2016 and related; DFA/regex learning is NP-hard in general, successful
  in restricted settings **[M]**.
- Verification: counting accepted strings of a DFA by dynamic programming is textbook (transfer-matrix); RE2's
  guarantee of linear-time matching (Cox 2007 articles) underlies the engine's resource bounds **[H]**. No full
  formal-verification framework is needed beyond this (THEORY §6).

## 7. Evaluation methodology pitfalls (directly applicable)

- Arp et al. 2022, *Dos and Don'ts of Machine Learning in Computer Security* (USENIX Sec) **[H]**: data leakage,
  spurious correlations, biased labels, base-rate neglect. All apply (A-03, A-12, L-13).
- DPI/traffic-classification dataset critiques (Bujlow et al. 2015; Dainotti et al. 2012 issues & future directions)
  **[M]**: ground truth is contested; payload-based ground truth tools share the same blind spots.
- PRE metric disputes (homogeneity/completeness vs. field-level F1) **[M]**.

## 8. Is the combination a contribution? (my assessment)

| Component | Prior art | Verdict |
|---|---|---|
| Template/format inference from traces | Extensive (§3) | Not novel |
| Signature synthesis from unlabeled-ish traffic | Extensive (§4), including noise-tolerance and attacks | Not novel |
| MDL/compression for model selection | Established generally and used in PRE ensembles [web] | Not novel; value over CV doubtful (H-T-02) |
| Passive automata learning | Established (§1) | Not novel; guarantees weak (L-06) |
| Gap detection via compression with calibrated threshold | Standard consequence of no-hypercompression | Likely not novel; *application to an engine's structured unknown reasons* may be |
| **Certified hard constraints (uniform-null exact count + Clopper–Pearson) on synthesized rules in a parity-gated engine with non-regression by construction** | I found nothing in a shallow search | **Possible contribution; the claim H-T-13 explicitly tries to be falsified** |
| LLM-based autonomous rule generation | Emerging [web] | Competing / baseline B6 |

A "self-evolving protocol intelligence engine" as a vision is not novel as a *vision*; what must be shown is
measurable value (recall at certified FP, cost, no regression, maintenance burden) over B0–B6.

## 9. Sources used via web search (not read in full)

- Discoverer (USENIX Sec 2007): https://usenix.org/event/sec07/tech/full_papers/cui/cui.pdf
- NetPlier (NDSS 2021): https://www.cs.purdue.edu/homes/ye203/pub/NDSS21.pdf
- NDSS 2023 poster (MDL-scored keyword-field ensemble): https://www.ndss-symposium.org/wp-content/uploads/2023/02/NDSS2023Poster_paper_8208.pdf
- BinaryInferno (NDSS 2023): https://www.ndss-symposium.org/wp-content/uploads/2023-131-paper.pdf
- NEMESYS (WOOT 2018): https://www.usenix.org/conference/woot18/presentation/kleber
- DynPRE (NDSS 2024): https://www.ndss-symposium.org/wp-content/uploads/2024-83-paper.pdf
- PRE tool list: https://www.github.com/techge/PRE-list
- GenTI (LLM IDPS rule generation benchmark): https://arxiv.org/pdf/2606.05844
- Szabó & Turányi, application signature generation (ValueTools 2011): https://eudl.eu/pdf/10.4108/icst.valuetools.2011.245606
- SEMPRE (arXiv): https://arxiv.org/pdf/2610.31844
