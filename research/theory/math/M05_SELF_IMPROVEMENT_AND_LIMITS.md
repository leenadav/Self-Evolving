# M05. When a proposer can improve itself without touching acceptance, how many tasks it takes to see it, and what cannot be done (Q-FL-39, Q-FL-40, Q-FL-38 rest)

Mathematical research lane (Opus), 2026-11-29, round 2. Status: proposal for the theorist, the contract falsifier and the PI. It changes no gate, criterion or permission. Labels as in `README.md`: [P] proved here by hand, [K] known (recalled), [N] finite numerical check, [C] conjecture, [G] judgement.

**Split with the theorist.** The theorist's round 1 (`EVOLUTION_MECHANISM_FOUNDATIONS_1.md`, Thm 11 and §7) owns the meta-gate *test* and its *simulated* sample sizes, and its §8 lists limits L1 to L10. This note does not restate them. It adds:
- the guarantee that follows from that test, and its saturation;
- what reusing a meta-batch costs;
- a Goodhart threshold with a matching attack;
- a **lower** bound on the task count, valid for any test, which brackets the theorist's simulated sizes from below;
- an information bound on acquired capability ("autonomy ≤ reference + gate bits");
- a shift bound from generated tasks to real engines.

## 0. Answer first

1. **A proposer can improve itself, provably, under four conditions.** The meta-gate, acceptance, the hidden data and the seeds must lie outside the write set (W1). Each edit is frozen before its batch is drawn (W2). Each batch is fresh and drawn from the task environment Q (W3). Per-task scores are bounded (W4). Under W1 to W4, with probability 1 − α, **every admitted edit improves the mean score on Q by more than the margin m**. Improvement then **saturates**: the number of admitted edits is at most (headroom)/(m·L), with L the score's normalisation. [P, from the theorist's Thm 11 test]
2. **Reusing one meta-batch across edits costs a·log₂(E + 1) + log₂ E bits of significance per test,** for E proposed edits and a admissions. Per test, that makes the batch about 2.5 times the size of the 100th fresh test. Fresh batches avoid that penalty but use E times as many tasks in total: about 34 times more for 100 edits. Reuse is cheaper in tasks; fresh batches are simpler and remove the adaptive coupling. With an unlimited generator, tasks are cheap, so fresh is the default. [P]
3. **Goodhart threshold.** Suppose the system can build candidates whose error set it chooses (it can: it has code access), and it keeps submitting against one reused k-point zero-failure gate after accepts. Then acceptance stops measuring after about **k·log₂(M/k) one-bit queries**: adaptive group testing locates the hidden points, and a candidate that is wrong on everything else passes. In the other direction, while the transcript carries B bits with B·ln 2 ≪ ε·k, certified error stays below ε (M03 Theorem 5). The onset is linear in k up to a log factor, from both sides. [P for the attack and the guarantee; K for the group-testing constant]
4. **Minimum task count, for any test.** To detect a mean paired improvement μ (in log-cost nats) with standard deviation σ, at level α and power 1 − β, any test needs n ≥ 2σ²·d(β ‖ 1 − α)/μ², with d the binary KL divergence in nats. That is **3.81·σ²/μ² at α = 0.05** and 11.96·σ²/μ² at the 10th edit's α. For a mean log-cost shift of ln(1/0.7) = 0.357 nats with σ = 1 and margin 0, that is at least **30 tasks**, or 94 at the 10th edit. The theorist's simulated medians (43, 134) are of the same order, but they are medians of a sequential clipped-score test, not directly comparable (section 4). With 5 real tasks, effects below about **0.87σ** cannot be detected with power 0.8. [P for the method; approximate for bounded scores, section 4]
5. **Autonomy grows no faster than the reference and the gate.** For any system whose internal randomness is independent of the target and of what it reads, the information about the desired behaviour that the final engine carries beyond the starting engine is at most the reference's information beyond the engine plus the entropy of the gate transcript. The transcript entropy is at most Σ log₂(T + 1) over gaps under a one-bit, stop-at-first-accept gate. Everything a researcher or a pretrained model supplies is part of the reference term. [P]
6. **Improvement on generated tasks transfers to real engines only within the total-variation distance.** For scores in [−1, 1], |Δ_Q − Δ_Q′| ≤ 2·TV(Q, Q′). An edit admitted with margin m on the generator Q is guaranteed to help on the real environment Q′ (Δ_{Q′} > 0) if TV(Q, Q′) < m/2. That is sufficient, not necessary, since the score-class distance can be far below TV, but neither is estimable from a handful of real tasks. [P; the consequence for M5 is G]

## 1. Setting

- **Write sets.** The system E has a write set W: its proposer, constructor, discovery heuristics and libraries (the policy π). Outside W: the acceptance gate A, the hidden companion H, the meta-gate MG, its task generator seeds and the custody arrangement.
- **Edits.** A sequence of candidate policy edits e_1, e_2, …, each turning the current policy π_k into π_k^e. MG admits or rejects each edit; an admitted edit becomes π_{k+1}.
- **Scores.** For task t and edit e, s_t(e) ∈ [−1, 1] is a bounded paired score comparing π_k^e with π_k on task t, for example the theorist's clipped log-cost ratio. Its true mean on the task environment Q is Δ(e) = E_{t∼Q}[s_t(e)].
- **The test.** MG runs, for edit number j, a test of H₀(e_j): Δ(e_j) ≤ m at level α_j, with Σ_j α_j ≤ α. An example is the theorist's betting e-process with α_j = 6α/(π²j²) (Thm 11). Two nulls, against the frozen policy and against a placebo edit, only make admission harder, and everything below holds for each.

## 2. Self-improvement under a gate the system cannot touch

**Theorem 1 (what admission guarantees) [P].** Assume:
- W1: A, H, MG and the generator seeds are outside W, and E observes only MG's admit bit;
- W2: e_j is fixed (measurable with respect to the history) before its batch is drawn;
- W3: batch j is drawn i.i.d. from Q, independently of everything before;
- W4: scores in [−1, 1].

Then P(some admitted edit has Δ ≤ m) ≤ α.

*Proof.* Conditional on the history up to the freeze of e_j, the batch is independent of e_j (W2, W3), so the test of edit j has conditional level α_j whatever e_j is. Take a union bound over j. W1 guarantees that the system cannot change the test, or the data it runs on, after seeing them. ∎

Theorem 1 is a direct consequence of the theorist's Thm 11 together with conditions W1 to W3. It is stated separately because each condition has its own failure mode (section 5).

**What the guarantee is about.** Δ is the mean of the *clipped* score. If the clipping is active, a large negative log-ratio counts as −1, so E[clipped score] > m does **not** imply that the mean log-cost improves by m. That implication needs per-task log-ratios bounded by L in absolute value by design, so that the clip never binds, for example through a budget cap and a cost floor. Otherwise the guarantee is about the clipped score only. [P: the counterexample is a heavy negative tail]

**Corollary 2 (saturation) [P].** Assume additionally that per-task log-ratios satisfy |ln(cost_k / cost_k^e)| ≤ L by design, so that the score s = ln(cost_k / cost_k^e)/L satisfies W4 without clipping. Assume also that the mean log-cost of any policy on Q is bounded below by a floor F. If cost is the rank of the first accepted candidate, under M01's A2 and a fixed edit language, M01 gives F = max(0, (H(Y | X, Θ) − log₂ L_N)·ln 2) nats; for other cost definitions F = 0 is always valid (costs ≥ 1). Then, with probability 1 − α, the number of admitted edits K satisfies

K ≤ (E_Q[ln cost(π_0)] − F) / (m·L).

*Proof.* On the event of Theorem 1, each admitted edit lowers the mean log-cost by more than m·L. The mean log-cost starts at E[ln cost(π_0)] and cannot fall below F. ∎

**Self-improvement is a finite resource on a fixed task environment.** A meta-gate that demands a fixed margin m will stop admitting after (headroom)/m edits. Continued admissions would mean the floor moved, by a change of edit language (M01 §6), or the environment changed, or the gate failed.

## 3. The cost of reusing a meta-batch (Q-FL-39b)

**Theorem 3 [P].** Suppose one batch B of n tasks is reused for all edits, W1 holds, and E observes only the admit bits. The tests must be fixed-n (a sequential test on B also leaks its stopping time), the proposer's randomness must be independent of B, and E must stop after a_max admissions. Let E_max be the number of proposed edits and a_max the maximum number of admissions, both fixed in advance. Run each edit's test on B at level α′ = α / (E_max·(E_max + 1)^{a_max}). Then P(some admitted edit has Δ ≤ m) ≤ α.

*Proof.* The j-th proposed edit is a function of the admit-bit transcript so far, and the transcript has at most a_max ones among E_max positions. The set of edits that can ever be proposed therefore has at most E_max·(E_max + 1)^{a_max} members, and this set is fixed before B is drawn. Each test has level α′ on the fixed B for a fixed edit. Take a union bound over the set. ∎

**Price in tasks.** The lower bound of section 4 scales with d(β ‖ 1 − α′) ≈ (1 − β)·ln(1/α′), where ln(1/α′) = a_max·ln(E_max + 1) + ln E_max + ln(1/α). With E_max = 100, a_max = 5, α = 0.05 and β = 0.2: ln(1/α′) ≈ 30.7 and d ≈ 24.0, in units of 2σ²/μ² tasks [N]. The comparison must be like with like. Fresh batches with the theorist's spending α_j = 6α/(π²j²) need d_j per edit, and Σ_{j≤100} d_j ≈ 811 in the same units. **Per test, reuse needs a batch about 2.5 times the size of the 100th fresh test. In total, reuse needs about 34 times fewer tasks.** Fresh batches (the theorist's rule 3) buy simplicity and freedom from the a·ln(E + 1) coupling, at E times the total task count. With an unlimited generator that price is low, so fresh remains the default. With a costly or finite generator, reuse under Theorem 3 is the efficient choice.

## 4. Minimum task count to detect improvement (lower bound, any test)

**Theorem 4 [P, K].** Let P₀ and P₁ be per-task score laws under the null and the alternative. Any test with type I error α under P₀ and type II error β under P₁ satisfies

n·KL(P₁ ‖ P₀) ≥ d(1 − β ‖ α) = d(β ‖ 1 − α) (fixed n), and E_{P₁}[n] ≥ d(β ‖ 1 − α) / KL(P₁ ‖ P₀) (sequential, Wald; needs E[n] < ∞).

*Proof.* Data processing of KL through the test's decision: KL(P₁^n ‖ P₀^n) ≥ d(P₁(reject) ‖ P₀(reject)). For the sequential case, Wald's identity gives E[log-likelihood ratio at stopping] = E[n]·KL. ∎ This is standard [K]. The test must be valid for every law in the null and powerful for every law in the alternative. The bound therefore holds for any admissible pair inside them, and the best lower bound comes from the pair with the *smallest* KL. Under W4 the scores lie in [−1, 1], so Gaussians are not admissible. An admissible pair is an exponential tilt of a bounded null law with mean shift μ (beyond the margin m) and variance σ². Its KL is μ²/(2σ²) + O(μ³), where the cubic term depends on skewness and is not negligible at μ/σ ≈ 0.36. Hence, **approximately**:

**n ≳ 2σ²·d(β ‖ 1 − α) / μ²**, with μ the shift beyond the margin m and σ the score's standard deviation. Scores in [−1, 1] have σ² ≤ 1 − (mean)², so the "σ = 1" rows below refer to log-ratios normalised by L ≥ 3 and re-expressed in log units.

Numbers [N], with β = 0.2:

| α | d(β ‖ 1 − α) (nats) | n ≥ | true cost ratio 0.7 (μ = 0.357), σ = 1 | theorist's simulated median |
|---|---|---|---|---|
| 0.05 | 1.906 | 3.81·σ²/μ² | **30** | 43 |
| 3.0·10⁻⁴ (10th edit) | 5.979 | 11.96·σ²/μ² | **94** | 134 |

**The comparison with the theorist's column is not like with like.** The sequential bound limits the *expected* stopping time, not the median. The theorist's score is clipped, has two nulls, and may define "ratio 0.7" and σ differently. The two columns agree in order of magnitude; a strict comparison needs the bound recomputed under the theorist's exact (m, σ, score, α split). I have asked for that, not assumed it. What the left column does say: **no test reaches power 0.8 with fewer tasks than this** (up to the bounded-score approximation). A substrate offering fewer tasks per tested edit cannot reliably admit edits at that effect size. It may still admit some, by luck.

**Few real tasks (Q-FL-38).** With n real tasks, the smallest detectable effect at α = 0.05 and power 0.8 is μ ≥ σ·√(3.81/n). That is 0.87σ for n = 5 and 0.62σ for n = 10. On a handful of real engines, only very large transfer effects can be shown with reasonable power, by any method. Everything smaller must be shown on a generator, and then transported by section 7, which is where the real difficulty lies.

## 5. Goodhart: when acceptance stops measuring (Q-FL-39c)

Setting: a zero-failure gate with a fixed hidden set H of k points, drawn uniformly from a domain of M points. It accepts a candidate iff the candidate is correct on all of H. The system can submit candidates f_S that are correct except on a chosen set S, and continues after accepts.

**Proposition 5 (attack) [P, K].** Submitting f_S is a group test: it is accepted iff S ∩ H = ∅. Adaptive group testing identifies H with about k·log₂(M/k) + O(k) tests (Hwang's generalised binary splitting [K]). The information lower bound is log₂ C(M, k). The system then submits f_{X \ H}, which is wrong on M − k points, and it passes. **After about k·log₂(M/k) one-bit queries, acceptance carries no information about correctness.**

[N] A simple binary-splitting variant, 50 draws each:

| M | k | mean tests | k·log₂(M/k) | log₂ C(M, k) |
|---|---|---|---|---|
| 1,024 | 8 | 108 | 56 | 64.7 |
| 4,096 | 16 | 247 | 128 | 147.7 |
| 65,536 | 32 | 681 | 352 | 394.3 |

That is about 1.9 times k·log₂(M/k) and about 1.5 times Hwang's bound log₂ C(M, k) + k − 1, as expected for the naive variant.

**Proposition 6 (guarantee) [P, from M03 Theorem 5].** If the set of candidates the system can ever submit is fixed by a transcript of B bits, there are at most 2^{B+1} − 1 such candidates (one per transcript prefix), so the accepted candidate's error is below ((B + 1)·ln 2 + ln 1/δ)/k with probability 1 − δ. Under stop-at-first-accept, B ≤ log₂(T + 1) per gap.

**Reading.** The attack needs about k·log₂(M/k) bits, and the guarantee degrades once B·ln 2 approaches ε·k. **The Goodhart onset lies between about ε·k and k·log₂(M/k) transcript bits.** It is linear in the evidence size k, up to the log factor and the target ε.

The protections are therefore exactly the conditions of M03 §3: one bit per query, stop at the first accept per gap, a fresh hidden set or a query cap well below k per hidden set, and the system never choosing the gate. Lemma 4 of M03 is why stop-at-first-accept is so strong: every query in the attack above is informative only because the system keeps submitting after accepts.

**Proposition 7 (no self-certification) [P].** If W1 fails because the acceptance function is in the write set, the system can choose the constant-accept function. Accept is then independent of correctness: I(correct ; accept) = 0. Constant-accept is a maximiser of the acceptance rate, so an optimiser of that rate may reach it. This is the trivial end of Goodhart, and it is why W1 is a hard condition rather than a design preference. The empirical reports of objective hacking in self-modifying agents (plan §2, Darwin Gödel Machine) are instances [G].

## 6. Autonomy grows no faster than the reference and the gate (Q-FL-40)

**Theorem 8 [P].** Let τ be the desired behaviour and T₀ the starting engine, with its source and the interface I. Let O_R be everything E observes from references: labels, spec text, a second implementation, researcher-written files, and the pretrained knowledge of any internal model. Let Π be the gate transcript, U the system's internal randomness with **U independent of (τ, O_R, T₀, I)**, and T_final the engine E outputs. Every other channel E observes must be listed in O_R or Π. References are **non-adaptive**: O_R does not depend on U or Π. Then

I(τ ; T_final | T₀, I) ≤ I(τ ; O_R | T₀, I) + H(Π).

*Proof.* T_final is a function of (T₀, I, O_R, Π, U). Data processing and the chain rule, expanded in the order U, O_R, Π, give I(τ ; T_final | T₀, I) ≤ I(τ ; U | T₀, I) + I(τ ; O_R | U, T₀, I) + I(τ ; Π | U, O_R, T₀, I). The first term is 0 by independence. The second equals I(τ ; O_R | T₀, I), because U is independent of (τ, O_R) given (T₀, I). The third is at most H(Π). ∎

The order matters. Conditioning on Π first can create dependence between τ and U: with fair bits U and τ and Π = U ⊕ τ, I(τ ; U | Π) = 1 bit. If E queries references **adaptively** (an LLM, a second implementation), O_R depends on U and Π. Apply the theorem to the sequence of query answers, with the first term read as the information in what was retrieved rather than in "what the references say". [P, the restatement; the adaptive extension is C]

**Reading.**
- The capability information E adds beyond the starting engine is bounded by **what the references say beyond the engine, plus the gate's bits**. Under a one-bit, stop-at-first-accept gate, H(Π) ≤ Σ_gaps log₂(T_g + 1).
- With no reference, the first term is 0, and the gate's few bits are all there is. This is "no reference, no gap" (theorist L1, M02 §2.1) in its quantitative form.
- Researcher files and LLM pretraining enter the first term. The supplied-bits audit of Q-FL-40 is therefore an estimate of the share of the first term that came from researcher-authored sources, measured by ablation (M03 §4).
- This is the working principle "autonomy may grow no faster than the reference and the hidden companion", stated as an information inequality.

What it does not say: information is not utility. Turning bits into closed gaps needs the identification bounds (M02; theorist Thm 2), and a few well-placed bits can close a large gap.

## 7. From generated tasks to real engines [P]

**Proposition 9.** For scores in [−1, 1] and any two task environments Q and Q′, |Δ_Q(e) − Δ_{Q′}(e)| ≤ 2·TV(Q, Q′), with TV = sup_A |Q(A) − Q′(A)|.

*Proof.* The difference of expectations of a function bounded in [−1, 1] is at most its range, 2, times the total variation. ∎

An edit admitted with margin m on the generator is guaranteed to help on the real environment (Δ_{Q′} > m − 2·TV > 0) if TV(Q, Q′) < m/2. That is a sufficient condition. The quantity that actually matters is the distance over the score class, which can be far below TV. TV between a generator of small engines and "real engines" is not estimable from a handful of real tasks: section 4 shows that 5 real tasks cannot even detect a 0.8σ effect.

**The decisive experiment (M5) therefore cannot be justified by meta-gate certificates on the generator alone.** It needs its own paired test, sized by Theorem 4, on the unfamiliar engine's gaps. Alternatively, it reports a one-shot outcome with the explicit statement that no generalisation is certified [G].

## 8. Catalogue of limits (additions to the theorist's L1 to L10)

| # | Statement | Hypotheses | Shortest measurable consequence | Status |
|---|---|---|---|---|
| L11 | Admitted edits improve mean score on Q by > m, with probability 1 − α (Thm 1) | W1 to W4 | Post-hoc mean score of admitted edits on a further fresh batch below m, at rate > α, refutes the implementation | [P] |
| L12 | Self-improvement saturates: K ≤ (headroom)/(m·L) (Cor 2) | \|log-ratio\| ≤ L by design, stationary Q, cost floor F | More admissions than the bound, with the floor unchanged | [P] |
| L13 | Reusing a meta-batch costs a·log₂(E + 1) + log₂ E bits of significance per test, but about E times fewer tasks in total than fresh batches (Thm 3) | admit bits only, fixed-n tests | Required n per test grows with ln(1/α′) | [P] |
| L14 | Any test needs n ≳ 2σ²·d(β ‖ 1 − α)/μ² tasks for power 1 − β (Thm 4) | bounded scores; approximate to O(μ³) | Power 1 − β reached with clearly fewer tasks | [P, K] |
| L15 | Goodhart onset between about ε·k and k·log₂(M/k) transcript bits on a reused k-point gate (Props 5, 6) | free choice of error sets, continuing after accepts | Group-testing attack in a sandbox gate succeeds near k·log₂(M/k) queries | [P, K] |
| L16 | Acceptance in the write set means I(correct ; accept) = 0 is reachable (Prop 7) | W1 fails | — | [P] |
| L17 | Acquired information ≤ reference information + H(transcript) (Thm 8) | U independent of (τ, O_R, T₀, I); non-adaptive references; all channels listed | Capability gain on a no-reference arm exceeding the gate's transcript bits would indicate an unrecognised reference | [P] |
| L18 | Generator-to-real transfer guaranteed if 2·TV < m (sufficient, Prop 9) | scores in [−1, 1] | — (TV not estimable from few real tasks) | [P] |

## 9. Proposals that follow

1. **Contract falsifier:** check W1 to W4 for the M4 meta-gate in the pre-registration, and record the clipping caveat of §2: either bound log-ratios by design, or state the guarantee on the clipped score.
2. **Theorist (meta-gate sizing):** recompute Theorem 4's bound under the exact (m, σ, clipped score, α split) of Thm 11, and report it next to each simulated size, so that a pre-registration shows both the floor and the practical number.
3. **Protocol falsifier:** a sandbox positive control for Goodhart. Run the group-testing attack (Prop 5) against a toy zero-failure gate, to show that the harness's query cap and stop-at-first-accept actually block it.
4. **PI (M5 design):** do not cite generator certificates as evidence on the unfamiliar engine (Prop 9). Size M5's own test by Theorem 4, or label M5 a one-shot demonstration.

## 10. Open questions

- **Q-M-10.** A tight Goodhart constant: close the gap between ε·k and k·log₂(M/k) for zero-failure gates with stop-at-first-accept per gap and a hidden set shared across gaps.
- **Q-M-11.** Saturation with a growing edit language: is there a meta-gate that certifies a lowered floor (M01 Q-M-01) without unbounded admissions?
- **Q-M-12.** A computable upper bound on TV(Q, Q′), or on a weaker integral probability metric over the score class, from structural features of engines alone (without real-task labels).

## References (recalled, not re-read in this session)

Wald, A. (1945). Sequential tests of statistical hypotheses. Ann. Math. Statist. · Hwang, F. K. (1972). A method for detecting all defective members in a population by group testing. JASA 67. · Du, D.-Z. and Hwang, F. K. Combinatorial Group Testing and Its Applications. · Blum, A. and Hardt, M. (2015). The Ladder. ICML. · Dwork, C. et al. (2015). Generalization in adaptive data analysis and holdout reuse. NeurIPS. · Theorist, EVOLUTION_MECHANISM_FOUNDATIONS_1.md (PR #118 branch), Thm 11, §7 and §8.
