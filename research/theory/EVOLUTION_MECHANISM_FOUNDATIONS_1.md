# Foundations of the evolution mechanism, round 1

ESTIMATED. Theorist, 2026-11-29. Answers the theorist's row of section 12 of the revised plan (Claude Doc "Revised research plan: autonomous evolution", rev 23): identifiability of gaps by reference class, bits per knowledge source, the gain bound for accumulated knowledge (Q-FL-29, Q-FL-30), task-generator design for M3, and the meta-gate test (Q-FL-33). All of it is domain-independent: no protocol, no hidden data, nothing from the Fable handoff folders. Labels: **[T]** derived here, **[N]** derived here and checked numerically by `theory/foundations/*.py` (self-tests pass), **[M]** a known result quoted from memory (check before citing outside), **[G]** judgement.

## 0. Answer first

1. **A correction to the plan.** Section 2 of the plan (row "No free lunch for transfer") says mixing a knowledge prior with the cold prior at weight λ bounds the loss "by a factor 1/(1−λ) (2 at λ = 0.5)". That holds for cost counted as *number of draws with replacement*. It is **false for the cost we actually pay**, the position of the right candidate in a proposed *ordering* (Gumbel-top-k, Plackett–Luce). [N] A candidate that the cold prior ranks 2nd and the knowledge prior ranks last falls from position 2 to about n: the ratio is n/2, that is 5, 25 and 100 at n = 10, 50, 200, growing without limit (`pl_mixture_bound_check.py`). With the proposer's weight clamp [1/16, 16] the inflation is bounded by about 257 (Thm 9b), and a hill-climb reached 15× at n = 200. **A deterministic round-robin of the cold order and the K order has the factor 2 exactly** (position ≤ 2·min(cold rank, K rank)). Recommendation: every non-empty K arm of M3 uses the interleave, or the plan stops claiming the 2× bound. The frozen proposer of #107 was never run with a non-empty K, so no completed result is affected.
2. **The gain bound (Q-FL-29).** [T, from Arikan 1996 [M]] For any knowledge K, the saving factor of the best K-ordered search over cold search is S with log₂ S = 𝓘(X;K) ± log₂(1+ln N), where 𝓘 is a Rényi-½ information (Thm 7). If K is independent of the next gap, S = 1 exactly and no ordering built from K can beat cold search in expectation (Thm 8). So **transfer is a statement about shared structure, and the size of M3 follows from the structure's description length**: about d/(2ε) tasks to learn a d-parameter bias to within ε nats per task, and in the planted-archetype model below, about 20 tasks per stage for 6 archetypes and 40 for 12 (Section 6).
3. **Identifiability (Thm 1–3).** Without any reference, no estimator can find a gap of mass β with worst-case error below β/2. Discovery is bits from the reference: n ≳ log₂M/h(β) labelled draws to pick the gap out of M a-priori hypotheses. **An LLM-based "R-none" arm is not a no-reference arm**: the model's pretraining is a reference. H-M1-ref as written (R-none recovers at most 1 in 5) is only a prediction for an LLM-free pipeline; I recommend a separate R-pretrain label (Section 2.4).
4. **Bits per source (Thm 5).** Coverage c of a size-m space over N candidates needs at least d(c ‖ m/N) bits (binary KL) of information about the fix: 4.00 bits for c = 0.5, N = 2²⁰, m = 2¹⁰. Ablation drops do **not** add up to the total: report ordered contributions (chain rule) or Shapley values, not leave-one-out drops alone (Section 3.2).
5. **The meta-gate (Thm 11).** A paired, bounded-score betting e-process with a fresh task batch per edit, two nulls (vs frozen, vs placebo) both required, and α spent as α·6/(π²k²) over edits. Sample size: median 43 tasks at α = 0.05 for a true cost ratio 0.7 when the log-ratio has sd 1; 134 tasks at the spending level of the 10th edit (Section 7).

## 1. Definitions

Everything is stated for a target program T, an authorised input distribution D and an observable projection π (the interface). The programme's earlier notation is kept.

- **Reference.** R is a map from inputs to desired outputs. T is *not* given R.
- **Gap.** g(T,R) = {x : π T(x) ≠ R(x)}, weighted by D; its **mass** is β = D(g). A **root cause** is a minimal site set whose change closes g and leaves π T unchanged outside g (conservative extension, as in Prop 3.1 of the plan).
- **Engine knowledge.** A function K of the *recorded history* (earlier tasks, their candidate spaces, the verifier's answers) that the engine may read at run time. It is a random variable, because the history is. Formally K = φ(H_{<t}); the **knowledge representation** (K0–K4 of the plan) fixes the range of φ.
- **Construction.** For a gap g, a *ranking* σ over the edit language Δ (a total order of candidates). A **space** of size m is the prefix of length m. Coverage c(m) = P(δ* ∈ prefix m). Search cost is the **position** G of δ* in σ (the number of verifier queries if each candidate costs one query).
- **Cost of a cycle** C = C_discover + C_construct + C_search + C_verify, as in plan Section 2. This note analyses C_search and the information needed by C_construct; the others are measured.
- **Task environment.** Q is a distribution over tasks (g, T, I); a curriculum draws g₁, g₂, … ∈ Q.

**Why a ranking, not a space [T].** For a prior p over δ*, the size-m space maximising coverage is the top-m of p, for every m at once (the prefix of the descending order). So a space-with-size and a ranking are the same object when the ranking is optimal; "construction" is producing a good ranking, and "expansion" is extending the prefix. A separate size decision matters only if candidates are *generated* lazily at a cost κ per candidate on top of the verifier cost (Section 4.2).

## 2. Identifiability of a gap by reference class

### 2.1 No reference, no gap

**Thm 1 [T].** Let the interface reveal an observation O whose law is the same under two worlds (T, R) and (T, R′). Then for every estimator ĝ(O) of the gap, max(err_R, err_R′) ≥ D(g_R Δ g_R′)/2, where err = D(ĝ Δ g). Take R′ = T (no gap): any gap of mass β is invisible, and the worst-case error is at least β/2.

*Proof.* Triangle inequality on the symmetric-difference measure: D(g_R Δ g_R′) ≤ err_R + err_R′. ∎

Consequence: with only source, executor and unlabelled traffic, every consistent behaviour of T is a fixed point of R′ = T. What remains detectable is *internal inconsistency* (crashes, budget hits, contradictions between T's tests or docs and T). This formalises "from D0 alone only retention". Reported: the R-none arm of M1 is a negative control for an LLM-free pipeline (but see 2.4).

### 2.2 Discovery is bits from the reference

Let 𝒢 be a finite family of M a-priori equally likely gap hypotheses, G uniform on 𝒢, O the reference-derived observation.

**Thm 2 [T].** Any procedure that names G with error at most δ has I(G;O) ≥ (1−δ)log₂M − 1 bits (Fano). For a labelled reference, each labelled draw carries at most h(β′) bits about G, where β′ ≥ the mass of the largest gap hypothesis and h is the binary entropy. So the number n of labelled draws satisfies

n ≥ ((1−δ)log₂M − 1) / h(β′),

and, separately, seeing even one input of a gap of mass β with probability 1−δ needs n ≥ ln(1/δ)/β draws (1 − (1−β)ⁿ ≥ 1−δ). For small β, h(β) ≈ β log₂(e/β), so **the label budget is about log₂M / (β log₂(e/β)) draws**. Both conditions are necessary; neither alone suffices.

**Reading.** A rare gap (β = 10⁻³) hidden among M = 10³ hypotheses needs at least about 10 / (10⁻³·11.4) ≈ 900 labelled draws *in the region where hypotheses differ*; passive unlabelled traffic gives 0 bits (Thm 1). The *which reference* question of M1 is therefore a bits-per-query question, and the arms are ordered by information.

### 2.3 Ordering of reference classes and adjudication

**Thm 3 [T].** (a) If the information in class A is a function of the information in class B, then no estimator using A beats the best estimator using B (data processing). In particular R-all ⊒ each single class. R-label and R-spec are **incomparable** in general: neither contains the other, so the H-M1-ref comparison among them is an empirical question, not a theorem.
(b) Differential testing against a second implementation gives a disagreement set Δ = g ∪ B_T ∪ B_O (gap plus bugs of T plus bugs of O). Without a third source the three cannot be separated. With k references whose errors are independent and each at most ε at an input, majority adjudication errs with probability at most P(Bin(k,ε) > k/2); k = 3 gives 3ε² − 2ε³. **Independence is the assumption that fails for related models** (plan Section 8: "independence is organisational, not epistemic"): with pairwise error correlation the majority error does not fall below roughly the common-mode error. So adjudication needs a reference of a different *kind* (a registry or an RFC against a dissector), not a third model.

### 2.4 Pretraining is a reference

**Prop 4 [T/G].** An internal LLM carries information about T's domain that is not in the interface I (public specifications, common implementations). Formally the observation set is O ∪ O_LLM and Thm 1's world pair is no longer indistinguishable: a prior over references concentrated on "the RFC behaviour" breaks the symmetry. Hence:
- H-M1-ref's falsifier ("the R-none arm recovers at least 3 in 5") is **confounded**: a pass would not show that T's own structure carries the reference, only that the model knows the standard. The plan's contamination probe addresses the code, not the specification.
- Required: report the R-none arm in two rows, **R-none (LLM-free)** and **R-pretrain (LLM, no other reference)**; Thm 1 predicts the first fails; the difference between the rows is the information in the pretraining, measured in recall. Without the LLM-free row the hypothesis cannot be falsified in the direction the plan intends.

### 2.5 What cannot be estimated

**Prop 5 [M].** The *number* of unseen gap classes is not identifiable from a sample without assumptions (the species-richness problem: only lower bounds such as Chao's are valid distribution-free). The *missing mass* of unseen input patterns is estimable (Good–Turing; mass of unseen ≤ singletons/n + O(√(ln(1/δ)/n)), McAllester–Schapire), which is Fable's H7 and consistent with it. Consequence for stop rules: the system can bound the mass it has not sampled, but **cannot certify "no gaps remain"**; any such claim is a claim about the reference, not the sample.

## 3. Bits per knowledge source

### 3.1 The coverage–information law

**Thm 5 [T].** Let δ* be uniform on N candidates, Z the information a source (or set of sources) supplies, S(Z) a space of size at most m, and c = P(δ* ∈ S(Z)). Then

I(δ*;Z) ≥ d(c ‖ m/N) ≥ c·log₂(N/m) − h(c),

with d the binary KL divergence. Equality in the first step is achieved when Z names the cell of a partition of Δ into N/m cells (then c = 1 and I = log₂(N/m)).

*Proof.* Under the product law δ*⊗Z, P(δ* ∈ S(Z)) ≤ m/N (δ* uniform, independent of S(Z)). Under the joint law it is c. The indicator of the event is a function of (δ*, Z), so data processing of KL gives d(c ‖ m/N) ≤ D(P_{δ*Z} ‖ P_δ* ⊗ P_Z) = I. The second inequality is d(c‖q) ≥ c·log₂(1/q) − h(c). ∎

Numbers [N] (N = 2²⁰, m = 2¹⁰): c = 0.1 needs 0.53 bits, c = 0.5 needs 4.00, c = 0.9 needs 8.53. This is the quantitative form of "a space that still contains δ* needs about log₂(N/m) bits", with the correct dependence on coverage c: **a half-covering space needs only 4 of the 10 bits**. It also gives the sizing rule for H-M2-a (coverage ≥ 0.6, size ≤ 10⁴): in an edit language of N = 2³⁰ candidates the sources must supply at least d(0.6 ‖ 10⁴/2³⁰) ≈ 9.1 bits about the fix, and about 15.6 bits if coverage 0.95 were demanded.

### 3.2 Contributions are not additive

**Prop 6 [T].** By the chain rule, I(δ*; Z₁,Z₂) = I(δ*;Z₁) + I(δ*;Z₂ | Z₁). The leave-one-out drop of source i is the loss of I(δ*;Z_i | Z_{−i}); these sum to less than the total when sources are redundant (each drop is near 0 although jointly they are needed) and to more when they are synergistic. So H-M2-bits as stated (each source's ablation lowers coverage) cannot distinguish "redundant" from "useless". Report, for each gap, **both the ordered contribution along a fixed source order and the Shapley value over all orders** (4 sources: 24 orders, a modest cost), and report redundancy explicitly. The prediction in plan Section 2 that localisation supplies about log₂(number of sites) bits is a best case: it is realised only when the site is uniform over sites a priori.

## 4. Construction and expansion

### 4.1 Optimal order, nested spaces, the cost of ignorance

**Prop 7 [T].** For prior p the descending-p order minimises E[G] for every distribution of δ* equal to p, and its prefixes maximise coverage for every size (Section 1). If the prior used for the order is q ≠ p, E_p[G_q] ≤ Σ_x p(x)/q(x) (position under q is at most 1/q(x), since Σq = 1). This is the master inequality for harm (Thm 9).

### 4.2 Expansion schedule when the ranking is generated at a cost

Suppose candidates beyond the current prefix are produced by a richer, costlier generator. Let the *nested* ladder Δ₀ ⊂ Δ₁ ⊂ … grow geometrically by ratio ρ > 1 and reuse earlier verifier answers; let m* be the position of the first accepted candidate in the final ordering.

**Thm 6 [T].** The total number of candidates ever tried is at most ρ·m*; if each round restarts (no reuse) it is at most ρ²/(ρ−1)·m*, minimised at ρ = 2 with value 4m*. No deterministic schedule that does not know m* can beat m* in the worst case. So a doubling expansion is within a factor 2 (nested) or 4 (restarting) of an oracle that knows the right size. *Proof* is the geometric sum. ∎

The choice of ρ matters when the generator cost per candidate κ_i rises with level i: then the optimal ratio is the one equalising marginal coverage per unit cost across levels, which is a measurable quantity once the coverage curve c_i(m) per level is logged (add it to the space artifact's schema; no new experiment).

## 5. Transfer and learning to learn

### 5.1 The gain bound

Let N be the candidate count, X = δ* the next task's solution, p its marginal, K the knowledge, G* the optimal guessing cost (descending order, conditional on K when K is used).

**Thm 7 [T on [M] Arikan 1996, Thm 1 and Prop 1; checked numerically].** 

(Σ_x √p(x))² / (1+ln N) ≤ E[G*] ≤ (Σ_x √p(x))², 
(1/(1+ln N))·Σ_k (Σ_x √P(x,k))² ≤ E[G*|K] ≤ Σ_k (Σ_x √P(x,k))².

Define the Rényi-½ information 𝓘(X;K) = log₂ [ (Σ_x√p)² / Σ_k(Σ_x√P(x,k))² ] ≥ 0. Then the saving factor S = E[G*]/E[G*|K] satisfies

2^𝓘 / (1+ln N) ≤ S ≤ (1+ln N)·2^𝓘.

**So the most that any retained knowledge can save is, up to a logarithmic factor, 2^𝓘, and 𝓘 is a property of the joint law of the next gap and the knowledge.** 𝓘 = 0 iff K carries no information about X. For a uniform X and K naming one of N/s equal classes of size s, 𝓘 = log₂(N/s) = I(X;K). The bound is on expected *position* (queries), the cost the proposer pays. [N] 500 random joint laws satisfy both sandwiches (`gain_bound_checks.py`).

**Learning from earlier tasks.** If K = φ(g₁..g_{t−1}) and the tasks are iid given a latent structure θ ∈ Θ, then X_t − θ − (X_{<t}) − K is a Markov chain, hence I(X_t;K) ≤ I(θ; X_{<t}) ≤ H(θ) (Shannon, by data processing). **Retained knowledge cannot reduce the Shannon information about the next gap by more than the information the earlier tasks carry about θ**, and no more than the description length of θ. **Correction (math lane, 2026-11-29):** the step from Shannon I to 𝓘 does not hold in general: 𝓘 can exceed I (0.84 against 0.56 bits on a 3×5 joint, reported by the math lane). What holds is data processing for 𝓘 itself, 𝓘(X;K) ≤ 𝓘(X;θ) for X–θ–K, and 𝓘(X;θ) ≤ log₂|Θ| for a finite Θ, so S ≤ (1+ln N)·|Θ|. I have not re-derived these; they are the math lane's lemma (their M01) and I rely on their checks (20k instances).

### 5.2 Exact no free lunch, and harm

**Thm 8 [T].** If X is independent of K, then every K-measurable ordering has E[G] ≥ E[G*] (cold-optimal), with equality only for orderings that are cold-optimal a.s. *Proof.* For fixed k the ordering is a fixed ordering of Δ; its expected position under the marginal p is at least that of the p-descending order. Average over k. ∎ So with no shared structure the best a knowledge arm can do is zero, and it loses whenever its ordering is not the cold-optimal one. The expected loss of a *misaligned* ordering is where negative transfer lives.

**Thm 9 [T, N].** Let the proposer order by weights q = (1−λ)p₀ + λp_K (p₀ cold prior, p_K knowledge prior) and let G_q(x) be the position of the true candidate x.
(a) *Sampling with replacement:* the expected number of draws is 1/q(x) ≤ (1/(1−λ))·1/p₀(x), so the cost is inflated by at most 1/(1−λ) = 2 at λ = 0.5. This is the bound in the plan.
(b) *Ordering without replacement (Plackett–Luce, Gumbel-top-k):* P(y before x) = q_y/(q_x+q_y), so E[G_q(x)] = 1 + Σ_y q_y/(q_x+q_y) ≤ 1/q(x), and **no constant bound relative to the cold position exists**: a cold prior that ranks x second and a K prior that lifts n−2 other candidates gives ratio n/2 ([N] n = 10, 50, 200 give ratios 5, 25, 100). If each candidate carries ONE feature weight clamped to [1/16, 16], its multiplier on p₀ lies in [(1−λ), (1−λ) + λ·256], so pair odds change by at most ≈ 257; a hill-climb found 15.6× at n = 200 ([N], not the maximum). **Correction after the integration engineer's check of the real proposer (#107, proposer.py 053af32e, confirmed Thm 9b: x at cold position 2.00 moves to 142.6 at n = 200 with K weight 1e12):** the proposer has no clamp of its own (the [1/16, 16] clamp is in `k_to_prior`, per feature), and it multiplies the weights of all of a candidate's tags, so the effective lift is up to 16^(number of tags) and the 257 bound does not apply to it. With one 16× tag the engineer's grid search at n = 200 still moved x from 7.75 to 41.1 (5.3×).
(c) *Round-robin interleave* of the cold order and the K order, cold first, with duplicates skipped: position(x) ≤ min(2·rank₀(x) − 1, 2·rank_K(x)) ≤ 2·min(rank₀, rank_K). The factor 2 against cold search holds for **every** x and every K, however wrong; the gain over cold search when K is right is at most the factor 2 below the K-only cost. ([N] 5,000 random cases.)

**Recommendation (to the engineering lane, a design note, not a change I make).** For M3, K1–K4 enter the proposer as an interleaved list, not as a weight in the mixture; the clamp then limits only the sampling temperature inside the K order. That restores the "twice cold cost" guarantee as a theorem rather than a hope, at the price of giving up at most a factor 2 on the gain (2.0× is also the best saving the interleave can show even for an oracle K, so the M3 bar of 0.7 against cold remains reachable: the oracle ratio of 0.14 in the generator below becomes at most 0.28).

### 5.3 Learning-to-learn: how many tasks

**Thm 10 [T, M].** (a) *Necessary:* to identify a structure θ from a finite family Θ exactly with error ≤ δ, the curriculum must carry at least (1−δ)·log₂|Θ| − 1 bits about θ (Fano), and each solved task carries at most H(X_t) ≤ log₂ N bits and in fact at most the entropy of the part of X_t that depends on θ. So n ≥ ((1−δ)log₂|Θ| − 1)/b with b the per-task information about θ.
(b) *Sufficient, parametric:* for a d-parameter smooth family, a Bayesian mixture predictor has cumulative extra log-loss over the oracle that knows θ of (d/2)·log n + O(1) nats (Rissanen's MDL regret, [M]). The average per-task excess falls below ε nats after about **n ≈ (d/(2ε))·ln n** tasks. The per-task cost excess relates to log-loss excess through Thm 7.

**M3 sizing in a planted-archetype model [N].** Suppose each task has an observable archetype a ∈ [A] (the structural model of K3) and its true recipe r ∈ [R] equals ρ(a) with probability q and is otherwise uniform. The oracle that knows ρ has cost ratio r_I = (q + (1−q)(R+2)/2) / ((R+1)/2) against cold search: r_I = 0.137, 0.235, 0.333 for q = 0.9, 0.8, 0.7 at R = 50. A Dirichlet-smoothed learner (α = ½) reaches [N, 400 seeds]:

| archetypes A | tasks 1–10 | 11–20 | 21–40 | 41–80 | 81–160 | oracle |
|---|---|---|---|---|---|---|
| 6 | 0.59 | 0.23 | 0.15 | 0.13 | | 0.14 |
| 12 | 0.60 (1–20) | | 0.22 (21–40) | 0.15 (41–80) | 0.14 | 0.14 |

So **about 20 tasks per stage learn 6 archetypes and about 40 learn 12**, and by 41–80 tasks the ratio equals the oracle. This is the best case: the archetype is observable, the recipe set is fixed and enumerated, and the regularity is exact. The honest reading for M3 is: **hundreds of generated tasks are ample if the regularity is planted at a coarse archetype level; thousands would be needed if the learner must also discover the archetypes (extra θ-parameters: each hidden feature of the task adds about its own log-loss)**. A real-engine sequence of five tasks (as in the programme so far) is two orders of magnitude below what Thm 10 asks, which is the formal reason the programme's earlier transfer tests could not show an effect.

**Mismatched K [N].** In the same model, putting a *different* archetype map ρ′ first costs about 1 + 1/(R+1) times cold: with a clamped smoothed lift the harm is of order 1/R, not factor 2. Mismatched-K is a *weak* control against the benefit but it detects structure leakage; the stronger control is the **placebo with permuted keys** (same weights, shuffled assignment), as already used in the converter.

## 6. Task-generator design requirements (M3, plan Section 9 step 2)

Derived from the theory above; these are constraints for the falsifier-owned generator, not a design of it.

1. **Planted structure with a known oracle ratio.** Choose generator parameters so that the oracle-K ratio r_I (computable exactly as above, or by the Arikan sum in Thm 7) is in [0.2, 0.5], and **freeze the feasibility gate** "r_I ≤ 0.5" before any arm runs, as in the knockout design (K-ideal gate). The bar 0.7 is then a fraction of a reachable range and is not set by hand.
2. **Description length of θ.** Report d (or log₂|Θ|) with the generator; the planned curriculum needs n ≥ the Thm 10 value. With A ≤ 12 archetypes and R ≈ 50 recipes, ≥ 40 tasks per stage and ≥ 3 stages give 120 training tasks, plus held-out tasks.
3. **Structure must be code shape, not labels.** The archetype must be a function of the engine (and reference) that the system can compute from source, not a tag written by the generator, or K0-type tag priors are being tested again. The generator publishes only seeds and archetype *kinds*; held-out seeds stay with the falsifier.
4. **Independent noise level q and a set of "decoy" archetypes** whose ρ differs across stages (this is what makes negative transfer measurable at all, Thm 8–9).
5. **Mismatch and placebo built into the generator**, not constructed afterwards: a second environment Q′ with the same complexity and different ρ for the mismatched-K arm.
6. **Stage design.** At least 3 stages; the primary statistic is the paired per-task log-ratio of search cost against cold start on held-out tasks, tested by the e-process of Section 7 (this fixes n per stage: Section 7).
7. **No researcher-written K.** Archetype detectors must come from earlier stages' training tasks (K3 learned, not supplied), or the arm is "supplied knowledge", reported as such.

## 7. The meta-gate test (Q-FL-33)

An edit to the constructor (plan M4) is admitted only if it improves the system on tasks it never saw, both against the frozen policy and against a placebo edit. All of the statistics below sit outside the system's write set.

**Setup.** For task t and edit e, the *score* is s_t = clip( ln(cost_frozen,t / cost_edited,t) / L, −1, 1 ) with L = ln 4 (a 4× change saturates the score). The placebo comparison uses the analogous score s′_t against a placebo edit of equal size. Costs are the four-term cost of plan Section 2 on the same task, paired by task.

**Thm 11 [T, M].** Fix the null H₀: E[s_t | F_{t−1}] ≤ m for all t (m = the required margin, in score units), where F_{t−1} contains the earlier tasks. For predictable λ_t ∈ [0, 1/(1+m)), the product E_t = ∏(1 + λ_s(s_s − m)) is a test supermartingale under H₀, so P(sup_t E_t ≥ 1/α) ≤ α (Ville). Then:
1. Admit edit e only when the e-process against the frozen policy **and** the e-process against the placebo both cross 1/α_e. A bad edit violates at least one null, so the admission error of one edit is at most α_e.
2. Over a run of edits indexed k = 1, 2, … spend α_k = α · 6/(π²k²): the total probability of ever admitting a non-improving edit is at most α (union bound). An online-FDR rule (e-LOND) can replace this when the aim is false discoveries among many edits rather than any false admission.
3. **Fresh tasks per edit.** The system may choose edits adaptively, so the meta-held-out batch for edit k must be drawn after the edit is frozen and not reused: with unlimited generated tasks this is free. Reuse of the same batch across edits is the adaptive-overfitting channel of the verified-bits law and breaks the e-process (the guarantee needs the F-measurability of the choice of edit before the tasks).
4. Betting fraction λ_t may be set by a plug-in estimate of mean and variance of earlier scores (a predictable rule).

**Sizes [N]** (score model: Gaussian log-ratio with sd σ_d, clipped; constant bet λ = δ/σ²; 300 repetitions per row; `gain_bound_checks.py`):

| true cost ratio | sd of the paired log-ratio | α | median tasks to admit | 90th percentile |
|---|---|---|---|---|
| 0.7 | 1.0 | 0.05 | 43 | 104 |
| 0.7 | 1.0 | 3.0·10⁻⁴ (10th edit of α = 0.05) | 134 | 232 |
| 0.7 | 1.5 | 0.05 | 115 | 229 |
| 0.7 | 1.5 | 3.0·10⁻⁴ | 344 | 534 |
| 0.5 | 1.0 | 0.05 | 20 | 32 |
| 0.5 | 1.0 | 3.0·10⁻⁴ | 52 | 75 |

**Like-for-like comparison with a lower bound (math lane's M05, recomputed under this exact setup)** [N, `eprocess_sizing.py`, 400 repetitions per row]. The same clipped score (L = ln 4), bet λ = min(½, μ/σ²) from the clipped score's own mean μ and variance σ², null mean 0. "Both nulls" is the maximum of two independent crossing times (frozen and placebo comparisons with the same score law; perfectly correlated scores would give the one-null column). Bounds use KL = μ²/(2σ²) of the clipped score (a Gaussian small-shift approximation): a level-α test that has stopped by time n with probability ≥ b needs n ≥ d(b‖α)/KL, and any level-α sequential test needs E[τ] ≥ ln(1/α)/KL (Wald).

| ratio | sd | α | clipped μ, σ | e-process mean / median / 80th / 90th (one null) | both nulls median / 90th | bound at power 0.5 / 0.8 / 0.9 | Wald bound on the mean |
|---|---|---|---|---|---|---|---|
| 0.7 | 1.0 | 0.05 | 0.214, 0.603 | 57 / 43 / 78 / 111 | 65 / 128 | 13 / 30 / 38 | 48 |
| 0.7 | 1.0 | 3.0·10⁻⁴ | 0.214, 0.599 | 143 / 133 / 193 / 239 | 167 / 276 | 53 / 94 / 109 | 127 |
| 0.7 | 1.5 | 0.05 | 0.164, 0.729 | 129 / 100 / 177 / 251 | 138 / 328 | 33 / 76 / 94 | 119 |
| 0.7 | 1.5 | 3.0·10⁻⁴ | 0.165, 0.728 | 314 / 281 / 422 / 531 | 414 / 684 | 131 / 234 / 272 | 317 |
| 0.5 | 1.0 | 0.05 | 0.401, 0.561 | 21 / 20 / 27 / 32 | 23 / 36 | 3 / 7 / 9 | 12 |
| 0.5 | 1.0 | 3.0·10⁻⁴ | 0.402, 0.560 | 55 / 53 / 65 / 73 | 61 / 78 | 13 / 23 / 27 | 31 |

Reading. (i) The math lane's 30 tasks (and 94 at the 10th edit) is the fixed-horizon bound at **power 0.8**, which my table did not report; the like-for-like quantity for my medians is the power-0.5 bound (13 and 53) and for the 80th percentile the power-0.8 bound (30 and 94). (ii) The sequential e-process is within about 1.2× of the Wald lower bound on its **mean** stopping time (57 against 48; 143 against 127; the 314 against 317 row is inside the approximation of KL by μ²/2σ²), so the betting rule leaves little to gain; the larger gap to the fixed-horizon bounds at power 0.8 and 0.9 is the price of anytime validity (the e-process must cross 1/α, not reach power b at a fixed n). (iii) Requiring both nulls adds 15 to 30% to the median and up to 30% to the 90th percentile.

**What follows.** The generator must supply a few hundred fresh tasks per *tested edit* (not per run), and the dominant parameter is the sd of the paired log-ratio. That sd is measurable from the M3 curriculum before any edit is tested, and the sizing should be fixed from it. A shrinking effect is the reason to keep edits large: a 0.9 ratio at sd 1 needs about 10 times more tasks than 0.7.

## 8. Impossibility and limit results, domain-free

| # | Statement | Status | Consequence for the plan |
|---|---|---|---|
| L1 | No reference, no gap: max error ≥ β/2 over indistinguishable worlds (Thm 1) | [T] | R-none must be LLM-free to be the negative control (Prop 4) |
| L2 | Discovery needs ≥ ((1−δ)log₂M − 1)/h(β) labelled draws, and ≥ ln(1/δ)/β to see one (Thm 2) | [T] | Budget the label arms by gap mass, not by the number of runs |
| L3 | Adjudication of T-vs-R disagreement needs a reference of a different kind; related models are not independent (Thm 3b) | [T/G] | Do not count a third LLM as a third source |
| L4 | The number of unseen gap classes is not estimable; the unseen mass is (Prop 5) | [M] | "No gaps remain" is never claimable |
| L5 | Coverage c with space size m needs ≥ d(c‖m/N) bits (Thm 5) | [T] | Sizing H-M2-a; the bits of the sources are bounded |
| L6 | Savings from any knowledge are within a (1+ln N) factor of 2^𝓘 (Thm 7); zero if K ⊥ X (Thm 8) | [T, M] | No transfer without shared structure; the size of M3 follows from d |
| L7 | A mixture prior has no constant bound on rank cost; an interleave has factor 2 (Thm 9) | [T, N] | Use the interleave in M3 |
| L8 | Learning a structure of log₂|Θ| bits needs at least that many bits from tasks (Thm 10a) | [T] | Five real gaps are far too few |
| L9 | Rice: whether an edit is a conservative extension is undecidable in general; it is decided empirically, on the sample the gate sees, with the verified-bits law | [M] | Autonomy may grow no faster than the hidden reference and companion |
| L10 | An engine that can write to its own acceptance function can make any candidate "pass" (Goodhart) | [G] | Acceptance, the meta-gate and its seeds outside the write set (plan Section 9) |

## 9. Fable relay: candidate lemmas, not used

The Fable thread relayed (untrusted, unverified) a summary of Fable's v006 report: H8 retry-game recurrence under region ownership, H10 arbitration topology (forest condition for zero priority-list regret), H12 symmetry floor A_H, and H3, H4, H7. I have **not** read the proofs and use none of them above. Two are close enough to be worth checking when they arrive formally: (1) H8's bound (1−T^{−1/k})(1−(1−1/T)^T) ≤ v_T ≤ ln(1+T/(e−1))/k for repeated partial claims of a region, which bears on certified error when the space is adaptively built, and which I would check against the verified-bits law's (T ln 2 + ln(1/δ))/n; (2) H4 "acquisition bounded by (K+I)/log L", which looks like Thm 5's statement in another form and should be compared with it. Neither enters a claim of this note.

## 10. What this note does not claim

- It does not derive a *lower* bound on the search cost of a construction that uses a given source: Thm 5 bounds the *information* needed, not the compute.
- Thm 10(b) and the learning-curve table assume an observable archetype and an exact planted map; they size the problem, they do not predict M3's outcome on the generator the falsifier builds.
- Thm 11 treats the score as bounded and the batches as exchangeable given the edit; a drifting task distribution invalidates the e-process (use windowed batches and re-freeze).
- Section 5.2's recommendation changes how the proposer enters K; it is engineering's decision, and I have not touched #107.

## 11. Next, in order

1. The falsifier or engineering confirm or reject the Thm 9 counterexample against the actual proposer code (a ten-line check I can supply: instantiate p₀ with a second-ranked true candidate and a K prior lifting the others; expected position should jump from 2 to about n/2).
2. Convert Section 6 into the generator's acceptance list with the falsifier (parameters A, R, q, r_I gate, n per stage) once the PI rules on the plan.
3. Check Fable's H8/H4 formal statements against Thm 5 and the verified-bits law when the v006 proofs are taken in.
4. Open theory item for Q-FL-30: the converse of Thm 7 for *learned* K, a bound on 𝓘(X_t;K_n) by n and d (so far only the Shannon chain I ≤ H(θ) and the Rissanen regret), including the effect of discovering the archetypes (hidden features).

*Files:* `theory/foundations/pl_mixture_bound_check.py` and `theory/foundations/gain_bound_checks.py`; both run with `python3 -I <file> --self-test` and pass.
