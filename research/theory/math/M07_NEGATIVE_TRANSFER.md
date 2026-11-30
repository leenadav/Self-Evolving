# M07. Negative transfer: when accumulated knowledge hurts on a structurally different gap, how to detect it, and what the M3 generator must supply

Mathematical research lane (Opus), 2026-11-29, round 4. Status: proposal for the theorist (who owns the M3 generator design), the protocol falsifier, the builders and the PI. It changes no gate, criterion or permission. Labels as in `README.md`. Numerical checks are on a synthetic planted model only (section 4); the scripts are described there and not committed.

## 0. Answer first

1. **In code length, K hurts exactly when it is a worse model of the target than the cold proposer.** The expected excess is D(P_T ‖ q_K | X) − D(P_T ‖ q₀ | X). A sufficient condition that can be checked from solved target tasks is E_T[q_K(Y|X)/q₀(Y|X)] < 1, tested with a one-sided confidence bound. (Proposition 1) [P]
2. **Harm lives only where the target activates keys that K has seen.** Suppose K is neutral on keys it never observed; the converter's shrunk lift is, for a feature with no records at all (D-073). Then the K-minus-cold difference is exactly 0 on every other task. A target that shares no keys with the source can show neither gain nor harm. This is the cycle-2 situation (D-079T) as a general fact. (Proposition 2) [P]
3. **In rank cost, K can destroy at most what the cold proposer already knows.**
   - For any ordering, the harm in E log₂ G is at most log₂ N − E log₂ G₀.
   - With a cold proposer that orders at random, that is below log₂ e = 1.44 bits per task.
   - With the theorist's interleave it is below 1 bit per task, pointwise.
   - Large rank harm (the theorist's Thm 9b, n/2) needs an informative cold proposer. (Proposition 3) [P]
4. **Code-length harm and rank harm are driven by different knobs.** Code-length harm grows with K's *confidence* on wrong candidates, and is unbounded without a clamp. Rank harm grows with the *breadth* of the wrong set K promotes. When K promotes s wrong candidates and otherwise follows a random cold order, the mean-rank factor is exactly 1 + s/(N+1). For one confident wrong candidate in 50, the code-length harm is 3.29 bits while the log-rank harm is 0.087 bits, 38 times smaller. (Proposition 4) [P]
5. **More accumulated knowledge means more harm, for longer.**
   - Carry per-key count learning into a conflicting target. The cumulative excess code length is an exact Γ-ratio that grows without bound in m, like n_S·log₂ m once m ≫ n_S². Here n_S is the source count on the key and m the number of target tasks.
   - The rank excess is 1 bit per task for n_S tasks.
   - A Bayesian mixture with a learner that starts fresh on the target caps the total at log₂ 1/(1−λ) bits (M01 Prop 7). (Proposition 5) [P, N]
6. **K and the permuted-key placebo P cannot differ in expectation on an unrelated target, apart from one artefact.**
   - Here "unrelated" means the target is drawn independently of the source, and the expectation is over the target draw.
   - The artefact: K − P picks up F·Cov(target key frequency, per-key table cost) even with no content relation. It was 0.59 bits over 400 instances of a deliberately skewed setting.
   - Content-specific negative transfer (K worse than P) needs *misbinding*: the target uses the source's fixes, but on different keys. In the homogeneous case, K − P is then exactly (c_mis − c_al)/F, with F replaced by the stratum size if the placebo is stratified. (Proposition 6) [P, N]
7. **A detectable test, T-NT** (section 5), uses two paired contrasts, K − 0 and K − P, on overlap tasks only, and reads them jointly in a table of all 9 sign cells. It has three controls:
   - an exact negative control: on non-overlap tasks the difference must be identically 0;
   - a planted positive control: a key-swap target with an informative cold proposer, which must reject on both contrasts. At F = 8 the prediction is about +1.2 bits on K − 0 (n ≈ 9) and +0.33 bits on K − P (n ≈ 61);
   - a covariance check for the placebo.
8. **Generator properties** (section 6, G1 to G8, agreed with the theorist with three changes of theirs):
   - key overlap κ ≥ 0.5 on decisive stages, plus one stage with no overlap;
   - an alignment dial with four settings: aligned, partial, unrelated, key swap;
   - an informative cold proposer, including a broad-lift setting;
   - two source-confidence levels;
   - 4 to 8 keys with distinct tables;
   - a placebo stratified by source-count bins, with the key swap preserving strata;
   - breadth and confidence varied separately;
   - stage length max(2·n_S, the test's n).

   Without G1, K = 0 by construction. Without G2's key-swap setting, K = P in expectation on any "different" gap. Without G3, harm with a random cold order is about 0.1 bits per task, with instance-to-instance spread larger than the mean, and needs several hundred to over a thousand overlap tasks.

## 1. Relation to earlier work

- The theorist's foundations round 1 (`EVOLUTION_MECHANISM_FOUNDATIONS_1.md`, PR #118 branch) supplies the following:
  - Thm 8: K independent of X gives E[G_K] ≥ E[G*].
  - Thm 9: no constant rank bound for a mixture; factor 2 for the interleave.
  - The "mismatched K" result: in the planted-archetype model, ordering by a different archetype map costs about 1 + 1/(R+1) times cold. That is a mean-rank factor.
  - Section 6, items 4 and 5: decoy archetypes, and a mismatch environment built into the generator.

  This note does not restate those results. Propositions 3 and 4 explain *why* the theorist's mismatched-K factor is 1 + 1/(R+1): the cold proposer there is a random order, so the ceiling is small, and K promotes one wrong recipe, so s = 1. In log-rank units, the same case costs about 0.09 bits at R = 50. Propositions 2 and 6 say what "different" must mean for item 4 to make K, 0 and P separable.
- M01 supplies Lemma 1 (E log₂ G ≥ H − log₂ L_N), Proposition 7 (mixture, 1 bit in total) and §9 (vary the fix within each archetype).
- M04 supplies the pre-run criteria IC-1 to IC-5 and counterfactual ranks.
- M05 Thm 4 supplies the KL lower bound on n.
- Prior art: negative transfer as an empirical phenomenon (Rosenstein et al. 2005; Pan and Yang 2010; Wang et al. 2019); domain-adaptation divergence bounds (Ben-David et al. 2010); misspecified Bayesian prediction and tracking (Cesa-Bianchi and Lugosi 2006; Herbster and Warmuth 1998). All recalled, not re-read. Nothing here is claimed as new. The propositions are short consequences of standard identities, specialised to this programme's proposer, placebo and gate.

## 2. Setup

- A task is (X, Y). X is the gap as the system sees it (engine, reference, failing evidence). Y ∈ Δ, |Δ| = N, is the accepted fix (assumption A1 of M04: one correct class).
- The **source** is the curriculum that produced K. The **target** law is P_T.
- Proposers:
  - q₀ is the cold proposer (no K), with q₀ > 0 on the support of P_T.
  - q_K is the K proposer.
  - q_P is the placebo: K's per-key tables re-assigned by a permutation π of the keys in F_S, independent of everything else.
- Each proposer induces an ordering, with position G_·(y). Costs per task:
  - code length, ℓ_q = −log₂ q(Y | X);
  - rank cost, log₂ G_q(Y), the cost the gate actually pays (M01, M04).
- A **key** is the feature K conditions on: f(X) ∈ F_all, an archetype or tag. F_S ⊆ F_all is the set of keys with at least one record in the source, accepted or not. A key observed but never accepted is in F_S, and the converter can give it a weight below 1 (section 7).
- **Definition.** K shows **negative transfer** (NT) on target T in cost c if E_T[c_K − c_0] > 0.
  - The NT is **content-specific** if also E_T[c_K − c_P] > 0.
  - Otherwise it is **generic**: any re-keying of the same tables hurts as much, so the harm comes from the shape of K's tables (confidence, breadth), not from what the source taught about each key.

## 3. Results

**Proposition 1 (code length, exact).** E_T[ℓ_K − ℓ_0] = D(P_T ‖ q_K | X) − D(P_T ‖ q₀ | X). Hence NT in code length holds iff K is a worse model of the target than cold. Sufficient condition: if E_T[q_K(Y|X)/q₀(Y|X)] < 1, then NT holds.

*Proof.* ℓ_K − ℓ_0 = log₂ q₀/q_K. Add and subtract log₂ P_T(Y|X), and take expectations. For the sufficient condition, apply Jensen: E log₂(q_K/q₀) ≤ log₂ E(q_K/q₀) < 0. ∎ [P]

Estimating the ratio mean:
- Without a clamp, the ratio is heavy-tailed, so a sample mean below 1 is weak evidence. Use a one-sided upper confidence bound.
- With the clamp of Proposition 4, the ratio lies in [W^{−2m}, W^{2m}], and Hoeffding's inequality gives one.
- The converse fails: NT can hold with a ratio mean ≥ 1, because Jensen's inequality is not tight.

**Proposition 2 (harm is supported on the key overlap).** Suppose:
- (i) K's proposal on task x depends on K only through the keys present on that task;
- (ii) on a task none of whose keys is in F_S, the proposal is identical to the cold proposal: the same distribution, hence the same ordering under a shared tie-break.

Then, for any per-task cost c,

  E_T[c_K − c_0] = κ · E_T[c_K − c_0 | task touches F_S],  where κ = P_T(task touches F_S).

The difference is **identically zero**, task by task, off the overlap. The same holds for c_P, if π permutes only keys in F_S.

*Proof.* On a task that touches no key of F_S, all three arms propose the same thing, so they cost the same. ∎ [P]

Consequences:
- (a) A target sharing no keys with the source cannot show any transfer, positive or negative. This is D-079T: cycle 2 had κ = 0, so K was identical to 0.
- (b) Including non-overlap tasks in the test only dilutes the mean by κ and adds no information. They should be excluded by a rule fixed before the run, and checked for exact identity instead (section 5, control C0).
- (c) Condition (ii) is a property to *verify*, not to assume.
  - The converter's shrunk lift gives weight 1 to a feature with no records (D-073).
  - The real proposer multiplies the weights of all of a candidate's tags and renormalises (theorist §5.2). A single seen tag on *any* candidate of a task can change q, and possibly the order, for every candidate.
  - So (ii) needs *every tag of every candidate proposed on that task* to be unseen.

**Proposition 3 (rank harm ceiling).** For any ordering G_K that may depend on K:

  E_T[log₂ G_K] − E_T[log₂ G_0] ≤ log₂ N − E_T[log₂ G_0] ≤ log₂ N − H(Y|X) + log₂ L_N,

and E[G_K]/E[G_0] ≤ N/E[G_0].

- If the cold order is a uniformly random permutation, the ceiling is log₂ N − (1/N)·log₂ N!, which is strictly below log₂ e ≈ 1.443 bits. The mean ratio is at most 2N/(N+1), attained when K puts Y last on every task.
- For the theorist's interleave (cold first, Thm 9c), the excess is below 1 bit on every task.

*Proof.*
- G_K ≤ N gives the first inequality.
- The second is M01 Lemma 1 applied to G₀.
- For the uniform order, E log₂ G₀ = log₂(N!)/N, and N! > (N/e)^N.
- For the interleave, the position is at most 2·rank₀ − 1, and log₂((2r − 1)/r) < 1. ∎ [P]

[N: the ceiling is 0.50, 1.14, 1.36, 1.436 and 1.4427 bits at N = 2, 10, 50, 10³ and 10⁶.]

Reading: **an accumulated K can only destroy knowledge the cold proposer has**, plus at most 1.44 bits.
- The theorist's counterexample (cold rank 2 moved to n/2) is the extreme of the first term: there the cold proposer is nearly perfect.
- The theorist's mismatched-K factor 1 + 1/(R+1) is the other extreme: a random cold order, and one wrong recipe promoted (Proposition 4).
- The harm a test can hope to see is therefore set by the generator's cold proposer (G3), not by K alone.

**Proposition 4 (breadth against confidence).** Fix one key, with N candidates. Let the cold order be uniformly random and q₀ = 1/N. Let K put a set D of size s first, with Y ∉ D, and then the rest in cold order. For the code length, let q_K put mass μ uniformly on D and 1 − μ uniformly on Δ \ D, with μ > s/N, so that q_K's own order puts D first. Then:

  E[G_K]/E[G_0] = 1 + s/(N+1),  and  ℓ_K − ℓ_0 = log₂(1 − s/N) − log₂(1 − μ).

*Proof.* The rest is a uniformly random order of N − s items containing Y, so E[G_K] = s + (N − s + 1)/2. The code length follows by direct computation. ∎ [P]

[N: simulated mean ratios were 1.0195, 1.0979, 1.4889 and 1.8162, against the formula's 1.0196, 1.0980, 1.4902 and 1.8182, at (N, s) = (50, 1), (50, 5), (50, 25) and (10, 9).]

At N = 50, s = 1 and μ = 0.9:
- the code-length harm is 3.29 bits per task;
- the mean-rank factor is 1.02;
- the registered log-rank harm, E log₂ G_K − E log₂ G_0, is 0.087 bits. It is 0.32 and 0.94 bits at s = 5 and 25.

**The two statistics are not interchangeable.** A rank statistic barely sees a confident one-hot mistake. A code-length statistic sees a broad, mild mistake only through log₂(1 − s/N) − log₂(1 − μ), which is small when μ is close to s/N. Proposers should expose probabilities (README proposal 4), and the test should register the statistic that matches the cost the plan cares about.

**Clamp bound.** With a clamp, the code-length harm is bounded per task. Let K multiply q₀ by weights in [1/W, W] per tag, with at most m tags per candidate, and renormalise. Then the normaliser lies in [W^{−m}, W^m], and ℓ_K − ℓ_0 ≤ 2m·log₂ W. That is 8 bits per tag at the converter's W = 16. [P]

**Proposition 5 (accumulation makes harm larger and longer).** Fix one key with N candidates and a symmetric Dirichlet(α) count learner, with c = Nα.
- The source has n_S tasks on the key, all with fix y_S.
- The target's tasks on that key all have fix y_T ≠ y_S.
- A *carry* learner starts from the source counts, a *fresh* learner from zero, and both update on the target.

Then:

(a) The cumulative excess code length of carry over fresh, over the first m target tasks, is

  Σ_{j<m} log₂[(n_S + j + c)/(j + c)] = log₂ [Γ(n_S + m + c)·Γ(c) / (Γ(n_S + c)·Γ(m + c))].

This increases in n_S and in m, and is unbounded in m. Its leading form is n_S·log₂ m − log₂[Γ(n_S + c)/Γ(c)], with an error of order n_S(n_S + 2c)/m. So that form is accurate only for m ≫ n_S². The per-task excess at target task j is log₂(1 + n_S/(j + c)), which decays like n_S/(j·ln 2).

(b) In rank, assume all other candidates have count 0 and ties break against y_T. From the second target task on, that is for j = 1 to n_S, the carry learner ranks y_T second, behind y_S (at j = n_S they tie). The fresh learner ranks y_T first. That is an excess of exactly 1 bit on each of target tasks 2 to n_S + 1, n_S bits in total, and 0 after.

(c) Consider the Bayesian mixture of the carry and fresh learners, with prior weight λ on carry. Its cumulative excess over fresh is at most log₂ 1/(1 − λ) bits, for every m (M01 Prop 7).

*Proof.*
- (a): the target fix has carry predictive (j + α)/(n_S + j + c) and fresh predictive (j + α)/(j + c). Take the ratio, sum, and telescope into Γ functions. The leading form and its error come from Stirling's formula.
- (b): compare the counts.
- (c): M01 Prop 7. ∎ [P]

[N: the exact sums match the closed form. At n_S = 40, N = 50 and α = ½, the excess is 12.4, 69.9, 184.2 and 314.8 bits at m = 10, 10², 10³ and 10⁴. The leading form gives −84.1, 48.8, 181.7 and 314.6. At n_S = 5 the excess is 2.3, 11.2, 26.3 and 42.7 bits. The mixture at λ = ½ gave 1.000 bit at n_S = 5, 40 and 200, with m = 10³.]

Reading:
- **A K learned from more source data hurts more on a conflicting target, and for longer.**
  - The per-task excess decays only harmonically.
  - The cumulative excess keeps growing (logarithmically, once m ≫ n_S²), unless K is mixed with, or replaced by, a learner fresh on the target.
- A clamp bounds the *per-task* harm (Proposition 4), not its duration.
- Design note for the builders, not a change I make: discount or cap the effective source count per key, or give the target-fresh learner a Bayesian weight.

**Proposition 6 (when K and the placebo can differ).** Setup:
- F = |F_S| is the number of keys on the overlap. K's table for key k is T_k, and the tables are distinct.
- P uses T_{π(k)}. Here π is either uniformly random over all permutations of F_S, or uniformly random within each stratum of a partition of F_S. In the second case, write F(k) for the size of k's stratum.
- The target has key frequencies w_k (summing to 1 on the overlap) and conditional laws P_k.
- c(T, P_k) is the expected per-task cost of table T on key k's target law. Any cost works, including log rank with an independent cold tie-break.

Then E[c_K] = Σ_k w_k·c(T_k, P_k), and E_π[c_P] = Σ_k w_k·(1/F(k))·Σ_{j ~ k} c(T_j, P_k), where j ~ k means j is in k's stratum. For the unstratified placebo, F(k) = F. In particular:

- **(a) Unrelated target.** Suppose the P_k are drawn from a common law, independent of the source. Taking expectations over the target draw gives c(T_j, P_k) = c̄_j for every k. For the unstratified placebo:

  E[c_K − c_P] = Σ_k (w_k − 1/F)·c̄_k = F·Cov_k(w_k, c̄_k),

  with Cov the population covariance over keys. This is zero iff target key frequencies are uncorrelated with per-key table costs, for example when w is uniform or all tables are equally costly. Stratifying the placebo removes the covariance across strata and leaves only the within-stratum part.
- **(b) Key swap (misbinding).** Let σ be fixed-point-free and map each key into its own stratum. Suppose P_k is the source law of key σ(k), with homogeneous costs: c(T_{σ(k)}, P_k) = c_al and c(T_j, P_k) = c_mis for j ≠ σ(k), with c_mis > c_al. Then

  E[c_K − c_P] = Σ_k w_k·(c_mis − c_al)/F(k) > 0.

  The unstratified case gives (c_mis − c_al)/F. This is **content-specific NT**: the placebo re-binds a key correctly with probability 1/F(k), and K never does. If σ crosses strata, the placebo can never re-bind correctly, and this term vanishes. If every stratum is a singleton, P ≡ K.
- **(c) Aligned target** (P_k is the source law of k, under the same homogeneity): E[c_K − c_P] = −Σ_k w_k·((F(k) − 1)/F(k))·(c_mis − c_al) < 0.

*Proof.* Expand E over π: P(π(k) = j) = 1/F(k) for j ~ k, and 0 otherwise. Substitute. ∎ [P]

[N: in the planted model of section 4, with ρ_S drawn without repetition, a random cold order, n_S = 40 and an unstratified placebo:
- The key-swap target gave K − P = +1.00, +0.45 and +0.21 bits at F = 4, 8 and 16.
- On the aligned target at F = 8, K − P = −3.45, so c_mis − c_al = (8/7)·3.45 ≈ 3.9 bits. (c_mis − c_al)/F then predicts 0.99, 0.49 and 0.25.
- In the frequency artefact of (a), half the keys had n_S = 2 and frequency 1, and half had n_S = 80 and frequency 6. An unrelated target gave a code-length K − P of +0.59 ± 0.03 bits over 400 instances at F = 8 (the referee measured 0.61, 0.57 and 0.59 at F = 4, 8 and 16).]

Reading:
- **K − 0 measures harm. K − P measures whether the source's key binding beats a random re-binding.**
- On a target drawn independently of the source, K − P is 0 in expectation over the target draw, apart from the covariance artefact.
- A *realised* "unrelated" target can contain chance misbindings, where ρ_T(k) equals ρ_S(j) for some j ≠ k. These give K − P ≠ 0 with no artefact or leak. In the model, that shows up as K − P ≈ +0.1 bits on the "unrelated" rows. The generator should report them from the oracle.
- Content-specific NT of a size worth testing exists only when the target *reuses* source fixes under different keys. The generator must plant that case deliberately (G2) if the programme wants to see it.
- The artefact is removed by permuting within strata of source-count *bins*, not exact counts (exact counts give singleton strata), or by balancing target key frequencies (G6). The key swap must then preserve strata.
- The converter's placebos permute by hash order (KNOCKOUT_CURRICULUM_PREREG). That is a fixed permutation per placebo, not a uniform random one. The 1/F(k) result then holds only approximately, on average over the 5 placebos. The fixed points of each placebo should be reported, as the ledger already does.

## 4. Numerical picture in a planted model [N]

**Model:**
- N = 50 candidates and F = 8 keys, unless stated.
- Source map ρ_S drawn without repetition, with n_S source tasks per key and noise 0.1.
- K is a Dirichlet(½) predictive per key, ordering by probability, with ties broken by the cold order.
- Target noise is 0.1. The alignment ω is the probability that a key keeps ρ_S; otherwise the key gets a random decoy fix different from ρ_S(k).
- Cold proposer, two settings:
  - *uniform*: a random order;
  - *informative*: the true fix in the top 3 with probability 0.7, else at a random position.
- Code length is always against q₀ = 1/N, so the two cold settings and the interleave share the code-length column.
- P is the mean log rank over 5 unstratified random key permutations.
- 30 random instances (fresh ρ_S, source counts and ρ_T), 600 overlap tasks each.

**Columns:**
- μ is the mean over instances.
- "inst sd" is the sd of the 30 instance means. It is the spread of the true mean across generator instances, and the within-instance standard error is about 0.04.
- σ pools the within- and between-instance variance.
- n is the normal-approximation number of overlap tasks for the registered test of section 5: each contrast two-sided at α = 0.025, power 0.8, n = 9.50·σ²/μ². The M05 Thm 4 lower bound at the same levels is 6.02·σ²/μ².
- **n treats tasks as independent draws across instances.** A test on *one* generator instance targets that instance's mean, which can lie anywhere within about ±2 inst sd of μ.

| Cold | Interleave | n_S | ω | K − 0 μ (log₂ rank) | inst sd | σ | n | K − P μ | n (K − P) | Mean-rank ratio | K − 0 code length |
|---|---|---|---|---|---|---|---|---|---|---|---|
| uniform | no | 5 | 1 | −3.85 | 0.08 | 1.77 | (gain) | −3.44 | (gain) | 0.14 | −2.72 |
| uniform | no | 40 | 1 | −3.85 | 0.07 | 1.80 | (gain) | −3.45 | (gain) | 0.14 | −4.20 |
| uniform | no | 5 | 0 | +0.09 | 0.09 | 0.43 | 203 | +0.08 | 426 | 1.02 | +0.25 |
| uniform | no | 40 | 0 | +0.11 | 0.24 | 0.93 | 682 | +0.13 | 431 | 1.03 | +1.25 |
| uniform | yes | 40 | 0 | +0.08 | 0.16 | 0.60 | 575 | +0.09 | 427 | 1.02 | +1.25 |
| informative | no | 5 | 0 | +0.63 | 0.08 | 0.55 | 8 | +0.05 | 596 | 1.13 | +0.25 |
| informative | no | 40 | 0 | +1.25 | 0.18 | 1.09 | 8 | +0.10 | 480 | 1.37 | +1.26 |
| informative | yes | 40 | 0 | +0.31 | 0.06 | 0.44 | 20 | +0.04 | 791 | 1.09 | +1.26 |
| informative | no | 40 | 1 | −1.59 | 0.08 | 1.98 | (gain) | −2.48 | (gain) | 0.23 | −4.21 |
| informative | yes | 40 | 1 | −0.99 | 0.06 | 1.57 | (gain) | −1.15 | (gain) | 0.28 | −4.21 |

**Key swap** (ω = 0; the target fix of key k is ρ_S of key k + 1; n_S = 40; no interleave):

| Cold | F | K − 0 μ | inst sd | n | K − P μ | inst sd | n |
|---|---|---|---|---|---|---|---|
| uniform | 4 | +0.11 | 0.30 | 746 | +1.00 | 0.49 | 11 |
| uniform | 8 | +0.08 | 0.22 | 1,325 | +0.45 | 0.30 | 51 |
| uniform | 16 | +0.05 | 0.16 | 3,345 | +0.21 | 0.20 | 222 |
| informative | 4 | +1.24 | 0.23 | 8 | +0.73 | 0.35 | 13 |
| informative | 8 | +1.23 | 0.15 | 9 | +0.33 | 0.21 | 61 |
| informative | 16 | +1.20 | 0.12 | 9 | +0.15 | 0.14 | 245 |

What the tables show, all as section 3 predicts:
1. **Rank harm with a random cold order is small.** On a misaligned target it is 0.08 to 0.11 bits, and the spread across instances (0.09 to 0.24) is as large as the mean. The test needs about 200 to 700 overlap tasks, and a single instance may show none.
2. **With an informative cold proposer, harm is detectable quickly.** Without the interleave it is 0.63 to 1.25 bits and needs about 8 tasks. With the interleave it is 0.31 bits and needs about 20.
3. **Harm grows with source confidence, by different factors per statistic.**
   - In code length it rises from 0.25 to 1.25 bits (a factor of 5) as n_S goes from 5 to 40. Proposition 5 at j = 0 gives log₂((n_S + c)/c) = 0.26 and 1.38.
   - In rank with an informative cold proposer it rises from 0.63 to 1.25 bits (a factor of 2).
   - In rank with a random cold order there is no clear change (0.09 against 0.11, within the instance spread).
4. **The interleave cuts both harm and gain.** Harm falls from 1.25 to 0.31 bits, and the gain on the aligned target from −1.59 to −0.99 bits (informative cold, n_S = 40).
5. **K − P separates misbinding from mere misalignment.** On a decoy target, K − P is about +0.05 to +0.13 bits, which is chance misbinding. On a key-swap target it is clearly larger, and falls like 1/F.
6. **The cold proposer decides whether K − 0 sees a key swap.** With a random cold order, the swap is barely visible to K − 0 (+0.05 to +0.11 bits, n in the thousands) but visible to K − P. With an informative cold proposer, it is visible to both.

## 5. A detectable test for negative transfer (proposal T-NT)

**Inputs, frozen before the run (M04 IC-1 to IC-5):**
- K, the cold proposer 0, and placebos P₁ to P₅, each permuting only keys in F_S, within strata of source-count bins.
- The overlap rule: the task touches F_S (Proposition 2, with the every-candidate condition).
- The registered statistic, the theorist's paired clipped score per task: s_t = clip(ln(cost_0,t / cost_K,t)/L, −1, 1), with L = ln 4. With this orientation, harm gives s_t < 0. Its analogue against P uses the mean placebo cost. Code length is added if the proposers expose probabilities.
- α and the error rates:
  - Each contrast is tested two-sided at 0.025, which is 0.05 family-wise over the two contrasts.
  - An equivalence margin δ is fixed before the run. "≈ 0" means the confidence interval lies inside (−δ, δ). A result that is neither significant nor equivalent is "unresolved".
- The stopping rule: the theorist's §7 e-process, or a fixed n computed at these levels.

**Procedure:**
- **C0, exact negative control.** On every non-overlap task, the K, P and 0 proposals must be identical (Proposition 2). This is a check, not a statistic. One difference means a leak or a tie-break bug, and the run is invalid. The theorist notes that the κ = 0 stage also calibrates the null.
- **Contrasts, on overlap tasks only:**
  - D^{K0}_t = log₂ G_K,t − log₂ G_0,t;
  - D^{KP}_t = log₂ G_K,t − (1/5)·Σ_p log₂ G_{P_p},t.

  These are the descriptive forms; the tests use the clipped score. Use counterfactual ranks from one gate run per task where M04's conditions hold, and per-arm runs otherwise. Report κ.
- **C1, planted positive control.** A generator stage with a key-swap target and an informative cold proposer. It must reject "no harm" on **both** contrasts at the registered n. Predicted at F = 8: D^{K0} ≈ +1.2 bits (n ≈ 9) and D^{KP} ≈ +0.33 bits (n ≈ 61). If C1 fails, every NT outcome below is INCONCLUSIVE (no power).
- **C2, artefact check.** Report the oracle's Cov_k(w_k, c̄_k) on each stage. The source-count covariance is only a proxy for it. Report chance misbindings of the realised target from the oracle. If either is non-zero, a K − P on an unrelated stage is read as those, not as content.

**Outcomes, fixed before the run.** In the table, "−" means K is significantly cheaper, "+" significantly costlier, and "≈" equivalent within δ.

| K − 0 | K − P | Reading |
|---|---|---|
| identical (κ = 0 or a neutral K) | identical | not testable: no overlap (C0) |
| − | − | positive, content-specific transfer: the key binding is aligned |
| − | ≈ | positive transfer from table shape, for example a generic preference for some fixes, not from per-key content |
| − | + | K helps, but a random re-binding helps more: the tables carry useful content but bound to the wrong keys, with an informative fix vocabulary. Check C2 |
| ≈ | − | the binding is right, but K is no better than cold: the headroom is used up by the cold proposer (Prop 3) |
| ≈ | ≈ | no detectable transfer. Reading requires C1 to have passed; otherwise unresolved |
| ≈ | + | misbinding without detectable NT: the random-cold key swap of section 4 |
| + | − | the binding is right, but K is worse than cold: over-confident aligned tables against an informative cold proposer, or demotion (section 7) |
| + | ≈ | **generic NT**: a confident prior misaligned with the target; any re-keying hurts the same |
| + | + | **content-specific NT (misbinding)**: the source's fixes are relevant but bound to the wrong keys |

The "+, ≈" reading needs equivalence, not mere non-rejection. By Proposition 6(b), an underpowered K − P on a key swap at F = 16 (+0.15 to +0.21 bits) would otherwise be misread as generic NT.

**What T-NT does not show:**
- whether NT will occur on real gaps;
- its size on targets not drawn from the generator (section 7).

A positive result shows the *mechanism*, that the accumulation rule can be harmed, and measures the instrument's power to see it.

## 6. What the M3 generator must supply so that K, 0 and P can differ (G1 to G8)

These extend the theorist's section 6 requirements. They refine item 4 (decoys) and item 5 (mismatch environment) and replace none of them. The generator design is the theorist's; these are constraints and numbers for it.

| # | Property | Why (result) | Proposed value |
|---|---|---|---|
| G1 | **Key overlap** κ on decisive target stages, plus one κ = 0 stage | Without overlap K ≡ 0 (Prop 2). The κ = 0 stage is control C0 and calibrates the null | κ ≥ 0.5; report κ per stage |
| G2 | **Alignment dial**, four settings per stage family: aligned; partial (ω = 0.5); unrelated (independent ρ_T); key swap (fixed-point-free σ over the source fixes, preserving placebo strata) | Separates positive transfer, generic NT and content-specific NT (Prop 6). "Unrelated" alone gives K = P in expectation | predicted D^{K0} and D^{KP} computed from the oracle per setting before the run; chance misbindings of each realised target reported |
| G3 | **Informative cold proposer on targets**, at a measured level, including one setting where the cold order puts the true fix in its top 3 and K lifts many other candidates (theorist) | The rank harm ceiling is log₂ N − E log₂ G₀ (Prop 3). With a random cold order, NT is about 0.1 bits per task and needs several hundred overlap tasks or more. The broad-lift setting is the only one that exercises the theorist's Thm 9(b), so it is where the mixture and interleave arms differ | report E log₂ G₀ and the ceiling per stage; ceiling ≥ 2 bits on C1 stages; the theorist's oracle-ratio gate (§6 item 1) computed against this informative cold order, not a uniform one |
| G4 | **Two source-confidence levels** n_S per key | Harm grows with n_S (Prop 5) | for example 5 and 40, crossed with G2 |
| G5 | **Key count and table heterogeneity** | K − P on a key swap is about (c_mis − c_al)/F(k) (Prop 6b). Identical tables give P = K | 4 ≤ F ≤ 8 on the overlap, and the same bound for each placebo stratum; distinct tables; fixed points per placebo reported |
| G6 | **Placebo permuted within strata of source-count bins**, or balanced target key frequencies | Removes the F·Cov(w, c̄) artefact across strata (Prop 6a, 0.59 bits measured) | stratified placebo by default; bins wide enough that each stratum has at least 4 keys |
| G7 | **Breadth s and confidence μ varied separately** | Rank harm and code-length harm respond to different knobs (Prop 4) | at least s ∈ {1, 5} and μ ∈ {0.5, 0.9}, if both statistics are registered |
| G8 | **Target stages long enough** for both recovery and the test | Rank harm lasts n_S tasks; per-task code-length harm decays harmonically, so the cumulative harm keeps growing (Prop 5); the test needs its own n | stage length max(2·n_S, n of the registered test). The theorist's §7 sizing (σ ≈ 0.72 in clipped-score units) needs about 650 tasks for a 10 % cost increase at α = 0.05, so 80 tasks would show only harm above about 30 %. The generator spec states the minimal detectable harm per stage, and the per-task harm curve is reported |

The theorist's item 3 (structure in code shape, not tags) applies to every key here: the alignment dial must change the engine's code shape, not a label the system can read.

The theorist's item 1 (oracle ratio r_I in [0.2, 0.5]) concerns the gain side. The analogous harm-side feasibility gate is "predicted mean paired score on C1 ≥ 3·σ/√n at the registered n, on both contrasts", computed before the run. It uses the meta-gate's paired, per-task clipped log-ratio score (foundations §7, L = ln 4), so that one analysis covers gain, harm and the placebo contrast.

**Both combination rules run in every alignment setting**: the #107 mixture arm and the interleave arm. Their contrast measures what the interleave is worth (Thm 9 against Prop 3).

*Agreed with the theorist by message, 2026-11-29.* G1, G2 and G4 to G7 are as written. Three changes are the theorist's: the G3 broad-lift setting, the G8 stage length, and the shared clipped score with both combination arms. The referee's changes made after that message are:
- the key swap preserves strata;
- placebo strata are count bins with at least 4 keys;
- chance misbindings are reported.

## 7. Limits

- The numbers come from a planted Dirichlet model with observable keys. The real proposer multiplies tag weights (up to 16^tags), and the converter rebuilds K from all events. Proposition 4's clamp bound (8 bits per tag) applies there, and Proposition 5's mechanism applies to its counts. The exact magnitudes do not.
- Under the converter's shrunk lift, a feature with records but no acceptance gets weight c/(|A| + c) < 1. A feature with no records gets weight 1. K can therefore also *demote* the target's fix, not only promote wrong ones. Demotion is covered by Propositions 1 and 3, but has no closed form here (Q-M-16).
- The sample sizes treat tasks as independent across instances. Between-instance spread is large on the small-harm rows, so a stage built from one generator instance needs its own pilot σ and its own predicted mean.
- A1 (one correct class) is assumed for counterfactual ranks. With several correct fixes, use M04's set version.
- Nothing here says that NT will or will not occur on real engines or real gaps. It says when it *can* occur, how large it can be, and what an instrument needs in order to see it.

## 8. Review

Before the PR, a fresh Opus referee checked this note adversarially, with no access to the drafting context, and reran the closed forms and the section 4 model. It found 27 issues; every one was applied. The main ones:
- An off-by-one in Proposition 5(b): with ties broken against y_T, the excess is n_S bits, not n_S − 1.
- The source map was drawn with repetition, which hid the key-swap harm under a random cold order. The tables were recomputed without repetition.
- The section 5 outcome table had 5 of 9 cells, and one row contradicted the definition of content-specific NT. It is now complete, with an equivalence margin.
- The α split and the sample-size constants did not match. They are now 9.50 and 6.02 at α = 0.025 per two-sided contrast.
- Proposition 6 lacked the stratified case and the condition c_mis > c_al.
- The asymptotic of Proposition 5(a) is accurate only for m ≫ n_S².
- Proposition 2(c) was stated per candidate instead of per task.
- The "0.028 bits" figure was a mean-rank figure. The log-rank harm is 0.087 bits.

The referee confirmed Propositions 1 to 6 as corrected, all closed forms, the constants and most simulation rows.

## 9. Open questions

- **Q-M-15.** A rank-safe combination with recovery: a data-weighted interleave (Q-M-08) whose per-task excess is at most 1 bit *and* whose total excess over the target-fresh learner is bounded, as the mixture achieves in code length (Prop 5c).
- **Q-M-16.** Demotion: a closed form for the harm when K down-weights the target's fix, under the converter's actual lift and the proposer's multiplicative tags.
- **Q-M-17.** Drift: under a source-to-target change point at an unknown time, the optimal discount of source counts (fixed-share tracking, Herbster and Warmuth 1998) and its regret in rank cost.

## References (recalled, not re-read)

Arikan, E. (1996). An inequality on guessing and its application to sequential decoding. IEEE Trans. IT 42(1). · Ben-David, S., Blitzer, J., Crammer, K., Kulesza, A., Pereira, F. and Vaughan, J. W. (2010). A theory of learning from different domains. Machine Learning 79. · Cesa-Bianchi, N. and Lugosi, G. (2006). Prediction, Learning, and Games. Cambridge. · Herbster, M. and Warmuth, M. K. (1998). Tracking the best expert. Machine Learning 32. · Massey, J. L. (1994). Guessing and entropy. ISIT. · Pan, S. J. and Yang, Q. (2010). A survey on transfer learning. IEEE TKDE 22(10). · Rosenstein, M. T., Marx, Z., Kaelbling, L. P. and Dietterich, T. G. (2005). To transfer or not to transfer. NIPS workshop on inductive transfer. · Wang, Z., Dai, Z., Póczos, B. and Carbonell, J. (2019). Characterizing and avoiding negative transfer. CVPR.
