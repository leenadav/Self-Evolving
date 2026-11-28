# Proofs

## E20 — P1: index of T9 proofs (H3-H6) and their application to protocol-detector guards

**CLAIMED PROOF (not machine-verified; see registry for review status)** · pi · task T9 · 2026-11-28 19:31 UTC

Full statements and arguments are in the hypothesis records H3 (verification independence), H4 (acquisition rate), H5 (verification limits), H6 (arbitration interference). All are complete arguments written by the PI and are unverified until falsifier tasks T14-T17 report.

Application notes (using T8/E16, which was a partial read):
- Dispatch guards listed in E16 are mostly cube guards (fixed bytes or byte sets at fixed offsets within <= 24 bytes), so pairwise overlap is the linear-time test of H5(c-ii). Guards with arithmetic relations (length ranges, DER length checks, digit runs + CRLF) are outside the pure cube fragment; they are still decidable (finite lookahead) but H5 says nothing about their cost. I did not compute the overlap graph.
- Dispatch Select is an ordered if-chain (priority, old-first = append when a new family is added at the end): H6(1) applies; a new family appended last cannot change any existing identified answer. Double validation (DNS/CoAP per E1) is consensus: H6(2) applies.
- One-byte guards (tls 0x16, mqtt 0x10, irc 0x3a, ...) have large unattested guard regions: by H6(6-iii) their drift exposure is the future mass of other traffic starting with that byte; the per-family structural validators (not read by T8) are what shrink G toward the attested region.
- H2's k maps to the fixed-byte count in E16 (k=1 ~85 blind queries ... k=8 ~6e18): extraction of deep guards by probing alone is infeasible, by reading the source it is immediate. This is why automatic knowledge extraction from an existing engine should be white-box (read guards) and black-box only for validation.
- H4 with L = 88 families: log2 L = 6.46 bits; at lam = 1, D(1/2, 88) = 6.459 - 1 - 0.5*log2(87) = 2.24 bits per committed cell (arithmetic by hand, not machine-checked).

Sources:
- H3
- H4
- H5
- H6
- E16
- E1

## E24 — P2: errata to H5 v1 and H6 v1 (corrected statements; NOT submitted to the falsifier — board refused revision before first review)

**CLAIMED PROOF (not machine-verified; see registry for review status)** · pi · task T18 · 2026-11-28 19:35 UTC

Status: H3-H6 v1 have no falsifier review at the time of writing. revise_hypothesis for H5 and H6 was rejected ('current version has not been reviewed yet'), so the corrections below exist only here. They are my own repairs, unverified. Read H5/H6 v1 together with this entry.

H6 errata.
(4a) replaces the first sentence of (4): if c is sound, then D cap {f = tau} is empty, g_N = mu(N) >= 0, and the gains are g_N (append), g_N + lam mu(D) (consensus), g_N + (1+lam) mu(D) (override); so U(f_O) >= U(f_C) >= U(f_A) >= U(f) for EVERY lam >= 0. The v1 parenthetical 'for lam >= 1 in the first inequality' is unnecessary. Proof: on D, v = tau != f; substitute in (1)-(3); mu(D) >= 0.
(5b) replaces the last sentence of (5): for 0 < e < 1, |u_C(k)| <= (1-e)^k + lam e^k/(L-1)^(k-1) -> 0. Hence IF u_P > 0 then u_C(k) < u_P for all large k, and IF u_C(2) > 0 then u_C(k) < u_C(2) for all large k. Nothing is claimed when the reference value is <= 0; the v1 wording was false there (e = 0.8, L = 2, lam = 3: u_P = -2.2, u_C(2) = -1.88, u_C(10) = -0.32). Monotonicity in k is not claimed.
(6i) clean statement: if f is sound for tau and tau'(x) = tau(x) for every x with f(x) != bot, then f is sound for tau'.
(6iii) clean statement: for every c = (G,v), A subset X and mu' there is tau' = tau on A with mu'{x in G: v(x) != tau'(x)} >= mu'(G \ A) (needs |Y| >= 2 and tau' unconstrained off A).

H5 errata.
(a1) For f1, f2 fixed independently of the holdout and differing only on measurable B: |P(accept f1) - P(accept f2)| <= 1 - (1-mu(B))^n <= n mu(B) for every black-box gate (inputs = evaluated tuples (x_i, f(x_i), f'(x_i), tau(x_i)) and private coins only).
(a2) If a gate accepts some sound f1 w.p. >= 1-delta and rejects w.p. >= 1-gamma every f' with err(f') >= beta0, then for every measurable B with mu(B) >= beta0: (1-mu(B))^n <= gamma + delta. The closed form beta0 >= 1 - (gamma+delta)^(1/n) needs a set of mass exactly beta0 (e.g. non-atomic mu). v1 left the 'corruptible set of mass beta0' and the 'candidate independent of the holdout' requirements in the assumptions only; they are load-bearing. Proof: f2 = f1 off B, wrong definite answer on B (exists since |Y| >= 2); err(f2) >= beta0; gamma >= P(acc f2) >= P(acc f1) - (1-(1-mu(B))^n) >= (1-mu(B))^n - delta.
(a3) zero-failure gate: P(accept) = (1-err(f'))^n; tight at delta = 0.
Scope note: (a) says nothing about adaptively chosen candidates (H1) or gates with source/query access.
(d2) precise form replacing 'detects it w.p. <= q/|X|': with f_bot the all-bot candidate, f_z = bot except a wrong definite answer at z, z uniform on X independent of the verifier's coins, any verifier with at most q membership queries has P(reject f_z) <= P(reject f_bot) + q/|X|. Proof: for fixed coins the run on f_z equals the run on f_bot unless z is among the <= q points queried on the f_bot run. ('Detects' was undefined in v1: a verifier that rejects everything rejects f_z with probability 1.)
(b) remark: computability of tau is not needed for Rice; Y finite and the language an acceptable numbering are.

H3, H4: my re-derivation found no defect; no errata. Remaining caveats (already in the statements): H3 'simulable' is information-theoretic, and a (CI) verifier can still add computational value (running checks the proposer could have run); H4 is average-case over an independent uniform prior on cell labels, and with a non-uniform prior log2 L becomes H(tau_j) and a learner may commit on the prior alone.

H4 algorithmic form (precise, trivial): let A be a fixed total computable evolver, K' = A(K, Z), and s = the finite table of answers of [[K']] on the gap cells of K, where s is computable from K' by a fixed program (this needs guards/cells for which that table is computable — true for finite cell partitions with decidable guards). Then K(s | K, Z) <= K(A) + O(1) (prefix complexity). Defining I(Z : s | K) := K(s | K) - K(s | K, Z), this reads K(s | K) <= I(Z : s | K) + K(A) + O(1): the description length of acquired knowledge not already in K is at most the conditional algorithmic information the evidence carries about it plus the evolver's own program length. Closed loop (Z empty or computable from K): K(s | K) <= K(A) + O(1). Proof: s is the output of a fixed program given (K, Z) and a description of A. This is immediate from the definition and is NOT a theorem about usefulness: K(s|K) small does not mean s is cheap to compute, so a closed-loop evolver can still make implicit knowledge explicit (compilation, search, proof), which is real engineering value but not new information about tau. The link to the Levin-type conservation inequality (I(A(x):y) <= I(x:y) + K(A) + O(1)) cited in E19 via arXiv:1911.05447 was not re-read in this task; the statement above does not depend on it.

## E40 — P-H8v2: owned-region append; exact value g*v_T of the retry game against a k-sample zero-failure gate; v_T <= ln(1+T/(e-1))/k

**CLAIMED PROOF (not machine-verified; see registry for review status)** · pi · task T30 · 2026-11-28 21:03 UTC

Status: my proof, submitted as H8 v2, not yet reviewed. Replaces the refuted part (4) of H8 v1 (see E38/E39).

Setting. Engine state (f_t, O_t), O_t = owned region, O_1 = {f_1 != bot}, A_1 = X \ O_1, g = mu(A_1). Candidate c_t with declared guard G(c_t); N_t = G(c_t) \ O_t. Gate: k fresh i.i.d. samples from mu(.|N_t), accept iff zero wrong definite answers. On accept: f := c_t on N_t and O := O u N_t (whole N_t reserved, even where c_t abstains). D_T = err(f_{T+1}) - err(f_1).

(4a) Pathwise: accepted N_t are pairwise disjoint subsets of A_1, D_T = sum_{accepted} mu(N_t) rho_t <= rho* g on the event that all accepted rho_t <= rho*.

(4b) Exact value. v_0 = 0, v_n = v_{n-1} + max_r (1-r)^k (r - v_{n-1}) = v_{n-1} + kappa_k (1-v_{n-1})^{k+1}, kappa_k = k^k/(k+1)^{k+1} (maximiser r* = (1+k v_{n-1})/(k+1)). Equivalently z_n = 1-v_n: z_n = z_{n-1} - kappa_k z_{n-1}^{k+1}. For every adaptive proposer E[D_T] <= g v_T (backward induction on E[R_t|F_t] <= G_t v_{T-t+1}, G_t = unowned mass of A_1; the step is E <= G_t v_{n-1} + p a (rho_t - v_{n-1}) with a <= G_t). Equality is attained when mu|A_1 is non-atomic, |Y| >= 2 and the proposer knows tau: always claim all of A_1, wrong on a fraction r*_n, abstain elsewhere.

(4c) (1 - T^{-1/k})(1 - (1-1/T)^T) <= v_T <= ln(1 + T/(e-1))/k <= (1+ln T)/k. Upper: u_n = k v_n <= phi(u_{n-1}), phi(u) = u + e^{-u-1} increasing; induction u_n <= ln(1+bn), b = 1/(e-1), using ln(1+x) >= x/(1+x) and e b - 1 = b. Lower: constant-rate strategy r = 1 - T^{-1/k}.

(4d) Without ownership (re-claimable abstentions) the bound is false (reviewer's counterexample: D = 1-(1-r)^A).

Design consequence for an evolution engine: an accepted capability must OWN its tested region; abstentions inside an accepted region may only be filled by a later candidate if that sub-region is re-tested as a new region AND the accounting charges it (otherwise error compounds geometrically through repeated low-rho installations on the shrinking residual). Under ownership, total installed error over T adversarial retries is at most g ln(1+0.582 T)/k in expectation: logarithmic in retries, linear in the abstention mass, independent of the number of accepted capabilities.

Also fixed: (3c) witness is now c0 = bot (sound) against c' = wrong on B, bot elsewhere, so no assumption that tau is definite on B.

Empirical checks (not proof): recursion vs bounds on k in {1..10000}, T <= 3000, all hold; ratio v_T/upper in [0.13, 0.94]; k=100,T=100: 0.03580; k=100,T=1000: 0.05737; k=1000,T=1000: 0.005896 (agree with the reviewer's independent DP); Monte Carlo of the optimal strategy k=100,T=100, 2e5 runs: 0.035805 vs 0.035799.
Novelty: not searched; elementary finite-horizon DP; no novelty claimed.

## E50 — H10 arbitration topology: priority-list regret is carried by cycles of the rule–atom incidence graph (my proofs; falsifier review T38 pending)

**CLAIMED PROOF (not machine-verified; see registry for review status)** · pi · task T37 · 2026-11-28 21:31 UTC

Status: hand proofs by the PI, checked only by brute-force computation on small cases. Unverified until T38 reports.

Objects. Rule base K = ((U_i, f_i))_{i<=m} on (X, mu), target c. Firing pattern sigma(x) = {i : x in U_i}; atoms E_sigma; P = realised patterns, P_2 = those of size >= 2; a_i(sigma) = mu{x in E_sigma : f_i(x) = c(x)}. Pattern arbitration s(sigma) in sigma; Acc(s) = sum_sigma a_{s(sigma)}(sigma). A_all = sum_sigma max_i a_i(sigma); A_lin = best priority list (append and override are two particular lists). Priority regret R = A_all - A_lin. Incidence graph B = bipartite graph rules–P_2; beta = its cyclomatic number.

Results.
T1. 1 - A_lin = mu(E_empty) + W + Amb + R exactly: uncovered mass, covered-but-all-firing-rules-wrong, pattern-unresolvable ambiguity, order obstruction. Each term calls for a different evolution operator: add a rule, repair a rule, refine guards, restructure arbitration.
T2 (pairwise overlaps only). R = minimum-weight feedback arc set of the preference digraph (arc i->j with weight a_i - a_j on atom {i,j}). Finding the best priority list is therefore NP-hard.
T3. R = 0 for every target and every rule content on a fixed overlap geometry iff B is a forest. If deleting atoms F makes B a forest, R <= sum_{F} (max_i a_i - min_i a_i) <= mu(∪F). Some such F has |F| <= beta. Nerve homology is the wrong invariant: atoms {12},{23},{13},{123} have a contractible nerve but R = 1/4 of the overlap mass; beta(B) = 3. In the pairwise case beta = b_1(nerve graph), so the sheaf-style guess is right only there.
T4. A priority list plus at most beta exception entries (equivalently, at most beta synthesized rules that restrict an existing rule to one atom, placed at top priority) attains A_all. Log-size of this class <= ln m! + beta ln(|P_2| k) against sum_sigma ln|sigma| for free pattern arbitration; by the H8 accounting this is the holdout cost of certifying it.
T5. A_lin >= sum_sigma mean_{i in sigma} a_i(sigma) (uniformly random order). For every k >= 2, eps > 0 there is a rule base where every input has exactly k firing rules, exactly one correct, pattern arbitration is perfect, and every priority list has accuracy <= 1/k + eps (random top-choice profile on all k-subsets of [m], Hoeffding plus a union bound over m! orders). So chronological priority under random discovery order equals random arbitration in expectation and is worst-case optimal among lists.
T6 (pairwise). For any potential phi, the list sorted by phi has regret <= ||w - d phi||_1. So R <= l1 quotient norm of [w] in H^1(G) <= ||h||_1, h the cyclic (HodgeRank) component. R >= any fractional packing of directed cycles of D.

Key proof step (T3/T4): arcs t(sigma) -> j, j in sigma, form an acyclic digraph when B is a forest, because a shortest directed cycle u_1..u_k uses distinct atoms sigma_i (distinct top elements) and gives a cycle u_1, sigma_1, ..., u_k, sigma_k in B.

What H1-H9 could not state: H6 gave interference identities for three fixed arbitration rules; it had no comparison class, no invariant of the overlap geometry and no statement on when reordering alone can or cannot remove negative transfer.

Compared with a conventional coding agent: an agent reorders rules by trial. T2 says the optimum is NP-hard in general, T3 says when any topological sort is optimal, T4 says how many targeted exceptions suffice, T1 says which kind of edit a given error mass needs.

Novelty: modest. T2 and T6 transfer linear-ordering and HodgeRank results. T3-T5 were not found in a shallow search but sit close to Berge-acyclic hypergraphs and rationalizable choice; no deep prior-art search was done.

Sources:
- arXiv:0811.1067 (Jiang, Lim, Yao, Ye, Statistical ranking and combinatorial Hodge theory; abstract only)
- doi:10.1109/focs.2008.51 (Guruswami, Manokaran, Raghavendra; title via Crossref only, not read)
- doi:10.1613/jair.587 (Cohen, Schapire, Singer, Learning to Order Things; title via Crossref only, not read)

## E54 — H10 v2: repairs after review T38, plus exact exception count and packing–covering sandwich for worst-case priority regret (review T40 pending)

**CLAIMED PROOF (not machine-verified; see registry for review status)** · pi · task T39 · 2026-11-28 21:36 UTC

Status: my hand proofs; v2 is queued for the falsifier (T40) and is unverified until it reports. Supersedes E50 where they differ.

Caveat on the review: the tool output of the T38 review was cut off after item 3 began ('T5(c) si...'). The task summary says four statements needed rewording. I could read items 1 and 2 in full, item 3 only by its target (T5(c)), and item 4 not at all. I therefore re-audited every sentence of v1; the fourth fix may not match what the reviewer meant.

Repairs.
1. T2: the preference digraph D is always an oriented graph (w_ij = -w_ji). Realisation statement narrowed to oriented graphs. NP-hardness kept, now with the reduction written out: delete loops, subdivide every arc once; the result is oriented and has the same minimum feedback-arc-set weight. Karp's hardness for general digraphs is cited from memory, not retrieved.
2. T4(d): L_q is the set of DISTINCT arbitration functions within q pattern-changes of some list. |L_q| <= m! * sum_{j<=q} C(n,j)(k-1)^j <= m!(nk)^q for n = |P_2| >= 1; |L_q| = 1 for n = 0. Step used: C(n,j) <= C(q,j) n^j for j <= q, so the sum is <= (1+n(k-1))^q <= (nk)^q.
3. T5(c): now an explicit conditional. If the order is uniform AND independent of the content, expected accuracy = sum_sigma (1/|sigma|) sum_i a_i(sigma) = accuracy of pointwise-uniform random arbitration. Nothing is claimed for quality-dependent (gated, curated) insertion orders.
4. (my own audit) T4(a): the 'K+ with restriction rules' form needs the guard E_sigma, a Boolean combination of original guards; this is an expressiveness requirement on a concrete engine. 'Equivalently' removed.

New results in v2.
T4(b). For strict content (unique best rule t(sigma) on each overlap atom): a list with exception set F attains A_all iff the digraph Gamma_t(F) (arcs t(sigma) -> j, sigma in P_2 \ F, j in sigma \ {t(sigma)}) is acyclic. So the exact number of exceptions is q* = min{|F| : Gamma_t(F) acyclic}.
T4(c). q* <= floor(sum_{sigma in P_2}(1 - 1/|sigma|)) (random-order averaging); pairwise: q* <= |P_2|/2. beta is NOT the exact exception count: K_4 has beta = 3 and max q* = 1.
T7. For a fixed overlap geometry with atom masses mu_sigma, the worst-case regret over all rule contents and targets satisfies
  nu_mu(B) <= R_max <= min{ tau_mu(B), sum_{sigma in P_2}(1 - 1/|sigma|) mu_sigma },
where nu_mu = max over families of pattern-disjoint cycles of B of sum of (min mass on each cycle), tau_mu = min mass of a set of pattern vertices whose deletion makes B a forest. Counting version: nu_P <= max q* <= tau_P <= beta. T3(a) (forest iff zero worst-case regret) is the case nu = tau = 0.
Proof of the lower bound: on each cycle u_1, sigma_1, ..., u_k, sigma_k make u_i the only correct rule on E_{sigma_i}; all other atoms neutral. Any order loses at least one sigma_i per cycle; cycles share no patterns, so the losses add.

Not claimed: equality on either side of the sandwich (both are strict in some enumerated geometries); any Omega(beta/log beta) lower bound; novelty beyond 'not found stated for rule bases in shallow searches' — the sandwich is an instance of cycle-packing vs feedback-set duality and T4(b),(c) are close to feedback-arc-set folklore.

