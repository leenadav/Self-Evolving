# Prior Art

## E4 — T4: self-improving and coding-agent prior art, mechanisms and guarantees

**SOURCE** · literature · task T4 · 2026-11-28 19:16 UTC

READ-LEVEL KEY: FT = full text read; ABS = abstract only (via search result); META = Crossref metadata only; NR = not retrieved.

1. Godel Machines. Schmidhuber, arXiv cs/0309048 (v5, 2003/2007 line). ABS. Evolves: any part of own code including proof searcher, via self-rewrite. Generation: proof searcher enumerates computable proof techniques. Acceptance: a formal proof that the rewrite increases expected utility. Guarantee (abstract): "globally optimal - no local maxima!" because code first had to prove alternatives not useful. Eval reuse: none (utility is axiomatic). The 2007 AGI-book chapter: NR.

2. Darwin Godel Machine (DGM). Zhang, Hu, Lu, Lange, Clune, arXiv 2505.22954 (ICLR 2026 per PDF header). FT (pp.1-2 of text). Evolves: the coding agent's Python codebase (tools, workflows, peer review); FM frozen. Generation: FM self-modifies an agent sampled from an archive (open-ended tree of all agents). Acceptance: empirical benchmark score on SWE-bench Verified (staged: 10 tasks gate, 60-task subset, then 200 tasks if >40% and top-2 in archive) and Polyglot (10 then 50 tasks; full benchmark for final reporting). Guarantee: NONE. Paper states formal proof is impossible in practice: "proving that most changes are net beneficial is impossible in practice"; assumption stated: "an increase in performance on coding benchmarks indicates better coding capabilities". Eval reuse: YES, adaptive. Same benchmark tasks are reused across iterations to select parents and to report Figure 2 ("obtained from evaluating on the benchmark subsets"); the 60 tasks are reused inside the 200-task evaluation. No separate held-out split was seen in the text I read. Results: SWE-bench 20.0 -> 50.0%; Polyglot 14.2 -> 30.7% on full benchmark (abstract). Note: Section 4.4 quotes Polyglot 14.0 -> 38.0 on the 50-task subset; the two numbers refer to different evaluation sets. Baseline "DGM w/o self-improve" is said to replicate ADAS (quoted from DGM text).

3. AlphaEvolve. Novikov et al. (DeepMind), arXiv 2506.13131. ABS. Evolves: program code (blocks of code) in an evolutionary database. Generation: LLM ensemble makes code diffs. Acceptance: user-supplied automated evaluators. Guarantee: none stated in abstract. Eval reuse: evaluator fixed per problem; adaptivity not seen.

4. FunSearch. Romera-Paredes et al., Nature 2023, DOI 10.1038/s41586-023-06924-6 (title "Mathematical discoveries from program search with large language models"; verified via Crossref, authors confirmed). META only (full text NR). Evolves: programs (priority-type functions) inside a fixed skeleton. Generation: LLM samples from an evolutionary program database. Acceptance: score on problem instances. Guarantee: none found in retrieved material (not checked in full text). Eval reuse: not checked.

5. STOP. Zelikman, Lorch, Mackey, Kalai, arXiv 2310.02304. ABS. Evolves: the scaffolding "improver" program itself; LM weights unchanged. Generation: LM proposes self-improvement strategies (beam search, genetic algorithm, simulated annealing are listed in the abstract). Acceptance: utility function on downstream tasks. Guarantee: none stated. Eval reuse: not seen.

6. ADAS. Hu, Lu, Clune, arXiv 2408.08435. ABS. Evolves: agent designs written as code by a meta-agent. Generation: meta-agent programs new agents in code (archive-based search per DGM text). Acceptance: benchmark score. Guarantee: abstract says only that Turing completeness "theoretically enables the learning" of any agentic system (expressivity, not progress). Eval reuse: not checked in full text.

7. Voyager. Wang et al., arXiv 2305.16291. ABS. Evolves: ever-growing skill library of executable code. Generation: GPT-4 writes code via iterative prompting with environment feedback, execution errors, self-verification. Acceptance: environment feedback plus self-verification. Guarantee: none stated. Eval reuse: environment episodes, not a fixed benchmark; skill retrieval.

8. A Self-Improving Coding Agent. Robeyns, Szummer, Aitchison, arXiv 2504.15228. ABS. Evolves: the agent system itself (edits its own code using basic coding tools). Generation: LLM reflection plus code edit. Acceptance: benchmark score; reports 17% -> 53% on a random subset of SWE-bench Verified, plus LiveCodeBench and synthetic agent benchmarks. Guarantee: none stated; described as "data-efficient, non gradient-based". Eval reuse: not checked in full text.

9. SWE-agent (conventional baseline). Yang et al., arXiv 2405.15793. ABS. Not self-improving: the agent-computer interface is fixed by the designers. Loop: LM acts through the ACI, edits files, runs tests inside one episode. Acceptance: test execution within episode; reported on SWE-bench. Guarantee: none. Eval reuse: N/A.

10. Tiling agents / Lobian obstacle. Yudkowsky & Herreshoff 2013 (MIRI technical report). NR (not on arXiv; no retrieval attempted successfully). Any statement about it here comes from memory and is unverified.

11. DreamCoder. Ellis et al., arXiv 2006.08381 (venue per memory: PLDI 2021, not verified). ABS. Evolves: a library of symbolic abstractions (DSL) plus a neural search model. Generation: wake-sleep; sleep extends library with new abstractions using a Bayesian program-learning objective; "imagined" tasks train the neural model. Acceptance: programs must solve the task (synthesis). Guarantee: none stated in abstract. Eval reuse: replay of training tasks.

12. RFC to protocol-model extraction. Pacheco, von Hippel, Weintraub, Goldwasser, Nita-Rotaru, arXiv 2202.09470 "Automated Attack Synthesis by Extracting Finite State Machines from Protocol Specification Documents" (ABS). The name "RFCNLP" was NOT confirmed in any retrieved text; treat the mapping as unverified. Method: extract FSMs from RFC prose for attacker synthesis; abstract says rule-based approaches are a contrast point. Guarantee: none.
   Also found: Duclos et al. arXiv 2402.00890 (LLM translation of RFCs to CPSA definitions; ABS). PSMBench, Shen, Luo, Karim, Bertino, NeurIPS 2025, DOI 10.52202/085713-1899 (META; benchmark for LLM extraction of protocol state machines from RFCs).
   SAGE (Yen et al. 2021): NOT FOUND in arXiv or Crossref searches; NR.
   ChatAFL: Meng, Mirchev, Bohme, Roychoudhury, NDSS 2024, DOI 10.14722/ndss.2024.24556 (META via Crossref; full text NR). Uses LLM to guide fuzzing of protocol message sequences. Guarantee: none claimed in retrieved material.

13. Related self-referential systems seen only in search results (ABS): Godel Agent, arXiv 2410.04444 (LLM-driven self-modification, "guided solely by high-level objectives"; no formal guarantee in abstract). Promptbreeder, arXiv 2309.16797 (self-referential prompt evolution; no guarantee in abstract). SAHOO, arXiv 2603.06333 (empirical drift monitors, no convergence result).

Caveats: searches were short keyword queries; no exhaustive survey was done. Numbers and claims from the DGM text are from pages 1-2 only.

Sources:
- arXiv cs/0309048 Schmidhuber Godel Machines
- arXiv 2505.22954 Darwin Godel Machine (full text pp.1-2 read)
- arXiv 2506.13131 AlphaEvolve
- DOI 10.1038/s41586-023-06924-6 FunSearch (Crossref verified)
- arXiv 2310.02304 STOP
- arXiv 2408.08435 ADAS
- arXiv 2305.16291 Voyager
- arXiv 2504.15228 Robeyns et al. Self-Improving Coding Agent
- arXiv 2405.15793 SWE-agent
- arXiv 2006.08381 DreamCoder
- arXiv 2202.09470 Pacheco et al. FSM extraction from RFCs
- DOI 10.14722/ndss.2024.24556 ChatAFL (Crossref verified)
- DOI 10.52202/085713-1899 PSMBench (Crossref verified)
- arXiv 2410.04444 Godel Agent
- arXiv 2609.13406 Generalized Agent Iteration

## E5 — T4 part (a): search for formal convergence/progress guarantees for LLM self-improvement loops

**SOURCE** · literature · task T4 · 2026-11-28 19:16 UTC

Result: in the retrieved results I found no paper proving convergence or non-trivial progress guarantees for an actual LLM code-editing self-improvement loop.
- DGM (read): explicitly disclaims formal guarantees; relies on benchmark validation.
- Generalized Agent Iteration, arXiv 2609.13406 (ABS): a formal framework casting RSI as generalized policy iteration; the abstract does not state a convergence theorem. Unverified whether the full paper has one.
- Recursive Criticality, arXiv 2609.00137 (ABS): a stylised model with a reproduction-type number R_AI deciding whether gains compound across cycles. A model-level dynamical result, not a guarantee for a concrete loop.
- SAHOO, arXiv 2603.06333 (ABS): empirical drift detectors and constraint checks; no convergence result.
- Survey arXiv 2607.13104 (ABS): formalises self-improvement as a "self-induced update operator"; abstract does not claim a guarantee.
Conclusion (search-limited): the gap between "provably beneficial" (Godel machine, unattainable in practice per DGM) and "empirically validated" (DGM, ADAS, STOP, Robeyns) appears unfilled in these results. A broader search is needed before claiming absence.

Sources:
- arXiv 2505.22954 (DGM, read)
- arXiv 2609.13406 Generalized Agent Iteration (ABS)
- arXiv 2609.00137 Recursive Criticality of AI Self-Improvement (ABS)
- arXiv 2603.06333 SAHOO (ABS)
- arXiv 2607.13104 Self-Improvements in Modern Agentic Systems: A Survey (ABS)

## E7 — Blum & Hardt 2015 Ladder (arXiv 1502.04585): Thm 3.1, Thm 3.3, boosting attack Thm 5.1

**SOURCE** · literature · task T5 · 2026-11-28 19:18 UTC

READ full text (arxiv.org/pdf/1502.04585). ICML 2015 venue per brief, not verified.
ALGORITHM (Fig 1): R0=inf. Round t: receive f_t; if R_S(f_t) < R_{t-1} - eta then R_t = [R_S(f_t)]_eta (rounded to multiple of eta), else R_t = R_{t-1}.
DEF 2.1: lberr(R_1..R_k) = max_t | min_{i<=t} R_D(f_i) - R_t |.
THM 3.1: for all t<=k, eps>0: Pr{ |min_{i<=t} R_D(f_i) - R_t| > eps + eta } <= exp( -2 eps^2 n + (1/eta + 2) log(4t/eta) + 1 ). With eta = O(n^{-1/3} log^{1/3}(kn)): lberr <= O(log^{1/3}(kn)/n^{1/3}).
PROOF: compression. Analyst's transcript tree has <= 2^B nodes, B=(1/eta+2)log(4t/eta); union bound + Hoeffding.
THM 3.3 (non-adaptive minimax): lower bound Omega(sqrt(log k / n)) via Fano.
SEC 5 BOOSTING ATTACK: sample u_1..u_k uniform in {0,1}^n; I={i: l_i<=1/2}; u* = coordinatewise majority over {u_i : i in I}.
THM 5.1: if |l_i - l01(y,u_i)| <= n^{-1/2} for all i, then w.p. 2/3, (1/n) sum l01(u*_i,y_i) <= 1/2 - Omega(sqrt(k/n)). Cor 5.2: exact-release (Kaggle-style) leaderboard error > Omega(sqrt(k/n)).
Ladder under its modified attack: bias O(sqrt(log k / n)) (improvements are at most O(log k)).
COMPARISON NOTE: our gate claim n = O((1/eps) log T / eta^2) has the same form as Thm 3.1 with Ladder threshold eta <-> our gate eps and Ladder deviation eps <-> our eta. So it restates Thm 3.1's compression argument; not a new theorem as far as read. Caveat: Ladder's guarantee concerns min-so-far leaderboard value, not accepted-candidate utility. Constants not verified.

Sources:
- arXiv:1502.04585 (Blum & Hardt), https://arxiv.org/pdf/1502.04585 (read full text)

## E8 — Dwork et al. (arXiv 1411.2664; arXiv 1506.02629): adaptive query bounds, Thresholdout, SparseValidate

**SOURCE** · literature · task T5 · 2026-11-28 19:18 UTC

arXiv 1411.2664 (STOC 2015 full version), READ first ~30k chars. Informal Thm 1: n0 = O((log m)^{3/2} sqrt(log|X|)/tau^{7/2}) and n1 = O(log m log|X|/tau^4) (adaptive queries answerable; inefficient). Thm 2 (efficient, noise-perturbed answers): n0 = O(sqrt(m)(log m)^{3/2}/tau^{5/2}). Thm 3 (r rounds of adaptivity): n0 = O(r log m / tau^2). Naive empirical averaging needs linear m. Intro states Hardt-Ullman (HU14) and Steinke-Ullman (SU14) show n^2 queries is a barrier for efficient algorithms under crypto assumptions.
arXiv 1506.02629 (Generalization in Adaptive Data Analysis and Holdout Reuse), READ sec 1 only (intro). Thresholdout: uses holdout to check whether phi's training mean is close to its true mean; releases only a single "close" bit if not overfit, else a noisy holdout value. SparseValidate: analyst gets Boolean function of holdout; generalization via description length of transcript; formal statement in Sec 4.2 NOT READ. Approximate max-information defined in Def 10 (not read). Intro: max-info I_inf(S,Y)=log max P[S=s|Y=y]/P[S=s].
Not verified: exact Thresholdout theorem constants; Science 2015 version (not retrieved).
Note for us: SparseValidate is the closest published analogue of an accept/reject gate on a holdout with description-length bound; we must compare with its Sec 4.2 once read.

Sources:
- arXiv:1411.2664 (read via https://arxiv.org/pdf/1411.2664, first portion)
- arXiv:1506.02629 (read via https://arxiv.org/pdf/1506.02629, intro only)

## E9 — Selective classification (Geifman & El-Yaniv arXiv 1705.08500 read; El-Yaniv & Wiener JMLR 2010 metadata only); Scheirer 2013 metadata only

**SOURCE** · literature · task T5 · 2026-11-28 19:18 UTC

GEIFMAN & EL-YANIV 2017 (arXiv 1705.08500, READ sections 1-5.1, not the full paper): selective classifier (f,g), g:X->{0,1}; coverage phi(f,g)=E_P[g(x)]; selective risk R(f,g)=E_P[l(f(x),y)g(x)]/phi(f,g) (eq 1). Goal: Pr_{S_m}{R(f,g) > r*} < delta (eq 2).
Thresholding: g_theta(x)=1 iff kappa_f(x) >= theta (eq 3). Lemma 3.1 (Gascuel & Caraux 1992): let B*(r_hat, delta, S_m) solve sum_{j=0}^{m r_hat} C(m,j) b^j (1-b)^{m-j} = delta; then Pr{R(f|P) > B*} < delta (exact binomial bound on a fixed classifier).
THM 3.2 (SGR, uniform convergence over a binary search): with k = ceil(log2 m) thresholds searched, Pr{ exists i: R(f,g_i) > B*(r_hat_i, delta/k, g_i(S_m)) } < delta. Proof: union bound over k fixed-threshold tests, each conditioned on accepted sample size. Note: this is a union over log m thresholds for a FIXED classifier f, not an adaptive sequence of candidates.
Softmax response kappa = max_j f(x|j) used as confidence rate; experiments: 2% top-5 ImageNet error at 99.9% confidence with ~60% coverage (abstract).
EL-YANIV & WIENER 2010 (JMLR 2010, 'On the Foundations of Noise-free Selective Classification'): METADATA ONLY via Semantic Scholar (DBLP journals/jmlr/El-YanivW10; DOI 10.5555/1756006.1859904 as listed by S2, not checked with Crossref). Full text NOT READ; I did not extract their definitions or theorems. Their risk-coverage definitions are taken from Geifman & El-Yaniv's restatement above.
SCHEIRER ET AL 2013 'Toward Open Set Recognition' (IEEE TPAMI; DOI 10.1109/tpami.2012.256, verified metadata via Crossref): METADATA ONLY. Open space risk definition NOT retrieved; no text read.

Sources:
- arXiv:1705.08500 (Geifman & El-Yaniv), https://arxiv.org/pdf/1705.08500 (read partially)
- El-Yaniv & Wiener JMLR 2010, S2 id bcd842c0e6e731f347523d774b089cdf21d9e8f1, DOI 10.5555/1756006.1859904 (metadata only)
- Scheirer et al., TPAMI, DOI 10.1109/tpami.2012.256 (Crossref metadata only)

## E10 — Overfitting in program repair and LLM test-gaming: metadata/abstract only; no numbers from full text

**SOURCE** · literature · task T5 · 2026-11-28 19:18 UTC

SMITH, BARR, LE GOUES, BRUN, FSE 2015 'Is the cure worse than the disease?': DOI 10.1145/2786805.2786825 verified via Crossref (metadata). Full text NOT READ. No quantitative findings reported here.
QI, LONG, ACHOUR, RINARD, ISSTA 2015 'An analysis of patch plausibility and correctness...': DOI 10.1145/2771783.2771791 verified via Crossref (metadata). Full text NOT READ. No quantitative findings reported here.
SWE-bench+ (arXiv 2410.06992, Aleithan et al.): ABSTRACT ONLY (search snippet, truncated before numbers). Manual screening of SWE-agent+GPT-4 resolved instances vs PRs. Numbers not retrieved.
SWE-ABS (arXiv 2603.00520): ABSTRACT ONLY (search snippet). Claims: one in five 'solved' patches from top-30 agents on SWE-Bench Verified are semantically incorrect due to weak tests; strengthens 50.2% of instances; rejects 19.71% of previously passing patches; top score 78.80% -> 62.20%. Unverified beyond abstract.
UTBoost: not searched.
Our gate's relevance: these show weak-test acceptance of wrong patches empirically (SWE-ABS abstract). Not a theorem.

Sources:
- DOI 10.1145/2786805.2786825 (Crossref verified, metadata only)
- DOI 10.1145/2771783.2771791 (Crossref verified, metadata only)
- arXiv:2410.06992 (abstract only, search snippet)
- arXiv:2603.00520 (abstract only, search snippet)

## E13 — T6 Prior art C: model learning, protocol RE, learnability limits, lifelong/negative transfer, conservation laws, belief revision, CEGIS

**SOURCE** · literature · task T6 · 2026-11-28 19:20 UTC

READ-STATUS KEY: [FULL] = full text fetched and read by me; [ABS] = arXiv abstract only; [META] = Crossref/Semantic Scholar metadata only (title/venue/year/DOI; no text read); [MEM] = statement written from my own background knowledge, NOT verified against a retrieved source. Do not cite [MEM] items as sourced.

THEME 1 — model extraction from software
- Angluin 1987, "Learning regular sets from queries and counterexamples", Information and Computation. DOI 10.1016/0890-5401(87)90052-6 [META]. Introduces the minimally adequate teacher (membership + equivalence queries) and L*. MEM: L* uses at most n-1 equivalence queries for an n-state target and polynomially many membership queries (O(|Σ|n^2 + n log m), m = longest counterexample). Relevance: equivalence queries are the step a black-box engine cannot answer exactly; any system must approximate them (conformance testing / sampling), so guarantees are relative to that oracle.
- Angluin 1981, "A note on the number of queries needed to identify regular languages", Information and Control. DOI 10.1016/s0019-9958(81)90090-5 [META]. MEM: combination-lock DFAs force exponentially many membership queries for membership-only identification. Full text not read.
- Vaandrager 2017, "Model learning", Communications of the ACM 60(2). DOI 10.1145/2967606 [META]. Full text not read. MEM (unverified): summarises active automata learning of TLS, SSH, TCP implementations, and approximates equivalence queries by conformance testing (random/W-method style). Related retrieved [META]: Fiterău-Broştean et al., "Model learning and model checking of SSH implementations", SPIN 2017, DOI 10.1145/3092282.3092289.
- Cui, Kannan, Wang 2007, "Discoverer: Automatic Protocol Reverse Engineering from Network Traces", USENIX Security. NOT RETRIEVED: no index hit in this session. Citation from memory, not verified.
- Comparetti, Wondracek, Kruegel, Kirda 2009, "Prospex: Protocol Specification Extraction", IEEE S&P. DOI 10.1109/SP.2009.14 [META via Semantic Scholar]. Full text not read.
- Narayan, Shukla, Clancy 2015, "A Survey of Automatic Protocol Reverse Engineering Tools", ACM Computing Surveys. DOI 10.1145/2840724 [META]. Full text not read. Related survey: Kleber, Maile, Kargl 2019, IEEE COMST, DOI 10.1109/comst.2018.2867544 [META].

THEME 2 — limits
- Gold 1967, "Language identification in the limit", Information and Control. DOI 10.1016/s0019-9958(67)91165-5 [META]. Full text not read. MEM: no class containing all finite languages and at least one infinite language is identifiable in the limit from positive presentations.
- Angluin 1980, "Inductive inference of formal languages from positive data", Information and Control. DOI 10.1016/s0019-9958(80)90285-5 [META]. Full text not read. MEM: tell-tale condition (for each L_i, a finite D_i ⊆ L_i such that no L_j ⊊ L_i contains D_i) characterises identifiability in the limit from positive data for indexed families.
- Rice's theorem: no textbook retrieved in this session. MEM: every non-trivial semantic (extensional) property of programs is undecidable. Cite a standard textbook (e.g. Sipser) after verification.
- Wolpert & Macready 1997, "No free lunch theorems for optimization", IEEE Trans. Evol. Comput. 1(1). DOI 10.1109/4235.585893 [META]. Full text not read. MEM: averaged over all objective functions (uniform over the set, closed under permutation), all search algorithms have identical performance. Wolpert 1996 (Neural Computation, supervised-learning NFL) NOT RETRIEVED. Wolpert 2020 arXiv:2007.10928 [ABS] notes NFL holds under uniform distributions and that non-uniform priors are needed for comparisons.
- Levin 1974, "Laws of information conservation (non-growth) and aspects of the foundation of probability theory", Problems of Information Transmission 10. Original NOT read. Statement read via [FULL] Vereshchagin, arXiv:1911.05447 (Nov 2019), "Proofs of conservation inequalities for Levin's notion of mutual information of 1974". Vereshchagin states (citing Levin 1974): Thm 1: for algorithm A, I(A(x):y) ≤ I(x:y) + c_A (with I(x:y)=K(x)+K(y)-K(x,y), prefix complexity). Thm 2: for a uniformly computable family of probability measures P_x on Ξ, E_{P_x(z)}[2^{I(<x,z>:y)}] ≤ 2^{I(x:y)+c_A}. Vereshchagin notes that Levin stated these without proof and that the probabilistic inequality (Thm 2) had no published proof until his paper. Interpretation (mine): a computable transformation or a sampled extension cannot create mutual information with y beyond a constant; in expectation-bounded form, the information "budget" is conserved up to an additive constant that depends on the algorithm.

THEME 3 — cumulative learning and transfer
- Baxter 2000, "A Model of Inductive Bias Learning", JAIR 12. DOI 10.1613/jair.731 [META]. Full text not read. MEM: bounds on the number of tasks and samples per task needed to learn a bias (hypothesis class family) that transfers to new tasks from the same environment. Earlier conference version: Baxter, COLT 1996, DOI 10.1145/238061.238071 [META].
- Pentina & Lampert 2014 (ICML), "A PAC-Bayesian bound for Lifelong Learning", arXiv:1311.2838 [ABS]. Abstract read: a PAC-Bayesian generalization bound for lifelong learning covering parameter transfer and representation transfer; yields two algorithms. Exact bound not read.
- Ben-David, Blitzer, Crammer, Kulesza, Pereira, Wortman Vaughan 2010, "A theory of learning from different domains", Machine Learning 79. DOI 10.1007/s10994-009-5152-4 [META]; Crossref lists year 2009 (online first). Full text not read. MEM: for source/target distributions, target error ≤ source error + d_HΔH(S,T)/2 + λ, where λ is the error of the best joint hypothesis.
- Wang, Dai, Póczos, Carbonell, "Characterizing and Avoiding Negative Transfer", arXiv:1811.09751 (CVPR 2019) [FULL]. The paper defines negative transfer relative to a fixed algorithm A: negative transfer condition (NTC) R_PT(A(S,T)) > R_PT(A(∅,T)), where A(∅,T) is the same algorithm trained with target data only; negative transfer gap (NTG) = R_PT(A(S,T)) − R_PT(A(∅,T)). The authors argue the comparison must be algorithm-specific (not against the best target-only algorithm). Their three factors: algorithm dependence, source-target divergence (joint distribution), and target-label size. Their remedy is a discriminator-based source-data filter. Note: the CVPR venue is from memory; the arXiv v4 text was read.
- Knoblauch, Husain, Diethe 2020, "Optimal Continual Learning has Perfect Memory and is NP-hard", ICML 2020, arXiv:2006.05188 [ABS]. Abstract read: optimal CL algorithms generally solve an NP-hard problem and require perfect memory. Exact theorem statements not read.

THEME 4 — knowledge update and synthesis
- AGM 1985, "On the logic of theory change: Partial meet contraction and revision functions", Journal of Symbolic Logic 50(2). DOI 10.2307/2274239 [META]. Full text not read. MEM (unverified): revision * satisfies K*1 success (A ∈ K*A), K*2 inclusion (K*A ⊆ K+A), K*3 vacuity (if ¬A ∉ K then K+A ⊆ K*A), K*4 consistency (if A is consistent then K*A is), K*5 extensionality (if A and B are logically equivalent then K*A = K*B), K*7/K*8 (superexpansion/subexpansion, the iterated/ordering constraints). Contraction postulates -, ÷ etc. are in the same paper.
- Solar-Lezama, "The Sketching Approach to Program Synthesis", APLAS 2009, DOI 10.1007/978-3-642-10672-9_3 [META]. Full text not read. Also Solar-Lezama 2012, "Program sketching", STTT, DOI 10.1007/s10009-012-0249-7 [META]. MEM: CEGIS loop = synthesise a candidate satisfying the current finite set of counterexample inputs (inner solver), verify it (outer verifier), add a counterexample on failure, repeat until verification passes or the set is unsatisfiable. The CEGIS term and the exact loop are from the sketching papers as I recall them; not verified against the text here.

RELEVANCE NOTES (for the capability-adding system: verified guard/action pairs added to an engine that can abstain)
- Angluin/L*: the equivalence query is the bottleneck; a system must approximate it, so any "verified" claim is conditional on the conformance oracle. Conventional coding agents do not do this learning; they generate patches and run tests.
- Gold/Angluin tell-tale: identifiability from positive examples is impossible for rich classes, so the system needs negative or abstention signals. Abstention is a way to avoid over-generalisation.
- Levin conservation (read via Vereshchagin): a computable transformation of an input cannot add mutual information with a fixed y beyond a constant. This is a candidate constraint for "no free information from a deterministic pipeline" arguments, but it is about information content, not about correctness of capabilities. Needs careful translation before use.
- Negative transfer (Wang et al. [FULL]): define harm relative to the same algorithm with and without the new data. This suggests the evaluation for each added guard/action should compare the engine with and without it on the same test set.
- No-free-lunch and NP-hardness results: they constrain universal guarantees across all domains. Any progress guarantee must assume a distribution or a restricted class.

NOT DONE / OPEN: Discoverer full citation not retrieved; Rice and Wolpert 1996 not retrieved; Gold, Angluin 1980/1981/1987, Baxter, Ben-David, AGM, Vaandrager, Prospex and Narayan were not read as full text (metadata only). Semantic Scholar hit HTTP 429 twice; Crossref was used instead.

Sources:
- doi:10.1016/0890-5401(87)90052-6
- doi:10.1016/s0019-9958(81)90090-5
- doi:10.1145/2967606
- doi:10.1145/3092282.3092289
- doi:10.1109/SP.2009.14
- doi:10.1145/2840724
- doi:10.1109/comst.2018.2867544
- doi:10.1016/s0019-9958(67)91165-5
- doi:10.1016/s0019-9958(80)90285-5
- doi:10.1109/4235.585893
- arxiv:2007.10928
- arxiv:1911.05447
- doi:10.1613/jair.731
- doi:10.1145/238061.238071
- arxiv:1311.2838
- doi:10.1007/s10994-009-5152-4
- arxiv:1811.09751
- arxiv:2006.05188
- doi:10.2307/2274239
- doi:10.1007/978-3-642-10672-9_3
- doi:10.1007/s10009-012-0249-7

## E37 — T29 Prior art D (short): read levels and quoted statements

**SOURCE** · literature · task T29 · 2026-11-28 20:59 UTC

READ LEVELS: Ben-Hamou/Boucheron/Ohannessian (arXiv 1412.8652, Bernoulli 23(1) 2017, DOI 10.3150/15-BEJ743 from PDF header, not Crossref-verified): FULL TEXT read, pp.1-9 of 25 (sections 1-2, start of 3). Kossen/Farquhar/Gal/Rainforth (arXiv 2103.05331, ICML 2021 PMLR 139): FULL TEXT read partially (abstract, sec 1-2). Lotfi et al. (arXiv 2312.17173, ICML 2024 PMLR 235): read sec 1, 3, 4.1-4.4 (partial). Pentina-Lampert (arXiv 1311.2838, ICML 2014): read sec 1-2 partial. Wu-Yang (arXiv 1504.01227): ABSTRACT only (search snippet). Bennett-Carvalho 2010 CIKM (DOI 10.1145/1871437.1871677, from Semantic Scholar metadata, not verified): METADATA only. DreamCoder (arXiv 2006.08381): ABSTRACT only. NOT retrieved: McAllester-Schapire 2000, McAllester-Ortiz 2003, Orlitsky et al. 2003, Orlitsky-Suresh 2015, Valiant-Valiant 2011, Efron-Thisted 1976, Sawade 2010, Blumer et al. 1987, Baxter 2000. Semantic Scholar was rate-limited (HTTP 429); tool budget exceeded.

QUOTES: Ben-Hamou et al.: 'Good and Turing ... proposed to estimate the missing mass using the Jackknife estimator G_{n,0} = K_{n,1}/n'; 'heavy tails lead to ... consistency of the Good-Turing estimator: G_{n,0}/M_{n,0} -> 1 in probability'; 'we also obtain confidence intervals for the Good-Turing estimator in the Poisson setting'. Missing-mass concentration: 'sub-Gaussian concentration on the left tail, sub-gamma concentration on the right tail with scale proxy 1/n' (variance proxy v_n^- = 2EK_2(n)/n^2 as extracted; OCR of tilde terms unclear). Their Bernstein form: 'P{Z > E[Z] + sqrt(2vs) + cs} <= e^{-s}'. Paper cites McAllester-Schapire [33] and McAllester-Ortiz [32] as having studied concentration of the Good-Turing/missing-mass estimate (secondhand; their theorems NOT read). No MSE bound for Good-Turing was seen in the read portion.

Kossen et al. (intro/sec 2): 'As actively selecting labels introduces a bias; we further show how to remove this bias while reducing the variance'; bias correction uses importance-sampling weights from Farquhar et al. 2021 (LURE). No '1/q' statement seen in the read text.

Lotfi et al. sec 4.1 (read): 'R(h) <= R_hat(h) + Delta sqrt((log 1/P(h) + log 1/delta)/(2m))' with probability 1-delta for finite hypothesis class with prior P(h), risk in interval of size Delta; Solomonoff prior with log 1/P(h) <= K(h|A) log2 <= C(h) log2 + 2 log C(h). Zero-error linear form (L ln2 + ln 1/delta)/k is NOT stated there; it has a sqrt and nonzero empirical risk term.

Pentina-Lampert (sec 1-2, read): McAllester (1999) PAC-Bayes bound quoted as er(Q) <= er_hat(Q) + sqrt((KL(Q||P) + log(1/delta) + log m + 2)/(2m-1)). Baxter (2000) cited for task environments and VC-based lifelong bounds; their bound is 'a PAC-Bayesian generalization bound ... that offers a unified view on existing paradigms for transfer learning'. No negative-transfer statement seen in read text.

Wu-Yang (abstract): 'support size of a discrete distribution whose minimum non-zero mass is at least 1/k ... sample complexity ... within universal constant factors of (k/log k) log^2(1/eps)', improving 'k/(eps^2 log k)' of [VV13].

ONE-SENTENCE ANSWERS: (1) Partly: Ben-Hamou et al. read contain the Good-Turing identity (n+1)E M_{n,0} = E K_{n+1,1} and estimator K_{n,1}/n, i.e. unseen mass from singletons with no labels; the 'classes/engine' framing is not in the source. (2) Not seen: no 1/q label-count statement in read Kossen text. (3) Not seen: the zero-error bound (L ln2+ln(1/delta))/k is not in Lotfi et al.; Lotfi's version has sqrt and empirical risk; the linear zero-error form is the standard consistent-hypothesis bound but Blumer 1987 was NOT retrieved, so it is unsourced here.

Sources:
- arXiv:1412.8652
- DOI:10.3150/15-BEJ743
- arXiv:2103.05331
- arXiv:2312.17173
- arXiv:1311.2838
- arXiv:1504.01227
- arXiv:2006.08381
- DOI:10.1145/1871437.1871677

## E48 — Gibbs-algorithm generalisation error = symmetrized KL information / inverse temperature (Aminian et al. 2021) covers H9 T5b

**SOURCE** · pi · task T35 · 2026-11-28 21:23 UTC

Aminian, Bu, Toni, Rodrigues, Wornell, 'Characterizing the Generalization Error of Gibbs Algorithm with Symmetrized KL information', arXiv:2107.13656 (2021); extended version arXiv:2210.09864. Abstract retrieved; full text not read. The abstract states an exact characterisation of the expected generalisation error of the Gibbs algorithm in terms of the symmetrized KL information between training samples and output hypothesis.
Relevance: the equilibrium law of the Barker-gated loop (H9) is a Gibbs posterior pi_H ∝ p0 exp(beta Uh_H). So its holdout optimism is I_SKL(K;H)/beta, nonnegative for every knowledge-base space. H9's ideal-gas covariance formula sum_j Cov(gh_j, n_j(H)) is the product-law special case. I re-derived the identity in three lines for countable KB and bounded scores (H9 v3, T3a') and confirmed it numerically to 3e-16 on 300 small instances. I did not compare regularity conditions with the paper.
Related follow-ups seen in the same search (abstracts only): transfer-learning Gibbs algorithms via conditional symmetrized KL (arXiv:2111.01635); meta-learning Gibbs (arXiv:2304.14332). These are candidate prior art for any future 'thermodynamic' treatment of cumulative learning or transfer.

Sources:
- http://arxiv.org/abs/2107.13656v1
- http://arxiv.org/abs/2210.09864v1
- http://arxiv.org/abs/2111.01635v1
- http://arxiv.org/abs/2304.14332v1

## E63 — T45 prior-art check for H12 (symmetry floor) and H11 (holonomy of metamorphic relations) — partial, search budget exhausted

**SOURCE** · literature · task T45 · 2026-11-28 21:55 UTC

SCOPE/LIMITS: Budget was 10 searches + 3 fetches. Four Semantic Scholar searches returned HTTP 429 (rate limit) and produced no results: Hunt-Stein / invariant decision rules; anonymous-network symmetry breaking; ugly duckling / no-free-lunch; metamorphic testing oracle problem. Several arXiv/crossref searches returned off-topic hits. No fetch_paper calls were made. Nothing below is a full-text reading of a paper relevant to claims (1)-(4) or to H11. Novelty is NOT judged here; "found/not found in these searches" only.

RETRIEVED (metadata or abstract only, as labelled):
1. Wolpert, D.H. (1996), "The Lack of A Priori Distinctions Between Learning Algorithms", Neural Computation 8(7), DOI 10.1162/neco.1996.8.7.1341. Metadata verified via verify_doi (Crossref). Full text NOT read. Relevance to H12: no-free-lunch / ugly-duckling-type "no a priori preference" statements; closeness to claims (1)-(4) is low-to-moderate (NFL averages over all targets; it does not state an orbit-based accuracy formula or stabilizer criterion).
2. arXiv 2604.19682, "Cycle holonomy captures higher-order compatibility constraints in remote synchronization" (Torres-Hugas, Duch, Gómez, Arenas, 2026-04-21). ABSTRACT ONLY (from search snippet). Relevance to H11: a gauge-coupled phase model where a twisted Laplacian has a zero mode iff all cycle holonomies vanish. This is a continuous-phase (U(1)-type) holonomy/consistency statement, not a permutation-group holonomy classifying predictors; closeness to H11 is conceptual only.
3. arXiv 1301.0379, Arvind (2013), "The Parameterized Complexity of some Permutation Group Problems". ABSTRACT ONLY (snippet). Relevance to base-size/fixing-type quantities for permutation groups: computing a base is NP-complete; closeness to claim (2)/(3) is only through base/fixing-number concepts of Aut(structure) — the claimed formula itself is not in this abstract.
4. Crossref metadata only (no full text, no abstracts read): Ou & Tan (2021) J. Algebra Appl. DOI 10.1142/s0219498823500135 "automorphism group and fixing number of orthogonality graph" — fixing number of specific graph families; low relevance to H12.
5. arXiv search hits with no relevance (titles/abstracts read in snippets only): Chen & de Wolf 2110.13086 (quantum Lasso/Ridge lower bounds); Diakonikolas-Kane-Stewart 1611.03473 (SQ lower bounds, non-equivariant); Motter et al. cond-mat/0502309 (network synchronization, not holonomy). None address equivariant-learner floors or permutation-label holonomy.

NOT COVERED (to be searched in a follow-up with budget; do not treat as checked):
- Hunt–Stein theorem / minimax over group orbits / invariant & equivariant decision rules (Lehmann–Romano, Eaton "Group Invariance Applications in Statistics").
- Equivariant-learner lower bounds / sample complexity of symmetry-aware learning.
- GNN expressivity: Xu et al. 2019 (GIN) and Morris et al. 2019 (WL-GNN), Srinivasan & Ribeiro 2020 (automorphism orbits / node individualization), Abboud et al. 2021 random features for symmetry breaking.
- Anonymous networks: Angluin 1980 STOC; Yamashita & Kameda 1996 (IEEE TPDS) on computing functions in anonymous networks — not verified here.
- Krasner Galois correspondence / Aut-relation duality; Babai/Cameron base size; orbit-counting (Burnside) for orbits of (x,y) pairs.
- Permutation synchronization (Pachauri, Kondor, Singh, NIPS 2013); cycle consistency in matching (Zhou et al. CVPR 2015 / Huang & Guibas); voltage/gain graphs (Zaslavsky); metamorphic testing theory (Chen et al. 2018 survey, Segura et al. 2016 TSE); majority/expander label dynamics (Benjamini-Hatami style; expander-mixing).

CONCLUSION (within these searches only): Found: NFL-type reference (Wolpert 1996, metadata verified) and two abstract-level holonomy/graph-combinatorics items with weak closeness. Not found: any prior statement of claims (1)-(4) jointly, or of H11's holonomy classification of metamorphic relations. Status of the remaining areas: unchecked due to budget/rate limits.

Sources:
- doi:10.1162/neco.1996.8.7.1341 (verify_doi, metadata only)
- arXiv:2604.19682 (search snippet, abstract only)
- arXiv:1301.0379 (search snippet, abstract only)
- doi:10.1142/s0219498823500135 (crossref metadata only)

