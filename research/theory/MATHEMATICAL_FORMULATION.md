# MATHEMATICAL FORMULATION (Sonnet 1, Phase A)

> **Phase B amendment.** Parts of this file were challenged and conceded; see `RESPONSE_TO_CHALLENGE.md` and `../HYPOTHESIS_REGISTRY.md` for the current statements (notably H-T-10, H-T-06, H-T-05, H-T-11, H-T-02, H-T-01, H-T-03, H-T-08, H-T-12, H-T-13, A-11 and MATH Lemma 3 for TCP). Text below is the Phase A record and is **not** edited.


Status legend used throughout: **[Established]** = a published or elementary result, stated with its conditions;
**[Derived]** = follows from established results plus the stated assumptions (proof sketch given); **[Conjecture]** =
believed, not proved; **[Definition]** = a modelling choice. Nothing here is a guarantee about real traffic unless
its assumptions (ASSUMPTIONS.md, `A-nn`) hold. Theorems about *learning* are conditional on A-03/A-04; theorems
about *certifying* a finished detector are far weaker in their assumptions and are the most useful part.

## 1. Observable representation  [Definition]

Σ = {0,…,255}. The engine's view of a flow (A-01) is a bounded trace

τ = ((d₁, w₁), …, (d_k, w_k)),  d_i ∈ {c→s, s→c},  w_i ∈ Σ^{≤B},  k ≤ K,

with transport t ∈ {tcp, udp}. For the first experiment K = 1 per direction (initial message, as in the engine).
Let 𝒪 be the finite set of such observations; |𝒪| < ∞ because B and K are bounded. This finiteness matters twice:
every language over 𝒪 is regular, so "expressiveness" arguments are about *size and sample complexity*, not
decidability; and anything beyond B bytes is unidentifiable by construction.

The engine is a map E : 𝒪 → F ∪ {⊥_c}, F the known families (88 in the repository; 79 automatic), c ∈ the closed
reason vocabulary (`no-dispatch`, `ambiguous`, `profile-unsupported`, `malformed`, `budget`, `no-payload`,
`incomplete`, `no-handshake`, `midstream`, `invalidated`).

## 2. Knowledge gaps and unknown traffic  [Definition]

Let Q be the (unknown, drifting) distribution of observations at a deployment.

- **Residual**: R = {τ : E(τ) = ⊥_c, c ∈ {no-dispatch, profile-unsupported, malformed}}. Other codes are lifecycle/
  capture artefacts and are excluded (A-02).
- **Type-I gap (extension gap)**: `c ∈ {profile-unsupported, malformed}` with a selected family f. The prior
  structure of f is *partially* right; the hypothesis space is a **refinement of the existing profile P_f** (a new
  field value, option, version). Learning cost should be measured *relative to P_f* (§4.3).
- **Type-II gap (novel-family gap)**: `c = no-dispatch`. No structure is assumed; the null for the test is the
  uniform/unstructured model (A-06).
- **Gap mass**: g = Q(R). It is *measured*, not learned, and is the denominator of any commercial claim.
- **Actionable gap** (an operational definition, parameters (τ_bits, μ_min, n_min)): a model M ∈ 𝓜 together with a
  residual subset S ⊆ R such that (i) compression gain G(M; S) ≥ τ_bits (§4.2), (ii) coverage |S|/|R| ≥ μ_min, (iii)
  the support of S spans ≥ n_min independent sources (A-03).

A residual can be large and *not* actionable: encrypted/compressed traffic, scanners, corrupt captures.
Distinguishing "no structure" from "structure not yet found" is the gap test of §4.2; it is one-sided: it can
confirm structure, never certify its absence (L-07).

## 3. Model class 𝓜: first-message templates  [Definition]

A **segment** is one of (with its parameters):

| Segment | Meaning | Data cost per message (bits) |
|---|---|---|
| `CONST(c)` | fixed byte string c (len ℓ) | 0 |
| `SET({v₁…v_r})` | one of r byte strings | log₂ r |
| `INT(w, endian, lo, hi)` | w-byte integer in [lo,hi] | log₂(hi−lo+1) |
| `LEN(δ)` | w-byte integer equal to (remaining length + δ) | 0 (determined) |
| `TEXT(Γ, delim, ℓmax)` | characters from class Γ up to delimiter | ℓ·log₂|Γ| + ⌈log₂ ℓmax⌉ |
| `RAW(ℓ)` | ℓ opaque bytes, modelled uniform | 8ℓ |

A **template** T is a sequence of segments. A **model** M = {(π_j, T_j)}_{j≤J} is a mixture of templates (message
types), optionally with a message-type automaton A over types for k>1 (§7). P(w | T) is the product of segment
probabilities (uniform on the allowed set) when w parses, else 0.

**Prefix code for the model.** L(M) = L_struct + Σ_j L(T_j) + L(π), with each segment costing a type tag
(log₂ 6 ≈ 2.58 bits) plus parameters (integers via Elias-γ or log₂ of the range; byte strings 8ℓ + a length
code; sets Σ 8ℓ_i + a size code). This is one concrete code (A-05); results must be re-run under at least one
alternative code (e.g. NML-style or a different integer code) to expose code dependence.

**Two-part score.** L(D, M) = L(M) + L(D | M), with L(D|M) = −Σ_τ log₂ Σ_j π_j P(w(τ) | T_j) over D ⊆ R. Observations
that no template parses are charged an **escape code**: a flag costing −log₂ ε_esc plus the raw cost 8|w| (+ length). The
escape gives the model class a built-in outlier mechanism (relevant to H-T-09) and makes L(D|M) finite for every
M, including the **null model M₀** = "everything is escape/uniform", whose score is L₀(D) = Σ_τ (8|w| + length cost).

## 4. Objective, gain and the calibrated gap test

### 4.1 Unconstrained form  [Definition]
M* = argmin_{M ∈ 𝓜} L(M) + L(D | M).

### 4.2 Compression gain and its null distribution  [Established, conditions stated]
G(M; D) = L₀(D) − [L(M) + L(D | M)] (bits).

**Lemma 1 (no-hypercompression).** Let Q_M(D) = 2^{−[L(M)+L(D|M)]} be the code-induced sub-probability of D
(Kraft inequality, holds because L(M) is a prefix code and L(D|M) a proper code given M). If D is drawn from the
*fully specified* null P₀ and M₀'s code is P₀ itself, then for every k ≥ 0: P₀( G(M̂(D); D) ≥ k ) ≤ 2^{−k}, where M̂ is
*any* data-dependent choice of model, including the minimiser. *Proof:* Q(D)/P₀(D) ≥ 2^k has P₀-probability ≤ 2^{−k}
by Markov on the likelihood ratio, because E_{P₀}[Q/P₀] ≤ 1; the sum over the model index is absorbed by L(M)
being a prefix code. (Grünwald 2007, "no-hypercompression" inequality.)

**Use.** A gap alarm at k = 20 bits has false-alarm probability ≤ 10⁻⁶ *under the stated null*, for any amount of
model search. This is the one place where MDL yields a genuine finite-sample guarantee, and it holds for the
minimiser, which a plain likelihood-ratio test does not. **It is exactly as strong as A-06**: if real traffic
that is "boring but not uniform" (e.g. a plain-text log-like stream) is the true null, alarms fire legitimately on
structure that is simply *not a new protocol*. The test establishes "has structure", not "is a protocol", and
not "is not already known".

### 4.3 Type-I gaps: coding relative to the known profile  [Definition]
For a residual observation rejected by family f, replace M₀ by M_f = the engine's profile P_f viewed as a model
(the accepted language with uniform mass). Gain is measured against the best *known-family-conditioned* code,
so a learned extension must beat "f with its documented exclusions". This prevents rediscovering what a
family already encodes.

### 4.4 Constrained synthesis  [Definition]
min_{M ∈ 𝓜} L(M) + L(D | M)  subject to

- (C1) **specificity**: UB_FP(M) ≤ ε_FP, where UB_FP is a *certified* upper bound (§5);
- (C2) **resource**: insts(M) ≤ I_max (A-10: ≤ 10⁴ per pattern, ≤ 10⁵ per set), bytes scanned ≤ B, work ≤ the engine's work limit;
- (C3) **non-regression**: the verdict of every observation with E(τ) ∈ F is unchanged (§6);
- (C4) **support**: ≥ n_min independent sources in the covering set (A-03);
- (C5) **representability**: M compiles into the signature DSL (A-11).

Constraints are hard: infeasible M are excluded, not penalised. The equivalent Lagrangian
L(M) + L(D|M) + Σ_i λ_i·violation_i with λ_i → ∞ is not used because weighted penalties allow trading a
safety constraint for compression. (If no feasible M beats M₀, the correct output is "no proposal".)

**Complexity.** Finding the smallest DFA consistent with labelled samples is NP-hard and not approximable within
any polynomial factor [Established: Gold 1978; Pitt & Warmuth 1993]. Identification from *positive data only*
of a superfinite class is impossible in the limit [Established: Gold 1967]; pattern languages are the classic
learnable-from-positives exception [Established: Angluin 1980], with NP-hard descriptive-pattern search. Our class
is finite and restricted, so these facts do not forbid learning, but they bound what a general search can promise:
the system must use restricted classes and greedy/heuristic search, and make no optimality claim. (L-02.)

**Greedy coverage guarantee.** Treat each candidate rule r_i as covering a subset S_i ⊆ D_train with certified
FP bound f_i. By the union bound the FP of the set is ≤ Σ f_i. Maximising covered training observations under an
additive budget Σ f_i ≤ ε_FP is *budgeted maximum coverage*, for which a cost-benefit greedy plus best single
item attains (1−1/e)/2 of optimum and an enumerated-triples variant attains 1−1/e [Established: Khuller, Moss,
Naor 1999]. [Derived] consequence: rule *selection* (not rule *discovery*) has an approximation guarantee **on
training coverage**; it says nothing about held-out recall.

## 5. Certifying a finished detector (strong results, weak assumptions)

**Lemma 2 (exact uniform-null acceptance).** [Derived, elementary] For a rule whose accept set is regular and
given as a DFA with s states over Σ, the number of accepted strings of length n, and hence
p_U(n) = |L ∩ Σⁿ| / 256ⁿ, is computable exactly by dynamic programming in O(n·s·256) time (equivalently, a vector–
matrix power). For the engine's patterns (RE2, byte semantics) the DFA is obtained by determinisation; the
instruction cap (A-10) bounds the worst case. **Specificity bits** I(M) = −log₂ p_U.
Check against the repository: the engine's own documented measurement of its CoAP acceptance of 200,000 random
datagrams gives p = 1.35·10⁻⁴ ≈ 2^{−12.85}, i.e. ≈12.9 bits of structure: it says the CoAP profile is
*specific to 12.9 bits*, which is the number a certification would have to report.

**Lemma 3 (flow-level multiplicity).** If a flow offers k independent inspected messages and each is accepted with
probability p under the null, P(flow false positive) = 1−(1−p)ᵏ ≤ kp. To keep this ≤ ε need I(M) ≥ log₂(k/ε).
Example from the repository's table: p = 1.35·10⁻⁴, k = 1000 gives 12.6 %; to get ε = 10⁻³ at k = 1000 a rule
needs ≥ 20 bits, e.g. a 3-byte constant (24 bits) at a fixed offset suffices under uniform bytes, a 2-byte one
(16 bits) does not. **This is a design law for synthesis under (C1) for encrypted/high-entropy residuals**, and it
is why [uniform-null analysis ≠ real-traffic specificity] must always be paired with an empirical negative set.

**Lemma 4 (rule of three / Clopper–Pearson).** With 0 false positives in n *independent* negatives, the one-sided
(1−δ) upper bound on the FP rate is 1−δ^{1/n} ≈ ln(1/δ)/n (3/n at δ = 0.05). Certifying ε = 10⁻⁴ costs ≈ 3·10⁴
independent negatives; ε = 10⁻⁶ costs ≈ 3·10⁶. If C candidate rules were screened on the same negatives and the best
kept, replace δ by δ/C (Bonferroni) or use an untouched confirmation set. (A-15.)

**Lemma 5 (constant-field sample complexity).** [Elementary] If a position (or field) takes a value other than the
modal one with probability ≥ ε, then n iid samples are all identical there with probability ≤ (1−ε)ⁿ ≤ e^{−εn};
so n ≥ ln(1/δ)/ε samples suffice to avoid a false "constant" at confidence 1−δ. For ε = 0.01, δ = 0.05, n ≥ 300
*independent* samples (A-03). Fewer samples support only a weaker claim.

**Lemma 6 (missing mass for enumerations).** [Established: Good 1953; McAllester & Schapire 2000] For a field that
takes values from an unknown set, the expected probability mass of values not yet seen after n samples equals
E[N₁]/(n+1) with N₁ = number of values seen exactly once (Good–Turing estimate N₁/n, with concentration). A
detector that enumerates observed values (`SET`) has expected held-out miss ≈ N₁/n *from this field alone*. This
predicts, without training anything, the recall ceiling of enumerated-value synthesis.

## 6. Non-regression  [Derived from an engine property, not a mathematical theorem]

The repository states signature contexts `unknown-req-*` "exist only after dispatch rejected every family"
(SIGNATURES.md) and that a signature "never replaces structural validation". Let E' be the engine with a
synthesized set Σ added. Then for every τ with E(τ) ∈ F, E'(τ) = E(τ) *provided* the unknown-context evaluation is
ordered after dispatch exactly as documented. So C3 reduces to (i) a code-level fact to be checked by the engineer
(the parity/fuzz gates replay frozen answers) and (ii) a statement about what E' can *add*: it may turn some ⊥ into
an identification. False identifications are therefore confined to the residual, which is the very place the
specificity certificate (C1) is about. Non-regression of *verdicts* does not imply non-regression of CPU, memory
or latency, covered by C2 and measured empirically.

## 7. Multi-message structure and state  [Definition + Established limits]

For k > 1, M adds a deterministic or probabilistic automaton A over template labels per direction. Passive learning
of A from positive traces uses state merging: k-tails (Biermann & Feldman 1972), RPNI/EDSM (Oncina & García 1992;
Lang et al. 1998), ALERGIA for stochastic automata (Carrasco & Oncina 1994), Bayesian model merging with
MDL-style scoring (Stolcke & Omohundro 1994), and modern implementations (flexfringe). Active learning (L*,
Angluin 1987) needs membership queries, which A-08 forbids. Known limit [Established]: convergence of state
merging requires a *characteristic sample* covering every transition; sparse traces give over-merged (too
general) or under-merged (too specific) automata with no passive guarantee. The theory does **not** assume A is
needed: H-T-07 tests whether the first message already carries most of the discriminative information.

## 8. Generalization (PAC–Occam bridge)  [Established, realizable case]

**Theorem (Occam bound; Blumer, Ehrenfeucht, Haussler, Warmuth 1987).** Let 𝓜_L be the set of models encodable in ≤ L
bits, |𝓜_L| ≤ 2^L, and let M be consistent with n iid samples from the protocol distribution (realizable: A-04
with ε = 0). Then with probability ≥ 1−δ, the *miss rate* of M on fresh samples (Q-mass of protocol messages M
rejects) is ≤ (L ln 2 + ln(1/δ)) / n. Example: L = 200 bits, n = 1000, δ = 0.05: ≤ 0.142; n = 10⁴: ≤ 0.0142.
This links MDL to a generalization claim, and its conditions are binding: iid (A-03 fails at flow level),
realizability (A-04), consistency (zero training misses, so contaminated data breaks it). It bounds *recall on the
positive class only*; it says nothing about false positives against other traffic (that is §5).
Agnostic version: miss rate ≤ empirical rate + √((L ln 2 + ln(1/δ))/(2n)).

**MDL vs BIC vs cross-validation.** [Established] BIC and two-part MDL coincide to first order for regular parametric
families; their differences are at small n, for non-regular (structural, discrete) classes like 𝓜, and in the
choice of code. There is no general theorem that MDL generalizes better than cross-validated model selection;
H-T-02 tests this empirically and predicts a *tie* at moderate n.

## 9. Drift and evolution  [Established tools, to be applied]

For a known family f with model M_f, the per-observation score s_t = L(x_t | M_f) (bits). A CUSUM on log-likelihood
ratios between "before" and "after" models detects a change; its expected detection delay for a post-change KL
divergence D (nats/obs) at false-alarm rate α is ≈ ln(1/α)/D [Established: Page 1954; Lorden 1971]. Example: D=0.1,
α=10⁻⁶ ⇒ ≈ 138 observations. Windowed Jensen–Shannon divergence between template-use histograms (Lin 1991) gives a
bounded (≤ ln 2 nats), symmetric, non-parametric drift score usable when the post-change model is unknown, without
the delay formula. Both assume A-09 *within* each window and a definition of "change" (new field value, new
version). Type-I gaps (§2) are the realisation of drift in observed data.

## 10. Conformal open-set rule  [Established, narrow guarantee]

For each known family f hold out calibration observations of f, define nonconformity a_f(x) = L(x | M_f). Split-
conformal p-value p_f(x) = (1+#{cal : a_f ≥ a_f(x)})/(1+n_cal). Declare "novel w.r.t. all f" iff max_f p_f(x) ≤ α.
*Validity*: if x is exchangeable with f's calibration set, P(max_f p_f ≤ α) ≤ P(p_f ≤ α) ≤ α. *No validity claim* for
power against novelty, under covariate shift, or under adversarial inputs (Barber et al. 2023 give weights for
non-exchangeable cases with extra assumptions). The engine's structural acceptance is already a *hard* decision;
conformal is only an add-on to flag *within-accepted* observations that are atypical (drift early warning).
Whether it adds value over thresholding L(x|M_f) is H-T-12 and the answer may be no.

## 11. Information-theoretic quantities actually used  [Definition]

- Per-byte (per-position) empirical entropy H(X_i) (small-sample bias-corrected, e.g. Miller–Madow): types a position
  as constant/enumerated/integer/opaque.
- Mutual information I(X_i; X_j) or deterministic dependence H(X_j | X_i) = 0: detects length/offset fields and
  repeated fields. Used only as a *proposal* mechanism; the MDL score decides acceptance.
- KL / JS divergence: drift and cluster distance.
Anything else from the brief's list (HMMs, Bayesian networks, formal verification beyond §5) is *not* in the
core formulation; see THEORY.md §6 for the necessity table.
