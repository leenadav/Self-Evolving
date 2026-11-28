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

