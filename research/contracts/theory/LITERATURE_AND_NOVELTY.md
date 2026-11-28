# LITERATURE AND NOVELTY REVIEW (Theorist, draft 1)

**Evidence quality, stated first.** Four items were checked through web-search summaries on 2026-11-28 and are marked **[S]**: the Darwin Gödel Machine, AlphaEvolve, the reusable holdout (Thresholdout), and regression verification.
Everything else is **[B]**, from background knowledge, with authors and years that were **not verified** and may contain errors. No full paper was read. No patent search was done. Prior-art checking belongs to the Falsifier
and its result may overturn §3. A reference here is a pointer to check, not a citation to quote.

## 1. Map of the neighbouring fields

| Field | Core idea | What it gives this track | What it does not give |
|---|---|---|---|
| Design by contract; behavioural subtyping [B] (Meyer, Eiffel, 1988 to 1992; Liskov and Wing 1994) | pre/postconditions and invariants; a subtype may weaken preconditions and strengthen postconditions | the *direction* of a safe change: an evolved component may accept more and promise at least as much. Maps onto conservative extension (CONTRACT_THEORY §3) | contracts over a deterministic function's *statistical* behaviour; adversarial authorship of the contract |
| Assume-guarantee and interface theories [B] (Alur and Henzinger; de Alfaro and Henzinger interface automata; Benveniste et al., "Contracts for system design") | components characterised by assumptions and guarantees; refinement and composition with algebraic laws | the vocabulary for refinement, and for *contract-based composition of detectors* (class N) | statistical guarantees with sampling error; the engine's contracts are not component assumptions in this sense |
| Regression verification [S] (Godlin and Strichman) | prove two program versions equivalent (or equivalent modulo stated differences) instead of proving each correct; undecidable in general, often tractable for closely related versions | the correct framing of P-class contracts: equivalence between versions, with explicit permitted deviation `Delta`. Differential testing (McKeeman 1998 [B]) is its sampled cousin | exact proof for the engine's procedural parsers; an architecture change is *not* a "closely related version" and this is the main limit |
| Verified compilation, translation validation, proof-carrying code [B] (Leroy, CompCert; Pnueli, Siegel and Singerman 1998; Necula 1997) | accept an optimisation if a small trusted checker validates a certificate for *this* output | the pattern for rung 4 and 5: keep the verifier small and outside the producer, and validate each result, not the producer. Supports Prop. 6.1 | an automatic certificate for an arbitrary architecture rewrite of a classifier |
| Mutation testing and metamorphic testing [B] (DeMillo et al. 1978; Jia and Harman survey 2011; Chen et al. 1998) | measure test strength by seeded faults; derive oracles from relations between runs | the kill-set ratchet and the fragmentation-invariance checks (CONTRACT_THEORY §8) | proof of effectiveness: the coupling effect is empirical and equivalent mutants are undecidable |
| Statistical model checking and PAC verification [B] (Younes and Simmons; Legay et al.) | sample runs to bound the probability a property fails | the rungs 3 certificates, with `delta` explicit | rare events without a distribution; adaptivity |
| Adaptive data analysis [S] (Dwork, Feldman, Hardt, Pitassi, Reingold and Roth, the reusable holdout / Thresholdout; also the description-length argument there; Blum and Hardt, the Ladder [B]) | a holdout reused across adaptive queries loses validity; mediating answers with noise or limiting transcript length restores it | Prop. 5.1 and the query-budget contract. The best-supported single piece of theory in this track | applying it to a *gate* with pass/fail answers and an agentic proposer is new work, not new theory |
| Multiple testing for model selection [B] (alpha-investing, Foster and Stine 2008; Learn then Test and conformal risk control, Angelopoulos, Bates et al. 2021 to 2022) | finite-sample risk control over many candidate configurations | Prop. 5.2 and certification of the *selected* candidate. Distinct from H-T-12 (conformal adds nothing for the unknown-detection claim) because here the use is selection control, not calibration of a score | a guarantee under distribution shift |
| Runtime assurance, shields, Simplex architecture [B] (Sha 2001; Alshiekh et al. 2018) | a verified simple controller overrides an unverified complex one | the architecture of a *fallback*: the frozen engine as the safe controller and the evolved one as the complex controller. An alternative to gating at change time | it constrains behaviour online; it does not decide whether an offline change should be accepted |
| Self-adaptive systems with runtime verification [B] (MAPE-K, Kephart and Chess 2003; Weyns; Leucker and Schallhart 2009) | a system monitors itself, plans and adapts, with models checked at run time | the control-loop vocabulary; monitors for resource contracts | guarantees about architecture-level change; adaptation is mostly of parameters or configuration |
| Genetic improvement and automated program repair [B] (Le Goues et al., GenProg 2012; Langdon and Harman) | evolve code, accept by a test suite | the *cautionary result*: test-suite acceptance is gamed (patches overfit weak tests; Smith et al. 2015 [B]). Direct motivation for held-out tests and kill-set checks | contract-based acceptance with statistical guarantees |
| LLM-driven program evolution [S] (AlphaEvolve, 2025: LLM proposals, automated evaluators, evolutionary database; guidance recommends deterministic evaluators and layered validation) | evolve programs when a machine evaluator exists | the closest *engineering* analogue to the proposer-and-evaluator loop; the evaluator is the specification | no stated notion of protected invariants that survive the loop, nor of evaluator independence from the proposer |
| Self-improving agents [S] (Darwin Gödel Machine, Zhang et al., 2025, ICLR 2026: modifications validated empirically on coding benchmarks, archive of variants; the paper notes sandboxing and human oversight) | open-ended self-modification, validated by benchmark performance | direct prior art for "an agent changes its own code under empirical validation" | its validation is benchmark performance, which is the thing being optimised (it assumes benchmark gain tracks capability); no protected guarantees, no statistical certificates, no independent acceptance authority |
| Gödel machines [B] (Schmidhuber 2003) | self-rewrite only when a proof says it is beneficial | the proof-based extreme of the ladder (rung 5) and the reason practical systems retreat to empirical gates | practicality |
| Specification gaming and reward hacking [B] (Amodei et al. 2016; Krakovna et al. 2020 list) | optimisers satisfy the letter of a metric | the threat model behind "learning agents must not control their own acceptance criteria" | a mitigation specific to detectors |
| Signature generation with false-positive control [B] (Autograph, Polygraph, Hamsa; Perdisci et al. 2006 on poisoning) | automatic network signatures with FP guarantees against a negative pool | the content-level analogue of class E. The Phase A theory already covers this | governance of the generator itself |

## 2. What the literature says about the hypothesis

The hypothesis (task §6): *can a detection engine autonomously propose architectural improvements and acquire new capabilities while preserving a protected set of independently verifiable
behavioural, statistical and computational guarantees?*

Decomposed, each part has substantial prior art and the **combination, applied to a classifier with contract tiers, an anchor and a budgeted held-out channel, was not found in this review**:

| Component | Prior art | Status |
|---|---|---|
| Agent proposes code changes, evaluator accepts | AlphaEvolve [S], DGM [S], genetic improvement [B] | well covered |
| Acceptance includes preserved behaviour of the old version | regression verification [S], differential testing [B], CI regression suites | well covered |
| Statistical guarantee on the accepted artefact | statistical model checking, LTT [B] | covered for model selection, thinly for *program* change |
| Validity of the guarantee under many adaptive queries to the same held-out set | adaptive data analysis [S] | covered in theory; **not found applied to an agentic gate** |
| Protected tier that proposers cannot amend, cumulative anchor | access-control and TCB literature [B]; code-owner rules; no specific paper found | engineering practice, not a research result |
| Resource contracts as deterministic counters | WCET analysis, resource-bound analysis [B] | covered |
| Architectural (not parametric) self-modification under those guarantees | self-adaptive systems [B]; DGM modifies the agent scaffold, not a certified classifier | **the unexamined cell** |

**Assessment [M].** The scientific novelty, if any, is not in any one mechanism. It is (i) the *quantitative* cost of independence (feedback bandwidth, error spending, anchored drift) measured on a real classifier,
and (ii) the empirical result of whether a gate of this kind catches a pre-registered set of unsafe or contract-weakening changes by a capable proposer. A paper would be an empirical systems and methodology contribution,
not a new theorem. The prior that a specific, close prior work exists that the Falsifier will find is substantial; see H-C-13.

## 3. Open questions for the Falsifier's prior-art pass

1. Is there prior work on *gate design for LLM-proposed code evolution* with held-out budget accounting? (Search leaderboard-overfitting literature, evaluator-hacking for evolutionary coding agents.)
2. Has anyone stated a *cumulative-anchor* monotonicity requirement for contract or specification evolution (as distinct from per-change regression checks)?
3. Is there a certified (statistical) guarantee on the *selected* program from an agentic search, by Learn-then-Test or an equivalent?
4. Do network-IDS or traffic-classification papers treat the governance of automatic signature generation, beyond the poisoning literature?
5. Patent search (none done).

## 4. References to verify (not verified unless marked [S])

- Zhang, Hu, Lu, Lange, Clune. Darwin Gödel Machine: Open-Ended Evolution of Self-Improving Agents. arXiv 2505.22954 (v3, 2026); ICLR 2026. **[S]**
- AlphaEvolve: a Gemini-powered coding agent for designing advanced algorithms. Google DeepMind, 2025; arXiv 2506.13131. **[S]**
- Dwork, Feldman, Hardt, Pitassi, Reingold, Roth. The reusable holdout: preserving validity in adaptive data analysis. Science 2015; arXiv 1506.02629. **[S]**
- Godlin and Strichman. Regression verification: proving the equivalence of similar programs. Software Testing, Verification and Reliability, 2013 (conference version 2009). **[S]**
- Blum and Hardt. The Ladder: a reliable leaderboard for machine learning competitions. ICML 2015. [B]
- Foster and Stine. Alpha-investing. JRSS B 2008. [B]
- Angelopoulos, Bates, Candès, Jordan, Lei. Learn then Test: calibrating predictive algorithms to achieve risk control. 2021. [B]
- Alpern and Schneider. Defining liveness. 1985. [B]
- Leroy. Formal verification of a realistic compiler (CompCert). CACM 2009. [B]
- Pnueli, Siegel, Singerman. Translation validation. TACAS 1998. [B]
- Necula. Proof-carrying code. POPL 1997. [B]
- Sha. Using simplicity to control complexity (Simplex). IEEE Software 2001. [B]
- Schmidhuber. Gödel machines: self-referential universal problem solvers making provably optimal self-improvements. 2003. [B]
- Jia and Harman. An analysis and survey of the development of mutation testing. IEEE TSE 2011. [B]
- Chen, Cheung, Yiu. Metamorphic testing: a new approach for generating next test cases. 1998. [B]
- Krakovna et al. Specification gaming: the flip side of AI ingenuity. 2020. [B]
- Benveniste et al. Contracts for system design. Foundations and Trends in EDA 2018. [B]
