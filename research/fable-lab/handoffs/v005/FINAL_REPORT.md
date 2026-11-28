# Final Report

# Final report: mathematical foundations of a domain-agnostic evolution engine (Culvert Labs)

## Bottom line

The programme produced a coherent model of gated, evidence-driven engine evolution and six registered claims. Three survived independent review; three were returned with gaps that have one-line repairs not yet re-reviewed. **No theorem here is new**: every reviewer rated novelty "known" or "likely known", and I agree. Nothing is formally verified. The engine has not been run on a real system; the only real-engine work is a partial read of the protocol-detector repository.

What the work does establish is a set of conditions under which an evolution loop can and cannot make certified progress, and which of those conditions a conventional coding agent violates.

## The model (definitions, not results)

- **Behaviour.** An engine is a function f: X → Y ∪ {⊥}, where ⊥ is explicit abstention. The target τ is ground truth. f is *sound* if it never gives a wrong definite answer.
- **Utility.** U_λ = coverage − λ·error under an input distribution μ.
- **Capability.** A guard G ⊆ X plus an answer map on G. A knowledge base is a list of capabilities with an arbitration rule: append (old wins), override (new wins) or consensus (disagreement → ⊥).
- **Evolution operator.** Loop: find gap inputs (engine says ⊥) → acquire evidence → synthesise a candidate (any proposer, e.g. an LLM coding agent) → static check in a restricted guard language → hidden-holdout gate returning one accept/reject bit → transactional install.
- **Interface for an unseen engine (five elements).** RUN, observable ABSTAIN, transactional EXTEND with declared arbitration, an EVIDENCE channel that depends on τ, and a VERIFY holdout hidden from the proposer.

## 1. Arguments that survived review (not formally verified)

**H1 v1 — gated evolution, safety and liveness.** Survived; novelty known (Blum–Hardt Ladder transcript-compression argument, arXiv:1502.04585, read in full).
- With holdout size n ≥ (2(1+λ)²/η²)·((m+1)·ln(T+1) + ln(2/δ)) and m = ⌊(1+λ)/ε⌋, for every proposer, with probability ≥ 1−δ, all T adaptive proposals are judged within η of their true gain.
- Every accepted step then has true gain ≥ ε−η, and at most m steps are ever accepted.
- Liveness: if the proposer has probability ≥ p of a good proposal while outside the goal set, the goal is missed with probability ≤ δ + P(Bin(T,p) ≤ m).
- Corrections adopted from review:
  - The guarantee is per proposer, not uniform over proposers.
  - The competence assumption conditions on a filtration.
  - The saving over fresh holdouts is about T/(m+1), not T.
  - The bits-only assumption (proposer sees nothing of the holdout except accept/reject) carries the whole result.

**H2 v3 — black-box extraction.** Survived after two repair rounds; no novelty claimed. N = s^k is the number of possible length-k prefix guards.
- Query-only: distinguishing a guarded engine from the empty one needs ≥ N/2 membership queries; recovering the guard needs ≥ ⌈2N/3⌉−1. Both are tight.
- One accepted input collapses recovery to ⌈log₂ L⌉ queries (0 if k is known).
- Labelled samples whose distribution is independent of the guard give no advantage.
- Necessary condition: with ε the average total-variation distance of the sample distributions from any engine-independent one, m samples plus q queries need m+q ≥ min(N/2−1, 1/(6ε)).
- Sufficient condition: accepted-input mass p ≥ N^(−(1−c)) gives a gap ≥ N^c/13.
- Accepted-input mass is not the operative quantity: a channel with zero accepted mass can still reveal the guard in one sample.
- Scope: prefix guards, plus a bounded-overlap generalisation. Nothing for high-overlap classes.

**H3 v1 — verification independence.** Survived; novelty known (data processing, Pinsker, Le Cam).
- If the verifier's evidence is independent of the target given the proposer's state (CI), acceptance gives zero lift: P(correct | state, accept) = P(correct | state).
- Without CI, the lift is at most √(I(τ; E_V | S)/2).
- Two targets the spec reading cannot tell apart force a combined false-accept mass ≥ the acceptance probability.
- Replay against a reference the proposer can read satisfies CI: it certifies non-regression, not correctness.
- Reviewer caveat: the mathematics is near-immediate; the real question is whether CI holds in a given setup.

**Parts of H4–H6 that the reviewers checked and could not break** (the hypotheses themselves are in "needs revision"):
- **H4 (acquisition rate, Fano).** Under an independent uniform prior on gap-cell labels:
  - zero-error commit probability per cell ≤ I_j/log₂L;
  - utility per cell ≤ I_j/D(1/(1+λ), L) when λ > 1/(L−1);
  - Σ I_j ≤ I, so gain follows the heaviest-cells-first ordering;
  - accept/reject bits carry at most m·log₂(T+1) bits of knowledge.
- **H5 (verification limits).**
  - A black-box gate on n holdout points cannot separate candidates differing on mass β better than 1−(1−β)^n (tight).
  - Exact soundness is undecidable for unrestricted capability languages (Rice).
  - Circuit guards: soundness is coNP-complete and overlap NP-complete.
  - Cube guards (fixed bytes or byte sets at fixed offsets): overlap is linear-time, but deadness in a priority list is coNP-complete.
  - A deterministic verifier with fewer than |X| queries cannot decide soundness.
- **H6 (arbitration).**
  - Exact utility-change identities for append, consensus and override.
  - Append has zero interference with existing answers.
  - Consensus on a sound base loses exactly the disagreement mass.
  - Negative transfer is possible under consensus and override even when the new capability's gain on new inputs is positive.
  - Distribution shift raises error by at most TV(μ, μ′).
  - Evidence on an attested region bounds nothing on the unattested part of a guard.

## 2. Empirical evidence (finite computations; none is a proof)

- **Gate simulation (E14, partial).** Naive gate (accept iff empirical gain > 0), 10 seeds, universe of 100,000 inputs:

  | Holdout n | Proposals T | True utility | Harmful accepts (mean / worst) | Zero-harm runs |
  |---|---|---|---|---|
  | 300 | 1,000 | 0.658 | 2.9 / 6 | 1/10 |
  | 300 | 10,000 | 0.591 | 20.7 / 35 | 0/10 |
  | 1,000 | 1,000 | 0.718 | 0.8 / 3 | 4/10 |

  Harm grows with adaptive reuse, as the theory predicts.
  - The threshold-gate grid was run, but I could not re-read its numbers in this task and do not quote them.
  - The fresh-holdout and leaky-proposer grids and the arbitration experiment were **not run**.
  - The theorem's sufficient n was never evaluated in code, so the simulation does not test the theorem's regime.
- **H1.** Reviewer Monte Carlo: 200 trials, T=200, n=1441, adaptive proposer; 0 failures; largest deviation 0.061 against η=0.4. The bound is loose.
- **H2.**
  - Binary search checked exhaustively on small cases.
  - Exact optimal success never exceeded the TV bound on 4 small parameter sets × 5 (m,q) pairs × 40 random families (max excess 1e−16).
- **H3.** 3000 random discrete instances without CI: 0 violations; worst ratio to the Pinsker bound 0.997.
- **H4.**
  - Adversarial channel search: utility bound never violated; worst ratio 0.84 (not tight).
  - 4000 random single-cell channels and 1000 two-cell channels: no violation (my own check).
- **H5.** Brute force on a 3-point space, n=2: 20,000 random gates stayed ≤ 11/36; the zero-failure gate hit 11/36 exactly.
- **H6.**
  - Identities held on 20,000 random instances in exact rational arithmetic (reviewer) and 5000 more (mine).
  - The consensus formula matched Monte Carlo to 0.001.

## 3. Conjectures and unreviewed material

- **Corrected H4/H5/H6 statements** (my repairs, recorded in the decision log, not re-reviewed):
  - H4: the n-sample coverage bound Σ q_j(1−(1−q_j)^n) holds for zero-error learners, and as a utility bound for any learner when λ > 1/(L−1).
  - H5: for a randomised q-query verifier, P(reject planted error) − P(reject all-⊥) ≤ q/|X|.
  - H6: "more consensus voters eventually lowers utility below the 2-voter value" requires that value to be positive; the consensus-beats-priority equivalence requires e > 0; the ordering override ≥ consensus ≥ append for a sound capability holds for every λ ≥ 0.
- **Algorithmic version of the acquisition bound** via Levin's information conservation (Vereshchagin, arXiv:1911.05447, read): sketch only, never registered.
- **Minimality of the five-element interface.** Each element carries a named guarantee, but no theorem says all five are necessary. Conjecture.
- **CI holds for typical coding-agent self-testing** (tests written from the same spec reading). A modelling conjecture; not measured.
- **Proposer competence** (H1's liveness assumption) for real LLM proposers: untested.
- **Acquisition bounds under structured priors**: open. The current result only describes a structureless world.

## 4. Falsified or withdrawn claims

- **H2 v1:** "a sample channel is not replaceable by membership queries", unconditionally. Withdrawn; false when samples are independent of the guard. Also an off-by-one in the recovery bound.
- **H2 v2:** "the gap is exponential exactly when p ≥ s^(−o(k))". False: p = s^(−k/2) gives a gap of about s^(k/2).
- **H2 v2:** "the separation is a property of accepted mass p". False: the p = 0 point-mass channel recovers the guard in one sample.
- **H1:** the uniform-over-proposers reading is false (a lookup-table candidate fitted to the holdout). The "saves a factor T" sentence was overstated.
- **H4 (e)(i) as written:** false. With n = 0 and L = 2 a uniform guesser gets coverage Σq_j/2 > 0.
- **H4 (d) without independent cells:** false. With fully correlated labels, Σ I_j = M·log₂L while I = log₂L.
- **H5 (d) randomised wording:** false. An always-reject verifier "detects" with probability 1.
- **H6 (5):** "eventually below u_C(2)" is false when u_C(2) ≤ 0 (e=0.5, L=2, λ=10); the "iff" fails at e = 0.
- **T18's statement** that H3–H6 had no verdicts is superseded; all four were reviewed.

## Novelty

**Relative to prior art: none at the theorem level.**
- H1 is the Ladder argument. Dwork et al.'s SparseValidate (arXiv:1506.02629, Sec. 4.2) is probably closer still, but that section was not read.
- H2 is the classical combination-lock bound. The Angluin attributions are from memory, not retrieved.
- H3–H6 are textbook tools (Fano, Pinsker, Le Cam, Rice, SAT).
- In the retrieved literature I found no paper proving progress guarantees for an actual LLM self-improvement loop. The Darwin Gödel Machine (arXiv:2505.22954, first pages read) explicitly disclaims them and reuses its benchmark adaptively. That search was limited and does not establish absence.
- The only candidate contribution is the assembly: abstention-aware capabilities, declared arbitration, evidence accounting and a bits-only gate as one interface contract. I do not claim it is new.

**Relative to a conventional coding agent** (propose patch, run visible tests, iterate):
- The agent sees per-test failures, which breaks H1's bits-only assumption; its adaptive reuse is uncontrolled.
- Its tests usually derive from its own reading of the spec, so H3 says passing them adds no correctness lift beyond consistency.
- Fallback chaining already gives it the append guarantee; the H6 reviewer made this point.
- What the framework adds is discipline, not capability:
  - a hidden holdout with a threshold and an accept budget;
  - explicit abstention;
  - an evidence channel that must depend on ground truth;
  - a restricted guard language where overlap is cheap to check.
- Synthesis itself is still done by the coding agent.

## Limitations

- **Idealised models.** I.i.d. holdout, stationary target and distribution, deterministic engine, no side channels.
- **The gate is expensive in the worst case.** By my arithmetic from the H1 formula, λ=1, ε=0.05, η=0.025, T=1000, δ=0.05 needs about 3.7 million labelled holdout points. The Monte Carlo suggests the bound is very conservative, but no tighter bound was proved.
- **Liveness is assumed, not derived.** Nothing here shows a proposer finds good candidates.
- **The acquisition bound says nothing about structured domains**, which is where inductive bias helps.
- **Protocol detection was only read, and partially.**
  - No overlap graph was computed and no evolution step was run on the detector.
  - The read suggests most dispatch guards are cube guards under priority arbitration, with consensus for DNS/CoAP.
  - One-byte guards carry large drift exposure.
- **Prior art coverage is thin.** Many items are abstract-only or metadata-only; program-repair overfitting papers were not read.
- **Experiments are incomplete**, as listed in section 2.

## Next steps, in priority order

1. Submit the corrected H4/H5/H6 statements as v2 for review.
2. Finish the simulation: threshold gate at the theorem's n, fresh-holdout and leaky-proposer baselines, and the arbitration experiment. Report the harm rate against the bound.
3. Run one real evolution step on protocol-detector: compute the cube-guard overlap graph, add one protocol family by append behind a hidden labelled-traffic holdout, and measure the gain.
4. Measure CI in practice: compare the acceptance lift of agent-written tests against independent traffic labels.
5. Prove a tighter gate bound (variance-based, or exploiting that capabilities change few inputs) to bring the holdout size down to something usable.
6. Read SparseValidate Sec. 4.2 and the program-repair overfitting papers before making any external claim.
7. Extend the acquisition bound to structured priors, and decide whether the five-element interface is provably minimal.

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

## Unfinished or failed tasks

- T23 [pi] Continue the research (cycle 2): blocked_budget Task cost cap $8.00 would be exceeded.
- T41 [pi] Research review round 2: running 
