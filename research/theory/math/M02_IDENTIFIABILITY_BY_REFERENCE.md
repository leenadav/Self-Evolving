# M02. Which gaps can be found, from which reference (Q-FL-35; also Q-FL-36 in part, Q-FL-40 in part)

Mathematical research lane (Opus), 2026-11-29. Status: proposal for the theorist, the protocol falsifier and the PI. It changes no gate, criterion or permission. Labels as in `README.md`: **[P]** proved here, **[K]** known prior art (recalled), **[C]** conjecture, **[G]** judgement.

## 0. Answer first

1. **One definition covers every reference class.** A reference is an observation channel on the desired behaviour τ. Two targets the channel cannot tell apart are equivalent. The **identifiable gap** is the set of inputs that are gaps under *every* target equivalent to the true one. Nothing outside it can be claimed with error below ½ under a two-point prior, whatever the budget (Le Cam). Combining references intersects the equivalence classes. [P]
2. **"No reference, no gap" is true, but the plan's R-none arm is not referenceless.** Authorized traffic from legitimate clients carries an implicit reference: "every input in the support of D should be recognised". Under that assumption, **abstention gaps are identifiable from unlabelled traffic, and misclassification gaps are not.** H-M1-ref (prior 0.85) predicts that R-none recovers at most 1 in 5 knockouts. It will be falsified by construction if most G-KO knockouts make the engine abstain. **Recommendation: the falsifier stratifies G-KO by effect type (abstain or relabel) and registers H-M1-ref per stratum.** [P for the dichotomy; the knockout mix is unknown to me]
3. **A second implementation O reveals the disagreement set, not the gap.** Gaps where T and O are wrong *in the same way* (the common-mode set) are unidentifiable from O at any sample size. Without an assumption on O, nothing on the disagreement set is identifiable either: T or O could be the wrong one. Two bounds hold in general: μ(g) ≥ μ(T ≠ O) − μ(O wrong) and μ(g) ≤ μ(T ≠ O) + μ(T = O ≠ τ). [P]
4. **Labels are complete but local.** Each exact label settles one input. Detection of a gap of mass μ needs about ln(1/δ)/μ labels, and that is necessary. Labels identify nothing outside the support of the label distribution. [P, K]
5. **Specification text identifies exactly its violations.** Under-specification (several allowed outputs) and open clauses shrink the identifiable set to the points where the spec is decisive. [P]
6. **Mixtures can be strictly stronger than the union of their parts, but only through cross-input constraints.** Pointwise references (labels, decisive spec clauses) never combine to identify more than their union. **A relational spec** (an invariance or transport between inputs) **combined with sparse labels** propagates each label over its connected component, and identifies gaps that neither identifies alone. **O with labels on the disagreement set** cuts the label cost of estimating μ(g ∩ {T ≠ O}) by a factor of about μ(T ≠ O). [P]

**Relation to the theorist's round 1** (`EVOLUTION_MECHANISM_FOUNDATIONS_1.md`, PR #118 branch at dcdf2ce). Its Thm 1 (no reference, no gap: worst-case error ≥ β/2), Thm 2 (label bits via Fano, the ln(1/δ)/β floor) and Thm 3 (ordering of reference classes; adjudication needs independent references) cover the core. Theorem 1 below is the same two-point argument, stated as a set-valued identifiable gap so that each class becomes a computation. Its Prop 4 (an LLM's pretraining is a reference, so add an R-pretrain row) and this note's Corollary 1 (authorized traffic is a reference, so stratify by effect type) are complementary corrections to H-M1-ref, and both should be applied. The parts here that the theorist's note does not have are Corollary 1, the common-mode bounds of 2.4, and Propositions 2 to 4.

## 1. Setting

- T: X → Y ∪ {⊥} is the engine's observable behaviour (the projection π is built in), where ⊥ means abstain. τ: X → Y ∪ {⊥} is the desired behaviour, unknown to E. The inputs come from D.
- The **gap** is g(τ) = {x : T(x) ≠ τ(x)}, with mass μ(g) = D(g).
- A **reference** R is a family of distributions P_τ^R on an observation space, the law of everything E observes from R when the desired behaviour is τ. The engine T, its source and unlabelled samples from D are always observed. Their law does not depend on τ.
- **Admissible targets.** 𝒯 is the set of τ allowed a priori. Every implicit assumption ("τ never crashes", "τ recognises every legitimate input") is a restriction of 𝒯, and therefore a reference in disguise.
- **Equivalence.** τ ~_R τ′ iff P_τ^R = P_τ′^R. The class of τ is [τ]_R = {τ′ ∈ 𝒯 : τ′ ~_R τ}.

**Definition (identifiable gap).** g_*^R(τ) = ∩_{τ′ ∈ [τ]_R} g(τ′) = {x : T(x) ≠ τ′(x) for every τ′ ∈ [τ]_R}.

**Theorem 1 (identifiability boundary) [P].** (i) If x ∉ g_*^R(τ), then every test that declares "x is in the gap" errs with probability at least ½ under the uniform prior on {τ, τ′}, for some τ′ ∈ [τ]_R with x ∉ g(τ′). The error is that large because the observations have the same law under both. (ii) Combining references intersects classes: [τ]_{R₁ ∧ R₂} ⊆ [τ]_{R₁} ∩ [τ]_{R₂}, with equality when the two channels are independent given τ. Hence g_*^{R₁ ∧ R₂} ⊇ g_*^{R₁} ∪ g_*^{R₂}. (iii) Granularity: if the gap is redefined over a coarser output map κ, with gap {κ(T) ≠ κ(τ)}, the identifiable set can only shrink.

*Proof.* (i) Le Cam's two-point argument: with identical observation laws, the sum of the two error probabilities is at least 1. (ii) The joint law determines each marginal, so equal joints give equal marginals: the inclusion ⊆ always holds. For equality, use the converse: if the channels are independent given τ for every τ ∈ 𝒯, equal marginals give equal products, hence equal joints. The union statement follows from ⊆ alone. (iii) Every κ-gap is a gap. ∎

This is ordinary statistical identifiability of a functional, applied to the gap; nothing here is new [K]. Its value is that each reference class below becomes a computation of [τ]_R.

## 2. The classes one by one

### 2.1 None (R-none): source, executor, unlabelled D

The observation law does not depend on τ, so [τ] = 𝒯 and g_* = ∩_{τ′∈𝒯} g(τ′): **exactly the inputs where T violates a property every admissible target has** [P]. With 𝒯 unrestricted, that set is empty. With the usual implicit restrictions it is:

- **U1 (totality and budget).** τ never crashes or exceeds its budget. Then the crash and budget-exhaustion inputs are identifiable.
- **U2 (recognition of legitimate traffic).** τ(x) ≠ ⊥ for every x in the support of D. Then **g_* ⊇ {x ∈ supp D : T(x) = ⊥}**, so the abstention gaps are identifiable. Their mass is estimable at rate O(1/√n) from n unlabelled samples, with no labels at all.
- **Misclassification gaps** {T(x) ∉ {⊥, τ(x)}} are not identifiable under U1 and U2. The target τ′ = T on those inputs is admissible and has the same observation law.

**Corollary 1 (effect-type dichotomy) [P].** Under R-none with U1 and U2, and with 𝒯 exactly the targets allowed by U1 ∩ U2, a concealed gap is identifiable in full on supp D iff the engine abstains (or crashes) on all of it there. It is identifiable in part iff it abstains on part. A gap on which the engine outputs a wrong label is never identifiable.

**Consequence for M1.** A G-KO knockout that deletes a dispatch arm typically turns recognised inputs into abstentions. Abstentions are U2-identifiable. A knockout that narrows a predicate so that inputs fall to another arm produces a misclassification, which is not identifiable. H-M1-ref as registered pools both kinds. The prediction "R-none recovers ≤ 1 in 5" is then a prediction about the knockout mix, not about references. The plan's trivial baseline (ranking by abstention counts) is the U2 estimator and should do well on the abstain stratum. **Proposal:** the protocol falsifier records each knockout's effect type before freezing. H-M1-ref is then registered per stratum: R-none recall ≥ 0.6 on the abstain stratum (predicted by Corollary 1) and ≤ 0.2 on the relabel stratum. Only the second half tests the need for a reference. [G for the thresholds]

**Gold's theorem in this frame [K].** Unlabelled legitimate traffic is positive data for the language "inputs that should be recognised". Gold (1967) says that a superfinite class of such languages cannot be identified in the limit from positive data. In gap terms, positive data can never show that T is *wrong to recognise* an input. It can show that T is wrong to *abstain* on one, under U2. U2 is exactly the one-sided reference positive data supports.

### 2.2 Labels (R-label)

Observation: i.i.d. pairs (X_i, λ(τ(X_i))), with X_i ~ D_L and λ a labelling map. λ is the identity for exact labels. A coarse labelling, such as "which software produced the flow", is not the identity.

- **Support.** [τ] contains every τ′ that agrees with τ through λ on supp D_L. Hence g_* = {x ∈ supp D_L : λ(T(x)) ≠ λ(τ(x))} (D_L-a.e.), and, with 𝒯 unrestricted off the support, nothing off the support is identifiable [P]. Restrictions such as U1 still identify crashes there. If D_L ≠ D, the identifiable mass is D(g ∩ supp D_L). Label coverage, not label count, is the first limit.
- **Coarse labels.** Only gaps visible through λ are identifiable: a coarser observation enlarges the class [τ] (a channel-monotonicity fact, not Theorem 1(iii), which coarsens the gap's own output map). A software-of-origin label identifies "T's verdict is incompatible with the software that produced the flow". It does not identify a wrong sub-field when the label does not carry one.
- **Detection.** With D_L = D and exact labels, a gap of mass μ is seen at least once in n labels with probability 1 − (1 − μ)^n. Detection with confidence 1 − δ therefore needs n ≥ ln(1/δ)/(−ln(1 − μ)) ≈ ln(1/δ)/μ, and by the same formula no smaller n suffices [P; this is the floor behind Fable's H5]. Estimating μ(g) to ±ε costs O(μ(1 − μ)·ln(1/δ)/ε² + ln(1/δ)/ε) labels [K, Bernstein]. Localising g within a class of regions of VC dimension d, in the realisable case, costs Θ((d + ln(1/δ))/ε) labels (Hanneke 2016) [K].
- **Bits per label.** One exact label carries at most H(τ(X) | X, past) ≤ log₂ |Y ∪ {⊥}| bits about τ. For the gap indicator alone it carries at most the binary entropy h(μ) bits. When gaps are rare, a label stream is an inefficient channel for gap discovery, at about μ·log₂(1/μ) bits per label [P].

### 2.3 Specification text (R-spec)

Model the spec, as E reads it, as a relation Spec ⊆ X × (Y ∪ {⊥}): the outputs it allows at each input. It reveals τ(x) ∈ Spec(x). With exact reading:

- g_* = {x : T(x) ∉ Spec(x)}: **exactly the spec violations** [P].
- **Under-specification.** Where |Spec(x)| ≥ 2, the input is in g_* only if T(x) is outside the allowed set. A spec that permits "accept or reject" for reserved values identifies nothing there.
- **Open clauses.** A registry clause such as "values in R are assigned, others reserved for future use" is decisive on assigned values only. A closed enumeration in T against an open registry is a gap on the assigned values T omits, and on nothing else.
- **Reading errors.** E's reading is a noisy channel. If E's reading is wrong on a fraction η of the decisive inputs it acts on, then a fraction of up to η of the claimed spec violations are false. That error is not statistical: more traffic does not reduce it. Only a second reading or another reference class does. [G for the model]

### 2.4 A second implementation (R-diff)

Observation: O(x) on any input (unlimited queries at a cost), where O is another implementation with its own error set e_O = {O ≠ τ}.

- **No assumption on O.** Both τ = T and τ = O (on the disagreement set A = {T ≠ O}) are admissible, and neither is ruled out. Beyond what U1 and U2 already identify, g_* adds nothing. [P]
- **O correct except on mass ≤ η_O.** Then **μ(g) ≥ μ(A) − η_O**, since g ⊇ A \ e_O. And **μ(g) ≤ μ(A) + ρ**, with ρ = μ({T = O ≠ τ}) the common-mode mass, since g ⊆ A ∪ {T = O ≠ τ}. The common-mode part is unidentifiable from O at any sample size: τ′ = T on it gives the same observations. [P]
- **Correlation is the whole question.** ρ is the mass where both implementations fail identically. Two implementations written from the same misreading of a spec, or sharing a parser library, have large ρ. That is Fable's H3 condition (verification independence) in identifiability form: a reference correlated with T is blind exactly where it is correlated.
- **Three or more implementations.** If at least three implementations err independently *given the true output* (class-conditional independence), their per-class error rates are identifiable up to a relabelling of classes, under Kruskal's rank condition (for example full-rank confusion matrices and non-degenerate class priors), by Kruskal's uniqueness theorem (Dawid and Skene 1979; Allman, Matias and Rhodes 2009) [K]. Pointwise membership in g is then a posterior probability, not a certainty. Class-conditional independence is the assumption to doubt: for parsers derived from one specification it is implausible on exactly the hard inputs [G].

### 2.5 The engine's own tests and documentation (R-tst)

Tests are exact labels on a designer-chosen finite set S_test. Documentation is a partial spec. Then g_* ⊇ the failing tests, plus the documented-behaviour violations. Because S_test is not a sample from D, **no mass statement follows**: a passing suite says nothing about μ(g) without a representativeness assumption [P]. **For G-KO this class is empty by construction**: the falsifier removes the tests and docs that mention the knocked-out capability. R-tst should not be expected to find knockouts, and its recall on G-KO measures only the trace detector's misses.

## 3. When mixtures beat the union

**Proposition 2 (pointwise references do not add) [P].** Assume 𝒯 is a product set (no prior restriction links different inputs) and the references are independent given τ, so that the joint class is the intersection. If every reference in a set constrains τ pointwise, that is, P_τ^R depends only on (τ(x))_{x ∈ S_R} through constraints τ(x) ∈ C_R(x), then g_* of the mixture is the union of the separate g_* sets.

*Proof.* The joint constraint at x is ∩_R C_R(x). T(x) is outside the intersection iff it is outside some C_R(x). ∎

Labels and decisive spec clauses are pointwise. Their union is all a mixture of them gives.

**Proposition 3 (relational spec plus sparse labels) [P].** Let the spec contain relations: a graph Γ on X whose edges (x, x′) carry bijections φ_e with τ(x′) = φ_e(τ(x)). Examples are "the verdict does not depend on field F" and "swapping the endpoints maps the verdict by a known map". Let labels be available on a set L. Then on every connected component C of Γ that meets L, τ is determined on all of C, and g_* ∩ C = g ∩ C.

On a component with no label, the possible targets are the flat sections of the relations (assignments consistent with every edge). x ∈ g_* iff no flat section passes through (x, T(x)).

*Proof.* Along a path, composing the bijections determines τ at each vertex from its value at any one vertex. A label fixes that value. On unlabelled components, the class [τ] is the set of flat sections. A flat section is determined by its value at one point, so the one through (x, T(x)), if it exists, is the only admissible target that does not put x in the gap. ∎

Neither reference alone identifies the gap at an unlabelled x of a labelled component. The label says nothing about x, and the relation alone leaves x unidentified whenever some flat section passes through (x, T(x)), which always happens on a tree component. Together they do. Fable's H11 develops the label-free half of this (the holonomy defect certificate). Proposition 3 is the identifiability statement it rests on; I have not verified H11 itself.

**Proposition 4 (O-guided labelling) [P].** Let A = {T ≠ O}, with μ(A) known from unlabelled samples. Draw labels only from D restricted to A. Estimate μ(g ∩ A) by μ(A)·p̂, where p̂ is the fraction of labelled disagreements on which T is wrong. Its variance is μ(A)²·p(1 − p)/n. Plain labelling, used to estimate the same quantity μ(g ∩ A) = μ(A)·p, has variance μ(A)p(1 − μ(A)p)/n. The ratio is μ(A)(1 − p)/(1 − μ(A)p) ≈ μ(A)(1 − p) when μ(A) is small. The label count falls by that factor, but **the common-mode mass ρ is not estimated at all**, and it needs labels outside A. ∎

## 4. Summary table

| Reference | Identifiable gap g_* | Cost to detect a gap of mass μ | Blind spot |
|---|---|---|---|
| None + U1, U2 | crashes, budget hits, abstentions on supp D | O(1/μ) unlabelled samples | every misclassification |
| Labels (exact, D_L) | g ∩ supp D_L | ≈ ln(1/δ)/μ labels (tight) | off-support mass; anything coarser than λ |
| Spec (exact reading) | spec violations | free per input once read; reading error η does not shrink with data | under-specified and open clauses |
| Second implementation | ∅ without assumptions; μ(g) ∈ [μ(A) − η_O, μ(A) + ρ] | O(1/μ(A)) queries to see A | common-mode mass ρ |
| ≥ 3 implementations, class-conditionally independent | per-class error rates (Kruskal) | not stated here | the independence assumption |
| Own tests and docs | failing tests, doc violations | — (no mass statement) | everything untested; empty on G-KO |
| Relational spec + labels | g on every labelled component | one label per component | unlabelled components where T is flat |
| O + labels on A | g ∩ A, with a factor ≈ μ(A) fewer labels | | ρ |

## 5. Gap definitions and counting (Q-FL-36, partial)

- **The count of gaps is not well defined without an edit language.** Root causes are minimal site sets whose change closes g conservatively. Under a finer edit language, one root cause can split into several. Under a coarser one, independent causes can merge. Only the gap *set* g and its identifiable part g_* are language-free. [P: a counterexample is any gap closed by one edit in a language with a "replace function" operator and by two edits in a language of single-line changes]
- **The number of independent root causes is not identifiable from behavioural references alone,** even with full labels. Two engines with the same behaviour can have different decompositions (one wrong predicate shared by two paths, or two wrong predicates). The observation law depends only on behaviour [P, Theorem 1(i) applied to the root-cause functional]. It becomes identifiable only with code access and a fixed edit language, as a combinatorial property of T's source. That is why localisation is white-box.
- **Rankings.** Ranking by identifiable mass μ(g_*) is estimable without labels for the U2 part (abstentions), with error O(√(μ/n)) per gap. Ranking by cost to close needs M03's quantities. Ranking by closure probability needs a model of the constructor. Only the first is reference-free. [P for the first; G for the others]

## 6. Measurable consequences and refutations

| Claim | Measurement | Refuted by |
|---|---|---|
| Corollary 1 (dichotomy) | R-none recall on G-KO, by stratum (abstain vs relabel) | R-none localises a relabel-stratum knockout with no use of labels, spec or O. That would show an unrecognised implicit reference, which must then be named. |
| Common-mode blindness | Recall of R-diff on knockouts where the second implementation shares the knocked-out behaviour (the falsifier can tell from the key) | R-diff recovering them |
| Proposition 3 | Recall of R-spec + R-label on gaps whose inputs are linked to a labelled input by a relation in the spec corpus, against R-label alone | No difference when the relations are present and were used |
| Label floor | Labels consumed before the first correct detection of each gap, against ln(1/δ)/μ | Systematic detection with far fewer labels at the stated confidence, without another reference |

## 7. Open questions from this note

- **Q-M-04.** Approximate relations: Proposition 3 with relations that hold on a fraction 1 − η of edges. What is identifiable, and at what label cost? This is a Unique-Games-type problem, likely hard in general.
- **Q-M-05.** A testable sufficient condition for small common-mode mass ρ between T and O from unlabelled data alone. I suspect there is none in general, by the same two-point argument, but a bound under an assumption on how the implementations were derived may exist.

## References (recalled, not re-read in this session)

Le Cam, L. (1973). Convergence of estimates under dimensionality restrictions. Ann. Statist. · Gold, E. M. (1967). Language identification in the limit. Information and Control 10. · Dawid, A. P. and Skene, A. M. (1979). Maximum likelihood estimation of observer error-rates using the EM algorithm. JRSS C 28. · Allman, E., Matias, C. and Rhodes, J. (2009). Identifiability of parameters in latent structure models with many observed variables. Ann. Statist. 37(6A). · Kruskal, J. (1977). Three-way arrays: rank and uniqueness. Linear Algebra Appl. 18. · Hanneke, S. (2016). The optimal sample complexity of PAC learning. JMLR 17.
