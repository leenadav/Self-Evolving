# Experiments

## E14 — T7 gated evolution sim: G0 and G1 grids only (N=100k, 10 seeds); G2/G3 and second experiment NOT completed

**EMPIRICAL EVIDENCE** · compute · task T7 · 2026-11-28 19:21 UTC

CODE: /workspace sim.py (run(gate,n,T,eps,seed); universe N=100000, 40 Zipf blocks covering 85%, BOT block 15%; K_1 = classes 1..5; lam=1; holdout H = default_rng([seed,n,T,7]).integers(0,N,n); proposer rng default_rng([seed,n,T,eps*1000,gate_id,9]); junk density via binomial count + integer indices (duplicates, effective density slightly below q); P_good keeps 0.95 of target block + 0.002 spill; "covered" for P_good = any accepted label). agg.py for summaries. Seeds 0..9. Result files res_G0_*.json, res_G1_*.json.
DEVIATIONS: (1) N=100,000 not 2,000,000 nor 500,000 (runtime; 60s per-call limit). (2) G2 and G3 grids NOT run: G3 call timed out twice; no numbers exist for G2/G3. (3) Second experiment (arbitration) NOT run. (4) The theorem-check table for sufficient n was not computed in code. Do not treat G2/G3 as evidence.
G0 (naive, accept iff emp>0), mean over 10 seeds (worst where relevant):
n=300,T=1000: Utrue 0.658 (worst 0.629), harmful accepts mean 2.9 (worst 6), runs with zero harm 1/10, overfit mean 0.014 (worst 0.050), mono 1/10
n=300,T=10000: U 0.591 (worst 0.444), harm mean 20.7 (worst 35), zero-harm 0/10, overfit 0.179 (worst 0.306), mono 0/10
n=1000,T=1000: U 0.718, harm 0.8 (worst 3), zero-harm 4/10, overfit 0.003, mono 4/10
n=1000,T=10000: U 0.778 (worst 0.740), harm 5.5 (worst 10), zero-harm 0/10, overfit 0.008, mono 0/10
n=3000,T=1000: U 0.713, harm 0.2 (worst 1), zero-harm 8/10
n=3000,T=10000: U 0.797, harm 2.1 (worst 4), zero-harm 2/10, overfit 0.001
n=10000,T=1000: U 0.727, harm 0 , zero-harm 10/10
n=10000,T=10000: U 0.801, harm 0.4 (worst 2), zero-harm 7/10
G1 (threshold gate, fixed hidden H, eps; eta=eps/2), mean U over seeds (worst), harm = accepts with true gain<0, viol = accepts with true gain < eps-eta:
eps=0.005: n=300,T=1000: U 0.650, harm mean 0.1 (worst 1), viol worst 1; n=300,T=10000: U 0.667, harm 0.9 (worst 2), viol worst 2, zero-harm 4/10; n=1000 T=1000/10000: U 0.690/0.730, harm 0, viol 0; n=3000: U 0.716/0.760, harm 0; n=10000: U 0.717/0.762, harm 0, maxdev worst 0.0046.
eps=0.01: n=300: U 0.621 / 0.612, zero harm 10/10; n=1000: 0.643/0.650; n=3000: 0.651/0.669; n=10000: 0.663/0.665; harm 0, viol 0 everywhere.
eps=0.02: n=300: U 0.517/0.528; n=1000: 0.543/0.524; n=3000: 0.556/0.564; n=10000: 0.551/0.552; harm 0, viol 0.
eps=0.05: accepts ~0 (U stays at 0.4536 = K_1 value), harm 0.
Overfit (U_hat - U) for G1 is within about +-0.01 mean at n>=1000 and up to 0.09 worst at n=300.
MAX DEVIATION |emp-true| over all proposals for G1: worst 0.03-0.04 at n=300, ~0.005 at n=10000 (goes down roughly like 1/sqrt(n)).
THEOREM CHECK (conditional claim 'accepted steps have true gain >= eps-eta whenever max deviation <= eta'): for each G1 config the observed max deviation exceeded eta=eps/2 in every run at n<=3000 for eps=0.005 (eta=0.0025) and at n=10000 max dev ~0.005 > 0.0025 too. So the hypothesis was never satisfied in any run; the claim is UNTESTED here (not contradicted). The two viol events at eps=0.005, n=300 occur in runs where deviation exceeded eta, so they do not contradict the conditional statement.
Sufficient n (formula) was not evaluated by the code; with eps=0.01, eta=0.005, T=1000, the formula gives an n on the order of 10^8, far above the grid, so the grid cannot confirm the bound (it is loose, not tight).
INTERPRETATION (empirical only, not a proof): the naive gate G0 accepts harmful steps and overfits (overfit grows with T at n=300); threshold gate G1 with a hidden holdout had no harmful accepts at eps>=0.01 and for n>=1000 at eps=0.005 in 10 seeds at N=100k. Compare with prior art: standard holdout-based acceptance (adaptive data analysis / reusable holdout literature) was not searched in this task; novelty not assessed.

Sources:
- sim.py (workspace)
- agg.py (workspace)
- res_G0_300_1000_3000_10000.json (workspace)
- res_G1_300_1000.json, res_G1_3000.json, res_G1_10000.json (workspace)

## E23 — T18 machine checks of H3-H6 (finite computations, PI-run, seed 12345): constants, identities, bounds — no violation found

**EMPIRICAL EVIDENCE** · pi · task T18 · 2026-11-28 19:35 UTC

One script, numpy only, default_rng(12345), 0.7 s. These are finite checks, not proofs, and they are my own checks, not the independent falsifier's.

H4 constants: D(1/2, 88) = log2 88 - h(1/2) - (1/2) log2 87 = 2.23796 bits (log2 88 = 6.45943). D(1/2, 2) = 0 (boundary lam = 1/(L-1)). BSC with flip 0.25 carries 1 - h(0.25) = 0.18872 bits.
H4 (a),(b),(c): 4000 random single-cell channels (L in 2..6, up to 8 evidence values, half with zeroed entries so that zero-error commit points exist), uniform prior, optimal learner for each objective. Max of [P(commit) - I/log2 L] = 1.6e-11 (float noise from the e<1e-12 commit threshold), [P(commit, d-calibrated) - I/D(d,L)] = 0.0, [optimal utility - min(1, I/D(1/(1+lam),L))] = 2.2e-16. No violation.
H4 (d): 1000 random joint channels on two independent cells: max(I_1 + I_2 - I) = -3.4e-4 (never positive).
H4 (e-iii): log2 sum_{i<=m} C(T,i) <= m log2(T+1) for all T < 40, m <= T: no violation.
H4 (e-i): q = (0.2, 0.1, 0.05, 0.05, 0.02), n = 15: predicted sum q_j(1-(1-q_j)^n) = 0.33127; Monte Carlo (1e5 runs) 0.33138.
H6 (1)-(3): 5000 random finite instances (|X| in 3..29, 2-4 labels, random lam, three modes: arbitrary / f sound / c sound): max absolute residual of the three identities 1.3e-15, 8.9e-16, 1.3e-15. (4a) ordering U(f_O) >= U(f_C) >= U(f_A) >= U(f) for sound c: no violation for any lam >= 0 sampled (including lam < 1). (4b) residual 6.7e-16.
H6 (5): formula vs Monte Carlo (4e5 draws) at (k,e,L,lam) = (2,0.2,3,1): 0.620 vs 0.621; (3,0.3,4,2): 0.337 vs 0.336; (5,0.1,2,1): 0.5905 vs 0.5908; (2,0.6,2,0.5): -0.020 vs -0.021; u_P matched likewise; the criterion lam(1-e/(L-1)) > 1-e agreed with the sign of u_C(2)-u_P in all four.
H6 (5) v1 wording is false without positivity: e = 0.8, L = 2, lam = 3 gives u_P = -2.2, u_C(2) = -1.88, u_C(10) = -0.32 (more consensus is better there).
H5 (a1): 300 random randomised gates on |X| <= 5, n <= 3, exact acceptance probabilities: max of [|P(acc f1) - P(acc f2)| - (1-(1-beta)^n)] = -5.6e-17 (no violation); zero-failure gate acceptance = (1-beta)^n exactly.
H3 (a): 3000 random discrete models; under (CI) the lift E|P(C|S,a) - P(C|S)| was at most 3e-16. H3 (c): without (CI), max of [lift - sqrt(I(tau;a|S)/2)] = -1.5e-6 (never positive).

NOT RUN (unchanged from E14): T7 grids G2/G3 and the arbitration simulation. The exact H6 identity check above covers what the arbitration simulation was meant to show (it is an identity, so a simulation adds nothing); G2/G3 remain without numbers and must not be cited as evidence.

## E28 — H6 v1 identities (1)-(3) checked on 20000 random finite instances: no failures

**EMPIRICAL EVIDENCE** · falsifier · task T17 · 2026-11-28 19:38 UTC

I generated random finite X (up to 6 points), Y={0,1,2}, tau allowed to be bot, random f (may be bot), random G and v, and lam in {0,0.5,...,2.5}. All computation used exact rational arithmetic. Identities (1) append, (2) consensus and (3) override held in all 20000 trials. Part (4) follows algebraically from them. One imprecision: the qualifier "for lam>=1 in the first inequality" is unnecessary. When c is sound, U(f_O)-U(f_C) = mu(D) >= 0 for every lam >= 0. (6)(i)-(iii) check out by direct argument. In (iii) one can take tau' = bot on G\A, which doesn't even need |Y|>=2. The definitions never define 'err'; I read it as mu{f != bot, f != tau}.

## E51 — H10 brute-force checks (exact enumeration over all priority orders, small m)

**EMPIRICAL EVIDENCE** · pi · task T37 · 2026-11-28 21:31 UTC

Exhaustive enumeration over all m! orders, random seed 1.
- T3(a): 400 random overlap geometries (m = 3..5, 1..4 patterns of size 2 or 3). 'B is a forest' coincided with 'worst-case regret over all 0/1 top-choice profiles is 0' in all 400 (231 non-forest, 169 forest).
- T3(b),(c): 300 random weighted instances (up to 5 patterns). Minimum forest-making atom set never exceeded beta; R never exceeded the spread bound.
- T2, T6: 300 random pairwise instances (m = 3..6, edge density 0.7). R = min feedback-arc-set weight to 1e-12; R <= regret of HodgeRank-sorted list <= certificate <= ||h||_1 in all; largest observed regret(HodgeRank list)/||h||_1 was 0.57.
- T5(b) at tiny sizes (not asymptotic): all k-subsets with random top choices; smallest best-list fraction seen: (m,k) = (5,2): 0.70; (6,2): 0.73; (6,3): 0.50; (7,3): 0.49. The 1/k limit needs large m; these runs show only the direction.
- T3(d): atoms {12},{23},{13},{123}, cyclic top choices: A_all = 4 atoms, best list = 3, beta(B) = 3.
Finite cases only; this is not a proof.

## E55 — H10 v2 new parts: brute-force check of exact exception count and the packing–covering sandwich (small cases)

**EMPIRICAL EVIDENCE** · pi · task T39 · 2026-11-28 21:36 UTC

Exact enumeration over all m! orders, random seed 7. 250 random geometries, m in 3..5, 1..5 patterns of size 2 or 3, random atom masses in (0.05, 1.05); 173 of them non-forest. For each geometry every 0/1 single-top content (one correct rule per overlap atom) was enumerated.
- q* by brute force over orders equalled min{|F| : Gamma_t(F) acyclic} in every case (T4(b)).
- q* <= tau_P and q* <= sum(1 - 1/|sigma|) in every case (T4(a),(c)).
- max over these contents of R was >= nu_mu and <= min(tau_mu, sum(1 - 1/|sigma|) mu_sigma) in every geometry (T7); max q* >= nu_P in every geometry.
- 5 random real-valued weight profiles per geometry: neither upper bound violated.
- 0 violations in total. The 0/1 maximum exceeded nu_mu in 82 geometries and was below tau_mu in 41, so neither inequality of the sandwich is an equality in general. (The 0/1 single-top maximum is a lower bound on R_max, not R_max itself; contents with fractional weights were only sampled.)
- K_4 with the 6 edges as patterns: max over all 64 orientations of the minimum number of exceptions is 1, while beta = 3.
Finite cases only; not a proof.

## E59 — H11 numerical checks: defect sandwich and holonomy count on small graphs; transport-plurality dynamics on random regular graphs

**EMPIRICAL EVIDENCE** · pi · task T41 · 2026-11-28 21:45 UTC

Python (networkx, numpy), seeds 3 (python and numpy), graph seeds = trial index or 1.
Small cases: 120 trials of random 3-regular graphs, n in {8,10}, k in {2,3,4}; connection either gauge-trivial, or random permutations on 15% or 50% of edges. Exact edge expansion by enumeration.
- Number of flat sections found by transport equalled |Fix(Hol)| in every trial; brute-force enumeration of all k^n engines (n=8, k<=3) matched in 41/41 trials, including zero when Fix(Hol) was empty.
- Distinct flat sections disagreed at every point in every trial.
- 18,900 (connection, f) pairs with f a random corruption of a flat t: h*min(e,n-e) <= |D(f)| <= 3e held in all; equality on the left in 80 cases.
Dynamics (random tie-breaking), 8 rounds:
- n=2000, d=16, k=4, trivial holonomy, lambda/d = 0.482 (proved basin eps < 0.018): error trajectories 0.05 -> 0; 0.30 -> 0.003 -> 0; 0.45 -> 0.052 -> 0. Clustered coherent errors (BFS ball, 8%, labelled by another flat section): 0.08 -> 0.0055 -> 0.
- n=3000, d=8, k=3, lambda/d = 0.661 (proved basin empty): 0.30 -> 0.054 -> 0; 0.45 -> 0.231 -> 0.051 -> 0.001 -> 0; clustered 0.08 -> 0.012 -> 0.0017 -> 0.
- n=2000, d=16, k=4, random permutations on 30% of edges: no flat section; after 10 rounds from a random start 57% of edges still violated.
Reading: T2 and T1 were not contradicted. T4's bound was only non-vacuous in one run (eps_0 = 0.0075, bound 0.96, observed 0), so these runs do not test its sharpness; they show convergence well outside the proved basin for random and for one clustered error pattern. No adversarial error patterns were searched. Finite cases, not a proof.

## Sandbox run provenance

| Run | Task | Role | Code SHA-256 | OK |
|---|---|---|---|---|
| R49 | T2 | falsifier | 68f4b92efcb51ad7 | True |
| R57 | T7 | compute | 075ddd010a67125a | True |
| R59 | T7 | compute | 6b8de5b954345860 | True |
| R62 | T7 | compute | 139e9a293a57d58d | True |
| R68 | T3 | falsifier | 6fb4206502ad4bbd | True |
| R78 | T7 | compute | a9c78cdb9a92ea25 | True |
| R96 | T7 | compute | f4de323948f3d359 | True |
| R97 | T10 | pi | e2b6a7a747773c17 | True |
| R108 | T7 | compute | 0f8b0860ef0783be | True |
| R113 | T7 | compute | 2558ed0a28cd8555 | True |
| R120 | T7 | compute | 1012fd3117a55eff | True |
| R121 | T11 | falsifier | de5567c7631fff41 | True |
| R141 | T7 | compute | 331bb2ed4e409b87 | True |
| R160 | T12 | pi | 3893f2dce04e9f32 | True |
| R164 | T12 | pi | a7a799b074eea51b | True |
| R181 | T13 | falsifier | 3940e95f92b23b1a | True |
| R202 | T14 | falsifier | 57f1aaa648c2eb5e | True |
| R206 | T18 | pi | a6c3c3deb9dc2529 | True |
| R207 | T15 | falsifier | 13aea653f2e72598 | True |
| R220 | T16 | falsifier | e352ab5f3eea9130 | True |
| R224 | T17 | falsifier | 14352d6c31e2986b | True |
| R255 | T19 | pi | a9f509f2026381c6 | True |
| R261 | T21 | pi | 1eb76fc9c358006e | True |
| R262 | T24 | falsifier | 6708051114796bfd | True |
| R272 | T25 | falsifier | bc005310e577cb2e | True |
| R279 | T26 | falsifier | 5ec748c860f097db | True |
| R291 | T23 | pi | 19445bc77e2cc37c | True |
| R304 | T27 | falsifier | 4ebd8dd18983946f | True |
| R330 | T28 | falsifier | 67c56120f49853c2 | True |
| R336 | T30 | pi | 4bea9d249fd8c7d9 | True |
| R341 | T31 | falsifier | efccecf5c9f3c17c | True |
| R348 | T23 | pi | 8f2cd1b920a3640f | True |
| R351 | T32 | falsifier | 5e7efac63f6f2eb4 | True |
| R359 | T33 | pi | 3b3560e9bebfa2d7 | True |
| R365 | T34 | falsifier | 662611e6ba2f5587 | True |
| R366 | T34 | falsifier | b902c4db74b9e1e4 | True |
| R367 | T34 | falsifier | c9f0ee399c408268 | True |
| R368 | T34 | falsifier | 43f15705ba81a8ef | True |
| R369 | T34 | falsifier | d96c3588a00cab0c | True |
| R370 | T34 | falsifier | 22175b62dea982be | True |
| R383 | T35 | pi | ddb4cf6b5fbc5c8a | True |
| R388 | T36 | falsifier | 504dc855e7700fcb | True |
| R389 | T36 | falsifier | 56cb52364b566e49 | True |
| R390 | T36 | falsifier | f015504e5cad37e1 | True |
| R396 | T37 | pi | fd3690b832e76a9e | True |
| R409 | T38 | falsifier | 5b6890adb9f5621d | True |
| R421 | T39 | pi | 7c7989f61ee529dc | True |
| R427 | T40 | falsifier | 411f58f86c2bcbb6 | True |
| R428 | T40 | falsifier | 3fd37bfdfaff11fa | True |
| R429 | T40 | falsifier | 52d5d2c1fbfe5178 | True |
| R435 | T41 | pi | 84bf3a35f91bea69 | True |
| R443 | T42 | falsifier | a0143e1e77975dd9 | True |
| R444 | T42 | falsifier | 1257a0e61cab0d2b | True |
| R455 | T43 | pi | 6e94972fdb03bbb5 | True |
| R460 | T44 | falsifier | 7d108fcd41a0ea44 | True |
| R463 | T44 | falsifier | ab421175259b437a | True |
| R467 | T44 | falsifier | fb0838bd15b98167 | True |
| R482 | T46 | pi | 46dc9fc9638c00c0 | True |
| R486 | T47 | falsifier | 0ccab62ac31e8a84 | True |
