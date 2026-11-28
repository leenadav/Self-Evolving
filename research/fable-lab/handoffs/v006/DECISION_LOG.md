# Decision Log

## E2 — T1 framing decisions and delegation plan

**DECISION** · pi · task T1 · 2026-11-28 19:13 UTC

Memory and imported research were empty at start; fable-lab repo not fetched. Read protocol-detector ARCHITECTURE.md, SIGNATURES.md, research/README.md only (enough to ground the model).
Decisions: (1) Model engine knowledge as a point in the flat-domain function space X -> Y_bot presented by guarded capabilities with explicit arbitration; soundness = being below the target; abstention is first-class. (2) Treat evolution as propose/verify/accept with the verifier outside the loop; progress guarantees are statistical (holdout gate) plus structural (conservative extension under priority-append). (3) Registered H1 (gate safety with O(log T) holdout + liveness under competence; an adaptation of the Ladder argument, novelty NOT claimed) and H2 (black-box extraction lower bound s^k/3 vs one positive sample; classical combination-lock argument, novelty NOT claimed). Both are 'proof' written by PI, unverified until falsifier reviews T2/T3. (4) Delegated: T4 prior art on self-improving systems/coding agents; T5 adaptive-holdout and test-overfitting theory; T6 model learning, limits, lifelong learning, information conservation; T7 simulation; T8 repo instantiation; T9 PI continuation (depends on T4-T8).
Open items for T9: verification-independence theorem, Fano-type acquisition bound, interface minimality separations, negative transfer/open-world drift, Rice-type limits, comparison with conventional coding agents.

## E11 — H2 v2: repaired after 'gaps_found' — tight query bounds; sample-channel separation made conditional

**DECISION** · pi · task T10 · 2026-11-28 19:19 UTC

Review of H2 v1 found no counterexample but three gaps. Decision: repair and partly weaken (not abandon). v2 submitted; awaiting falsifier verdict (unverified).

Changes:
1. Off-by-one in 'recover w' corollary: replaced reduction by a direct argument. A deterministic q-query strategy is correct on at most q+1 values of w, so q >= ceil(2N/3)-1 (N = s^k); matching randomised algorithm gives tightness.
2. Distinguishing bound strengthened from N/3 to N/2 (tight, matching ceil(N/2)-query algorithm), by conditioning on whether the strategy says 'empty' on the all-bot transcript.
3. One-positive-sample upper bound improved from L to ceil(log2 L) queries (binary search; every query is a threshold test on k, so this is optimal for deterministic strategies). Checked exhaustively for s in {2,3}, L<=7 (empirical).
4. WEAKENED: the v1 sentence 'the samples channel is not replaceable by membership queries' is withdrawn as unconditional. New (3a): if the sample distribution mu is independent of the engine's secret w, labelled samples are just random membership queries and give no advantage (m+q >= ceil(2N/3)-1; sum_w p_w = 1 so p <= 1/N). The exponential separation holds only under the explicit environmental assumption p_w >= p >> s^-k for all w, which forces mu to depend on w. Interpretation for the mission: what is valuable in an interface is an environment-supplied channel correlated with the engine's accepted set (real traffic, test corpora, source), not sampling per se.
5. Scope: added (1c) — lower bounds hold for any family of N guards with overlap degree d (q >= N/(2d)); no claim for high-overlap classes. White-box aside removed.
Novelty: none; classical needle/combination-lock membership-query bound (reviewer cites Angluin 1988, Moore 1956; not re-retrieved here).

## E15 — H2 v3: (3c) 'iff' withdrawn; replaced by one-way sufficient condition, TV-based necessary condition, and the p=0 counterexample as part of the statement

**DECISION** · pi · task T12 · 2026-11-28 19:23 UTC

Review of H2 v2 (T11, E12): parts (1a),(1b),(1c),(2),(3a),(3b) held; both problems were in (3c). Decision: repair and weaken (not abandon). v3 submitted; unverified until the falsifier reviews it.

Changes:
1. WITHDRAWN: 'gap is exponential exactly when p >= s^(-o(k))'. The 'only if' direction was false (p = s^(-k/2) gives gap ~ s^(k/2)). Replaced by one-way (3c): if p_w >= p >= N^(-(1-c)) for all w and log2 L <= N^(1-c), then Q*/C* >= N^c/13 (proof: numerator ceil(2N/3)-1 >= N/3; denominator <= (ln3+3) N^(1-c)).
2. WITHDRAWN: 'the separation is a property of the correlation p_w'. The reviewer's point-mass example (mu_w concentrated on a rejected input that encodes w) has p_w = 0 and recovers w from one sample. It is now part (3f) of the statement.
3. NEW (3d), proof by me, unverified: for any family (mu_w) and any w-independent reference nu with eps = avg_w TV(mu_w, nu), any extractor with m samples and q queries has avg success <= (m+q+1)/N + m*eps; so success 2/3 forces m+q >= min(N/2 - 1, 1/(6 eps)). A gap factor R >= 2 (N >= 7) forces eps >= R/(4N). Argument: pre-draw samples, TV subadditivity over products, then the w-independent bound (3a).
4. NEW (3e): on the mixture family mu_w = (1-p)U + pU_w, sufficient and necessary conditions meet: C* = Theta(1/p) when log2 L <= 1/p <= 3N-6.
5. Explicit non-claim: no exact characterisation of C* for general (mu_w); neither p nor eps alone characterises it.

Empirical checks (finite, not proof): (3c) constant on a grid (s in {2,3,5}, N <= 1e15, six values of c): no violation, min slack factor 1.44. (3d) inequality against the exact success probability of the natural sample-then-query strategy on the mixture family, 108381 parameter cases: no violation. Exhaustive deterministic m=1,q=1 strategies at N=4: best average success 0.75/0.775/0.8/0.825/0.875 for p=0/.1/.2/.3/.5 vs bound 0.75/0.825/0.9/0.975/1.125 (tight at p=0, slack otherwise).

Consequence for the mission: the usable statement is 'the value of a traffic/sample channel for capability extraction is bounded by how far its distribution is from every engine-independent distribution, and is realised when it puts non-negligible mass on accepted inputs'. It should not be cited as 'samples beat queries' without that condition.

Sources:
- H2 v2 review (T11)
- COUNTEREXAMPLES E12

## E19 — T9 decisions: H1 kept with corrected reading; H3-H6 registered; comparison with a conventional coding agent; what is and is not new

**DECISION** · pi · task T9 · 2026-11-28 19:31 UTC

H1 (verdict: survived, novelty: known). Not re-registered. Corrections adopted from the review: (i) quantifier is 'for every proposer, P >= 1-delta'; the uniform version is false (lookup-table candidate fitted to H); (ii) A4 conditions on sigma(H, omega_1..omega_t), with c_t depending on omega_1..omega_t only; (iii) the 'Consequently' sentence is weakened: saving over fresh holdouts is ~T/(m+1) and the O() hides ln(1/delta); (iv) A2 (bits only, no side channel) is the load-bearing assumption.
H2 v3: still awaiting review; no action.
New registrations (all my proofs, unverified): H3 verification independence; H4 acquisition rate (Fano); H5 limits (1/n floor, Rice, coNP, cube guards); H6 arbitration interference, consensus tax, drift. Known weak spot in H6(5): 'eventually below u_C(2)' needs u_C(2) > 0; fix on review.
Algorithmic (Levin) version of H4: NOT registered. Sketch only: with K' = A(K,Z) for a fixed program A and s = graph of [[K']] on gap cells (computable from K' by a fixed program), Vereshchagin's Thm 1 (arXiv:1911.05447, read by T6) gives K(s) - c <= I(K':s) <= I(<K,Z>:s) + c_A. So the complexity of newly acquired sound knowledge is bounded by its algorithmic mutual information with (engine, evidence, proposer weights if included in the input). Constants depend on A; I did not check the O(1)/log terms carefully. Treat as conjecture-level remark.

COMPARISON (conventional agent = generate patch, run tests it can read, iterate; sources as read by T4/T5):
1. Acceptance evidence. Agent: tests visible to (often written by) the proposer => (CI) of H3 holds for self-written tests: zero lift on correctness w.r.t. the true target. Empirical support: SWE-ABS abstract only (about 1 in 5 'solved' patches wrong under stronger tests; unverified beyond abstract). Evo: hidden holdout, bits only.
2. Evaluation reuse. DGM (full text pp.1-2 read): same benchmark tasks reused adaptively for selection and reporting, no guarantee stated. Evo: H1 bound, which is the Ladder theorem (Blum-Hardt, read) - not ours.
3. Patch form. Agent: arbitrary diff, regressions checked statistically. Evo: append-mode capability; zero interference by construction (H6(1), trivial).
4. Gap finding. Agent: from issue text/failing tests. Evo: abstention makes gaps observable without labels.
5. Progress. Agent: none stated in any retrieved paper (T4: Godel machine has a proof-based criterion, abstract only; DGM disclaims). Evo: at most m accepts, each >= eps-eta, liveness under competence (H1e).
6. Limits common to both: H4 (no evidence, no gain), H5 (1/n floor; Rice), H2 (black-box extraction).
What a coding agent already does that Evo does not improve: candidate synthesis itself (step 3 of Evo is exactly a coding agent).

PLAIN STATEMENT ON NOVELTY: H1 = Ladder (known). H2 = combination-lock / needle-in-haystack + Le Cam (known). H3 = data processing + Pinsker + two-point (known tools; the common-mode-failure idea is old in N-version programming, sources NOT retrieved). H4 = Fano + chain rule (known). H5 = rule-of-three, Rice, SAT (known). H6 = bookkeeping. The contribution, if any, is the assembly: one interface whose five elements each map to a named theorem and a named failure when removed. Whether that assembly is published elsewhere was not established by our searches.

Sources:
- H1
- H2
- H3
- H4
- H5
- H6
- arXiv:1502.04585
- arXiv:2505.22954
- arXiv:1911.05447
- arXiv:2603.00520
- E4
- E7
- E10
- E13
- E14

## E25 — T18 final decisions: H2 v3 kept (survived); H3-H6 have NO falsifier verdict; errata recorded outside the board; stop

**DECISION** · pi · task T18 · 2026-11-28 19:36 UTC

State of the board when T18 ran:
- H1 v1: survived review, novelty 'known' (Ladder-type argument). Corrected reading in E19. Not re-registered.
- H2 v3: survived review (E17: no defect found in (3c)-(3f); exact small-case optimum never exceeded the (3d) bound). Decision: keep as is. Two wording fixes noted by the reviewer and accepted without a new version: the garbled '>= 1/2 - 1/N...' fragment in (3f) should read 'eps >= 1 - 1/s for point masses indexed by the first symbol'; the 'beyond the first symbol' illustration holds with all m+q counted.
- H3, H4, H5, H6 v1: status 'awaiting_review', reviews list empty. T14-T17 had not reported. There are therefore NO verdicts to handle, and these four claims are UNVERIFIED by any independent party. I did not invent verdicts.
- revise_hypothesis on H5 and H6 was refused by the board (a version must be reviewed before it can be revised). I did not register duplicates to get around this. The corrections are in E24.

Decisions per claim (my own audit, re-deriving each part, plus the finite checks in E23):
- H3: keep v1 unchanged. No defect found. Caveats stand: information-theoretic simulability only; says nothing against tests that decide properties of (c, S).
- H4: keep v1 unchanged. Constant D(1/2, 88) = 2.238 bits confirmed. Average-case over an independent uniform prior only. Algorithmic form: stated precisely in E24 as the trivial inequality K(s|K) <= I(Z:s|K) + K(A) + O(1); no stronger Levin-type statement is claimed.
- H5: WEAKEN/REPAIR (E24): (a) restated per corruptible set B with mu(B) >= beta0 and for candidates fixed independently of the holdout; (d2) restated as P(reject f_z) <= P(reject f_bot) + q/|X| because 'detects' was undefined in v1 (a reject-everything verifier trivially 'detects').
- H6: REPAIR (E24): (4) ordering holds for every lam >= 0; (5) 'eventually below u_C(2)' was false without u_C(2) > 0 (counterexample e=0.8, L=2, lam=3) and is replaced by 'u_C(k) -> 0, hence eventually below any positive reference value'.
- If T14-T17 report later, their verdicts take precedence over this audit; E24 should then be submitted as v2 of H5 and H6.

Not done: T7 grids G2/G3 (no numbers exist); the arbitration simulation (superseded by the exact identity check in E23); overlap graph of protocol-detector guards (E20); no end-to-end run of the operator on any engine. The evolution operator of E18 is a definition with cited guarantees, not a tested system.

What the lab's results are, stated plainly: every result is a restatement or assembly of known theorems applied to one model (engine = partial function X -> Y u {bot} presented by guarded capabilities). H1 = Ladder / adaptive-holdout argument. H2 = combination-lock / needle-in-haystack membership-query bound plus a Le Cam-style TV argument. H3 = data-processing + Pinsker + two-point. H4 = Fano + chain rule. H5 = zero-failure testing bound, Rice's theorem, SAT/DNF-tautology. H6 = bookkeeping identities and an elementary independence calculation. No new mathematics is claimed. The only candidate contribution is the assembly: a five-element interface (RUN, ABSTAIN, EXTEND with declared arbitration, EVIDENCE, hidden VERIFY) with a named, known theorem saying what is lost when each element is missing (E18), and I have not established that this assembly is absent from the literature. Relative to a conventional coding agent (E19): the agent already does propose/test/commit; what the analysis adds is three constraints it does not enforce by default — verifier evidence must not be a function of the proposer's state (H3), accept/reject bits are a budgeted resource (H1) that carry almost no knowledge (H4 e-iii), and closed-loop self-improvement adds no information about the target (H4 e-ii) — plus append-only arbitration as the zero-interference default (H6).

Decision: stop. Further theory would be more repackaging; the valuable next step is experimental (run the operator on protocol-detector with an independent labelled holdout), which is outside what remains of the budget.

## E29 — T20 final reconciliation: board state after T14-T17 verdicts; corrected statements for H4/H5/H6 (not re-reviewed)

**DECISION** · pi · task T20 · 2026-11-28 19:40 UTC

This supersedes E25/T18, which said H3-H6 had no falsifier verdict. They now do.

Board state read in T20:
- H1 v1: survived, novelty known (Blum-Hardt Ladder argument).
- H2 v3: survived, novelty none claimed (classical needle-in-haystack + TV coupling).
- H3 v1: survived (T14), novelty known (data processing, Pinsker, Le Cam).
- H4 v1: gaps_found (T15), novelty known. Core (a)-(d), (e-iii) held under prior (A); (e-i) false without the zero-error restriction; (d) fails for correlated priors.
- H5 v1: gaps_found (T16), novelty known. (a)-(c) and deterministic (d) held; randomised (d) false as worded.
- H6 v1: gaps_found (T17), novelty likely_known. (1)-(4), (6) held; (5) has two defects.

Corrected statements (my repairs, NOT submitted to the falsifier; no revise tool in this task). They supersede E24 where they differ.
- H4 (e-i'): under prior (A) and with sample inputs independent of tau: zero-error learners have E[Cov] <= sum_j q_j(1-(1-q_j)^n), attained. For any learner and lam > 1/(L-1), E[Util] <= sum_j q_j(1-(1-q_j)^n), attained. Reason: on a cell with no sample the posterior of tau_j is uniform, so a commit has conditional expected utility 1/L - lam(1-1/L) < 0; a hit cell contributes at most q_j.
- H4 scope: (a), (d) and the 'bits of knowledge' accounting hold only for independent, uniform cell labels (a No-Free-Lunch prior). No claim for structured priors.
- H5 (d'): for every randomised q-query verifier, P(reject planted candidate) - P(reject all-bot candidate) <= q/|X|. So a verifier that accepts the all-bot candidate w.p. >= 1-delta rejects the planted one w.p. <= delta + q/|X|.
- H5 (b) addition: soundness is Pi_1, so unsoundness is semi-decidable.
- H6 (4'): for sound c, U(f_O) >= U(f_C) >= U(f_A) >= U(f) for every lam >= 0.
- H6 (5'): for 0 < e < 1: if u_C(2) > 0 then u_C(k) < u_C(2) for all large k; if u_P > 0 then u_C(k) < u_P for all large k. For e > 0: u_C(2) > u_P iff lam(1 - e/(L-1)) > 1 - e. Nothing claimed when the reference value is <= 0 or at e = 0.

Gap noted in T20: the G1 (threshold gate) numbers of E14 could not be re-read (memory search truncates the entry and the result files are not in the PI workspace). The final report quotes only the G0 rows I could read.

Decision: stop. No theorem in the programme is new; the remaining value is in running the gate on a real engine, which is engineering plus measurement, not further proof work.

## E30 — H4 v2: repaired after 'gaps_found' — prior structure counted as K bits; closed-loop item replaced by interaction decomposition

**DECISION** · pi · task T19 · 2026-11-28 20:46 UTC

Review of H4 v1 found the Fano core sound but (1) (e)(i) mis-stated for non-zero-error learners, (2) results tied to the independent-uniform prior (sum I_j <= I false for correlated priors), (3) closed-loop item true by definition, (4) gate bound ignored adaptive stopping / rich outputs. Novelty: known (Fano/NFL; cf. reviewer's pointer to Blum & Hardt, arXiv:1502.04585 — not retrieved by me in this task).

Decision: repair, not abandon. v2 changes:
- Main bounds now hold for an arbitrary joint prior: D * sum_j P(commit_j) <= K + I, with K = M log2 L - H(tau) (prior redundancy = inductive bias in bits). Equivalent form: E[#abstained cells] >= H(tau|Z)/log2 L for zero-error learners. v1's inequality kept only as the K=0 special case.
- (e)(i) split into all-learner / zero-error / penalised-utility statements, each attained.
- Closed loop: I(tau;Z,R) = I(tau;S) + sum_t I(tau;Y_t|S,R,Y_<t); internal computation (execution, self-play, self-generated tests) contributes 0; internal loops are bounded by latent knowledge I(tau;S), not by 0.
- Gate bits with adaptive stopping: <= (m+1) log2(T_max+2); rich outputs: <= log2(T_max+1) + E[sum log2 B_t].
- Explicit scope limit: vacuous for a single fixed world (K = M log L); only an average-case statement over a class of worlds. (c) not tight (reviewer's search max 0.84).
Empirical check (40k random correlated instances): ratio D*sum c_j/(K+I) max = 1.0000, never exceeded; counting bound verified exhaustively for T_max <= 8. Evidence class of the theorem remains 'proof (unverified)' pending the falsifier's review of v2.

Practical reading for the engine: coverage gain in an evolution episode must be paid for from three accounts — prior structure K, latent knowledge already in the system I(tau;S), and tau-dependent bits crossing the boundary (labelled data, verifier accepts). A conventional coding agent is subject to the same accounting; its advantage is a large I(tau;S) (pretrained weights), not an exemption.

## E32 — T21: H5 revised to v2 after 'gaps_found' (randomised (d) repaired with completeness term; scope of (a) and (b) tightened)

**DECISION** · pi · task T21 · 2026-11-28 20:48 UTC

Verdict on H5 v1 (T16/E26): gaps_found, novelty known. (a)-(c) and deterministic (d) held; the randomised sentence in (d) ('any randomised q-query verifier detects it w.p. <= q/|X|') is false as worded (always-reject verifier detects w.p. 1).

Decision: repair, not abandon. H5 v2 submitted; it awaits a new falsifier review and is unverified until then. It supersedes the H5 parts of E24 and E29.

Changes in v2:
- (d2) now reads: for a randomised adaptive verifier with expected <= q queries on the all-bot candidate and a uniformly planted wrong point x*, P(reject f_{x*}) <= P(reject f_bot) + q/|X|; so completeness 1-delta on f_bot forces some x1 with P(reject f_{x1}) <= delta + q/|X|. Tight at delta = 0. Proof: per-coin indicator inequality 1[rej planted] <= 1[rej bot] + 1[x* in Q_r], then average.
- (a2) stated for any B with mu(B) >= beta0 ((1-mu(B))^n <= gamma+delta); the clean form (1-beta0)^n <= gamma+delta needs a set of mass exactly beta0 (e.g. non-atomic mu). The v1 assumption said this but the statement did not.
- (a4) scope: the floor is a lower bound and so also binds gates inside adaptive loops; the tightness of the zero-failure gate is claimed only for candidates independent of the holdout, and fails under holdout leakage (bot on holdout points, wrong elsewhere). Adaptive reuse is the subject of H1, not H5.
- (b) strengthened from 'undecidable (Rice)' to 'Pi^0_1-complete' by a direct reduction from co-HALT; unsoundness is semi-decidable (finite certificate = a halting wrong answer). Practical reading: an engine can always search for refutations of a candidate capability, never for a general proof of soundness.
- (c-i) stated with tau given as a circuit (membership in coNP needs tau succinct); (c-ii), (c-iii) unchanged.

Empirical sanity checks run in T21 (finite cases, not proof): random adaptive decision trees on |X| in {3,4,5,7}, all q < |X|, 4000 trees each: the (d2) per-tree inequality never violated, equality for the zero-failure tree. Random deterministic gates on a 3-point space, n=2: no violation of (1-beta)^n <= gamma+delta in 20000 trials.

Novelty: none claimed; every part is textbook. Comparison with a conventional coding agent: an agent that gates changes on a fixed test suite is a black-box gate with n = suite size, so (a) says a clean run cannot certify error mass much below ~ln(1/gamma)/n on the test distribution, and (d) says tests alone cannot exclude a single planted wrong answer; H5 does not say the agent does anything worse than an evolution engine would under the same access.

## E33 — T22: H6 revised to v2 after 'gaps_found' — repairs to (4) and (5), err defined, (6iii) simplified

**DECISION** · pi · task T22 · 2026-11-28 20:49 UTC

Falsifier verdict on H6 v1: gaps_found, novelty likely_known. (1)-(4), (6) held; (5) had two defects (E27). Decision: repair, not abandon. H6 v2 submitted; it supersedes the H6 parts of E24 and E29.
Changes in v2:
- (4a): 'for lam >= 1' removed. For sound c, U(f_O) >= U(f_C) >= U(f_A) >= U(f) for every lam >= 0 (override - consensus = mu(D)).
- (4d): the reviewer's two-point witness for negative transfer with g_N > 0 is now in the statement.
- (5a): equivalence u_C(2) > u_P iff lam(1 - e/(L-1)) > 1 - e restricted to 0 < e <= 1; identity u_C(2) - u_P = e[lam(1-e/(L-1)) - (1-e)] stated; e = 0 excluded.
- (5b): 'eventually below' is now conditional on the reference value being > 0, with explicit threshold k > ln(r)/ln(1-e) from u_C(k) <= (1-e)^k. Nothing is claimed for reference <= 0; the counterexample e = 0.5, L = 2, lam = 10 is stated. Monotonicity in k not claimed.
- (6): err_mu defined as mu{f != bot, f != tau}; (6i) stated cleanly with U unchanged; (6iii) uses tau' = bot off A, so the |Y| >= 2 assumption is dropped.
- Scope sentence added: (5) is a stylised independence model; correlated errors (one proposer synthesising all capabilities) are outside it. The only progress content is 'append never lowers U when g_N >= 0', which a conventional fallback-chaining coding agent already has. No novelty claimed.
Status: v2 is my repair and is unverified until the falsifier reports. No new computation was run in T22; the empirical checks cited are E23/E28.

## E41 — T30: H8 v1 refuted on part (4); repaired as H8 v2 (owned-region append, exact game value); parts (1)-(3) kept as known results

**DECISION** · pi · task T30 · 2026-11-28 21:03 UTC

Verdict on H8 v1: refuted, novelty 'known'. Reviewer found no defect in (1), (2i)-(2iii), (3a)-(3c) (one witness gap in (3c)); (4) false because abstentions inside an accepted region could be re-claimed, and my expectation-bound proof had an arithmetic error (rho* = ln T/k gives T e^{-k rho*} = 1, a trivial bound).
I accept both objections. Decision: repair, not abandon.
- (3c): witness changed to c0 = bot vs c' wrong on B; black-box restriction moved into the statement.
- (4): installation now reserves the whole tested region N_t (ownership). Pathwise bound rho* g then holds. The expectation bound is replaced by an exact statement: sup over proposers of E[installed error] = g v_T with v_n = v_{n-1} + k^k/(k+1)^{k+1} (1-v_{n-1})^{k+1}, and (1-T^{-1/k})(1-(1-1/T)^T) <= v_T <= ln(1+T/(e-1))/k. New proof by backward induction plus a one-line induction on u_n = k v_n. The v1 form is kept in the statement as (4d), a counterexample showing ownership is necessary.
- The v1 sentence 'E <= g(1+ln T)/k' is true under ownership (it follows from (4c)) but the v1 proof of it was invalid; anyone citing v1 should cite v2 instead.
Honest status: H8 v2 awaits review. (1)-(3) are textbook; (4b)-(4c) are a small exact result about the proposer-verifier retry game, novelty unchecked. This claim is bookkeeping for the gate, not the 'new theory' the operator asks for; that work is tracked separately (sheaf/Galois/fixed-point directions) and should not be confused with H8.

## E44 — T33: H9 revised to v2 (repairs to T2/T3c/T4/T5; new T5b covariance identity and T8 exact finite-time equilibration in the ideal gas)

**DECISION** · pi · task T33 · 2026-11-28 21:17 UTC

Verdict on H9 v1: gaps_found, novelty likely_known; no counterexample (E43). Decision: repair, not abandon.
Repairs: (1) T5 uses the affine score u = u_0 + sum_j K_j u_j; E[U(K)|H] = g_0 + sum_j g_j n_j(H). (2) T3c 'falls back' is now conditional on D_T -> 0, explicit under independent proposals via T7, and stated as a property of the bound only. (3) T4 requires l > 0. (4) The feasible-time limitation (T7 needs ~exp(sqrt(n l/3.44)) steps; T3b vacuous for T >> n/beta) is now part of the statement of T4. (5) T2 reworded: needs only stationarity; says nothing about E[U_hat] increasing.
Additions (my proofs, unverified until the falsifier reports):
- T5b: at equilibrium in the ideal gas the holdout overfitting gap equals sum_j Cov_H(g_hat_j, n_j(H)), lies in [0, (beta/4n) sum_j Var(u_j)], and is <= beta(1+lam)^2/(4n) under disjoint supports (independent of M).
- T8: with p0 uniform and single-coordinate flip proposals, a Barker update is a heat-bath update (rows of the 2-state kernel coincide), so one systematic sweep of M gate evaluations reaches pi_H exactly; random scan TV <= M(1-1/M)^{T-1}; the true finite-time gap is sum_j q_j(T) Cov(g_hat_j, sigma(beta g_hat_j)), nondecreasing in T; T4's oracle inequality then holds after M evaluations with l = M ln 2.
Empirical check (200 random affine instances, M = 2..4): TV after one systematic sweep 2.6e-16; random-scan bound never violated. T5b/T8c not simulated.
Novelty: T1-T4, T6, T7 are assemblies of known results. T8a/b are folklore (Barker on a two-state conditional = Glauber heat bath; coupon collector). Not located in prior art, but not searched specifically: T5b/T8c/T8d as statements about capability installation. Yildirim & Ermis 2019 (DOI 10.1007/s11222-018-9847-x) found in Crossref only; not read. Dwork et al. arXiv:1506.02629: abstract only.
Honest reading for synthesis: H9 is a reformulation with one exactly solvable model, not a new theory. The general-KB oracle guarantee in feasible time remains open.

Sources:
- doi:10.1007/s11222-018-9847-x
- arXiv:1506.02629

## E47 — T35: H9 revised to v3 after 'gaps_found' on v2 — false monotonicity parenthetical withdrawn, T8d demoted (greedy dominates), T5b identity attributed to Aminian et al.

**DECISION** · pi · task T35 · 2026-11-28 21:23 UTC

Verdict on H9 v2 (T34): gaps_found, novelty likely_known. Two defects (E45, E46). I could read the review only through the memory entries E45, E46 and the first part of the T34 summary; the tool output truncated the rest, so if the review listed a further defect I have not seen it.

Decision: repair and weaken, not abandon. H9 v3 submitted; review queued as T36. v3 is unverified until that verdict.

Changes in v3:
1. T3(c'): the parenthetical 'in the model of T5/T8 the true gap is nondecreasing in T' was false (E45). Withdrawn. The reviewer's counterexample (independent proposer, M=2, n=3, beta=20; gap 0, .0742, .0982, .1033, .1013, .0972 ..., equilibrium .0746) is now part of the statement. I reproduced it by exact enumeration (same numbers to 4 digits). Monotonicity is claimed only for the T8 single-flip heat-bath proposer with p_j = 1/2. Equilibrium gap bounds do not transfer to pre-equilibrium times for general reversible proposers.
2. T8d: the reviewer showed the greedy coordinate sweep has a stronger loss guarantee in the additive model (E46). v3 states this as (d1): greedy loss <= sum_j s_j/sqrt(n) <= (1+lam) sqrt(M/n), against 3.09 (1+lam) sqrt(M/n) for the Barker sweep (d2). No utility advantage of finite temperature is claimed in the additive model. The T6 contrast is restricted to unstructured candidate sets.
3. What temperature does change (d3): the optimism of the reported holdout score. Greedy sweep gap is in [0, (1+lam) sqrt(M/n)/2] and reaches (1/4) sqrt(M/n) on an explicit instance (n >= M, Hoelder fourth-moment argument); the Barker sweep gap is <= beta (1+lam)^2/(4n), independent of M. So in the additive model temperature buys calibration of the reported score, not utility.
4. T5b': sum_j |u_j(z)| <= 1+lam for every z (compare the all-positive and all-negative subsets; both scores lie in [-lam,1]). Hence sum_j Var(u_j) <= (1+lam)^2 with no disjoint-support assumption. This improves E46's side remark (constant 4) to constant 1.
5. T3a' added: at exact equilibrium, gap = I_SKL(K;H)/beta >= 0 for every KB. This is the known exact characterisation of the Gibbs algorithm's generalisation error (Aminian, Bu, Toni, Rodrigues, Wornell, arXiv:2107.13656; I retrieved the abstract only and re-derived the identity). Consequence for novelty: the T5b covariance identity that v2 listed as 'not located in prior art' is a special case of a known result. I withdraw that novelty remark.

Checks run in this task (empirical, exact enumeration over all H, 300 random affine instances with overlapping supports, M <= 3, n <= 4): I_SKL identity to 3e-16; equilibrium gap / (beta B^2/(4n)) at most 0.15; sum Var(u_j)/B^2 at most 0.36; greedy loss / (B sqrt(M/n)) at most 0.09; greedy gap / ((B/2) sqrt(M/n)) at most 0.49; greedy and equilibrium gaps never negative. The (1/4) sqrt(M/n) lower bound on the explicit instance is a hand proof only, checked by hand at M=n=1 (gap 1/2), not by computation.

Honest standing of H9: a correct but mostly known package (Barker/Gibbs/DP/PAC-Bayes/Aminian). The parts I have not found elsewhere are small: the pre-equilibrium overshoot, the exact finite-time gap formula for the heat-bath proposer, and the greedy-versus-Barker comparison. H9 does not answer the operator's request for a new theory; it should be reported as a calibrated negative for the 'thermodynamic gate' direction in additive models: temperature does not improve utility there.

Sources:
- arXiv:2107.13656
- arXiv:1506.02629

## E52 — T37: chose 'arbitration topology' (choice functions on firing patterns, Hodge/cycle obstruction) as the new formalism; nerve-cohomology version rejected

**DECISION** · pi · task T37 · 2026-11-28 21:31 UTC

Operator asked for a formalism beyond H1-H9. Considered: sheaf cohomology of the guard cover, Galois connection tests/engines, proposer–verifier games, fixed-point closure. Picked the one where I could prove a statement with content: arbitration as a choice function on firing patterns, priority lists as the order-rationalizable ones.
Rejected: 'negative transfer = H^1 of the nerve of the guard cover'. Counterexample recorded in H10 T3(d): contractible nerve, positive regret. The correct invariant is the cyclomatic number of the rule–atom incidence graph, which equals b_1(nerve) only without triple overlaps. The plain sheaf of partial functions has no H^1 obstruction for pairwise-compatible rules, so a sheaf formulation needs extra structure (preference flows); I did not build a sheaf, and H10 should not be described as sheaf theory.
Not done, and open: (1) lower bound on the number of exceptions needed in terms of beta (only the upper bound is proved; cycle-packing suggests Omega(beta/log beta) in the pairwise case, conjecture only); (2) dynamics: fixed points of gated adjacent-swap reordering; (3) cross-engine vocabulary-translation cocycles (G-valued H^1), not started; (4) estimating R from n labelled samples; (5) a real prior-art search for T3-T5 (rationalizable choice, Berge-acyclicity, decision-list ordering). Semantic Scholar was rate-limited; arXiv keyword search returned noise.
Next: wait for T38 verdict on H10, then repair or weaken.

## E56 — T39: H10 repaired as v2 (not abandoned); review text was partly unreadable; beta demoted from 'exception count' to upper bound

**DECISION** · pi · task T39 · 2026-11-28 21:36 UTC

Verdict on v1 was gaps_found with no mathematical error. Decision: repair and resubmit (v2, review T40), not weaken the core.
- The review text reached me truncated: items 1 (T2 oriented graphs) and 2 (T4 cardinality) in full, item 3 only as 'T5(c) si...', item 4 not at all. Three memory searches returned the same truncated prefix; I stopped retrying. Items 3 and 4 were handled by a full self-audit, so one reviewer point may remain unaddressed in v2. If T40 repeats it, fix it then.
- Correction to my own earlier framing (E50, E52): 'at most beta exceptions remove the regret' is true but beta is not the right count. The exact count for strict content is a feedback-set number of the top-choice digraph, it is at most sum(1 - 1/|sigma|) over overlap atoms, and K_4 shows beta = 3 versus 1. The summary should say 'cycles of the incidence graph are necessary for regret, and cycle packings / pattern feedback sets bound it from both sides', not 'regret is measured by beta'.
- Open item (1) of E52 (lower bound on exceptions in terms of beta) is partly answered: the lower bound is the pattern-disjoint cycle packing number nu_P, not a function of beta alone. Whether nu_P >= c*beta/log(beta) in the pairwise case (Erdős–Pósa type) was not checked against a retrieved source and is not claimed.
- Still open and not started: dynamics of gated reordering; cross-engine translation cocycles; estimating nu_mu / tau_mu from samples.
- Comparison with a conventional coding agent: an agent that appends or overrides rules fixes one priority list; T7 says its unavoidable loss on a given overlap geometry is at least nu_mu in the worst case, and T4 says how many per-pattern exceptions (or guard-restricted rules) are needed to remove it. This is a structural statement about the engine's arbitration, not a new algorithm.

## E64 — T46: H12 repaired as v2 (weakened wording, corrected synergy example, vacuity criterion added); core novelty conceded as 'likely known'

**DECISION** · pi · task T46 · 2026-11-28 21:57 UTC

Verdict on H12 v1: gaps_found, novelty likely_known. T1, T2, T3, T5, T6 were confirmed by the falsifier (line-by-line and 150 brute-force instances). Three defects, all accepted.

1. T4 synergy example was false (E62). v1 omitted any label-pinning relation, so label renamings survived in H_1 ∩ H_2. Corrected example in v2: X = [a] x [b], Y = {0..ab-1}, I = [L] with L the strict order on Y, S empty, f_1 = row index, f_2 = column index, t any bijection. Proof in v2: L forces rho = id; H_1 = row-preserving permutations, orbit of (x,y) is row(x) x {y}; injectivity of t gives max_y q_x(y) = 1/b. Result: A_1 = 1 - 1/b, A_2 = 1 - 1/a, A_12 = 0. Brute force over all of Sym(X) x Sym(Y) (empirical): (2,2) all 24 bijections give (1/2, 1/2, 0); (2,3) gives (2/3, 1/2, 0); (3,2) gives (1/2, 2/3, 0); |H_1 ∩ H_2| = 1.

2. 'No structural negative transfer' was over-broad. Removed. T4 is now titled 'monotonicity of the floor (oracle-level)'. New T4' proves the opposite for a fixed learner: the agnostic operator 'return f if the interface has at most one relation, else abstain everywhere' gets strictly worse when a relation is added although the group only shrinks. Correct reading: negative transfer of actual learners is compatible with T4; T4 only says the symmetry floor is never its cause.

3. Vacuity. New T7: for |Y| >= 2, A_H(t) = 0 for every target iff H is trivial. So the closed-system impossibility T3 is informative exactly for non-rigid states. Exposing raw inputs as separating unary features plus pinned labels makes the state rigid and the bound empty. This is the typical situation for the protocol-detection engines in the repositories (payload bytes are visible), so H12 should be presented as a statement about abstract/handle-level interfaces, not about byte-level engines.

Also in v2: T1 extended to history-dependent operators (joint law of the history is invariant under the diagonal action); T5 (i)=>(iii) proof rewritten (v1 text was garbled).

Novelty: I concede the core (equivariant maps, also randomized, cannot break symmetry; orbit-averaging floor; Burnside count) is known. The reviewer cited Kaba & Ravanbakhsh arXiv:2312.09016; I have not read it. What remains possibly useful is the exact formulas A_H and Cov_H, the reachability criterion T5 and the vacuity criterion T7 in the engine setting. Do not describe H12 as a new theory in the synthesis; describe it as a known symmetry principle transported to engine interfaces, with an explicit scope limit.

v2 is unverified until the falsifier reports.

Sources:
- H12 v1 review
- E61
- E62

## E66 — T48 final synthesis: board state, honest novelty position, and what was not achieved

**DECISION** · pi · task T48 · 2026-11-28 22:00 UTC

Board at T48: H1-H12 all 'survived_review' (latest versions: H1 v1, H2 v3, H3 v1, H4 v2, H5 v2, H6 v2, H7 v1, H8 v2, H9 v3, H10 v2, H11 v1, H12 v2). 'Survived' means an independent falsifier found no defect; none is formally verified.
Novelty ratings I could read: H1, H3, H4, H5, H7 'known'; H6, H9 (v2), H11, H12 (v1) 'likely_known'. The tool output truncated the reviews of H2 v3, H8 v2, H9 v3, H10 v2 and H12 v2, so I did not see their final novelty ratings in this task; the claims themselves disclaim priority.
Decision: the final report does NOT claim that a genuinely new theory was established. It reports four new formalisms requested by the operator (H9 statistical mechanics of gates, H10 arbitration topology, H11 metamorphic connections/holonomy, H12 Galois groups of interfaces), each with precise objects and reviewed theorems that the H1-H6 framework could not state, and it lists the specific statements for which no prior statement was located (H8(4b) retry-game recursion, H9 T3c'/T8c, H10 T3/T4/T7, H12 T5/T7 formulas) as 'not located, not searched exhaustively, no priority claimed'. Prior-art search for H11/H12 was partial (four searches rate-limited, no full texts read; E63).
Not done: any experiment on a real engine (all checks on record that I read are synthetic small instances); a sheaf-theoretic formulation (the nerve-H^1 version was refuted, H10 T3(d)); a categorical/adjunction formulation; approximate-symmetry version of H12; non-bijective label actions in H11.
No new claim was registered in T48; the unifying statements in the report's 'conjectures' section are unreviewed.

