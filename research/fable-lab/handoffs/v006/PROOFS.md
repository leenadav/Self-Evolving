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

## E58 — H11 metamorphic connections: holonomy, label-free isoperimetric error certificate, zero-label transport-plurality evolution (my proofs; falsifier review pending)

**CLAIMED PROOF (not machine-verified; see registry for review status)** · pi · task T41 · 2026-11-28 21:45 UTC

Status: hand proofs by the PI, small-case numerical checks only, falsifier review pending. Unverified until it reports.

Formalism. Inputs X (n points), labels Y. Metamorphic knowledge is a connection K = (Gamma, c): a connected graph on X whose edges are input transformations, each carrying a bijection of Y ('x has label y => x' has label c(y)'). An engine is a section f: X -> Y; it is flat if it satisfies every relation. Defect D(f) = violated edges, computable without labels. Hol(x_0) = group of closed-walk transports.

T1. Flat sections <-> Fix(Hol(x_0)); distinct flat sections disagree everywhere. Empty Fix(Hol) = relations do not glue: every engine has positive defect.
T2. If the target t is flat: h*min(e, n-e) <= |D(f)| <= sum of degrees over Err(f), h = edge expansion, e = number of errors. Left side tight when |Fix(Hol)| >= 2. With imperfect relations (t violates edge set N): h*min(e, n-e) <= |D(f)| + |N|.
T3. Labels cannot be dispensed with when |Fix(Hol)| >= 2 (a flat f has err 0 or 1, undecidable label-free), but ln(1/delta)/(2(1/2-a)^2) labels suffice to certify err <= a = |D|/(hn), independent of a. With |Fix(Hol)| = 1, t is computable from K with zero labels.
T4. Transport-plurality operator M (each input adopts the plurality of its neighbours' transported labels), d-regular, lambda = second absolute eigenvalue: err(Mf) <= (lambda/(d(1/2-eps)))^2 * eps. From err < 1/2 - lambda/d, M^r f = t after O(log n) rounds, no labels. Every flat section is an attractor with a Hamming-ball basin of radius (1/2 - lambda/d)n.
Proofs: T1 standard transport argument; T2: an edge joining a correct and a wrong point is violated because c is a bijection, so the edge boundary of Err lies in D; T4: a point wrong after M has >= d/2 wrong neighbours, then expander mixing lemma. Full text is in hypothesis H11.

What this adds relative to H1-H10 (my reading):
- H5/H8 say a label-only gate needs about ln(1/delta)/eps labels to certify error eps. T2+T3 certify error eps with O(log 1/delta) labels plus unlabelled relation checks. The labels are replaced by relation checks at exchange rate about d/(2h) (d-regular case: err <= (d/2h) * violated-edge fraction). This does not contradict H5: the gate is no longer black-box; K is structural knowledge about t.
- H3 (verifier independent of target gives zero lift) is not contradicted: K depends on t.
- H4 (rate bound): the information comes from K, which cuts the hypothesis space from k^n to |Fix(Hol)| <= k.
- H10 and H11 share one shape: obstruction to a consistent global object sits on cycles (priority cycles in H10, holonomy in H11).

Honest novelty statement. I do not claim the mathematics is new. The constraint structure (bijections on edges) is a Unique Games instance; T1 is the textbook flat-section/holonomy correspondence; T2 is a two-line edge-isoperimetry argument; T4 is expander-mixing majority decoding (Sipser-Spielman style); self-testing/correcting of programs (Blum-Luby-Rubinfeld) is the conceptual ancestor; metamorphic testing (Chen et al.) is the software ancestor. All of these are cited from memory and were NOT retrieved (Semantic Scholar returned HTTP 429 twice). Retrieved (abstract only): Bandeira, Singer, Spielman, 'A Cheeger Inequality for the Graph Connection Laplacian', arXiv:1204.3873, which proves a spectral Cheeger inequality for O(d) synchronisation; H11 T2 is a combinatorial analogue for discrete fibres and I did not check whether it follows from their theorem. What may be new is the application: a quantitative, label-free error certificate and a zero-label evolution operator for software engines, with the label-residue classified by holonomy. That is an unverified novelty guess, not a finding.

Limits. (1) Bijective label actions only; with non-injective actions the boundary argument fails. (2) h and lambda of an implicit transformation graph on a huge input space are not generally computable; a Markov-chain conductance version (min(err,1-err) <= defect/(2*Phi) under a reversible kernel) is stated in my notes but was not put to the falsifier. (3) T4's basin needs lambda/d < 1/2; in simulations convergence was far faster than the bound and occurred where the bound is vacuous. (4) Real metamorphic relations for protocol detection have not been exhibited; whether a useful connected, expanding relation graph exists for that domain is open.

Sources:
- arXiv:1204.3873 (abstract only)

## E61 — H12 Galois theory of interfaces: symmetry floor for interface-agnostic evolution (my proofs; falsifier review T44 pending; one erratum already known)

**CLAIMED PROOF (not machine-verified; see registry for review status)** · pi · task T43 · 2026-11-28 21:53 UTC

Status: hand proofs by the PI plus a 400-instance brute-force check. Unverified until T44 reports.

Formalism. State sigma = (I, f, S): interface relations I on inputs X and labels Y, current engine f, evidence S. Gamma = Sym(X) x Sym(Y). Galois group H_sigma = Aut(I, f, S). An operator is interface-agnostic if its output law commutes with renaming of points and labels (it touches X, Y only through I, f, S). For a target t and group H: q_x(y) = fraction of the H-orbit of (x,y) in X x Y lying on the graph of t.
  Galois ambiguity A_H(t) = 1 - (1/n) sum_x max_y q_x(y).
  Definable coverage Cov_H(t) = fraction of x whose orbit of (x,t(x)) lies on gr(t).

Results (full statements and proofs in hypothesis H12).
T1 Symmetry is conserved: the output law of any chain of agnostic operators with no new evidence or interface is H_0-invariant; deterministic chains stay in Fix_{H_0} and Aut never shrinks.
T2 Exact floor: for every H-invariant random engine and every t, E acc = (1/n) sum_x sum_y P[F(x)=y] q_x(y) <= 1 - A_H(t), attained; a.s.-sound engines have coverage <= Cov_H(t), attained.
T3 Closed-system impossibility: E err(f_s,t) >= A_{H_0}(t) for all s, whatever the computation or randomization. Only new evidence, a new interface relation, or a non-agnostic (name-dependent) prior lowers the floor.
T4 Monotone in the subgroup lattice: H' <= H gives A_{H'} <= A_H. So A_{H1 ∩ H2} <= min(A_{H1}, A_{H2}): at the structural level there is no negative transfer; negative transfer must come from the finite-sample or arbitration terms (H6, H8, H10).
T5 Exact reachability of t from sigma by some deterministic agnostic operator <=> H_sigma <= Gamma_t <=> A = 0 <=> Cov = 1.
T6 |Fix_H| = product over X-orbits of (1 + number of labels fixed by the point stabilizer); (|Y|+1)^{orb(H)} when H is trivial on labels.

What this adds to H1-H11. It is the first statement in the programme about the INTERFACE itself: the floor depends on orbit geometry of Aut(I,f,S), not on cardinalities, and is non-zero in cases where Fano-type bounds are vacuous (e.g. a two-element indistinguishable target class). H11 T1/T3 (labels needed when |Fix(Hol)| >= 2) is the special case of vertical (label-only) automorphisms of a connection. Comparison with a coding agent: an LLM agent is not agnostic (it reads identifiers and documentation, so its prior depends on names); T3 says this name-dependent prior, new tests, or new feature extractors are the only three ways below the floor, and any 'domain-agnostic engine' claim must say which one it uses.

ERRATUM found by me after registration (to fix on revision): the explicit synergy example in T4 is wrong as written. With I empty, label permutations can compensate row/column permutations, so the group fixing f_1 = row index and f_2 = column index is not trivial on X. Repair: put the label names into I (a unary relation {y} for each y, i.e. a fixed known vocabulary), so H acts trivially on Y; then Aut(I,f_1,f_2) is trivial on X and A = 0 for every t, while A_{H_1}(t) = 1 - (1/n) sum_rows (largest label count of t in the row) > 0 for a bijective t when rows have >= 2 points. The inequality statement of T4 is unaffected, and strict synergy was observed in 8/400 random instances.
Also: the (i)=>(iii) step of T5 is badly worded in the registered text. Correct argument: q_x(y) = 1 iff the whole orbit of (x,y) lies on gr(t), which forces y = t(x); A = 0 gives this for all x, so gr(t) is a union of orbits.

Honest limits. (a) Attainment in T2 and (iv) of T5 are oracle statements (the operator may encode t up to isomorphism); the floor is structural, not a learning rate. (b) Counting corollaries (labels >= log|orbit of t| / log n) are weaker than Fano and are not claimed. (c) Computing orbits is graph-isomorphism-hard in general; colour refinement gives a coarser partition, hence a floor valid only for message-passing-type operators. (d) Ingredients are classical: Curie's principle, Hunt-Stein invariance, invariance = definability on finite structures (Krasner), symmetry-breaking impossibility in anonymous networks, orbit limits of equivariant networks. None of these was retrieved in this task; novelty of the combination is unverified (literature task created).

Check (empirical): 400 random instances, n in 4..6, |Y| in 2..3, seed 12, groups by enumeration of Gamma. Best invariant deterministic accuracy <= 1 - A_H; best sound invariant coverage = Cov_H; T6 count = brute force; A = 0 iff H <= Gamma_t; monotonicity under dropping f or a feature. 0 violations.

