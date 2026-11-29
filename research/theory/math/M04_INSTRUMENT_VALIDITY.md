# M04. Could the test have detected an effect? A pre-run criterion for knowledge-versus-cold-start comparisons (Q-FL-41; sharpens Q-FL-12, Q-FL-33)

Mathematical research lane (Opus), 2026-11-29. Status: proposal for the protocol falsifier, the baselines owner and the PI. It changes no gate, criterion or permission. Labels as in `README.md`. Builds on M01.

## 0. Answer first

1. **Identical by construction is decidable from the manifest.** If both arms' proposers are frozen, seeded functions of (bundle, context), evaluate them on the registered contexts before the run, with no gate query and no hidden data. If they produce the same ordering on every registered task, the arms are identical and the test has zero power (criterion IC-1). A sufficient cheap check is that the bundle the K-arm reads is constant across the placebo set (IC-2), as it was in D-079T. [P]
2. **A positive control needs no extra gate queries.** Once a fix is accepted on task t, its rank and code length under *any* frozen proposer can be computed offline. Gate queries are spent only on the arm actually run. The headroom of the instrument is then measured directly: the cold proposer's code length for the accepted fix, minus the floor H(Y | X, Θ) ≥ 0 (M01 Theorem 1). [P, under one correct class per task]
3. **The minimum task count is a paired-test calculation in bits.** With per-task differences in log-rank or code length having mean μ and standard deviation σ (bits), a one-sided paired test at α = 0.05 with power 0.8 needs n ≈ (2.49·σ/μ)². That is 14 tasks for μ = 2, σ = 3 and 25 for μ = 1, σ = 2. **Cycles are not the unit; tasks are.** Two or three cycles of one task each cannot reach power for any plausible effect. [K: the known-σ normal approximation; with a t-test the n = 14 case becomes about 16. The σ values are G until a pilot measures them]
4. **What must be held constant:** the proposer model and its prompts, the edit language Δ, the budget, the gate, the task set and its order, and the seeds. If any of these differs between arms, the comparison measures that difference as well as K. [G, standard]

## 1. Criteria a pre-registration must pass

Each comparison of an accumulated-knowledge arm K against a cold arm 0 registers, before any gate query: the frozen proposers π_K and π_0, as code hashes with seeds; the bundle b_K the K-arm reads; the registered task set {x_1, …, x_n}; and the statistic. Then:

**IC-1 (not identical by construction).** For each registered task, compute the orderings π_K(b_K, x_t) and π_0(x_t) over the constructed space Δ_t. If they coincide on every task, the arms are identical and **the test is void**. This holds for enumeration. In sampling mode, or for S2, the *distributions* must coincide, not only the orderings. The check needs the bundle frozen before the run; a bundle that grows during the run can be checked only at each task, from what it holds then. It must be declared "no power, by construction" before it runs, never reported as REFUTED. *Why this is sound:* with the same ordering and the same gate, every outcome is the same random variable in both arms [P]. *Cost:* n evaluations of each frozen proposer, no gate queries, no hidden data.

**IC-2 (sufficient and cheaper).** If the K-arm reads the bundle only through features ψ(b_K), and ψ is constant over b_K and the placebo bundles, then the K-arm is identical to its placebo arm [P, M01 Corollary 6]. It is identical to the cold arm only if, in addition, π_K(ψ_const, ·) = π_0. D-079T is the IC-2 case: zero exported features, so every bundle was empty.

**IC-3 (headroom floor).** On a pilot set of tasks drawn from the same generator, but not the registered tasks, measure the cold proposer's code length ℓ_0 for each accepted fix. The ceiling for any saving is ℓ_0 − H(Y | X, Θ) + log₂ L_N (M01 Theorem 1, Lemma 1), and H(Y | X, Θ) ≥ 0. Hence **if the mean ℓ_0 on the pilot is below the registered minimum effect μ_min (for S2), or if the mean cold log-rank log₂ G_0 is below μ_min (for S1, since S1_t ≤ log₂ G_0 pointwise), the test cannot detect μ_min at any sample size**, and must be redesigned (larger spaces, harder tasks, or another metric) [P]. This is the general form of the "headroom pilot" of CYCLE2_K_BUNDLE_AND_HEADROOM §2. It is now stated in bits, so it applies to any engine.

**IC-4 (power).** With the pilot's standard deviation σ̂ of the paired difference S_t (bits), register n ≥ ((z_{1−α} + z_{1−β})·σ̂/μ_min)². Because S_t is bounded (for S2 under a per-task mixture with weight 1 − λ on q₀: −log₂ 1/(1 − λ) ≤ S2_t ≤ log₂ 1/q₀(y_t), at most log₂ N_t for a uniform q₀; for S1, |S1_t| ≤ log₂ N_t), a distribution-free alternative is the Hoeffding size for a threshold test at μ_min/2: n ≥ 2·R²·ln(1/min(α, β))/μ_min², with R the width of the range of S_t. It is very conservative: 863 tasks for R = 24 bits, μ_min = 2 bits, α = 0.05. **The distribution-free size is useless in practice, so a pilot estimate of σ is required.** [P for both formulas]

**IC-5 (positive control).** Run the analysis once, before the real run, on a synthetic K-arm with a known effect. Example: an "oracle-hint" proposer that moves the true fix to rank ⌈G_0(y_t)/2^{μ_min}⌉ on pilot tasks (an S1 effect of about μ_min), or sets q_K(y_t) = min(1, q_0(y_t)·2^{μ_min}) and renormalises the rest (an S2 effect of up to μ_min). The analysis must detect it at the registered n. If it does not, the instrument is invalid whatever the real result. [G; this is how the transfer track's positive control worked, now made task-generic]

## 2. Statistics

All are computed from accepted fixes and frozen proposers. None uses the hidden set beyond the accept bits already spent.

- **S1 (rank bits).** S1_t = log₂ G_0(y_t | x_t) − log₂ G_K(y_t | x_t). Operational, and needs only orderings. It identifies the code-length saving to within ±log₂ L_N per task (M01 section 4).
- **S2 (code-length bits).** S2_t = ℓ_0(y_t | x_t) − ℓ_K(y_t | x_t). Needs the proposers to expose probabilities. It is the unit in which M01's identities are exact: E S2_t = I(Y_t ; D_{t−1} | X_t) + D(P̄ ‖ q₀ | X_t) − D(P_t ‖ q_K,t | X_t) in general, where P_t = P(· | X_t, D_{t−1}) is the Bayes predictive. The first divergence is the cold start's miscalibration, the second the K-arm's distance from Bayes. Only the mutual-information term is transfer.
- **Counterfactual evaluation.** Both S1 and S2 can be computed for the arm that was *not* run on task t, once y_t is known, by evaluating its frozen proposer on x_t. **One gate run per task then gives a paired comparison.** Under assumption A1 (one correct class) this is exact. With several correct classes, the counterfactual rank of the arm not run needs the whole success set, which costs gate queries. In that case run both arms.
- **Anytime-valid version.** For sequential monitoring over tasks, the paired differences are bounded, so a betting e-process for "mean S ≤ 0" (Waudby-Smith and Ramdas 2023) [K] gives a test valid at any stopping time. The plan's L1 e-process can be reused with tasks as units.

**Relation to the theorist's Thm 11.** The theorist's meta-gate (a paired, bounded-score betting e-process, fresh tasks per edit, two nulls) is the anytime-valid test for M4. IC-1 to IC-5 are the pre-run conditions under which that test, or a fixed-n paired test, can have power at all. They do not replace it.

## 3. What must be held constant [G]

| Held constant | If it varies |
|---|---|
| Proposer model, version and prompts (the same weights, the same temperature, frozen) | Measures model differences. A coding-agent "memory" arm must use the same model as its no-memory control. |
| Edit language Δ, or the constructor | A larger Δ in one arm changes the units (M01 section 6). Report against a cold arm with the same library. |
| Budget (tokens, wall time, submissions) | A larger budget wins without K |
| Gate, anchor, hidden companion policy | Not a comparison of proposers |
| Task set, order, seeds | Order effects confound K (M01 assumption A2) |
| Defaults | A hand-improved default in the K-arm is supplied knowledge (M01 Corollary 5). Run a *prior-predictive* or *placebo-K* arm to separate miscalibration from transfer. |

## 4. Refutations

- IC-1 or IC-2 reports "identical", yet the arms' outcomes differ beyond seed noise: the proposers were not what the manifest says (an audit failure).
- IC-5 detects the planted effect at the registered n, but the real-run analysis differs from the one validated (a deviation to be logged).
- A measured mean S2 above the IC-3 ceiling: a leak or a computation error, because it is impossible under M01.

## References (recalled, not re-read in this session)

Waudby-Smith, I. and Ramdas, A. (2023). Estimating means of bounded random variables by betting. JRSS B. · Standard paired-test sample-size formula and Hoeffding's inequality.
