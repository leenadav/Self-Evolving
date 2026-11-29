# M01. The gain bound: how much accumulated knowledge can save, measured in bits of search (Q-FL-29, Q-FL-30; also Q-FL-31, Q-FL-38 in part, Q-FL-39a)

Mathematical research lane (Opus), 2026-11-29. Status: proposal for the theorist and the PI. It changes no gate, criterion or permission. Labels are defined in `README.md`: **[P]** proved here (by hand, not machine-checked), **[K]** known prior art (cited from memory, not re-read in this session), **[N]** finite numerical check, **[C]** conjecture, **[G]** judgement.

## 0. Answer first

1. **The saving is an information quantity, and it is exact in one unit.** Measure the cost of closing a gap in *bits of search*: the code length log₂ 1/q(y) of the accepted fix y under the proposer's distribution q. In that unit, the expected saving at task t of the best possible use of the past over the best possible data-free proposer is exactly **I(Y_t ; D_{t−1} | X_t)**: the mutual information between the current fix and the past tasks, given what the system observes about the current gap. This is the relatedness quantity Q-FL-30 asks for. [P, an identity]
2. **The headroom has two parts.** Against a given cold-start proposer q₀, the oracle saving (the headroom, written 𝓗 to avoid a clash with entropy) is 𝓗 = **I(Y ; Θ | X) + D(P̄ ‖ q₀ | X)**. The first term is shared structure of the task environment Θ. The second is miscalibration of the cold start, which a better default could remove without any data. [P, the redundancy identity, K]
3. **Learning the headroom costs at most I(Θ ; D_n) bits in total over n tasks.** The Bayes learner's shortfall from the oracle, summed over all tasks, is at most the information the task history carries about the environment. That is at most log₂ M for an environment family of M members, and about (d/2)·log₂ n for a smooth d-parameter family. [P for the bound; K for the rates]
4. **Search counts (ranks) follow the bits to within log₂(1 + ln N).** The log-rank of the first accepted candidate is at most its code length for every outcome, and at least the conditional entropy minus log₂ L_N in expectation, where L_N = 1 + 1/2 + … + 1/N. The slack is tight (it is reached by a Zipf law), and it is not small: 3.3 bits at N = 10⁴. [P, N]
5. **Consequences for the plan.** (a) **Transfer headroom is at most H(Y | X)**: the better per-task discovery and construction already pin down the fix, the less room is left for accumulated knowledge. Together with Corollary 6 (an empty bundle gives exactly zero gain), this accounts for the cycle-2 and cycle-3 instrument findings; the residual entropy itself was never measured [G]. (b) **In a stationary environment the gain saturates.** Cost per task cannot fall below H(Y | X, Θ) − log₂ L_N, so "compounding" is a transient: the per-task saving converges to the headroom from below and cannot exceed it. (c) **Safe accumulation costs one bit in total, not one bit per task.** In code length (not in ranks), a Bayesian mixture of "use K" and "cold start" with prior ½ each is never worse than the better of the two by more than 1 bit over the whole sequence. The plan's fixed λ = 0.5 mixing guarantees only 1 bit *per task* against cold, though against a comparator that may switch on every task. In ranks neither holds; the theorist's interleave does. (d) **Task count.** About 32 tasks *suffice* for half of a 3-bit-per-task ceiling in a 19-parameter environment, by an upper bound on the shortfall. This is a sufficient count, not a proven necessary one, so it does not prove that five gaps fail. It does say that no guarantee exists at five. [P for (a) to (c); (d) is an asymptotic illustration, N]

**Relation to the theorist's round 1** (`EVOLUTION_MECHANISM_FOUNDATIONS_1.md`, PR #118 branch at dcdf2ce, Thm 7 to 10). That note bounds the expected *count* E[G] through a Rényi-½ information 𝓘 (Arikan). This note bounds the expected *log-count* and the code length through Shannon information. Both are correct, and they bound different cost functionals. They do not conflict, and section 11 says which applies where. Section 11 also closes a step the theorist left open: 𝓘 is not bounded by the Shannon information, but it satisfies data processing and 𝓘 ≤ log₂ |Θ|.

None of the mathematics here is new. The tools are Shannon's chain rule, the redundancy–capacity identity, Bayesian universal prediction, guessing inequalities and Bayesian model averaging. What is offered is the translation to the evolution setting and the measurable consequences. I claim no novelty.

## 1. Setting

- **Tasks.** A task environment is a parameter Θ with prior w (Θ is unknown to the system E). Tasks t = 1, 2, … are drawn conditionally i.i.d. given Θ. Task t has a **context** X_t (everything E observes about gap t before proposing: its own M1 report, the engine source, the interface) and a **fix** Y_t ∈ Δ_t, the verifier-equivalence class of the correct edits, with |Δ_t| ≤ N.
- **Assumption A1 (one correct class).** Exactly one class in Δ_t passes the gate. Section 7 says what changes when there are several.
- **Assumption A2 (conditional i.i.d.).** (X_t, Y_t) are i.i.d. given Θ. Real curricula break this when researchers choose the order of gaps. A2 is the assumption the M3 task generator is meant to make true.
- **History.** D_{t−1} = ((X_1, Y_1), …, (X_{t−1}, Y_{t−1})): the contexts and accepted fixes of earlier tasks. The knowledge state K_{t−1} is any function of D_{t−1}. It may also contain rejected candidates; everything below holds with D_{t−1} enlarged to include them, as long as they carry no hidden-set information beyond the accept bits already charged (M03 section 3).
- **Proposer.** A policy maps (K, X_t) to a probability distribution q(· | X_t) over Δ_t. E evaluates candidates either by **enumeration** in decreasing q-order or by **sampling** from q. Each evaluation costs one gate or local-check query.
- **Cost in bits.** The code length is ℓ_q(y | x) = log₂ 1/q(y | x). The rank bits are log₂ G_q(y | x), where G_q is the position of y in the q-order (ties broken by a fixed rule). For sampling with replacement, the expected number of draws is exactly 1/q(y | x), so ℓ_q is the log of the expected sampling cost.

Three reference policies:

| Policy | Uses | Distribution |
|---|---|---|
| Oracle | knows Θ | P_Θ(y \| x) |
| Prior predictive (best data-free policy) | knows w, no data | P̄(y \| x) = Σ_θ w(θ \| x)·P_θ(y \| x) |
| Bayes learner | w and D_{t−1} | P(y \| x, D_{t−1}) |
| Cold start of the experiment | a fixed default q₀ | q₀(y \| x) |

## 2. Ranks against bits [P]

**Lemma 1.** For every ordering G of Δ (|Δ| = N) and every distribution p of Y: E log₂ G(Y) ≥ H(Y) − log₂ L_N. If G is the q-order, then log₂ G_q(y) ≤ log₂ 1/q(y) for every y.

*Proof.* (i) q′(y) = 1/(L_N·G(y)) is a probability distribution, because G is a bijection onto {1, …, N}. By Gibbs' inequality, E log₂ 1/q′(Y) ≥ H(Y), and E log₂ 1/q′(Y) = log₂ L_N + E log₂ G(Y). (ii) Every y′ ranked before y has q(y′) ≥ q(y). The G_q(y) items up to and including y therefore carry mass at least G_q(y)·q(y), which is at most 1. ∎

Conditioning on X (and on D) goes through unchanged. **Tightness:** for p_k = 1/(k·L_N), equality holds in (i) [N: 2.904 bits at N = 1000]. For the uniform law the gap is about log₂ e = 1.44 bits. Lemma 1 is the standard guessing argument (Massey 1994; Arikan 1996) [K]. In expected *counts* rather than log-counts, the governing entropy is Rényi's of order ½ (Arikan 1996) [K]. Heavy tails then matter more than the Shannon entropy shows.

**Consequence.** Theory determines the rank bits only to within log₂ L_N: 3.3 bits at N = 10⁴, 3.85 bits at N = 10⁶. Code length is the exact unit. Experiments should report both, and that requires the proposer to expose q, or at least its ranking (M04).

## 3. The identities [P]

All quantities are expected code lengths in bits, conditional on the context.

**Theorem 1 (decomposition of a task's cost).** For task t and any fixed default q₀:

E ℓ_{q₀} − E ℓ_{oracle} = I(Y_t ; Θ | X_t) + D(P̄ ‖ q₀ | X_t)  (headroom against q₀)
E ℓ_{prior} − E ℓ_{learner,t} = I(Y_t ; D_{t−1} | X_t)  (realised transfer gain)
E ℓ_{learner,t} − E ℓ_{oracle} = I(Y_t ; Θ | X_t, D_{t−1})  (shortfall)

*Proof.* E ℓ_{oracle} = H(Y | X, Θ), E ℓ_{prior} = H(Y | X) and E ℓ_{learner,t} = H(Y_t | X_t, D_{t−1}). Each is an expected log-loss under the true conditional law. The second and third lines are definitions of conditional mutual information. They use Y_t ⊥ D_{t−1} | (Θ, X_t), which follows from A2. The first line is the compensation identity E_Θ D(P_Θ ‖ q₀) = I(Θ ; Y) + D(P̄ ‖ q₀), conditioned on X: expand log P_Θ/q₀ = log P_Θ/P̄ + log P̄/q₀ and take expectations. ∎ [N: the identities hold to 10⁻⁸ on 200 random finite environments]

**Theorem 2 (total learning cost).** Σ_{t=1..n} I(Y_t ; Θ | X_t, D_{t−1}) ≤ I(Θ ; D_n).

*Proof.* By the chain rule, I(Θ ; D_n) = Σ_t I(Θ ; X_t, Y_t | D_{t−1}) = Σ_t [I(Θ ; X_t | D_{t−1}) + I(Θ ; Y_t | X_t, D_{t−1})], and the first summand is ≥ 0. Equality holds when contexts carry no information about Θ. ∎

Known rates for the right-hand side [K]: I(Θ ; D_n) ≤ H(Θ) ≤ log₂ M for a finite family. For a smooth d-parameter family, I(Θ ; D_n) = (d/2)·log₂ n + O(1) (Clarke and Barron 1990; Rissanen's stochastic complexity). This is the information-theoretic form of Baxter's (2000) statement that the number of tasks needed grows with the complexity of the environment family.

**Corollary 3 (relatedness is the conditional mutual information).** The gain of the best use of the past over the best data-free policy is r_t = I(Y_t ; D_{t−1} | X_t). It is non-decreasing in t, and it is bounded by the ceiling I(Y_t ; Θ | X_t). This is Q-FL-30's notion: "relatedness" is neither shared vocabulary nor a shared hypothesis class. It is how much the past outcomes tell about the next fix, given what the system already sees of the next gap. [P; monotonicity: by exchangeability (A2), I(Y_t ; D_{t−1} | X_t) = I(Y_{t+1} ; D'_{t−1} | X_{t+1}) for the history D'_{t−1} of t − 1 of the first t tasks, and adding a task to the history cannot lower the mutual information (chain rule)]

**Corollary 4 (transfer headroom ≤ H(Y | X)).** I(Y ; Θ | X) ≤ H(Y | X). If per-task discovery and construction leave few bits of uncertainty about the fix, no accumulated knowledge can save more than those few bits, plus the miscalibration term of the cold start. [P]

[G] My reading of the cycle-2 and cycle-3 findings (D-079T, D-080T) in these terms: the K bundle exported no features, so ψ(D) was constant and the gain was exactly 0 (Corollary 6). The arms were then equal by construction (M04, criterion IC-1). Whether the localised fixes also had small residual entropy H(Y | X) was not measured; it is the next thing to measure, because it caps the gain even with a non-empty bundle.

**Corollary 5 (no free lunch for transfer, Q-FL-38).** If Y_t ⊥ D_{t−1} | X_t, then every policy that uses the past has expected code length at least that of the prior predictive. The expected saving of K over the best data-free proposer is ≤ 0. [P: r_t = 0, and the prior predictive is Bayes-optimal among data-free policies by Gibbs' inequality]

A saving over a *particular* cold start q₀ can still be positive in this case. It then comes from D(P̄ ‖ q₀): a better default, which a researcher could equally hand-write. M04 asks for both controls for this reason. **Supplied knowledge shows up here:** a researcher-written default that reduces D(P̄ ‖ q₀) produces "savings" with zero transfer.

**Corollary 6 (representation-limited transfer, archetypes).** Suppose the policy reads the past only through features ψ(D_{t−1}) and the present only through φ(X_t). Then its gain over the best φ-only data-free policy is at most I(Y_t ; ψ(D_{t−1}) | φ(X_t)) ≤ H(ψ(D_{t−1})). [P: data processing]

An environment may share structure across engines, in the sense that I(Y ; Θ | X) is large, and the system still gets nothing from it if its features do not carry that structure. This is the precise sense in which Q-FL-38's "shared archetype" matters: archetypes are a choice of φ and ψ under which the shared part of Θ becomes visible. If the bundle ψ is empty (D-079T), the gain is exactly 0. **Structurally different engines can transfer only through features defined on code shape and reference shape, never on the engines' own vocabulary.** The bound says how much such features can carry, at most their entropy. It does not say that they exist.

## 4. From bits back to ranks and counts [P]

Combining Lemma 1 with Theorem 1, the Bayes learner's saving in rank bits over the prior-predictive ordering satisfies

r_t − log₂ L_N ≤ E[log₂ G_prior − log₂ G_learner] and, for any policy π based on the past, E[log₂ G_prior − log₂ G_π] ≤ r_t + log₂ L_N.

The upper bound uses E log₂ G_prior ≤ H(Y | X) by Lemma 1(ii), and E log₂ G_π ≥ H(Y | X, D) − log₂ L_N by Lemma 1(i), since π is a function of D.

The relatedness r_t is identified only up to ±log₂ L_N bits from rank data alone. With q exposed, the code-length saving estimates r_t without this slack (M04, statistic S2).

In counts, E G ≥ 2^{E log₂ G} (Jensen). The theory therefore gives lower bounds on expected counts directly. Upper bounds on expected counts need the Rényi-½ form (section 2).

## 5. Safe accumulation (Q-FL-31) [P, K]

**Proposition 7 (one bit in total).** Let q_K,t and q₀ be any two proposers, possibly adaptive. Define the Bayesian mixture q_mix,t = α_t·q_K,t + (1 − α_t)·q₀, with α₁ = λ and α updated by Bayes' rule on the accepted fixes. Then for **every** sequence of fixes y_1, …, y_n:

Σ_t ℓ_{q_mix,t}(y_t) ≤ min{ Σ_t ℓ_{q_K,t}(y_t) + log₂ 1/λ , Σ_t ℓ_{q₀}(y_t) + log₂ 1/(1 − λ) }.

*Proof.* The product of the mixture's predictive probabilities telescopes to λ·Π q_K,t(y_t) + (1 − λ)·Π q₀(y_t), which is at least either term alone. Take −log₂. ∎ (Bayesian model averaging, prediction with expert advice; Cesa-Bianchi and Lugosi 2006, ch. 3 and 9 [K]) [N: 2,000 random sequences, no violation]

Compare a fixed per-task mixture, q = λ·q_K + (1 − λ)·q₀ (the plan's current rule). It guarantees ℓ ≤ ℓ_{q₀} + log₂ 1/(1 − λ) **on every task**: at λ = ½ that is 1 bit per task, a factor 2 in sampling cost, matching the 1/(1 − λ) row of the plan's section 2 table. The Bayesian version pays log₂ 1/λ once against the best *single* proposer over the whole sequence. The two guarantees are not ordered: the fixed mixture competes per task with whichever of the two is better on that task, and on sequences that alternate it can beat the Bayesian mixture by many bits. Fixed-share mixing interpolates between them. Against an environment that changes over time, fixed-share mixing (Herbster and Warmuth 1998) [K] pays about log₂ n bits per switch instead.

**Invariants.** The mixture changes only the order of proposals. Acceptance, retention and the protected invariants are decided by the unchanged gate. Proposition 7 therefore costs nothing in invariant preservation, because it never touches the acceptance test. The leak to the hidden set is governed by the number of submitted candidates (M03 section 3), and a better order can only lower that number.

**Ranks are different (the theorist's Thm 9).** Proposition 7 does **not** give a rank guarantee. Ordering by a mixture, with or without replacement, has no constant bound relative to the cold *rank*. The theorist's counterexample moves a cold rank-2 candidate to about n/2. The bound above is relative to the cold *code length* log₂ 1/q₀(y), which can be far larger than the cold log-rank. For a per-task rank guarantee, use the theorist's round-robin interleave: the position is at most 2·min(cold rank, K rank), that is, at most 1 bit per task in rank bits. Whether a data-weighted interleave can pay a total rather than a per-task price in rank bits is open (Q-M-08).

**Measurement.** Proposition 7 bounds *code length* only. Rank safety does not follow from it, even up to log₂ L_N: pointwise, the gap between ℓ_{q₀}(y) and log₂ G_{q₀}(y) is unbounded. *Counterexample:* q₀ puts mass 1 − ε on y₁ and ε on the true y (rank 2), and q_K is uniform with 1/N > ε. Then the mixture ranks y behind about N items, a loss of about log₂ N rank bits.

## 6. Does improvement compound? (Q-FL-39a) [P]

In a stationary environment (A2), the expected code length per task is bounded below by H(Y | X, Θ), and the expected rank bits by H(Y | X, Θ) − log₂ L_N, whatever is accumulated. The per-task saving is bounded by the headroom, so the total saving over n tasks is at most n·[I(Y ; Θ | X) + D(P̄ ‖ q₀ | X) + log₂ L_N]. The learner's per-task shortfall is non-increasing, so it is at most I(Θ ; D_t)/t. For a smooth family it is about d/(2t·ln 2) bits, that is Θ(1/t) [K, Clarke–Barron]. That is **polynomial convergence to a floor, not geometric decrease.**

Geometric compounding of the kind the milestone imagines needs one of two things, and neither is free:

1. **A non-stationary environment** whose later tasks are harder, so that the headroom grows with t. The cost per task is then not falling; only the cost relative to a cold start grows.
2. **A change of the edit language Δ itself.** This is library learning (K1 in the plan): an abstraction makes later fixes shorter to describe, lowering H(Y | X, Θ) measured in the new language.

For case 2, the floor moves only because Δ changed. A fair comparison then gives the cold start the same library. Otherwise the "saving" is a change of units. [G] I know of no theorem giving geometric compounding for case 2 without strong assumptions on the task family (for example a hierarchy of sub-solutions, as in DreamCoder's evaluation). I state it as an open question, Q-M-01 below.

## 7. Assumptions and where they break

| Assumption | Where used | What happens if it fails |
|---|---|---|
| A1, one correct class | Y_t well defined | With a success set A_t, replace q(y) by q(A_t) in code length. Rank bits become the log-rank of the first member of A_t. Theorem 1 does **not** carry over with q(A_t) = Σ_{a∈A_t} q(a): that is not a distribution over the values of A_t when success sets overlap (an element common to every A_t gets q = 1 and code length 0 < H(A_t)). The identities hold for a proposer that puts a distribution on the possible success sets themselves, which is rarely what a real proposer does. Lemma 1(ii) becomes log₂ G ≤ log₂ 1/max_{a∈A} q(a). The offline counterfactual rank of M04 then needs every member of A_t, which costs gate queries. |
| A2, i.i.d. given Θ | Theorems 1 and 2 | Researcher-ordered curricula make D_{t−1} depend on the choice of task t. The identities hold conditionally on the selection only if selection uses nothing the system cannot see. Otherwise the selection itself is supplied knowledge. |
| Proposer is the Bayes learner | the lower bounds on gain | A real proposer (an LLM, a pipeline) is not Bayes with the true prior. The upper bounds (Lemma 1(i), Corollaries 4 to 6) hold for every policy. The lower bounds hold only for the Bayes learner, or, with log₂ 1/w(θ) regret pointwise, for a mixture over a class that contains P_Θ. Proposition 7 holds for every proposer. |
| Fixed N | Lemma 1 slack | With a constructed space of variable size, use N_t. If the space misses the fix, the code length is +∞ and the residual cost takes over (M03 section 2). |
| Gate errors | everything | If the gate can accept a wrong class, Y_t is the accepted class, not the correct one. The theory then measures the cost of acceptance, not of correctness. That is the verifier's problem (M03 section 3), not the gain bound's. |

## 8. Measurable consequences and refutations

| Claim | Measured quantity (domain-free) | Refuted by |
|---|---|---|
| Ceiling, Corollary 4 | Per-task residual entropy proxy: log₂ \|Δ_g\| of the constructed space, or the code length of the accepted fix under the cold proposer | A K-arm saving in code length larger than the cold code length plus log₂ L_N. That is impossible, so it would indicate a measurement or leakage error. |
| Gain = relatedness, Corollary 3 | Paired per-task difference S_t = ℓ_{q₀}(y_t) − ℓ_{q_K,t}(y_t), from the accepted fix alone and the two frozen proposers, with no extra gate query | Mean S_t significantly > 0 while the K bundle is empty or shuffled (placebo). That would mean a leak or a miscalibration effect, which Corollary 5 separates. |
| No free lunch, Corollary 5 | Mismatched-K arm (K trained on a different environment) against the prior-predictive arm | A mismatched-K arm that beats the prior predictive in expectation |
| Safe mixing, Proposition 7 | Cumulative code length of the Bayesian mixture minus that of the cold start | Exceeds log₂ 1/(1 − λ) on any sequence. That is impossible if the mixture is implemented as stated, so it would show an implementation error. |
| Saturation, section 6 | Per-stage mean S_t over M3 stages | A geometric decrease of cost per task over ≥ 3 stages in a stationary generator with fixed Δ. That would refute A2, or show that Δ changed. |

## 9. How large must a task substrate be (the question v008 says this decides)

Take a target of realising a fraction 1 − ε of the ceiling h bits per task on average over n tasks. By Theorems 1 and 2, **it suffices** that I(Θ ; D_n)/n ≤ ε·h, because Theorem 2 is an upper bound on the shortfall. The condition is necessary only in the equality case (uninformative contexts), and then only asymptotically. For a finite family of M environments, n ≥ log₂ M /(ε·h) suffices. For a smooth d-parameter family, with the asymptotic form (d/2)·log₂ n (Clarke–Barron; it needs Θ in the interior of a smooth family, and a simplex of archetype weights has a boundary, so treat this as indicative), the smallest such n is [N, asymptotic, constants ignored]:

| d | h (bits per task) | ε | n |
|---|---|---|---|
| 19 (e.g. weights over 20 archetypes) | 3 | 0.5 | 32 |
| 19 | 1 | 0.5 | 135 |
| 50 | 3 | 0.5 | 114 |

The ceiling h itself is bounded by H(Y | X) (Corollary 4). A generator that plants gaps with a well-localised fix therefore has small h, and needs *more* tasks. **The generator should vary the fix within each archetype** (several admissible edits whose distribution depends on the archetype), or transfer has nothing to act on. This is a design requirement for the M3 task generator [P from Corollary 4; the numbers are G for real systems].

## 10. Open questions from this note

- **Q-M-01.** Compounding with a changing edit language (section 6, case 2): give conditions on a task family under which library learning lowers H(Y | X, Θ) geometrically in the number of stages, with the library cost charged.
- **Q-M-02.** Rank-bit slack: is there a natural condition (for example log-concave posteriors) under which the log₂ L_N slack of Lemma 1 shrinks to O(1)? That would let rank data identify r_t.
- **Q-M-08.** A data-weighted interleave with a total (not per-task) rank-bit safety guarantee.
- **Q-M-09.** A learning curve in count units: a bound on Σ_t of the count-unit shortfall in terms of a Rényi quantity of Θ and D_n.
- **Q-M-03.** Selection effects: a bound on the bias of S_t when the curriculum order is chosen adaptively by a party who has seen the outcomes.

## 11. Consistency with the theorist's Rényi-½ gain bound

**Two cost functionals.** The theorist's Thm 7 bounds the expected number of evaluations E[G]. Its sandwich runs through 2^{H_½} (Arikan 1996), and the saving factor is S = E[G*]/E[G* | K], within a (1 + ln N) factor of 2^𝓘. Here 𝓘(X ; K) = H_½(X) − H^A_½(X | K), with Arimoto's conditional Rényi entropy of order ½. This note bounds E[log₂ G] and the code length, and the governing quantity is Shannon's. By Jensen, log₂ E[G] ≥ E[log₂ G], so a saving in mean count and a saving in mean log-count can differ. Mean counts are dominated by the heavy tail, where the fix is ranked very low. Mean log-counts weigh every task equally on a log scale.

**Which applies where [G].** A registered statistic that is a *ratio of mean costs* (the plan's "cost ratio ≤ 0.7") is governed by 𝓘. A statistic that is a *mean of per-task log-ratios* (the theorist's Thm 11 meta-gate score, and S1 and S2 of M04) is governed by the Shannon quantities here. A pre-registration should name one, and use the matching bound for its headroom check.

**The step from I to 𝓘.** The theorist's §5.1 bounds the Shannon I(X_t ; K) by I(θ ; X_{<t}) ≤ H(θ), and notes that the step to 𝓘 "loses at most the log factor" for structured families. In general **𝓘 is not bounded by Shannon's I**. A random 3 × 5 joint law gives 𝓘 = 0.840 bits and I = 0.557 bits [N]. What does hold:

**Lemma 8 [P, N].** Write F(P) = Σ_k (Σ_x √P(x, k))², so that 2^{H^A_½(X | K)} = F(P_{XK}).
(i) *Data processing.* If X – θ – K is a Markov chain, then 𝓘(X ; K) ≤ 𝓘(X ; θ).
(ii) *Cardinality.* 𝓘(X ; θ) ≤ log₂ |Θ|.
Hence, for K any function of past tasks under A2, the theorist's saving factor satisfies **S ≤ (1 + ln N)·2^{𝓘(X_t ; θ)} ≤ (1 + ln N)·|Θ|**.

*Proof.* The map v ↦ f(v) = (Σ_x √v_x)² on the non-negative orthant is concave (it is the ℓ_½ quasi-norm, which is concave for exponents below 1) and homogeneous of degree 1. It is therefore superadditive: f(Σ_j v_j) ≥ Σ_j f(v_j). (i) With W(k | θ) the channel from θ to K, P(x, k) = Σ_θ W(k | θ)·P(x, θ). Superadditivity and homogeneity give f(P(·, k)) ≥ Σ_θ W(k | θ)·f(P(·, θ)). Summing over k gives F(P_{XK}) ≥ F(P_{Xθ}), hence H^A_½(X | K) ≥ H^A_½(X | θ), and the claim follows. (ii) By Cauchy–Schwarz over θ, Σ_θ f(P(·, θ)) ≥ (1/|Θ|)·(Σ_θ Σ_x √P(x, θ))². Since Σ_θ √P(x, θ) ≥ √P(x), this is at least f(P_X)/|Θ|. Hence H^A_½(X | θ) ≥ H_½(X) − log₂ |Θ|. ∎ [N: 20,000 random instances, maximum violation of (i) 3·10⁻¹⁶, none of (ii)]

Both properties are, as far as I recall, known for Arimoto's information (Arimoto 1977; Fehr and Berens 2014; Verdú 2015) [K]. The proof is included because it is short.

**Reading.** In count units, a finite environment family bounds the saving factor by |Θ| (up to the log factor), not by 2^{H(θ)}. The difference matters when the prior on Θ is very uneven: H(θ) can be far below log₂ |Θ|, and in count units the unlikely environments still cost. In log units the Shannon bound with H(θ) holds exactly (Theorem 2). There is no Rényi analogue of Theorem 2's chain rule that I know of. A per-task *learning curve* in count units is open (Q-M-09).

## References (recalled, not re-read in this session)

Arikan, E. (1996). An inequality on guessing and its application to sequential decoding. IEEE Trans. IT 42(1). · Massey, J. L. (1994). Guessing and entropy. ISIT. · Clarke, B. and Barron, A. (1990). Information-theoretic asymptotics of Bayes methods. IEEE Trans. IT 36(3). · Haussler, D. and Opper, M. (1997). Mutual information, metric entropy and cumulative relative entropy risk. Ann. Statist. 25(6). · Baxter, J. (2000). A model of inductive bias learning. JAIR 12. · Cesa-Bianchi, N. and Lugosi, G. (2006). Prediction, Learning, and Games. CUP. · Herbster, M. and Warmuth, M. (1998). Tracking the best expert. Machine Learning 32. · Dawid, A. P. (1984). Present position and potential developments: the prequential approach. JRSS A 147. · Cover, T. and Thomas, J. Elements of Information Theory (redundancy–capacity identity, ch. 13). · Arimoto, S. (1977). Information measures and capacity of order α for discrete memoryless channels. · Fehr, S. and Berens, S. (2014). On the conditional Rényi entropy. IEEE Trans. IT 60(11). · Verdú, S. (2015). α-mutual information. ITA. · Theorist, EVOLUTION_MECHANISM_FOUNDATIONS_1.md (PR #118 branch, dcdf2ce), Thm 5, 7, 9, 11.
