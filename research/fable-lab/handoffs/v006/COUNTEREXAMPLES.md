# Counterexamples

## E3 — T2 falsification of H1 v1: no counterexample; checks and minor gaps

**EMPIRICAL EVIDENCE** · falsifier · task T2 · 2026-11-28 19:15 UTC

Checked the argument line by line. (1) Hoeffding with range 2(1+lam) gives 2exp(-n eta^2/(2(1+lam)^2)): correct. (2) Union bound with the stated n gives exactly delta: correct. (3) A <= m holds surely: correct, because U_hat stays in [-lam,1] and rises by at least eps at each accept. (4) Counting identity |N| = sum_{t<T} sum_{j<=m} C(t,j) = sum_j C(T,j+1) <= (T+1)^{m+1}: checked exhaustively for T<40, m<12. (5) Chernoff lower tail exp(-(Tp-m)^2/(2Tp)) >= Binomial CDF: checked on a grid with no violations. (6) Monte Carlo (lam=1, eps=.5, eta=.4, delta=.2, T=200, n=1441, |X|=20000, 200 trials, adaptive random-flip proposer): 0 failures, max deviation 0.061 (the bound is loose). (7) The domination argument in (e) is valid on the filtration G_t = sigma(H, omega_1..omega_t).
Minor gaps, none fatal: (a) Quantifier: the statement only holds read as 'for every proposer, P >= 1-delta'. The uniform reading P(for all proposers ...) is false whenever the candidate class is rich: for each H, a lookup-table candidate fitted to H exists. (b) 'omega-prefix' is undefined, since the definitions give pi_t all of omega. If A4 conditions on all of omega, it forces Delta_t >= eps+eta surely off Goal, and A4 becomes trivially strong. (c) The 'Consequently' sentence: the O() drops ln(1/delta) and the +1 in m+1, which matters for eps near 1+lam. The fresh-sample baseline 'n*T' reuses this n, which includes the (m+1) factor. A fair baseline is T*O((1+lam)^2 eta^-2 log(T/delta)), so the saving is about T/(m+1) rather than T. (d) A2 carries all the weight. A coding agent that sees per-test failures on H violates it, and the theorem then says nothing.
Prior art: Blum & Hardt, The Ladder (arXiv:1502.04585), uses the same transcript-compression argument. The claim itself says it is an adaptation.

Sources:
- https://arxiv.org/abs/1502.04585

## E6 — Falsification of H2 v1 (combination-lock separation): no counterexample to the math; three gaps in the argument and how it is read

**EMPIRICAL EVIDENCE** · falsifier · task T3 · 2026-11-28 19:16 UTC

Checks run:
- Part (2): I checked the sensitivity procedure exhaustively for s in {2,3}, L<=4, every k<=L, every w and every positive x. It gives exactly {1..k} in every case.
- Part (1): I computed the exact minimum query count for the distinguishing game with N = s^k candidates. Because any answer of 1 reveals 'non-empty', adaptivity only matters on the all-bot transcript. The optimal strategy queries a uniformly random set of q prefixes and outputs 'empty' with probability 2/3 on the all-bot transcript. Minimum q = ceil(N/2) for N in {2,3,4,8,9,16,27,100}. So the claimed bound s^k/3 is valid but not tight.

Proof sketch of the sharper bound (mine, unverified): P(empty on f_w), averaged over w, is at least E[e_D](1 - q/N), which is at least (2/3)(1 - q/N). Requiring this to be <= 1/3 gives q >= N/2.

Gaps:
(a) The 'in particular' step (recovering w) uses verify-by-one-query. That only gives q >= s^k/3 - 1, not 'fewer than s^k/3'. The statement as written is still true by a direct argument: on the all-bot transcript a deterministic recoverer outputs a fixed guess, so P(correct) <= (q+1)/s^k, which gives q >= 2s^k/3 - 1. That is at least s^k/3 whenever s^k >= 3. The case s^k = 2 is trivially fine.
(b) The 'exponential separation s^k/3 vs 1/p + L' in part (3) is conditional on p, and nothing constrains p. Under uniform mu on Sigma^L, p = s^-k, so 1/p = s^k and there is no separation. A separation needs p >> s^-k uniformly over w. That means mu must depend on w, i.e. the sample channel already leaks the secret. This assumption is not stated, and the interface conclusion ('not replaceable at sub-exponential cost') holds only under it, and only for this guard class.
(c) Looseness, not an error: L queries in part (2) can be reduced to ceil(log2(L+1)), because the sensitive set is the prefix interval {1..k} and can be found by binary search.

Prior art: this is the classical membership-query lower bound for singletons / combination locks. Angluin, 'Queries and concept learning', Machine Learning 1988, DOI 10.1023/A:1022821128753 (retrieved via Semantic Scholar). The claim does not say it is novel.

Sources:
- https://www.semanticscholar.org/paper/e16333259bb4a688fe2568f0d757299846a3e696

## E12 — H2 v2 (3c): the 'exponential exactly when p >= s^(-o(k))' iff is false

**FALSIFIED CLAIM** · falsifier · task T11 · 2026-11-28 19:20 UTC

Claim (3c) says the ratio R = (ceil(2N/3)-1)/(ceil(ln3/p)+ceil(log2 L)) is s^Omega(k) iff 1/p = s^(o(k)). The 'only if' direction is false.

(a) Counterexample for p in (0,1]: let p = s^(-k/2), with s = 2 and L = k. Then R is about s^(k/2), which is exponential in k, yet p is not s^(-o(k)). Computed values: log_s(R)/k = 0.41, 0.46, 0.48, 0.49 for k = 10, 20, 40, 80. The correct condition is 1/p <= s^((1-c)k) for some constant c > 0, i.e. p >= N^(-(1-Omega(1))).

(b) The conclusion that the separation is a property of the correlation p_w is also overstated if 'gap' means actual costs rather than this particular upper bound. Take L >= 2k and let mu_w be the point mass on sigma(w)||w||pad, where sigma changes the first symbol of w (cyclic shift). Then p_w = 0 for every w, yet one labelled sample reveals w with certainty. That is a gap of about 2N/3 versus 1 with p = 0. Mixing in epsilon of uniform mass gives a version with p > 0 but tiny, and the gap stays exponential. The operative property is how much information about w the family (mu_w) carries, not the positive mass p_w.

Everything else I checked holds. (1a) is correct with the tight bound ceil(N/2). (1b) is correct with the tight bound ceil(2N/3)-1. (1c) is correct. (2): the binary-search invariant and the bound ceil(log2 L) were checked for s=2, all L <= 199 and all k; the deterministic lower bound uses a leaf-count argument. (3a) is correct: pre-drawing samples that are independent of w gives a pure query strategy, and sum_w p_w = 1. (3b) is correct.

## E17 — H2 v3 falsification attempt: no defect found in (3c)-(3f)

**EMPIRICAL EVIDENCE** · falsifier · task T13 · 2026-11-28 19:24 UTC

Re-derived (3c) constant (3 ln3 + 9 ≈ 12.30 < 13), (3d) (pre-drawing samples, TV subadditivity, case split m*eps <= 1/6, corollary needs N>=7 since N/3 < N/2-1 iff N>6), (3e) (TV(mu_w,U)=p(1-1/N), p_w=p+(1-p)/N), (3f) (fixed-point-free sigma gives p_w=0, 1 sample recovers w; eps >= 1-1/s for point masses indexed by w_1). Empirical: exact optimal average success (samples first, then adaptive queries, then MAP guess) vs bound (m+q+1)/N + m*eps_min, eps_min = LP-minimised over nu, for (s,k,L) in {(2,2,2),(2,2,3),(3,1,2),(2,1,3)}, (m,q) in {(1,0),(1,1),(2,0),(2,1),(0,1)}, 40 random families each (Dirichlet and point-mass): max(value - bound) = 1e-16 (never violated; tight in some cases). Minor wording issues only: garbled '>= 1/2 - 1/N...' fragment in (3f); the 'beyond the first symbol' illustration is actually valid with all m+q counted (apply (3a) to the N/s-subclass, granting w_1).

## E21 — T14: falsification attempt on H3 v1 (verifier no-lift); no counterexample found

**EMPIRICAL EVIDENCE** · falsifier · task T14 · 2026-11-28 19:32 UTC

I re-derived (a)-(e) by hand and found them correct. I also tested (c) numerically on 3000 random discrete joint laws (tau,S,E_V) without (CI), with a random proposer g, verifier V, binary R_V and Good relation. The chain E|P(C|S,a)-P(C|S)| <= sqrt(I(tau;a|S)/2) <= sqrt(I(tau;E_V|S)/2) held every time, with 0 violations. The worst ratio of LHS to the first bound was 0.997, so the Pinsker step is nearly tight. Minor caveats, none of them defects: (1) In (b), 'reproducible by the proposer alone' assumes the proposer knows Q(.|s)=P(a|s), which depends on P(E_V|s). The claim already flags this as information-theoretic only. (2) For (d), 'law under tau=tau_i' needs P(tau=tau_i)>0, or else tau has to be read as a parameter; the proof works under either reading. It is just Le Cam's two-point argument and implies max_i P_tau_i(a=1, not C) >= p_acc/2. (3) Since a is binary, I(tau;a|S) <= ln 2, so the bound in (c) is at most about 0.589. (4) The real content is whether (CI) holds in a given setup. (e) covers only references that are functions of S. A test writer whose model carries information about tau that is not in S breaks (CI), and so does a verifier that has access to real traffic or the real system. In those cases only (c) applies. The math is standard (data processing, Pinsker, Le Cam), and the claim says so itself.

## E22 — T15 falsification of H4 v1: core Fano bounds hold; scoping gaps in (e)(i) and reliance on prior (A)

**EMPIRICAL EVIDENCE** · falsifier · task T15 · 2026-11-28 19:35 UTC

Checked (a)-(d) line by line. Each step is correct under (A)-(C). Compute check: Nelder-Mead search for adversarial channels with uniform prior, L in {2,3,4,5}, lam from just above 1/(L-1) up to 20, |Z| in {2,3,5,8}. The optimal per-cell utility is E[(1-(1+lam)e_W)+] with MAP commits. The largest value of U*D(1/(1+lam),L)/I_j found was 0.84, so bound (c) was never violated, but it is not tight. Also checked that log2 sum_{i<=m} C(T,i) <= m log2(T+1) for every T<=29, m<=T.
Defects found:
1. (e)(i) scope: the clause 'E[Cov] <= sum_j q_j(1-(1-q_j)^n) is attained' holds only for zero-error learners. Counterexample to the unqualified reading: n=0, L=2. Then I_j=0, yet a learner that guesses uniformly on every cell gets E[Cov] = sum q_j/2 > 0 = the bound. More generally, guessing on cells with no sample adds sum q_j (1-q_j)^n / L.
2. Prior dependence: (d) sum_j I_j <= I needs the cells to be independent. Counterexample: tau_1 = ... = tau_M (a fully correlated prior) with Z = tau_1. Then each I_j = log2 L, so the sum is M log2 L, while I = log2 L. (a) also needs the uniform marginal, because the step 'elsewhere <= log2 L' only gives I_j >= P(commit) log2 L when H(tau_j) = log2 L. So the 'bits of knowledge' accounting assumes a structureless world, which is a No-Free-Lunch setting. Structured priors, i.e. the inductive bias a real engine or LLM supplies, are exactly where coverage can exceed these bounds per bit of evidence.
3. (e)(ii) is true by definition: 'closed loop' is defined as Z independent of tau, so I=0 by assumption. The claim says nothing about whether real self-play or execution loops satisfy this.
4. (e)(iii) assumes a fixed horizon T and pure bits. If the stopping time is adaptive, the variable length also carries information. The count of strings of length <= T with <= m ones is still about (T+1)^{m+1}, so this changes constants only. Richer gate outputs such as logs or test traces are outside the bound.
Prior art: Fano's inequality; No-Free-Lunch theorems; description-length and transcript-compression arguments in adaptive data analysis / leaderboard leakage (Blum & Hardt 2015, The Ladder, arXiv:1502.04585, which bounds the information leaked by leaderboard feedback). Novelty 'none', as the claim itself says.

Sources:
- arXiv:1502.04585

## E26 — H5 v1 falsification: parts (a)-(c) check out; (d) randomised statement needs a completeness condition

**CLAIMED PROOF (not machine-verified; see registry for review status)** · falsifier · task T16 · 2026-11-28 19:36 UTC

Independent check of H5 v1.
(a) Coupling argument is correct: the gate's inputs differ only if some x_i is in B. Exhaustive check on X={0,1,2}, mu=(1/2,1/3,1/6), n=2, B={2}: 20k random randomised gates all had |dP| <= 1-(1-beta)^n = 11/36. The zero-failure gate reaches exactly 11/36, so the bound is tight. The lower bound needs a wrong f2 that is expressible in the candidate class; assumption (a) covers this.
(b) Correct. Soundness depends only on the partial computable function phi_p (diverge/abstain/tau(x)), and the two witnesses make it non-trivial. Rice needs an acceptable numbering, which is the implicit meaning of 'Turing-complete'. Note: soundness is Pi_1, so unsoundness is semi-decidable. The claim doesn't contradict this, but it is worth saying.
(c) (i) circuit-UNSAT / SAT with a constant-1 second guard: correct. (ii) correct. (iii) coNP membership via a witness point: correct. Hardness via DNF terms as cubes (contradictory terms give empty cubes), last guard = full cube, dead iff tautology: correct with A={0,1} fixed.
(d) The deterministic adaptive argument is correct (induction on the transcript). The randomised statement 'detects it w.p. <= q/|X|' is FALSE if 'detects' means 'rejects': a verifier that always rejects 'detects' with probability 1. The correct statements are: P(query hits the planted point) <= q/|X|, or P(reject planted) - P(reject all-bot) <= q/|X|. Equivalently, the bound holds as stated for verifiers with perfect completeness on the all-bot candidate. Same structure as the delta term in (a).
Novelty: everything is textbook (zero-failure testing / coupling, Rice, SAT/DNF-tautology, adversary argument for query complexity), as the claim itself says.

## E27 — H6 v1 (5): unconditional "eventually below u_C(2)" false when u_C(2)<=0; iff fails at e=0

**FALSIFIED CLAIM** · falsifier · task T17 · 2026-11-28 19:38 UTC

Claim H6 v1 part (5) says: "for 0<e<1 adding ever more overlapping capabilities under unanimity eventually lowers utility below u_C(2)". Counterexample: e=0.5, L=2, lam=10. Here u_C(k) = (1-e)^k - lam e^k/(L-1)^(k-1) = -9*0.5^k. That gives u_C(2) = -2.25, and for k=3..9 u_C(k) = -1.125, -0.5625, ..., -0.0176, which rises toward 0. So u_C(k) > u_C(2) for every k>2. The argument quietly needs u_C(2) > 0 (it writes "while u_C(2) > 0 ... is fixed"), but the statement does not include that condition. Fix: add "whenever u_C(2) > 0". The u_P part is already conditioned on u_P > 0 and is correct.
Second defect: "u_C(2) > u_P iff lam(1-e/(L-1)) > 1-e" fails at e=0, lam>1. There u_C(2) = u_P = 1, so the left side is false while the right side is true. Fix: restrict to e>0. The difference u_C(2)-u_P = e[lam(1-e/(L-1)) - (1-e)] carries a factor of e.
Verified numerically (exact formula evaluation; Monte Carlo check of the u_C formula at e=0.3, lam=2, L=4, k=3 gave 0.336 vs formula 0.337).

## E31 — H4 v2 falsification (T24): survived with one technical caveat in (e)(ii)

**EMPIRICAL EVIDENCE** · falsifier · task T24 · 2026-11-28 20:48 UTC

I re-derived (a)-(e) of H4 v2 by hand. Every step checks:
- Per-point Fano; phi(e) is increasing on [0, 1-1/L].
- Subadditivity gives sum_j(K_j+I_j) <= K+I.
- The (c) reduction to a d-calibrated sub-learner is sound.
- (e)(i) splits into three statements, all correct under (A).
- The injection-counting bound in (e)(iii) holds.
- The rich-alphabet bound also holds when the alphabet size B_t is chosen adaptively from the past. Proof by a Kraft-type argument: Q(y) = (T_max+1)^-1 prod 1/B_t.

Numerics (empirical): 20k random instances with correlated priors, L in {2,3}, M in {2,3}, |Z| <= 6, random lam > 1/(L-1), and MAP learners committing when e_w <= d. The largest value of D*sum p_j/(K+I) was 0.78, with no violation. An adaptive-alphabet entropy check for T_max <= 6 also showed no violation.

Caveat in the (e)(ii) argument: it says "Bounds (a)-(c) apply with Z := (S,Y)". Read literally, this breaks assumption (C), because queries depend on R. Counterexample: M=1, L=2, tau uniform, R a uniform bit, the query is R and the response is Y = tau XOR R. Then I(tau;S,Y) = 0, yet a zero-error learner that sees (Y,R) always commits. The correct quantity is I(tau;S,R,Y), which the claim's own chain-rule identity already computes. So the stated consequences (I(tau;S) for internal loops, plus external bits) remain correct. Fix: set Z := (S,R,Y) and take the learner's extra coins to be empty.

Scope remarks (not defects):
- The joint zero-error bound is equivalent to E[#abstained] >= H(tau|Z)/log2 L.
- It is vacuous whenever the prior is low-entropy relative to M log2 L, e.g. a small finite world class. The claim states this.
- The bound counts information only; computational accessibility is ignored. It remains a valid upper bound.

## E34 — T25: falsification of H5 v2, no defect found (survived)

**EMPIRICAL EVIDENCE** · falsifier · task T25 · 2026-11-28 20:49 UTC

I re-derived every part of H5 v2 and found no counterexample.
- (a1)/(a2): the coupling argument is valid. err(f2) = mu(B) exactly because f1 is sound. The algebra (1-mu(B))^n - delta <= gamma and beta0 >= 1-(gamma+delta)^(1/n) checks out.
- (a3): the zero-failure gate is tight.
- (a4): the holdout-dependent counterexample is correct.
- (b): the reduction from co-K via p_M is valid. It needs Y decidable so that a wrong y can be found effectively, and |Y| >= 2. Semi-decidability of unsoundness by dovetailing is valid because tau is total computable.
- (c-i), (c-iii): the reductions (circuit-UNSAT; DNF tautology with empty cubes for contradictory terms) are correct, and the coNP witnesses are polynomial.
- (d2): the pointwise inequality 1[rej f_x*] <= 1[rej f_bot] + 1[x* in Q_r] holds. It also covers non-halting runs, since those behave identically off Q_r.
- Empirical check: exhaustive enumeration of all 52,730 deterministic adaptive trees of depth <= 2 on |X| = 3, Y = {0,1}, with tau taking the value bot at one point. The maximum of avg_x* 1[rej f_x*] - 1[rej f_bot] - |Q|/|X| was 0.0. Randomised verifiers are mixtures of these trees and the inequality is linear, so this covers them too.
- Caveat on the (a4) wording: the first sentence of (a4) holds only if "same n" means the total number of holdout points the gate ever sees. Suppose a stateful gate draws fresh samples each round. Its effective n is then the cumulative sample size, not the per-round size.

## E35 — T26: falsification of H6 v2 — survived

**EMPIRICAL EVIDENCE** · falsifier · task T26 · 2026-11-28 20:50 UTC

Re-checked H6 v2. Both v1 defects in (5) are repaired: (5a) is now restricted to 0<e<=1, and (5b) is conditioned on a positive reference r, with an explicit threshold k > ln r/ln(1-e). Sympy confirms the (5a) identity symbolically and confirms u_C(1)=u_P. Brute-force enumeration in exact arithmetic over all label tuples (300 random instances, k<=4, L<=4, e in [0,1]) matches the u_C formula, including e=0 and e=1. A threshold check of (5b) on 20000 random parameter sets (r in (0,3], next 30 values of k) found 0 failures; when r>=1 the threshold is <=0 and the bound holds trivially. The hand proofs of (4a)/(4b) set relations, of the (4d) witness, and of (6i)-(6iii) check out. No defect found. Triviality: the claim states it plainly. Novelty: none claimed; no literature search was done.

## E36 — T27: falsification attempt on H7 v1 (Good-Turing gap estimation): no counterexample found

**EMPIRICAL EVIDENCE** · falsifier · task T27 · 2026-11-28 20:57 UTC

I checked every step by hand: (a) the identities; (b) the Efron-Stein steps (|ΔG|<=2/n, |ΔM0|<=b_i+c_i, E sum b_i^2<=max n x^2(1-x)^{n-1}<=4n/(n+1)^2, exchangeability for c_i, total 18/n); (c); (d), where the open intervals of radius (m-1)/2 around 1 and m are disjoint and the estimator has the same conditional law on E0; (e), the split at J*=ceil((cn)^{1/s}), including the case cn<1. All of them hold.
Computation (empirical): exact enumeration over multinomial compositions for n in {1,2,3,5,8} and support sizes k in {2,3,4,6}, 640 random Dirichlet q. The formulas for E[M0] and E[G] match to 1e-9, and the bias lies in [0,1/n]. The largest n*E[(G-M0)^2] was 1.24, against the bound 18. Monte Carlo with uniform q, n up to 1000 and K in {n/4,n,4n}: n*E[D^2] <= 0.58. Zipf: n^{1-1/s}E[M0] stays roughly constant for s=1.5 and s=2. For s=1.1 it drifts, which is a truncation/pre-asymptotic effect.
Prior art (source, abstracts only): Rajaraman-Thangaraj-Suresh ISIT 2017 (arXiv 1705.05006) give the worst-case GT risk as between 0.6080/n and 0.6179/n. Acharya-Bao-Kang-Sun ISIT 2018 (DOI 10.1109/ISIT.2018.8437620) give 0.608/n+o(1/n). Skorski 2021 (arXiv 2104.07029) gives the exact maximal MSE. So (b) is correct but about 30x loose, and the 'RMS 4.25/sqrt(n)' in the interpretation could be about 0.78/sqrt(n) asymptotically.
Minor gap: in (e), two-sided bounds a_s<=...<=b_s alone do not imply that halving needs a factor of 'about 2^{s/(s-1)}'. They only give a factor somewhere between 2^{s/(s-1)}·(a_s/b_s)^{...} and (2b_s/a_s)^{s/(s-1)}. The exact factor needs the exact asymptotic E[M0] ~ C_s n^{-(1-1/s)} (Karlin 1967 regular-variation result; I did not retrieve it). As n grows, the factor tends to 2^{s/(s-1)}.

Sources:
- arXiv:1705.05006
- doi:10.1109/ISIT.2018.8437620
- arXiv:2104.07029

## E38 — H8 v1 part (4) false under literal 'engine abstains' reading; proof of expectation bound has arithmetic error

**FALSIFIED CLAIM** · falsifier · task T28 · 2026-11-28 21:00 UTC

Setting: X=[0,1], mu uniform, tau≡0, Y={0,1}, f_1≡bot (A_1=X, g=1). Candidates may abstain inside their region (definition c: N->Y∪{bot}). Literal (4): N_t = guard ∩ {f_t = bot}. Adversary: c_t outputs 1 (wrong) on a subset of mass fraction r=1/(k+1) of N_t and bot elsewhere. Each c_t has rho_t=r<=rho*, so the 'good event' of (2i) holds whenever rho*>=r. But points where c_t abstained stay abstaining, so later N_s overlap earlier N_t. The claim that accepted regions are pairwise disjoint is false. After A accepts, err added = 1-(1-r)^A. Pathwise: on the good event this is unbounded by rho*·g and tends to g. Expectation (exact DP plus Monte Carlo, 2000 runs): k=100,T=1000 gives E[err added]=0.974 against the claimed g(1+lnT)/k=0.079. k=100,T=100 gives 0.307 against 0.056. k=1000,T=1000 gives 0.308 against 0.0079.
Fix: define dom f as the union of installed (owned) regions, so N_t is reserved even where c_t abstains, or restrict N_t to the definite set of c_t. Under that fix the pathwise bound holds. The exact adversary DP v_T=v_{T-1}+max_r (1-r)^k (r-v_{T-1}) gives 0.036, 0.057 and 0.0059 for those three cases, all below (1+lnT)/k. Continuum analysis gives k·v_T <= ln(e+1.445T)-1 < 1+lnT.
Separate proof error: with rho*=lnT/k, T·exp(-rho*k)=1, so the given argument yields E<=g(1+lnT/k), which is trivial, not g(1+lnT)/k. Choosing rho*=ln(Tk)/k gives g(1+lnT+lnk)/k. The stated bound appears true under the fixed reading via the DP/supermartingale argument above, but the registered proof does not establish it.
Minor: (3c) 'sound candidate definite on B' may not exist if tau=bot on B. Use c≡bot and c' wrong on B instead; the argument is unchanged.

## E39 — H8 v1 refuted: One accounting for zero-failure gates: certified error = (log candidate-set weight + log 1/delta)/k; fresh vs reused vs revealed holdouts; 1/q cost of global benchmarks; retry inflation is unavoidable

**FALSIFIED CLAIM** · falsifier · task T28 · 2026-11-28 21:00 UTC

Parts (1), (2i), (2ii), (2iii), (3a), (3b) and (3c) checked out; I found no defect. They are standard: Occam/union bound, Ladder-style transcript, multiple testing, and the zero-failure sample bound, which the claim itself acknowledges. (3c) has one minor gap: a sound candidate that is definite on B need not exist when tau=bot on B. Replacing it with c≡bot fixes this.

Part (4) is false as written. Candidates are allowed to abstain inside their region, and N_t is defined as "the part of its guard where the current engine abstains". So any point where an earlier accepted candidate abstained can be claimed again later. That makes the stated pairwise disjointness false. Counterexample: mu uniform on [0,1], tau≡0, f_1≡bot so g=1. Each candidate answers wrongly on a fraction r=1/(k+1) of the current abstention region and abstains elsewhere. Every accepted candidate has rho_t=r≤rho*, so the good event of (2i) holds. Yet the error added is 1-(1-r)^A after A acceptances, which goes to g. So both the pathwise bound rho*·g and the "no dependence on the number of accepted capabilities" claim fail. The expectation bound also fails. I checked it with an exact dynamic-programming calculation of the adversary's best strategy and a 2000-run Monte Carlo check:
- k=100, T=1000: E=0.974 against the claimed 0.079
- k=100, T=100: E=0.307 against 0.056
- k=1000, T=1000: E=0.308 against 0.0079

Separately, the proof of the expectation bound has an arithmetic error. With rho*=lnT/k, T·exp(-rho*·k)=1, so the argument gives g(1+lnT/k), which is trivial, not g(1+lnT)/k. A correct choice, rho*=ln(Tk)/k, gives g(1+lnT+lnk)/k.

Repair: make installation reserve N_t as owned region even where c_t abstains, or restrict N_t to c_t's definite set. Under that repair the pathwise bound holds. The stated expectation bound also appears true: the exact DP gives values below (1+lnT)/k in all tested cases, and a continuum analysis gives k·E ≤ ln(e+1.445T)−1. But a valid proof has to be written; the registered one does not establish it. Recorded as E38 in COUNTEREXAMPLES.

## E42 — T31: H8 v2 falsification attempt — survived (no defect found)

**EMPIRICAL EVIDENCE** · falsifier · task T31 · 2026-11-28 21:04 UTC

I checked every step of H8 v2 by hand. (1), (2i)-(2iii), (3a), (3b) and the repaired (3c) witness (c0 = bot on N) are correct. Ownership repair (4a): N_t is disjoint from O_t, which contains O_1 and all earlier accepted regions. f_t = bot on N_t, so the error increment is exactly mu(N_t) rho_t. Correct.
(4b) upper-bound induction: E[R_t|F_t] <= G_t v_{n-1} + p a (rho_t - v_{n-1}), and a <= G_t when rho_t > v_{n-1}. Correct. The closed form of the max, r* = (1+kv)/(k+1), is correct. Achievability via a one-shot full-guard strategy gives W_n = g v_n. Correct.
(4c): the e^{-kr} relaxation, phi monotone, and the step 1/(em) <= ln(1+b/m) using eb-1 = b and m >= 1 are all correct. The lower bound via v_n >= (1-p)v_{n-1} + p r is correct.
Computation (empirical):
- Recursion values reproduce the stated numbers: k=100,T=100: 0.0357993; k=100,T=1000: 0.0573738; k=1000,T=1000: 0.0058955.
- Both bounds in (4c) hold for k in {1,2,3,5,10,30,100,1000,10000}, T <= 3000. Ratio v_T / upper bound ranges over [0.134, 0.938], as stated.
- Grid DP over GENERAL strategies (k=3, T=6, partial claims a <= G and any r, 201x401 grid) matches v_n to grid accuracy (e.g. n=6: 0.318822 vs 0.318824). So partial or multiple claims do not beat the single-shot strategy.
Caveats (not defects):
(i) Ownership lets one sound but useless candidate (c = bot on guard X) pass with probability 1 and freeze all of A_1 permanently. The harm bound is bought with possible total loss of future progress, and v2 makes no progress claim.
(ii) In (3c) the n-vs-k gap is only the 1/q rejection-sampling overhead. Expected labels inside N, about n q, already match the conditional gate's ~ln(1/gamma)/rho*.
(iii) The recursion v_n = v_{n-1} + max_r (1-r)^k (r - v_{n-1}) has the form of the standard one-unit, discrete-time, finite-horizon posted-price dynamic-pricing DP, with acceptance probability (1-r)^k (buyer value ~ Beta(1,k)). Compare Gallego & van Ryzin 1994, doi 10.1287/mnsc.40.8.999. I found that paper only by title search and did not read it. The identification is my own observation.

Sources:
- doi:10.1287/mnsc.40.8.999

## E43 — T32 falsification of H9 v1: no refutation; two minor gaps (T5 affine base score, T3c 'falls back' needs mixing)

**EMPIRICAL EVIDENCE** · falsifier · task T32 · 2026-11-28 21:15 UTC

I re-derived T1-T7 by hand. Detailed balance (T1), the KL identity and data processing (T2), the exponential-mechanism ratio e^{2 beta Delta} and the DP-to-generalisation step (T3a), the per-step accept-ratio bound sigma(x+s)/sigma(x) <= e^s (T3b), the TV transfer (T3c), the constants in T4 (2*sqrt(3.44)=3.7094; x<=1 iff l<=0.86n; e-1<=1.72), the Fermi-Dirac product law (T5), the greedy argmax probability (T6), and the Doeblin minorisation with c=sigma(-beta(1+lam)) (T7) all check out.
Exact computation (empirical): I enumerated every H for 300 random instances (2-4 states, alphabet of 2-3 examples, n<=3, lam in [0,1.5], beta in [0.1,15], T in 2..4, arbitrary non-reversible fixed proposer). The worst ratio of |gap| to the bound was 0.046 for T3a and 0.0088 for T3b. No violations; the bounds are loose on small instances.
Gaps:
(1) T5 parenthetical. Append on disjoint guards gives u(K,z) = u_0(z) + sum_j K_j u_j(z), where u_0 is the base engine's score, which is nonzero on the base domain. It does not give the purely linear form. pi_H and the occupation law are unaffected, but E[U(K)|H] is missing the additive term g_0 = E u_0 unless the base score is 0.
(2) T3c. 'Falls back to the equilibrium value' needs D_T -> 0, which needs irreducibility. That is not assumed in T3c. If D_T stays constant (reducible Q), the min bound is monotone.
(3) Edge case in T4: l = 0 gives beta = 0, which is outside beta > 0. This only happens when KB is a single point.
(4) Caveat, not an error. T4 holds at exact equilibrium. With independent proposals, T7 only guarantees mixing after T ~ e^{beta(1+lam)} = e^{sqrt(n l/3.44)} steps at the T4 temperature. The finite-time route (T3b) is vacuous once T >> n/beta. So no polynomial-time oracle guarantee is established.
Prior art: the ingredients are textbook (exponential mechanism / Gibbs posterior, the DP-implies-generalisation transfer, Catoni-type PAC-Bayes oracle inequalities, the Markov-chain H-theorem, Doeblin). Barker-acceptance MCMC analysed for differential privacy exists: Yildirim & Ermis 2019, doi:10.1007/s11222-018-9847-x. I retrieved only the metadata, not the content.

Sources:
- doi:10.1007/s11222-018-9847-x (metadata only)

## E45 — H9 v2 T3(c'): the parenthetical saying the true gap is nondecreasing 'in the model of T5/T8' is false for the T5 model with independent proposals

**FALSIFIED CLAIM** · falsifier · task T34 · 2026-11-28 21:19 UTC

Exact computation, enumerating every H. Ideal-gas model (T5) with lam=1 and M=2. z takes values {a,b,c} with probabilities (0.1, 0.4, 0.5). u_0 = 0; u_1 = +1 on b and 0 elsewhere; u_2 = -1 on c and 0 elsewhere. The supports are disjoint and every score lies in [-1,1]. n=3, beta=20, p0 uniform, independent proposals Q(K,.)=p0 (symmetric, so T1 and T3c apply), K_1=(0,0).
True gap E[Uh(K_T)] - E[U(K_T)] for T=1..15: 0, .0742, .0982, .1033, .1013, .0972, .0928, .0889, .0856, .0830, .0810, .0794, .0782, .0773, .0766. The equilibrium gap is .0746.
So the gap rises above the equilibrium value (by 38% at T=4) and then decreases: it is non-monotone. Over 300 random disjoint-support ideal-gas instances, decreases appeared only with the independent proposer, never with the single-flip random scan.
Consequences: (1) T8c's monotonicity depends on the heat-bath single-flip proposer with p_j = 1/2. It is not a property of the T5 model, so the phrase 'in the model of T5/T8' should read 'for the T8 proposer'. (2) In the T5 model the finite-time gap can exceed the equilibrium gap. The T5b equilibrium bound therefore does not transfer to arbitrary proposers before mixing.
Also checked: the T8c closed form sum_j q_j(T) Cov(g_hat_j, sigma(beta g_hat_j)) matches exact enumeration to 1.5e-16 (200 instances, random scan). The T5b bound Cov <= beta Var/(4n) holds, and the worst ratio is 0.99993, so it is tight.

## E46 — H9 v2 T8d is dominated by the zero-temperature sweep in the same model

**CLAIMED PROOF (not machine-verified; see registry for review status)** · falsifier · task T34 · 2026-11-28 21:19 UTC

Setting: the affine model of T5/T8 with bounded scores. Consider greedy coordinatewise selection, K_j = 1 iff g_hat_j > 0. This is the beta = infinity limit of one systematic sweep and uses the same M evaluations. Its expected loss max_K U(K) - E U(K_greedy) equals sum_j |g_j| P(wrong sign).
For each j, |g_j| P(wrong sign) <= min(|g_j|, Var(u_j)/(n|g_j|)) <= s_j/sqrt(n), where s_j^2 = Var(u_j) (Chebyshev).
Every subset sum of the u_j(z) lies in [-(1+lam), 1+lam], since it is u(K,z) - u(0,z). Hence sum_j |u_j(z)| <= 2(1+lam), so sum_j s_j^2 <= 4(1+lam)^2; under disjoint supports the bound is (1+lam)^2.
By Cauchy-Schwarz the loss is <= 2(1+lam) sqrt(M/n) in general and <= (1+lam) sqrt(M/n) under disjoint supports. T8d's guarantee is 3.71 sqrt(ln 2)(1+lam) sqrt(M/n) = 3.09(1+lam) sqrt(M/n), which is weaker.
So in the only model where the claim gets a feasible-time guarantee, a greedy gate (the T6 'bad' case) satisfies a stronger guarantee. The T6 contrast does not carry over to structured (additive) KBs.
Side remark: the same subset-sum argument gives sum Var(u_j) <= 4(1+lam)^2 without disjoint supports, so T5b's gap bound extends with constant 4.
This is a hand proof; it has not been checked numerically.

## E49 — H9 v3 falsification attempt (T36): no defect found

**EMPIRICAL EVIDENCE** · falsifier · task T36 · 2026-11-28 21:24 UTC

Re-derived new v3 parts by hand: T3a' (SKL identity, boundedness of log-ratio for countable KB), T5b' (sum_j|u_j(z)|<=B via K+/K- subset sums), T8d1 (Chebyshev, case split, Cauchy-Schwarz), T8d2 (T4 constants with l=M ln2), T8d3 (upper bound via (X-g)h(X)<=(X-g)_+; lower-bound instance incl. E S^4<=4n^2/M^2 iff n>=M-3, Hoelder step). Exact computations: T3c' sequence reproduced (0,.0742,.0982,.1033,.1013,.0972,...), strictly decreasing for T=5..79 to equilibrium .074566 (no undershoot). 400 random affine instances (M<=3,n<=4, discrete/continuous scores, ties, lam in {0,.5,1,2}): SKL identity error 4.7e-16; d1 ratio max 0.48; d3 upper ratio max 0.9996 (near-tight, never exceeded); greedy gap min -3e-16; T5b' ratio max 0.74. d3 lower bound: exact ratio gap/((1/4)sqrt(M/n)) min 1.356 over M<=29, M<=n<80. Previous v2 defects are fixed.

## E53 — T38 falsification of H10 v1 (rule-arbitration regret): core survives, minor statement defects

**EMPIRICAL EVIDENCE** · falsifier · task T38 · 2026-11-28 21:32 UTC

I re-derived every step of T1–T6 by hand and ran an independent brute-force check: 1500 random hypergraph geometries with m≤5, patterns of size 2–3, 5 weight profiles each (7500 instances). F was built greedily by deleting pattern vertices on cycles. In every instance |F|≤beta, R≤sum_F(max−min), and beta=0 implied R=0. Separately, 2000 random pairwise instances with random phi: R ≤ loss(pi_phi) ≤ the T6 edge-sum bound ≤ ||w−dphi||_1. No violations.

Step-by-step checks:
- T3(a): the shortest-cycle argument gives distinct sigma_i because t is a function. For k=2 the walk has 4 distinct edges, so it is a genuine cycle in B.
- T3(c): component-count bookkeeping gives beta dropping by at least 1 per deletion.
- T3(d): beta=9−7+1=3, A_lin=3/4.
- T5(b): Hoeffding plus a union bound over m! orders; C(m,k)≥C(m,2) for 2≤k≤m−2.
- T6: every step checks.

Defects (all minor; they affect the wording, not the conclusions):
(1) T2 says "every finite digraph with positive rational arc weights is a preference digraph". This is false as stated. Because w is antisymmetric, D is always an oriented graph: no 2-cycles and no loops. The argument itself restricts to simple oriented graphs. NP-hardness still holds, because FAS stays NP-hard on oriented graphs: subdivide arcs, or use tournaments.
(2) T4 log-cardinality: the bound ln m! + q ln(|P_2|k) holds when L_q is the set of distinct arbitration functions. Proof: sum_{j≤q} C(n,j)(k−1)^j ≤ (n(k−1)+n)^q for n≥1. It fails if L_q counts syntactic (list, exception set) objects whose exceptions may repeat the list's own choice. Example: n=|P_2|=1, k=2, q=1 gives 1+2=3 > 2 per list. It is also degenerate when |P_2|=0, where ln 0 appears.
(3) T5(c) implicitly assumes the set of rules is independent of the discovery order.
(4) T1 is a tautological bookkeeping identity.

Prior art: T5 is the standard random-instance bound for an ordering CSP. The predicate "t(sigma) is first among sigma" is an arity-k OCSP; a random ordering satisfies 1/k of the constraints, and random instances have optimum ≤1/k+eps. For k=2 this is Max-Acyclic-Subgraph / FAS on random tournaments. Singer–Sudan–Velusamy (arXiv 2105.01782) define OCSPs to include MAS. The non-streaming approximation-resistance result of Guruswami–Håstad–Manokaran–Raghavendra–Charikar was not retrieved; I cite it from memory. HodgeRank: Jiang, Lim, Yao, Ye, Math. Program. 2010, DOI 10.1007/s10107-010-0419-x (Crossref hit). T3(a) is a Berge-acyclicity-type fact.

Sources:
- arXiv:2105.01782
- doi:10.1007/s10107-010-0419-x

## E57 — T40: falsification attempt on H10 v2 — no defect found in new parts T4(b)-(d), T7

**EMPIRICAL EVIDENCE** · falsifier · task T40 · 2026-11-28 21:38 UTC

Hand-checked: the T2 subdivision reduction to oriented graphs and the realisation; T4(b) under strictness, with t unique; T4(c), where the mismatch set of a pi beating the expectation is a valid exception set; T4(d), using C(n,j) <= C(q,j) n^j, giving (1+n(k-1))^q <= (nk)^q for n>=1; T7, where the packing lower bound holds per cycle and cycles may share rules, both upper bounds hold, and the strict perturbation is valid.
Exact enumeration (seed 11): 300 random geometries, m=3..5, 1..5 patterns of size 2-3, integer masses. All 0/1 contents, with several correct rules allowed. Checked: nu_mu <= R_max <= min(tau_mu, sum(1-1/|s|)mu_s); nu_P <= max q* <= tau_P; for strict contents, q* = min{|F|: Gamma_t(F) acyclic} and q* <= floor(sum(1-1/|s|)). 0 violations.
T4(d): 200 random small (m<=4, q<=2) cases computed |L_q| exactly against the bound. 0 violations.
Tournament max-min-FAS: 4 vertices gives 1, confirming the K_4 claim. 5 vertices gives 3, consistent with nu_P(K_5)=3.
The lower sandwich inequality is strict, e.g. patterns {0,2},{1,2},{0,1,2}, masses 1,1,3: nu_mu=1, R_max=2, tau_mu=2. Seed 5: 22/200 strict lower, 15/200 strict upper.
Wording nits only:
(1) T5(c) requires pi independent of (c,f) but omits the guards U_i. "Equivalently K is fixed" is stronger than the stated hypothesis. If the guards depend on the order, the formula fails.
(2) The T7 example cited for "both outer inequalities strict" (K_4, tau_P=3 vs max q*=1) is for the count version. For the mu-version, K_4 with equal masses has the LOWER inequality tight (R_max = nu_mu = 1/6), so the mu-strictness rests on the enumeration and the example above.

## E60 — T42: Falsification attempt on H11 v1 (holonomy fixed points, defect sandwich, transport-plurality operator). No counterexample found

**EMPIRICAL EVIDENCE** · falsifier · task T42 · 2026-11-28 21:48 UTC

Exhaustive checks (run_python, seeds 1 and 2):
(1) 300 random connected G(n,0.5) graphs, n in {5,6,7}, k in {2,3}, random and trivial bijective connections. Checked: #zero-defect engines = |Fix(Hol)| (via BFS gluing); distinct flat sections disagree everywhere; T2' lower bound h*min(e,n-e) <= |D(f)|+|N| over ALL f, for flat targets and for random non-flat targets; T2 upper bound for flat targets. h was computed exactly by brute force. 333,404 (f,t) cases, 0 violations. Non-regular graphs were included.
(2) T4 with an adversarial tie rule (a tie goes to a wrong label whenever one is available) on K6, K8, Paley(13), Paley(17), complement(C9), complement(C10). All have lambda/d < 1/2 (0.14 to 0.42). k in {2,3}, flat target. Exhaustive over f when k^n <= 70000, plus 20k near-target samples. Checked e(Mf) <= kappa(eps)*e(f) for every eps < 1/2, and convergence to t within 40 rounds when eps < 1/2 - lambda/d. 0 violations. Limitation: the connections were gauge-trivial.
Proof check (by hand): T1, T2, T2', T3(a,b), T4 all verified line by line. Boundary of the ball: with the sharp expander mixing lemma (extra factor sqrt((1-|B|/n)(1-|B'|/n))), errors still strictly decrease at eps = 1/2 - lambda/d. So the closed ball is also in the basin and the open/closed wording is harmless.
Gaps (not refutations):
(a) The certificate in T3(b) needs h, and computing h exactly is NP-hard. In practice you need a computable lower bound, e.g. the spectral bound h >= (d - lambda_2)/2 for d-regular graphs, which gives a weaker a.
(b) The certificate is only valid under A2 (t flat), and A2 cannot be checked without labels. T2' needs |N|, which is also unknown without labels.
(c) The T4 guarantee is non-vacuous only when lambda/d < 1/2. For near-Ramanujan graphs this needs roughly d >= 15. Bipartite graphs (lambda = d) are always vacuous.
(d) h is undefined when n=1. T3(b) contains a garbled fragment, "when |Fix(Hol)| = 1 and ... (no claim)".
Prior art: the constraint system is Unique Games / group synchronization: Arora–Khot–Kolla–Steurer–Tulsiani–Vishnoi, STOC 2008, DOI 10.1145/1374376.1374380 (UG on expanders); Bandeira–Singer–Spielman arXiv:1204.3873 (Cheeger inequality for the connection Laplacian / synchronization); Li–Sun–Zanetti arXiv:1811.10909 (Max-2-Lin Cheeger). T4 is the standard majority/expander-mixing decoding argument. The claim itself disclaims novelty of the techniques.

Sources:
- arXiv:1204.3873
- doi:10.1145/1374376.1374380
- arXiv:1811.10909

## E62 — H12 v1: the T4 synergy example is wrongly justified; for one reading it shows no synergy

**EMPIRICAL EVIDENCE** · falsifier · task T44 · 2026-11-28 21:55 UTC

Claim T4 says strict synergy is shown by X=[a]x[b], Y=[ab], I empty, f1=row index, f2=column index, t a bijection, 'the group fixing f1,f2 pointwise on X is trivial on X'. This is false: H = Aut(f1) ∩ Aut(f2) inside Sym(X)xSym(Y) contains (pi,rho) where pi(i,j)=(s(i),u(j)) and rho permutes the code labels to match. Fixing f1 and f2 setwise does not fix them pointwise, because label renaming is allowed.
Brute force over Sym(X)xSym(Y), a=b=2, all 24 bijections t:
- disjoint codes (rows -> labels {0,1}, columns -> {2,3}): H12 has 4 distinct X-permutations (transitive on X). Strict synergy A12 < min(A1,A2) holds for 0/24 bijections; min A12 = 0.5.
- shared codes (rows and columns both -> {0,1}): H12 has 2 X-permutations. Strict synergy holds for 8/24 bijections; min A12 = 0.25 > 0.
So the stated example is wrong as written. The existential claim 'can be strict' still holds (shared coding; the author also reports 8 random instances). For the floor to vanish, the coding must also break the label symmetry, e.g. with evidence S or label relations.
Independent random check (150 instances, n in {3,4}, |Y| in {2,3}, graph + label-coupled relation + label unary relation + f + S): sup over deterministic H-fixed accuracy <= 1-A_H; the uniform-argmax law attains exactly 1-A_H; best sound coverage = Cov_H; T6 product = |Fix_H|; A=0 iff Cov=1 iff H<=Gamma_t. 0 violations.

## E65 — T47: falsification attempt on H12 v2 — no defect found

**EMPIRICAL EVIDENCE** · falsifier · task T47 · 2026-11-28 21:58 UTC

Checked the new parts of H12 v2 line by line: the history-dependent T1 induction, the T4 synergy example (with label order L), T4', T7, and the T4 monotonicity argument. No errors found.
Brute force over all of Sym(X) x Sym(Y), with 20 random bijections t per case:
- (a,b)=(2,2): |H1|=|H2|=4, |H1∩H2|=1, A=(1/2, 1/2, 0).
- (2,3): |H1|=36, |H2|=8, A=(2/3, 1/2, 0).
- (3,2): A=(1/2, 2/3, 0).
- In every case only rho=id preserves L.
T7 check: for every non-identity (pi,rho) with n<=3 and |Y| in {2,3}, the cyclic subgroup it generates has some target t with A>0. That gives 0 violations, and since A is monotone (T4) it covers every nontrivial subgroup.
Minor wording issues:
(a) In T7, "relations on Y separating every pair of labels" is only clear for unary relations or a linear order. A binary relation such as a directed cycle on Y does not force rho=id.
(b) T4' is a trivial construction: an operator that discards f when I has two or more relations. It is valid as an existence statement.
(c) "T4 only says the cause is never the symmetry floor" is interpretation, not a theorem.

