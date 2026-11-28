# Final Report

# Final report (T48): mathematical foundations of a self-evolving engine

## 0. Bottom line

The lab did not establish a genuinely new mathematical theory of self-evolving engines. It produced twelve claims (H1–H12), and all twelve survived independent falsifier review in their latest versions. None is formally verified.

- **H1–H8** are a baseline calculus built from known tools; the reviewers rated the parts I could read as "known" or "likely known".
- **H9–H12** are four new formalisms written in response to the operator's direction: statistical mechanics of gates, arbitration topology, metamorphic connections with holonomy, and Galois groups of interfaces. Each has precise objects and theorems that the H1–H6 framework could not state.
- **Novelty of H9–H12:** the reviewers rated the core of H9 (v2), H11 and H12 (v1) "likely known". A handful of specific statements were not located in prior art (listed in section 5), but the searches were shallow and I claim no priority.

Two limits on this report:
- The tool output truncated the final reviews of H2 v3, H8 v2, H9 v3, H10 v2 and H12 v2. I report their board status ("survived") but did not see their final novelty ratings.
- Every computation I read on record is on small synthetic instances. I found no experiment on a real protocol-detection engine.

Common setting: an engine is a partial function f: X → Y ∪ {⊥} (⊥ = abstain); the target is τ; utility is U(f) = μ(correct) − λ·μ(wrong); f is sound if it is never wrong.

## 1. Arguments that survived review (proofs by the PI, not formally verified)

### Baseline calculus (H1–H8)

**H1 v1 — gated evolution (novelty: known, Blum–Hardt Ladder).**
- If the proposer sees only accept/reject bits, a holdout of size n ≥ (2(1+λ)²/η²)·((m+1)·ln(T+1) + ln(2/δ)), with m = ⌊(1+λ)/ε⌋, certifies that every accepted step has true gain ≥ ε − η over T fully adaptive proposals.
- At most m steps are accepted. Under a competence assumption, P(goal not reached) ≤ δ + P(Bin(T,p) ≤ m).
- Reviewer corrections: the guarantee is "for every proposer", not uniform over proposers; the saving against fresh holdouts is about T/(m+1), not T; any side channel beyond the bits voids it.

**H2 v3 — black-box extraction.**
- For a hidden prefix guard with N = s^k possibilities, query-only recovery needs ⌈2N/3⌉ − 1 membership queries (tight).
- One positive sample reduces this to 0 queries (k known) or ⌈log₂ L⌉ queries (k unknown).
- A sample channel helps by at most its total-variation dependence on the engine: average success ≤ (m+q+1)/N + m·ε.
- Accepted mass p_w is sufficient for a large gap but not the operative quantity (counterexample (3f)).

**H3 v1 — verification independence (known).**
- If the verifier's evidence E_V is independent of τ given the proposer's state S, then P(correct | S, accept) = P(correct | S): zero lift, and the proposer could simulate the verdict.
- In general the lift is at most sqrt(I(τ; E_V | S)/2).
- Replay against a reference derived from S certifies consistency only.

**H4 v2 — acquisition accounting (known: Fano plus chain rule).**
- For a zero-error learner on M cells with L labels: Σ_j P(commit_j) ≤ (K + I)/log₂ L, where K = M·log₂ L − H(τ) is prior structure and I = I(τ; Z) is evidence.
- Coverage ≤ Top((K+I)/D), heaviest cells first.
- Interaction decomposition: I(τ; Z, R) = I(τ; S) + Σ_t I(τ; Y_t | past). Internal rounds (self-play, self-generated tests, traces) contribute exactly 0.
- Gate bits contribute at most (m+1)·log₂(T_max + 2).

**H5 v2 — limits of verification (known).**
- Black-box statistical gates have a floor: (1 − β₀)^n ≤ γ + δ.
- Soundness of programs is Π⁰₁-complete.
- Circuit-guard soundness is coNP-complete. Cube-guard overlap takes O(w|A|), but dead-rule detection for cube lists is coNP-complete.
- Randomised query verifiers: P(reject f_{x*}) ≤ P(reject f_⊥) + q/|X|.

**H6 v2 — arbitration identities (likely known).**
- Exact gains for append, consensus and override.
- Append never lowers U when g_N ≥ 0; consensus and override can lower U even when g_N > 0.
- Unanimity utility u_C(k) = (1−e)^k − λ·e^k/(L−1)^(k−1) tends to 0 as k grows (stylised independence model).

**H7 v1 — gap self-knowledge (known: Good–Turing).**
- The missing mass M₀ is estimable without labels by G = N₁/n, with E(G − M₀)² ≤ 18/n + 1/n².
- The number of missing capabilities is not estimable (two-world argument).
- Under a Zipf(s) law, E[M₀] = Θ(n^(−(1−1/s))).

**H8 v2 — zero-failure gate accounting.**
- Certified error = (ln(1/w(c)) + ln(1/δ))/k across fresh, reused and revealed holdouts.
- A global benchmark costs a factor 1/q compared with region-conditional labels.
- Exact value of the retry game under owned-region append: v_n = v_{n−1} + κ_k·(1 − v_{n−1})^(k+1), with κ_k = k^k/(k+1)^(k+1). Then E[installed error] ≤ g·v_T, and this is attained.
- Bounds: (1 − T^(−1/k))·(1 − (1−1/T)^T) ≤ v_T ≤ ln(1 + T/(e−1))/k.
- Ownership of the claimed region is necessary (4d).

### New formalisms (H9–H12)

**H9 v3 — statistical mechanics of gated evolution.**
- Barker gate: accept with probability σ(β·ΔÛ_H). If the proposer is p₀-reversible, the equilibrium is the Gibbs law π_H ∝ p₀·exp(β·Û_H).
- Free energy F_H(ρ) = −E_ρ[Û] + KL(ρ‖p₀)/β is non-increasing along the chain.
- Equilibrium optimism = I_SKL(K; H)/β, which lies in [0, B(e^(2βB/n) − 1)] with B = 1+λ, independent of T and of the size of the knowledge-base space. This identity is Aminian et al. arXiv:2107.13656; I read only the abstract.
- Additive capabilities give Fermi–Dirac occupations n_j = σ(β·ĝ_j + μ_j) and a gap ≤ β·B²/(4n), independent of M.
- T3c′: the pre-equilibrium gap can overshoot the equilibrium gap (exact instance: 0, .0742, .0982, .1033, … → .0746).
- T8c: exact finite-time gap formula for the heat-bath proposer.
- T8d: greedy has the stronger utility guarantee; temperature only lowers the optimism of the reported score.

**H10 v2 — arbitration topology.**
- Objects: rules (U_i, f_i); firing patterns σ(x); atoms E_σ; bipartite rule–pattern incidence graph B(K). Priority regret R = A_all − A_lin.
- T1: 1 − A_lin = μ(E_∅) + W + Amb + R.
- T2: in the pairwise case, R equals the minimum feedback-arc-set weight of the preference digraph (NP-hard to decide).
- T3: R = 0 for every content on a geometry if and only if B is a forest.
- T4: with strict content, the exact exception count is q* = min{|F| : Γ_t(F) acyclic}, and q* ≤ ⌊Σ_σ (1 − 1/|σ|)⌋ ≤ … ≤ β(K).
- T5: 1/k law — A_lin ≥ Σ_σ (1/|σ|)·Σ_{i∈σ} a_i(σ), and this is attained to within ε.
- T6: Hodge bound R ≤ min_φ ‖w − dφ‖₁.
- T7: packing–covering sandwich ν_μ(B) ≤ R_max ≤ min{τ_μ(B), Σ (1 − 1/|σ|)·μ_σ}.

**H11 v1 — metamorphic connections (likely known: Unique Games / synchronization).**
- Objects: a connection K = (Γ, c) with bijective label transports on the edges; defect set D(f), computable without labels.
- T1: flat sections correspond bijectively to Fix(Hol(x₀)); distinct flat sections disagree everywhere.
- T2: h·min(e, n−e) ≤ |D(f)| ≤ Σ_{x∈Err} deg(x). With imperfect relations, add |N| on the right of the lower bound's inequality.
- T3: err(f) ≤ a or err(f) ≥ 1 − a, with a = |D|/(hn); deciding which takes at most ln(1/δ)/(2(1/2 − a)²) labels.
- T4: the transport-plurality operator M satisfies err(Mf) ≤ (λ/(d(1/2 − ε)))²·err(f). Each flat section is an attractor whose basin contains the Hamming ball of radius (1/2 − λ/d)·n.
- Reviewer caveats: h is NP-hard to compute; flatness of τ cannot be checked without labels; T4 needs λ/d < 1/2.

**H12 v2 — Galois theory of interfaces.**
- Objects: state σ = (I, f, S); H_σ = Aut(I, f, S) ≤ Sym(X) × Sym(Y); agnostic operators are the equivariant kernels.
- Galois ambiguity: A_H(t) = 1 − (1/n)·Σ_x max_y q_x(y), with q_x(y) = |Ω(x,y) ∩ gr t| / |Ω(x,y)|.
- T1: symmetry is conserved along any agnostic trajectory.
- T2/T3: E err(f_s, t) ≥ A_{H₀}(t) for all s, attained; sound coverage ≤ Cov_{H₀}(t).
- T4: the floor is monotone in the subgroup lattice. Synergy example: floors (1 − 1/b, 1 − 1/a) for two engines separately, 0 jointly.
- T4′: a fixed agnostic learner can still get worse when a relation is added.
- T5: A = 0 ⇔ Cov = 1 ⇔ H_σ ≤ Γ_t ⇔ some deterministic agnostic operator outputs t.
- T6: counting formula for Fix_H.
- T7: the floor vanishes for every t if and only if H is trivial. The theory is therefore silent for rigid states (for example, raw bytes exposed as features) and for non-equivariant agents.

## 2. Empirical evidence (finite computations, not proofs)

- **H1:** Monte Carlo with an adaptive proposer, 200 trials, T = 200, n = 1441: 0 failures.
- **H2:** grid check of (3c); minimum ratio 1.44.
- **H3:** 3000 random instances; worst LHS/bound ratio 0.997.
- **H4:** 40,000 random instances; D·Σc_j/(K+I) reached 1.0000 and was never exceeded.
- **H5:** random decision trees and gates; no violation.
- **H6:** 20,000 exact-arithmetic instances for the identities; exact enumeration for u_C.
- **H7:** exact enumeration over 640 distributions; n·MSE ≤ 1.24 against the bound of 18 (the bound is loose).
- **H9:** the symmetrized-KL identity confirmed to 3e-16 on 300 instances; the overshoot instance computed exactly.
- **H10:** exhaustive K₄ check (β = 3, q* ≤ 1).
- **H11:**
  - 333,404 (f, t) cases with 0 violations (E60).
  - 18,900 cases with equality in 80; flat-section count equal to |Fix(Hol)| in 41/41 (E59).
  - Dynamics at n = 2000–3000 converged from error 0.05–0.45 in 1–4 rounds, even where the proved basin is tiny or empty. The theorem is far from the observed behaviour.
  - Limitation: the adversarial-tie tests used gauge-trivial connections.
- **H12:** brute force over Sym(X) × Sym(Y) for (a,b) ∈ {(2,2), (2,3), (3,2)} gives the predicted floors; T7 checked for n ≤ 3 (E65); 150 and 400 random-instance checks of T1–T3, T5, T6.

## 3. Conjectures and open items (unreviewed)

1. **Exception lower bound (H10).** ν_P ≥ c·β/log β in the pairwise case (Erdős–Pósa type). The dynamics of gated adjacent-swap reordering have not been analysed.
2. **Unification of H11 and H12.** The holonomy group (label-invisible errors) and the Galois group (interface-invisible distinctions) should both be instances of one "indistinguishability groupoid" of a state, with a floor of the form 1 − (1/n)·Σ_x max_y q_x(y) over its orbits. Not proved.
3. **Composite floor (interpretation, not a theorem).** Residual error after a closed episode ≥ max{A_{H₀}(t), 1 − Top((K + I(τ;S) + external bits)/D)}; the certified part is bounded by H8; the arbitration loss is given by H10 T1.
4. **Approximate symmetry.** A stable version of A_H for near-automorphisms, which would make H12 informative for almost-rigid real interfaces.
5. **Non-bijective label actions in H11**, which is where a genuine sheaf would appear, and a cross-engine vocabulary-translation cocycle. Not started.
6. **Feasible-time oracle inequality for the Barker gate** on a structured knowledge-base space. Open; H9 T4 holds only at exact equilibrium.
7. **Reach of the observed dynamics.** Whether the convergence seen in H11 far beyond the proved basin, and the Zipf progress law, hold on real engines.

## 4. Falsified or withdrawn claims

- **H1:** the uniform-over-proposers reading is false (a lookup-table candidate defeats it); the "factor T saving" was overstated.
- **H2 v2 (3c):** the "iff in terms of positive mass p_w" is false. A point-mass channel with p_w = 0 recovers w from one sample.
- **H4 v1:** Σ_j I_j ≤ I is false for correlated priors. The (e)(i) coverage bound was wrongly stated for all learners.
- **H5 v1 (d2):** "detects with probability ≤ q/|X|" is false (the always-reject verifier).
- **H6 v1 (5):** the unconditional "more voters eventually worse than two" is false when u_C(2) ≤ 0; the "iff" fails at e = 0; the "λ ≥ 1" restriction was unnecessary.
- **H8 v1 (4):** the aggregate error bound without region ownership is false. Repeated partial claims drive the error to g.
- **H9 v2:** "the true gap is nondecreasing in T" is false (the overshoot instance). The suggested utility advantage of finite temperature was withdrawn (greedy dominates in the additive model).
- **H10:**
  - "Negative transfer = H¹ of the nerve of the guard cover" is false (contractible nerve with R > 0).
  - "β is the exception count" is false (K₄).
  - T2 holds only for oriented graphs.
  - The v1 cardinality bound was corrected.
- **H12 v1:** the synergy example was false without a label-pinning relation (E62). "No structural negative transfer" was over-broad (T4′).

## 5. Novelty

### Relative to prior art

- **Self-declared or reviewer-rated known:** H1 (Ladder, arXiv:1502.04585), H2 (needle-in-haystack, Le Cam), H3, H4 (Fano), H5 (Rice, SAT), H6, H7 (Good–Turing; the sharp constants are in Rajaraman et al. arXiv:1705.05006), H8 (1)–(3) (Occam, multiple testing).
- **H9:** Barker/Gibbs, PAC-Bayes and differential-privacy generalisation are textbook. The gap identity is Aminian et al.
- **H10:** T2 and T6 are feedback-arc-set and HodgeRank ideas.
- **H11:** Unique Games on expanders, connection-Laplacian Cheeger inequalities, majority decoding (sources cited by the reviewer).
- **H12:** Curie's principle and the equivariance literature (Kaba & Ravanbakhsh arXiv:2312.09016, cited by the reviewer, not read by me).
- **Not located in the searches done** (shallow; E63 records four rate-limited searches and no full texts read):
  - H8 (4b)–(4c): the retry-game recursion and its log-T bounds.
  - H9: T3c′ overshoot, T8c, T8d.
  - H10: T3 (forest criterion), T4 (exception count via the top-choice digraph), T7 (sandwich) for rule bases.
  - H12: the exact formulas A_H and Cov_H, T5 and T7 in this setting.
  - H11: the combination of a label-free certificate with a zero-label operator, as a statement about metamorphic testing.
- These are modest and elementary. Likely neighbours are Berge-acyclicity, rationalizable choice, Erdős–Pósa and Hunt–Stein.

### Relative to a conventional coding agent

A conventional agent already does propose–test–accept with fallback chaining, which is all H1 and H6 guarantee. The theory adds accounting the agent does not perform:

- **Information budget (H3, H4).** Self-generated tests carry zero target information.
- **Certified error (H8).** Certified error per accepted change under retries, plus the region-ownership rule.
- **Gap estimate (H7).** A label-free estimate of the residual gap.
- **Rule-order diagnostic (H10).** Whether reordering can fix a rule base (forest test) or exceptions are required.
- **Metamorphic defect (H11).** A lower bound on error from the defect when the relations are correct.
- **Symmetry floor (H12).** A coding agent is useful precisely because it is non-equivariant: it imports name semantics and priors. H12 does not bound it; it classifies its contribution as symmetry-breaking input.

None of these has been shown to improve a real agent.

## 6. Limitations

- No formal verification; "survived" means one falsifier found no defect.
- Finite, static model throughout: fixed μ and τ, i.i.d. holdouts, exact labels. Drift is covered only by a TV bound and a no-free-lunch remark.
- Key hypotheses are unverifiable in practice:
  - bit-only feedback (H1, H8, H9);
  - conditional independence of verifier evidence (H3);
  - correctness of the metamorphic relations (H11);
  - equivariance (H12), which is vacuous for rigid interfaces by T7.
- Several quantities are NP-hard to compute (h in H11, R in H10); the oracle attainments in H12 are not algorithms.
- H9's guarantees are at equilibrium, with exponential mixing in general.
- No sheaf-theoretic, categorical, type-theoretic or game-theoretic formalism was completed. The one sheaf-style claim tried was refuted.
- No real-engine experiment; protocol detection served only as motivation for prefix and cube guards.

## 7. Next steps, in order of value

1. Instrument one real rule-based engine: compute B(K), τ_P, ν_P, the Good–Turing gap and the metamorphic defect, and test whether the forest criterion and the 1/k law predict observed arbitration loss.
2. Prove or refute conjecture 2 (groupoid unification) and conjecture 4 (approximate symmetry). These decide whether H11 and H12 amount to a theory or two observations.
3. Do the full prior-art reading that was rate-limited: Hunt–Stein, anonymous networks, rationalizable choice, Erdős–Pósa for hypergraph incidence, metamorphic-testing theory.
4. Extend H11 to non-bijective transports (a cellular sheaf) and state the gluing obstruction correctly, given the refuted nerve version.
5. Formalise H8 (4b), H10 T3 and H12 T2/T5 in a proof assistant. They are finite and combinatorial, and are the cheapest route to actual verification.

## Registry status (generated from the database)

- H1 Gated evolution: safety with O(log T) holdout under full adaptivity, and liveness under proposer competence: **survived_review**
- H2 Black-box capability extraction needs |Sigma|^k/3 queries; one positive sample collapses it to O(k|Sigma|): **survived_review**
- H3 Verification independence: a verifier whose evidence is independent of the target given the proposer's state gives zero correctness lift: **survived_review**
- H4 Knowledge-acquisition rate bound: sound coverage gain on an L-ary gap is at most (information received)/(log L minus Fano slack), heaviest cells first: **survived_review**
- H5 Limits of verification: 1/n floor for black-box statistical gates; Rice and coNP barriers for exact verification; cube guards as an easy case: **survived_review**
- H6 Negative transfer under arbitration: exact interference identities (append / consensus / override), consensus tax, drift exposure: **survived_review**
- H7 Gap self-knowledge: the unseen-capability mass is estimable label-free (Good-Turing), the unseen-capability count is not; Zipf progress law: **survived_review**
- H8 One accounting for zero-failure gates: certified error = (log candidate-set weight + log 1/delta)/k; fresh vs reused vs revealed holdouts; 1/q cost of global benchmarks; retry inflation is unavoidable: **survived_review**
- H9 Statistical mechanics of gated evolution: Barker gate => Gibbs equilibrium, free-energy H-theorem, T-independent holdout reuse, Fermi-Dirac occupation law: **survived_review**
- H10 Arbitration topology: priority-list regret of a rule base lives on the cycles of the rule–atom incidence graph (vanishing criterion, exception count, 1/k law, Hodge bound): **survived_review**
- H11 Metamorphic connections: holonomy classifies label-invisible errors; isoperimetric label-free error certificate; transport-plurality evolution converges with zero labels: **survived_review**
- H12 Galois theory of engine interfaces: symmetry floor for interface-agnostic evolution (exact error/coverage formulas, closed-system impossibility, lattice monotonicity): **survived_review**

## Unfinished or failed tasks

- T23 [pi] Continue the research (cycle 2): blocked_budget Task cost cap $8.00 would be exceeded.
