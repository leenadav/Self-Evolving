# M03. Building a candidate space: bits, size, and what the gate must be charged (Q-FL-37)

Mathematical research lane (Opus), 2026-11-29. Status: proposal for the theorist, the integration engineer (M2 builder), the contract falsifier and the PI. It changes no gate, criterion or permission. Labels as in `README.md`.

## 0. Answer first

1. **(a) The bits law, made precise.** The theorist's round 1 (Thm 5) already gives the sharp form: coverage c at size m needs **I(δ* ; Z) ≥ d(c ‖ m/N)** bits, with d the binary KL divergence. I use it, and add only the weaker list-Fano form, c·log₂(N/m) − 1, as a quick check. It is necessary, not sufficient. [K: theorist Thm 5; list Fano]
2. **(a) The cost-optimal size is set by a hazard rule.** Search the candidates in decreasing posterior order. Keep extending the space while the next candidate's conditional probability of being the fix, given that all earlier ones failed, is at least v / C_fail. Here v is the cost of one evaluation and C_fail the cost of failing on this space (the fallback). With b bits that leave a uniform set of size N·2^{−b}, the space is worth searching at all only if **b ≥ log₂(N·v / (2·C_fail − v))**. [P]
3. **(b) Adaptive construction costs only the number of submissions, if three conditions hold.** If the space is built only from interface data that never touched the hidden evidence, plus earlier reject bits, and the gate returns one bit and the system stops at the first accept, then the submitted sequence is a fixed sequence. Before the first accept every bit is 0, so rejections carry no information. The certified error of the accepted candidate after T submissions is at most (ln T + ln 1/δ)/k for a k-sample zero-failure gate. Over a accepts on a reused hidden set it is at most (a·ln(T + 1) + ln 1/δ)/k. **The size of the space does not enter; only submissions do.** [P; this is the Ladder and description-length argument, K]
4. **(c) One-at-a-time ablation misattributes bits.** With redundant sources, each single ablation shows 0 bits while removing both destroys the space. With synergistic sources, the single ablations sum to more than the total. The registered rule "a source whose ablation adds nothing is dropped" (H-M2-bits) is unsafe. **Measure the whole subset lattice (16 configurations for 4 sources) and report the interaction terms.** [P]
5. **(d) Self-expansion without enlarging the leak** is possible under exactly the conditions in (b). Any extra channel voids it: scores, failure reasons, partial passes, or construction from data that overlaps the hidden companion. [P]

## 1. Setting

- Δ is the edit language, with |Δ| = N; δ* is the correct fix (up to verifier equivalence, as in M01 assumption A1). Z is everything E extracted before constructing: code sites, spec passages, traffic statistics and M1's report.
- A **constructed space** is Δ_g = f(Z) ⊆ Δ with |Δ_g| = m, and **coverage** c = P(δ* ∈ Δ_g).
- **Costs.** v is the cost of evaluating one candidate (local gates, plus a gate query where one is spent). C_construct is the cost of building the space. C_fail is the cost incurred when the space is exhausted without success, such as falling back to a wider space or a coding agent.

## 2. The bits law and the optimal size

**Theorem 1 (list Fano, weaker than the theorist's Thm 5) [P].** The theorist's Thm 5 gives I(δ* ; Z) ≥ d(c ‖ m/N) ≥ c·log₂(N/m) − h(c), which is sharper. The list-Fano form below is kept only because it needs no product-measure argument. For any construction f and prior P on δ*:

H(δ* | Z) ≤ 1 + c·log₂ m + (1 − c)·log₂ N.

With a uniform prior (H(δ*) = log₂ N), this gives **I(δ* ; Z) ≥ c·log₂(N/m) − 1**.

*Proof.* Let E = 1[δ* ∈ Δ_g]. Then H(δ* | Z) ≤ H(δ*, E | Z) ≤ H(E) + H(δ* | E, Z) ≤ 1 + c·log₂ m + (1 − c)·log₂ N, because given Z and E = 1, δ* lies in a known set of size m. ∎ [N: 2,000 random channels, no violation] This is the list-decoding form of Fano's inequality [K].

**Reading.** "The space must come from somewhere": for a space of size 10⁴ with coverage 0.6 in a language of 2⁴⁰ candidates, the list-Fano form asks for at least 0.6·(40 − 13.3) − 1 ≈ 15 bits about the fix. The theorist's d(c ‖ m/N) gives about 15.0 bits as well at these values, and it is sharper at small c. This lower bound is what each ablation in section 4 is measured against.

**Theorem 2 (optimal size: the hazard rule) [P].** Let p_(1) ≥ p_(2) ≥ … be the posterior masses of the candidates given Z, and c(m) = p_(1) + … + p_(m). Search in this order and stop after m candidates. The expected cost is

J(m) = v·Σ_{k ≤ m} (1 − c(k − 1)) + (1 − c(m))·C_fail.

Each term of the sum is the probability of reaching candidate k. Then J(m + 1) − J(m) = v·(1 − c(m)) − p_(m+1)·C_fail. Extending the space by one candidate pays exactly when the **hazard** h_{m+1} = p_(m+1) / (1 − c(m)) is at least v / C_fail.

*Proof.* Direct subtraction. ∎

If the hazard is non-increasing (a peaked posterior), the optimal m is the first m where the hazard drops below v / C_fail. If the hazard increases, as it does for a uniform set, J is concave between the endpoints in the uniform case (quasi-concave in general), and the optimum is either 0 or the whole set.

**Corollary 3 (minimum bits for a worthwhile space) [P].** If the sources reduce the candidates to a uniform set of size s = N·2^{−b}, then searching it beats falling back at once iff v·(s + 1)/2 < C_fail, that is, iff **b > log₂ N − log₂(2·C_fail/v − 1)**.

*Example:* N = 2³⁰, one evaluation costs 1 unit and the fallback 10⁴ units. Then b must exceed 30 − 14.3 ≈ 15.7 bits.

**Consequence for M2.** The metric "median space size ≤ 10⁴" (H-M2-a) is meaningful only together with v and C_fail. Corollary 3 turns the size into a minimum number of bits the construction must have extracted. That figure is comparable across engines with different N.

## 3. Adaptive construction and the gate (Q-FL-37 (b), (d))

**Setting.** The hidden companion H is drawn independently of everything the system sees, except through the gate's answers. The gate answers one bit per submission. The gate is k-sample zero-failure: it accepts a candidate iff the candidate makes no error on k fresh-or-reused hidden points. The risk to control is accepting a candidate whose true error is ≥ ε.

**Lemma 4 (rejections carry no information before the first accept) [P].** Suppose (i) the construction and the proposal order are functions of the interface data, of the system's own randomness (fixed in advance) and of the gate's past bits only, and (ii) the system stops at the first accept on this gap. Then the sequence c_1, c_2, … of submitted candidates is a fixed sequence given the interface data, the same for every realisation of H.

*Proof.* At step t, all earlier bits are 0 (otherwise the system would have stopped). The t-th submission is therefore a function of the interface data and the all-zero string of length t − 1. ∎

**Theorem 5 (certified error under adaptive construction) [P].** Under Lemma 4's conditions, with T submissions on one gap:

P(the accepted candidate has true error ≥ ε) ≤ T·(1 − ε)^k ≤ T·e^{−εk}.

So with probability 1 − δ, the accepted candidate's error is below (ln T + ln 1/δ)/k. **Here T is a cap fixed before the run.** If T is the realised number of submissions, weight the union, for example δ_t = δ/(t(t + 1)), which gives about (2·ln(T + 1) + ln 1/δ)/k.

*Proof.* Union bound over the fixed sequence c_1, …, c_T. Each candidate with error ≥ ε passes k independent points with probability at most (1 − ε)^k. ∎

**Across gaps.** If a gaps are closed against the *same* hidden set, the full transcript is determined by the positions of the accepts. With at most T submissions per gap there are at most (T + 1)^a transcripts, and the candidate sequence is fixed given the transcript. Each transcript prefix fixes the next submission, so the number of distinct candidates ever submitted is at most Σ_{j=1..a} T·(T + 1)^{j−1} ≤ (T + 1)^a. The error bound becomes (a·ln(T + 1) + ln 1/δ)/k [P], as in section 0. This is the Ladder or description-length bound (Blum and Hardt 2015; Dwork et al. 2015) [K]. Fable's H1 and H8 state the same form [not verified by me]. A fresh hidden set per gap removes the a·ln(T + 1) term.

**What is not charged, and what is.** The space size m does not enter, only the number of submissions. A system may build a space of 10⁹ candidates and still pay ln T for the T it submits. Construction is charged *nothing* beyond that, provided all of the following hold:

| Condition | If it fails |
|---|---|
| C1. The gate returns one bit | Scores, failure reasons or partial passes are extra bits per query. Charge log₂(number of possible answers) per query in the transcript count, and the free-rejection property of Lemma 4 is lost. |
| C2. Stop at the first accept on each gap | After an accept, continuing to submit leaks the accept's position into later choices. Charge the ladder term. |
| C3. The construction never reads data that overlaps the hidden set | If lab traffic used by M1 and the hidden companion share flows, the "fixed sequence" depends on H through Z. Theorem 5 fails, and there is no simple charge. The fix is disjointness, checked by hash before the run. |
| C4. The randomness is fixed before the run (seeded) | Unseeded randomness is harmless only if it is independent of H. A seed is the cheap way to make that auditable. |

**Remark (multi-word gate answers, added 2026-11-29 for M2 prereg rev 4).** What matters is the set of answers that can occur *before* the first accept, and whether those answers depend on H.
- Terminal answers that are functions of the submission count and the frozen policy (CLOSED, CAP) carry no information.
- An ERROR that is a function of the candidate alone, decided before any hidden point is touched, carries no information either. Lemma 4 then holds unchanged.
- If r ≥ 2 non-terminal answers can depend on H (for example REJECT and an ERROR triggered by a crash on a hidden input), the candidate sequence branches. At most (r^T − 1)/(r − 1) < r^T candidates are reachable, and the bound becomes **(T·ln r + ln 1/δ)/k** [P, same union argument].
- Folding hidden-input crashes into REJECT restores r = 1 and the (ln T + ln 1/δ)/k bound.
- Return times must not depend on H, for example by padding; otherwise timing is a further answer channel.

**Answer to (d).** A system can provably expand its own space, for example after rejections, using new sources or wider templates, *without enlarging the leak*, under C1 to C4. The price is ln T per gap in certified error, where T is the number of submissions, not the size of the space. Expansion that uses anything beyond the single bit (C1) or anything correlated with H (C3) enlarges the leak, and must be charged by a transcript count or avoided.

## 4. Bits per knowledge source and ablations (Q-FL-37 (c))

Let the sources be Z = (Z₁, …, Z_k): code sites, spec text, traffic, active queries. Write B(S) for the bits the constructor extracts from the subset S of sources. B(S) can be measured as the mean code length saved on the accepted fix (M01, statistic S2), or by log₂(N/m_S) at matched coverage.

**Proposition 6 (non-additivity) [P; also the theorist's Prop 6].** The theorist's round 1 states the same point through the chain rule, and recommends ordered contributions and Shapley values. Single-source ablations B(all) − B(all \ {i}) need not sum to B(all), in either direction.

*Redundancy:* δ* = (a, b) ∈ {0,1}², uniform, with Z₁ = Z₂ = a. Each single ablation loses 0 bits, while removing both loses 1 bit. *Synergy:* Z₁ = s (an independent fair bit) and Z₂ = a ⊕ s. Each source alone carries 0 bits, both together carry 1 bit, and each single ablation loses 1 bit, so the losses sum to 2 > 1. ∎

**Consequence.** H-M2-bits says "one source adds nothing, then it is dropped". Under redundancy that rule drops each of two redundant sources in turn, and destroys the space. **Proposal, adding to the theorist's:** for k ≤ 4 sources, run all 2^k subsets (16 configurations) on the pilot gaps. Report B(S) on the whole lattice and its Möbius interaction terms. "Unique", "redundant" and "synergistic" contributions can then be read off rather than guessed. Partial-information decompositions (Williams and Beer 2010) [K] give one convention for the split. Since there is no agreed unique decomposition, report the lattice itself. For larger k, Shapley values over the lattice are a reasonable summary, at the cost of hiding interactions [G].

**Supplied bits.** Any source written by a researcher for this target (Q-FL-40) is a Z_i like the others. Its contribution B is measured the same way. If B(all) − B(all \ {researcher file}) > 0, that many bits were supplied, not discovered. The M2 provenance manifest makes this measurable: every file is a source, and ablating the researcher-authored ones is the audit.

## 5. Measurable consequences and refutations

| Claim | Measured quantity | Refuted by |
|---|---|---|
| Theorem 1 | Coverage c and size m per gap, against the bits each source is measured to supply | No sharp refutation. The bound holds under a uniform prior on Δ; with a non-uniform prior it reads H(δ*) − 1 − c·log₂ m − (1 − c)·log₂ N and can be negative. The measured "bits" are proxies (saved code length, log₂(N/m_S)), not I(δ* ; Z). A large shortfall of measured bits against the bound is a **flag** to look for a key leak (for example G-KO traces), not a proof of one. |
| Theorem 2, Corollary 3 | Posterior or score order, v and C_fail per run | An observed optimal m far from the hazard rule's m, under a calibrated posterior |
| Theorem 5 | Submissions per gap T, and the post-hoc error of accepted candidates on a fresh companion | An accepted-candidate error rate on fresh data above (ln T + ln 1/δ)/k at rate > δ. That would show a violation of C1 to C4. |
| Proposition 6 | The full ablation lattice on pilot gaps | (No refutation; it is a counterexample. The measurement shows which regime holds.) |

## 6. Open questions from this note

- **Q-M-06.** An achievability counterpart to Theorem 1 for structured edit languages: when does a constructor that extracts b bits reach coverage near 1 at size N·2^{−b}? This needs the bits to be "erasure-like" (they rule out sets), not merely correlated with δ*.
- **Q-M-07.** Charge for the multi-bit gate (C1 fails): the leak per query when the gate returns a failure reason from a finite set, and whether a one-bit gate plus local diagnostics on non-hidden data loses anything.

## References (recalled, not re-read in this session)

Fano's inequality for lists: e.g. Cover and Thomas, Elements of Information Theory (Fano, ch. 2), and the list-decoding literature. · Blum, A. and Hardt, M. (2015). The Ladder: a reliable leaderboard for machine learning competitions. ICML (arXiv:1502.04585). · Dwork, C., Feldman, V., Hardt, M., Pitassi, T., Reingold, O. and Roth, A. (2015). Generalization in adaptive data analysis and holdout reuse. NeurIPS. · Williams, P. and Beer, R. (2010). Nonnegative decomposition of multivariate information. arXiv:1004.2515.
