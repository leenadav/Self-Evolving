# Hypothesis Registry

`survived_review` means one adversarial review found no defect. It does not mean proved.

## H1 — Gated evolution: safety with O(log T) holdout under full adaptivity, and liveness under proposer competence

Status: **survived_review** (version 1)

### v1 (claimed_theorem, task T1, 2026-11-28 19:12 UTC)

**Statement.** Let 0 < eta < eps, delta in (0,1), and n >= (2(1+lam)^2/eta^2) * ((m+1) ln(T+1) + ln(2/delta)). Then with probability at least 1 - delta over H (for every proposer satisfying A1-A3, including adversarial ones), simultaneously for all t in 1..T:
(a) |(U_hat(K_t (+) c_t) - U_hat(K_t)) - Delta_t| <= eta;
(b) every accepted step has true gain Delta_t >= eps - eta > 0, so U(K_t) is non-decreasing in t;
(c) every rejected candidate has true gain Delta_t < eps + eta;
(d) the number of accepted steps A is at most m (this holds surely), and U(K_{T+1}) - U(K_1) >= (eps - eta) * A.
(e) If additionally A4 holds, then P(K_t not in Goal for all t <= T+1) <= delta + P(Binomial(T,p) <= m) <= delta + exp(-(Tp - m)^2/(2Tp)) when Tp > m.
Consequently a holdout of size O(((1+lam)^3/(eps*eta^2)) log T) certifies monotone true improvement over T fully adaptive proposals, versus n*T labelled samples for fresh-sample-per-proposal gating.

**Definitions.** X: input set; Y: set of definite answers; bot: abstention. A behaviour is f: X -> Y u {bot}. tau: fixed target behaviour. mu: fixed probability distribution on X. lam >= 0 fixed. Score u(y,t) = 1 if y = t != bot; = -lam if y != bot and y != t; = 0 if y = bot. U(f) = E_{x~mu} u(f(x), tau(x)) in [-lam, 1].
A knowledge base K denotes a behaviour [[K]]; K (+) c denotes the knowledge base after adding candidate c (any deterministic update rule; no structure assumed). Write U(K) = U([[K]]).
Holdout H = (x_1..x_n) i.i.d. from mu, with labels tau(x_i). U_hat(K) = (1/n) sum_i u([[K]](x_i), tau(x_i)).
Gate with threshold eps > 0: at step t = 1..T a proposer emits candidate c_t; a_t = 1 (accept) iff U_hat(K_t (+) c_t) - U_hat(K_t) >= eps; K_{t+1} = K_t (+) c_t if a_t = 1, else K_t. K_1 is fixed in advance.
Proposer model: c_t = pi_t(omega, a_1..a_{t-1}) where omega is arbitrary randomness independent of H (it may include the proposer's own samples from mu, documents, source code, an LLM's sampling noise). The proposer learns nothing about H except the bits a_1..a_{t-1}.
Delta_t = U(K_t (+) c_t) - U(K_t) (true gain); m = floor((1+lam)/eps).

**Assumptions.** (A1) H is i.i.d. from mu and independent of omega; mu and tau do not change during the T steps. (A2) The only H-dependent information reaching the proposer is the accept/reject bit sequence (no per-example failure details, no timing or other side channel). (A3) [[K]](x) is a deterministic function of (K, x). (A4, only for part (e)) Competence: there is a set Goal of knowledge bases and p in (0,1] such that for every t, on the event K_t not in Goal, P(Delta_t >= eps + eta | H, omega-prefix and bits up to t-1) >= p.

**Argument.** Condition on omega (H remains i.i.d. mu by A1). Then K_t and c_t are deterministic functions of the bit prefix b = (a_1..a_{t-1}). Accept bound: along the realised path U_hat rises by >= eps at each accept and is unchanged at rejects; U_hat lies in [-lam,1]; hence at most m accepts, for every H. So the realised prefix at each step lies in the fixed (H-independent) set N of bit strings of length < T with at most m ones. |N| = sum_{t=0}^{T-1} sum_{j=0}^{m} C(t,j) = sum_{j=0}^{m} C(T,j+1) <= sum_{i=0}^{m+1} C(T,i) <= (T+1)^{m+1}. For each b in N, the pair (K_b, K_b (+) c_b) is fixed, and the empirical gain is a mean of n i.i.d. variables d_b(x_i) = u([[K_b (+) c_b]](x_i),tau(x_i)) - u([[K_b]](x_i),tau(x_i)) in [-(1+lam), 1+lam] with mean Delta_b. Hoeffding: P(|mean - Delta_b| > eta) <= 2 exp(-n eta^2/(2(1+lam)^2)). Union bound over N gives failure probability <= 2 (T+1)^{m+1} exp(-n eta^2/(2(1+lam)^2)) <= delta for the stated n. On the complement (good event) (a) holds for all nodes of N, in particular realised ones. (b): accepted means empirical gain >= eps so Delta >= eps - eta. (c): rejected means empirical gain < eps so Delta < eps + eta. (d): sum Delta over accepted steps. Integrate over omega.
(e): let B_t = 1{Delta_t >= eps+eta}. On the good event every step with B_t = 1 is accepted by (a), so sum_t B_t <= m. On {K_t not in Goal for all t<=T}, each B_t has conditional success probability >= p given the past; define B'_t = B_t before the first time K_t enters Goal and independent Bernoulli(p) afterwards; then B' has conditional success probability >= p at every step so sum B'_t stochastically dominates Binomial(T,p), and on the no-goal event sum B' = sum B <= m. Hence P(no goal and good event) <= P(Bin(T,p) <= m); Chernoff lower tail gives the exponential bound. This is an adaptation of the Blum-Hardt 'Ladder' transcript-compression argument (not claimed novel) to utility-with-abstention and to a liveness statement.

**Falsifier verdict (T2): survived** · novelty: known

I found no counterexample, and every step of the argument checks out.
- The Hoeffding constant is right: the per-example gain has range 2(1+lam).
- With the stated n, the union bound comes to exactly delta.
- A <= m holds for every H, because U_hat stays in [-lam,1] and rises by at least eps at each accept.
- The prefix set N does not depend on H once omega is fixed. Its size equals sum_j C(T,j+1) <= (T+1)^{m+1}; I checked this exhaustively for T<40, m<12.
- Parts (b)-(d) follow directly from the good event.
- In (e), B'_t has conditional probability >= p on the filtration sigma(H, omega_1..omega_t), so its sum dominates Binomial(T,p). The Chernoff lower tail is correct (no violations on a grid).
- In a Monte Carlo run with an adaptive proposer (200 trials, T=200, n=1441), there were 0 failures and the largest deviation was 0.061 against eta=0.4.

Minor problems, none of which break the result:
1. **Quantifier order.** The claim is only true read as "for every proposer, P >= 1-delta". The uniform reading, P(for all proposers ...), is false whenever the candidate class is rich: for each H there is a lookup-table candidate fitted to H.
2. **"omega-prefix" is undefined.** The definitions give pi_t all of omega, so a filtration omega = (omega_1, ..., omega_T) with c_t depending only on omega_1..omega_t should be stated. If A4 instead conditions on all of omega, it forces Delta_t >= eps+eta surely whenever K_t is not in Goal, which makes A4 trivially strong.
3. **The "Consequently" sentence is overstated.**
   - The O() hides ln(1/delta) and the +1 in m+1, which matters when eps is close to 1+lam.
   - The "n*T" fresh-sample baseline reuses this n, which already contains the (m+1) factor. A fair baseline is T*O((1+lam)^2 eta^-2 log(T/delta)), so the saving is about a factor T/(m+1), not T.
4. **A2 carries all the weight.** Any agent that sees per-example failures on H, or any timing or other side channel, falls outside the theorem.

Prior art: the result is the Blum-Hardt Ladder transcript-compression argument (arXiv:1502.04585, retrieved), applied to an accept/reject gate with abstention-aware utility, plus a simple liveness corollary. The claim itself says it is not novel.

## H2 — Black-box capability extraction needs |Sigma|^k/3 queries; one positive sample collapses it to O(k|Sigma|)

Status: **survived_review** (version 3)

### v1 (claimed_theorem, task T1, 2026-11-28 19:12 UTC)

**Statement.** (1) Lower bound. Any black-box extractor that, for every w, outputs 'non-empty' with probability >= 2/3 on f_w and outputs 'empty' with probability >= 2/3 on f_empty must make at least s^k/3 membership queries in the worst case. In particular it cannot recover w with probability >= 2/3 using fewer than s^k/3 queries.
(2) Upper bound with one positive sample. Given a single x* with f_w(x*) = 1, w = x*[1..k] is recovered exactly using at most L membership queries when k is unknown (and 0 queries if k is known): for each position i in 1..L query x* with symbol i replaced by a different symbol; the answer is bot iff i <= k.
(3) If positive inputs have probability mass p under a sampling distribution mu and the engine's guard is unknown but labelled samples (x, tau(x)) from mu are available, the expected number of samples to obtain a positive is 1/p. Hence the interface channel 'samples from mu' (or white-box source access) is not replaceable by membership queries at sub-exponential cost: there is an exponential separation s^k/3 versus 1/p + L.

**Definitions.** Sigma finite alphabet, |Sigma| = s >= 2, k >= 1. X = Sigma^L for a fixed L >= k (strings of length L). For w in Sigma^k the engine f_w: X -> {1, bot} is f_w(x) = 1 iff w is a prefix of x, else bot. f_empty is the engine that returns bot everywhere. A membership query submits x in X and receives the engine's output. A black-box extractor is a (possibly randomised, adaptive) algorithm with membership-query access only. A positive sample is some x* with f_w(x*) = 1.

**Assumptions.** The hidden engine is either f_empty or f_w with w uniformly random in Sigma^k (for the lower bound). The extractor has no access to source code, documentation, or samples from any traffic distribution, only membership queries (lower bound). For the upper bound the extractor additionally receives one positive sample x*.

**Argument.** (1) By Yao's principle fix a deterministic extractor making q queries. Run it against f_empty: it issues a fixed sequence x_1..x_q (all answers bot) and outputs 'empty' or 'non-empty' deterministically. If it outputs 'non-empty' it fails on f_empty with certainty, so a randomised extractor must put probability >= 2/3 on deterministic extractors that answer 'empty' on the all-bot transcript... more carefully: for a randomised extractor R (a distribution over deterministic extractors D), let S_D be the set of length-k prefixes of D's queries on the all-bot transcript, |S_D| <= q. On f_w with w not in S_D, D sees the all-bot transcript and outputs the same as on f_empty. Let e_D = 1 if D outputs 'empty' on the all-bot transcript. Correctness on f_empty: E_D[e_D] >= 2/3. For w uniform, P(R outputs 'empty' on f_w) >= E_D[e_D * 1{w not in S_D}] >= E_D[e_D] - E_D[P_w(w in S_D)] >= 2/3 - q/s^k. Correctness on f_w for every w implies the average over w of P(output 'empty' on f_w) <= 1/3. So 2/3 - q/s^k <= 1/3, i.e. q >= s^k/3. Recovering w with probability >= 2/3 implies distinguishing (output 'non-empty' iff a query returned 1 - a w-recoverer can be converted by verifying its guess with one more query), giving the same bound up to one query.
(2) Replacing symbol i <= k of x* destroys the prefix w so the engine returns bot; replacing symbol i > k leaves the prefix intact so it returns 1. Thus the set of sensitive positions is exactly 1..k and w = x*[1..k].
(3) Geometric waiting time. This is the classical combination-lock lower bound for query learning (Moore 1956; Angluin 1981), restated for capability guards; not claimed novel.

**Falsifier verdict (T3): gaps_found** · novelty: known

I found no counterexample to the mathematics.
- Part (1): the Yao-style lower-bound argument is correct.
- Part (2): the prefix-sensitivity procedure is correct. I checked it exhaustively for s in {2,3}, L<=4, all k, w and positives.
- Part (3): the geometric waiting time 1/p is correct.

Gaps:
1. **Off-by-one in the "in particular" step.** Converting a w-recoverer into a distinguisher with one verifying query gives only q >= s^k/3 - 1. That does not prove "fewer than s^k/3" as stated. A direct argument repairs it: on the all-bot transcript, a deterministic recoverer outputs a fixed guess, so P(correct) <= (q+1)/s^k, which gives q >= 2s^k/3 - 1 >= s^k/3 when s^k >= 3.
2. **The separation in part (3) silently depends on p.** The claimed exponential separation s^k/3 vs 1/p + L assumes p is much larger than s^-k, and nothing in the claim says so. Under uniform mu on Sigma^L, p = s^-k and 1/p = s^k, so there is no separation. Getting a large p for every w requires a w-dependent mu, meaning the sample channel already leaks the secret. The conclusion that "the samples channel is not replaceable by membership queries" is therefore conditional on this unstated assumption. It is also shown only for the prefix-guard class.
3. **Looseness, not errors.**
   - The bound s^k/3 holds but is not tight. Computed exactly, the minimum is ceil(s^k/2), and an improved averaging argument proves q >= s^k/2.
   - The L queries in part (2) can be reduced to ceil(log2(L+1)) by binary search, because the sensitive positions form the prefix interval {1..k}.

**Prior art:** this is the classical membership-query lower bound for singletons / combination locks (Angluin 1988, "Queries and concept learning"; Moore 1956). The claim itself acknowledges this.

### v2 (claimed_theorem, task T10, 2026-11-28 19:19 UTC)

**Statement.** Write N = s^k. All query counts are worst-case counts of membership queries of a (possibly randomised, adaptive) extractor.

(1a) Distinguishing lower bound, tight. If a query-only extractor makes at most q queries, outputs 'empty' with probability >= 2/3 on f_empty, and outputs 'non-empty' with probability >= 2/3 on f_w for every w in Sigma^k, then q >= N/2. This is tight: ceil(N/2) queries suffice. (This strengthens the v1 bound N/3.)

(1b) Recovery lower bound, tight. If a query-only extractor makes at most q queries and, for every w, outputs w with probability >= 2/3 when run on f_w, then q >= 2N/3 - 1, i.e. q >= ceil(2N/3) - 1. This is tight: ceil(2N/3) - 1 queries suffice. (Proved directly, not via reduction to (1a); this removes the v1 off-by-one.)

(1c) Scope beyond prefix guards. Let A_1..A_N be distinct non-empty subsets of an arbitrary input set X such that every x in X lies in at most d of them, and let f_i(x) = 1 iff x in A_i. Then distinguishing every f_i from f_empty (as in 1a) needs q >= N/(2d) queries, and recovering i with probability >= 2/3 for every i needs q >= (2N/3 - 1)/d queries. Prefix guards are the case d = 1. The claim says nothing about classes with large overlap degree d.

(2) One positive sample. Given one x* with f_w(x*) = 1: if k is known, w = x*[1..k] with 0 queries. If k in {1..L} is unknown, w is recovered exactly with ceil(log2 L) queries by binary search, and no deterministic query strategy does better in the worst case. (v1 used L queries.)

(3) Sample channel: conditional separation only. A labelled-sample channel returns i.i.d. pairs (x, f_w(x)) with x ~ mu_w, where mu_w is a distribution on X that may depend on w. Let p_w = mu_w({x : w is a prefix of x}).
 (3a) If mu_w = mu does not depend on w, the channel gives NO advantage: any extractor using m labelled samples and q queries that recovers w with probability >= 2/3 for every w satisfies m + q >= ceil(2N/3) - 1. Moreover sum_w p_w = 1, so min_w p_w <= 1/N and E_w[1/p_w] >= N for uniform w.
 (3b) If p_w >= p > 0 for every w, then ceil(ln 3 / p) labelled samples plus ceil(log2 L) queries recover w with probability >= 2/3 for every w; the expected number of samples until the first positive is 1/p_w <= 1/p.
 (3c) Consequently the gap between query-only cost (>= ceil(2N/3) - 1) and sample-assisted cost (<= ceil(ln 3/p) + ceil(log2 L)) is exponential in k exactly when the assumption 'p >= s^(-o(k))' holds, and such p for all w forces mu_w to depend on w (by 3a p <= 1/N otherwise). The correct reading is therefore: membership queries cannot replace a sample channel WHOSE DISTRIBUTION IS CORRELATED WITH THE ENGINE'S ACCEPTED SET (e.g. real traffic that the engine was built to recognise); the separation is a property of that environmental correlation, not of sampling as such. The v1 unconditional sentence 'the samples channel is not replaceable by membership queries' is withdrawn, as is the unproved aside about white-box source access.

Novelty: none claimed. (1a)/(1b) are the classical needle-in-haystack / combination-lock membership-query bound for singleton-like classes (the reviewer attributes it to Angluin 1988 and Moore 1956; I did not re-retrieve those papers in this task).

**Definitions.** Sigma is a finite alphabet with |Sigma| = s >= 2; k >= 1; L >= k; X = Sigma^L; N = s^k. For w in Sigma^k the engine f_w : X -> {1, bot} has f_w(x) = 1 iff w is a prefix of x (x[1..k] = w), else bot. f_empty returns bot on every input. A membership query submits some x in X and receives the engine's output. A query-only extractor is an adaptive, possibly randomised algorithm whose only access to the engine is membership queries; formally it is a probability distribution over deterministic adaptive query strategies (decision trees), each making at most q queries. 'Transcript' = sequence of (query, answer) pairs. The all-bot transcript of a deterministic strategy D is the run of D in which every answer is bot. A positive sample is an x* with f_w(x*) = 1. A labelled-sample channel with distribution family (mu_w) returns i.i.d. pairs (x, f_w(x)), x ~ mu_w, at unit cost per sample. For (1c): X arbitrary, A_1..A_N distinct non-empty subsets of X, overlap degree d = max_x |{i : x in A_i}|, f_i(x) = 1 iff x in A_i.

**Assumptions.** (i) Lower bounds (1a),(1b),(1c),(3a): the extractor has no source code, no documentation and no side information about w other than what is stated; for (3a) the sample distribution mu is independent of w (the extractor need not be able to sample mu itself). The bounds are information-theoretic and count worst-case queries; expected-query-count variants are not claimed. Success requirement is 'probability >= 2/3 for every w' (worst case over w), from which the average over uniform w is >= 2/3.
(ii) Upper bound (2): one positive sample x* is given and s >= 2 (so a symbol can be replaced by a different one); k >= 1.
(iii) (3b),(3c): the environment supplies samples from mu_w with p_w >= p for every w. This is an explicit assumption about the environment (traffic concentrated on what the engine accepts); it is NOT derivable from the engine class and fails for uniform mu, where p = 1/N.
(iv) Everything in (1a),(1b),(2),(3) is for the prefix-guard class only; (1c) extends the lower bounds to bounded-overlap families. No claim is made for general capability classes.

**Argument.** Setup for lower bounds. A randomised extractor R is a distribution over deterministic strategies D with at most q queries. For D let S_D be the set of length-k prefixes of the queries D issues along its all-bot transcript; |S_D| <= q. If w is not in S_D, then running D on f_w produces exactly the all-bot transcript (by induction on query index: each query has prefix != w so the answer is bot, so the next query is the same as in the all-bot run), hence D's output on f_w equals D's output on the all-bot transcript.

(1a) Let e_D = 1 if D outputs 'empty' on the all-bot transcript, else 0, and a = P_D(e_D = 1). D on f_empty yields the all-bot transcript, so correctness on f_empty gives a >= 2/3. If q >= N the claim q >= N/2 is trivial; assume q < N. For D with e_D = 1, D outputs 'non-empty' on f_w only if w in S_D, so the fraction of w on which it says 'non-empty' is <= q/N. For D with e_D = 0 that fraction is <= 1. Averaging over uniform w and over D: avg_w P(R says 'non-empty' on f_w) <= a*(q/N) + (1 - a) = 1 - a(1 - q/N) <= 1 - (2/3)(1 - q/N) (using a >= 2/3 and 1 - q/N > 0). Correctness on every f_w makes the left side >= 2/3. So (2/3)(1 - q/N) <= 1/3, i.e. q >= N/2.
Tightness: let m = ceil(N/2). Choose a uniformly random m-subset T of Sigma^k and query one string with each prefix in T. If some answer is 1 output 'non-empty'. Otherwise output 'empty' with probability 2/3 and 'non-empty' with probability 1/3. On f_empty: P('empty') = 2/3. On f_w: P('non-empty') = m/N + (1 - m/N)/3 = 1/3 + (2/3)(m/N) >= 2/3 since m/N >= 1/2.

(1b) For deterministic D let g_D be its output on the all-bot transcript. For w not in S_D, D outputs g_D on f_w, which is correct only if w = g_D. So D is correct on at most |S_D| + 1 <= q + 1 values of w, and avg_w P(R correct on f_w) <= (q + 1)/N. Correctness for every w gives >= 2/3, so q >= 2N/3 - 1; q integer gives q >= ceil(2N/3) - 1. (For N >= 3 this is >= N/3; for N = 2 it gives q >= 1 > 2/3, so the v1 phrase 'cannot recover w with fewer than s^k/3 queries' is now proved in all cases.)
Tightness: let m = ceil(2N/3) - 1. Query strings with m distinct uniformly random prefixes; if one answers 1 output that prefix; otherwise output a uniformly random prefix among the N - m unqueried ones. P(correct) = m/N + (1 - m/N)*1/(N - m) = (m + 1)/N >= 2/3.

(1c) Same proofs with S_D := {i : some query on D's all-bot transcript lies in A_i}; |S_D| <= q*d because each query lies in at most d sets. For i not in S_D the run of D on f_i is the all-bot transcript. Replacing q by q*d in (1a) gives q*d >= N/2, and in (1b) gives q*d + 1 >= 2N/3.

(2) Since f_w(x*) = 1, w = x*[1..k]; only k is unknown. For any query x let delta(x) be the first position where x differs from x* (delta = L + 1 if x = x*). Then f_w(x) = 1 iff x[1..k] = x*[1..k] iff delta(x) > k. So every query is a threshold test 'is k < t?' for some t, and the test with threshold t in {1..L} is realised by replacing symbol t of x* with a different symbol (possible as s >= 2). Binary search: keep the invariant k in [lo, hi], start lo = 1, hi = L (k >= 1 is given). While lo < hi: mid = floor((lo + hi + 1)/2); query x* with symbol mid replaced; if the answer is bot then mid <= k, set lo = mid; else set hi = mid - 1. The candidate interval of size n shrinks to size at most ceil(n/2), so ceil(log2 L) queries suffice; output x*[1..lo]. Optimality among deterministic strategies: each answer is one bit and there are L possible values of k all consistent with x*, so a decision tree needs depth >= ceil(log2 L). Checked exhaustively by computation (empirical, s in {2,3}, L <= 7, all x*, all k): always correct, worst-case query count equals ceil(log2 L).

(3a) If mu does not depend on w, the draws x_1..x_m are random variables independent of w, and the label of x_j is exactly the answer to the membership query x_j. Conditioning on the draws and on the extractor's internal coins yields a deterministic adaptive query strategy with at most m + q queries; the extractor is thus a distribution over such strategies, and (1b) applies with q replaced by m + q. Also the events {x has prefix w}, w in Sigma^k, partition X, so sum_w p_w = 1; hence min_w p_w <= 1/N, and by Jensen (1/t convex) E_w[1/p_w] >= 1/E_w[p_w] = N.
(3b) Each sample is positive independently with probability p_w >= p, so the waiting time is geometric with mean 1/p_w <= 1/p, and P(no positive among m samples) = (1 - p_w)^m <= exp(-p*m) <= 1/3 for m = ceil(ln 3/p). On obtaining a positive x*, apply (2).
(3c) Combine (1b), (3a), (3b). If p_w >= p for all w with p > 1/N then by (3a) mu_w cannot be w-independent. The ratio (ceil(2N/3) - 1)/(ceil(ln 3/p) + ceil(log2 L)) is s^(Omega(k)) iff 1/p = s^(o(k)) (for L polynomial in k); for uniform mu (p = 1/N) the ratio is below 1 and there is no separation.

Changes from v1 in response to the review: gap 1 (off-by-one) fixed by the direct argument (1b); gap 2 (hidden dependence on p) fixed by making the separation explicitly conditional, proving that a w-independent channel gives no advantage (3a), and withdrawing the unconditional conclusion; scope gap addressed by (1c) and assumption (iv); looseness fixed by the tight constants N/2 and 2N/3 - 1 with matching algorithms and by ceil(log2 L) binary search.

**Falsifier verdict (T11): gaps_found** · novelty: known

**Verdict: gaps found, all in part (3c).** I re-derived parts (1a), (1b), (1c), (2), (3a) and (3b) and found no defect in them.

**Checks that passed:**
- **(1a)** The averaging bound gives a(1 − q/N) ≤ 1/3 with a ≥ 2/3, so q ≥ N/2. The matching algorithm (query a random ceil(N/2)-subset of prefixes, otherwise answer 'empty' with probability 2/3) succeeds with probability exactly 2/3 on f_empty and at least 2/3 on every f_w.
- **(1b)** A deterministic strategy is correct on at most |S_D| + 1 values of w, which gives q ≥ ceil(2N/3) − 1. The algorithm achieves success probability (m+1)/N = ceil(2N/3)/N ≥ 2/3. The edge cases N = 2 and N = 3 check out.
- **(1c)** |S_D| ≤ qd, and the two proofs carry over unchanged.
- **(2)** The threshold-test reduction is correct. The binary-search invariant halves the candidate interval to at most ceil(n/2), and the leaf-count lower bound for deterministic strategies holds. I checked computationally that the search recovers k with at most ceil(log2 L) queries, for s = 2, all L ≤ 199 and all k (empirical).
- **(3a)** Samples drawn independently of w can be drawn in advance, which turns the extractor into a pure query strategy with m + q queries. Also, the prefix events partition X, so the p_w sum to 1.
- **(3b)** The geometric waiting-time bound and the ln3/p sample count are correct.

**Defects in (3c):**

1. **The "iff" is false in the 'only if' direction.**
   - Take p = s^(−k/2). Then the stated ratio (ceil(2N/3) − 1)/(ceil(ln3/p) + ceil(log2 L)) is about s^(k/2), which is exponential in k, yet p is not s^(−o(k)).
   - Numerically, log_s(ratio)/k = 0.41, 0.46, 0.48, 0.49 for k = 10, 20, 40, 80 (s = 2, L = k).
   - The correct condition is 1/p ≤ s^((1−c)k) for some constant c > 0.

2. **The claim that the separation is a property of the correlation p_w is overstated.**
   - Example: let L ≥ 2k and let μ_w be the point mass on a negative string σ(w)‖w‖pad.
   - Then p_w = 0 for every w, yet one labelled sample reveals w exactly, while query-only recovery needs about 2N/3 queries.
   - Mixing in some uniform mass gives a version with p > 0 but tiny, and the gap stays exponential.
   - So the actual cost gap depends on how much information about w the family (μ_w) carries, not on the positive mass p_w. The ln3/p bound is only an upper bound on the sample-assisted cost, and the claim never proves a matching lower bound for w-dependent channels.
   - The weaker direction stated in the claim, that w-independent μ gives no advantage and that p > 1/N for all w forces μ_w to depend on w, is correct.

**Suggested fix:** restate (3c) as one-directional: if p ≥ s^(−(1−c)k), the separation is at least s^(Ω(k)). Separately note that dependence of μ_w on w is necessary for any advantage (by 3a), but a large p_w is not necessary.

**Prior art:** the claim makes no novelty claim. Parts (1a)/(1b) are the classical membership-query lower bound for singleton-like classes (combination lock, needle in a haystack). I did not re-retrieve those references in this task.

### v3 (claimed_theorem, task T12, 2026-11-28 19:23 UTC)

**Statement.** Write N = s^k. All query counts are worst-case counts of membership queries of a (possibly randomised, adaptive) extractor. Parts (1a), (1b), (1c), (2), (3a), (3b) are unchanged from v2 (the v2 review re-derived them). Part (3c) of v2 is WITHDRAWN (its 'exactly when / iff' was false, and its conclusion that the separation is a property of the positive mass p_w was overstated) and replaced by the one-directional (3c) plus the new (3d), (3e), (3f) below.

(1a) Distinguishing, tight. A query-only extractor with at most q queries that outputs 'empty' w.p. >= 2/3 on f_empty and 'non-empty' w.p. >= 2/3 on every f_w has q >= N/2; ceil(N/2) queries suffice.

(1b) Recovery, tight. A query-only extractor with at most q queries that outputs w w.p. >= 2/3 on f_w for every w has q >= ceil(2N/3) - 1; that many suffice. Averaged form used later: for ANY distribution over deterministic strategies with at most Q queries (no correctness assumed), avg_w P(output = w on f_w) <= (Q + 1)/N.

(1c) Bounded overlap. For distinct non-empty A_1..A_N in an arbitrary X with every x in at most d of them, f_i = indicator of A_i: distinguishing needs q >= N/(2d), recovery needs q >= (2N/3 - 1)/d. Nothing is claimed for large d.

(2) One positive sample. Given x* with f_w(x*) = 1: if k is known, w = x*[1..k] with 0 queries; if k in {1..L} is unknown, ceil(log2 L) queries suffice (binary search) and no deterministic strategy does better in the worst case.

(3) Labelled-sample channel: i.i.d. pairs (x, f_w(x)), x ~ mu_w. Let A_w = {x : w is a prefix of x}, p_w = mu_w(A_w).
 (3a) If mu_w = mu for all w, samples give no advantage: m samples plus q queries with success >= 2/3 for every w force m + q >= ceil(2N/3) - 1. Also sum_w p_w = 1, so min_w p_w <= 1/N.
 (3b) If p_w >= p > 0 for every w, then ceil(ln 3/p) samples plus ceil(log2 L) queries recover w w.p. >= 2/3 for every w.
 (3c) SUFFICIENT condition for a large gap (one direction only). Suppose p_w >= p for every w, with p >= N^(-(1-c)) for some c in (0,1], and log2 L <= N^(1-c). Let Q* be the least query-only recovery cost and C* the least sample-assisted recovery cost (samples + queries). Then Q*/C* >= (ceil(2N/3) - 1)/(ceil(ln 3/p) + ceil(log2 L)) >= N^c/13. No converse in terms of p is claimed; (3f) shows none exists.
 (3d) NECESSARY condition, in terms of total-variation dependence on w. Let (mu_w) be an arbitrary family, nu any distribution on X not depending on w, and eps = (1/N) sum_w TV(mu_w, nu). Any extractor using at most m samples and q queries satisfies avg_w P(output = w on f_w) <= (m + q + 1)/N + m*eps. Hence if it succeeds w.p. >= 2/3 for every w then m + q >= min(N/2 - 1, 1/(6 eps)) (second term read as infinity if eps = 0). Corollary: if N >= 7 and some sample-assisted extractor has cost C with (ceil(2N/3) - 1)/C >= R >= 2, then eps >= R/(4N) for every reference nu. (3a) is the case eps = 0 up to constants.
 (3e) (3b) and (3d) match on a natural family. For mu_w = (1 - p)*U + p*U_w (U uniform on X, U_w uniform on A_w, p in (0,1]): p_w = p + (1-p)/N >= p and TV(mu_w, U) = p(1 - 1/N) <= p, so min(N/2 - 1, 1/(6p)) <= C* <= ceil(ln 3/p) + ceil(log2 L). Thus C* = Theta(1/p) whenever log2 L <= 1/p <= 3N - 6.
 (3f) The positive mass p_w is NOT the operative quantity. Assume k known. Let sigma be a fixed-point-free bijection of Sigma^k (cyclically shift the first symbol) and mu_w the point mass on sigma(w) followed by a fixed padding. Then p_w = 0 for every w (every sample is labelled bot), yet one sample and zero queries recover w = sigma^{-1}(x[1..k]) with certainty: gap ceil(2N/3) - 1 versus 1 with p = 0. Conversely large eps is not sufficient: if mu_w depends only on the first symbol of w, eps can be >= 1/2 - 1/N... (precisely: >= (1 - 1/s) for point masses indexed by the first symbol) while samples reveal only that symbol and recovery still costs >= ceil(2(N/s)/3) - 1 queries-plus-samples-beyond-the-first-symbol; this last remark is an illustration, and no exact characterisation of C* for general families (mu_w) is claimed.

Reading for the mission (interpretation, not a theorem): membership queries cannot cheaply substitute for a sample channel whose distribution carries information about the engine's hidden guard; the advantage is bounded above by how far the channel is from every engine-independent distribution (3d) and is realised when the channel puts non-negligible mass on accepted inputs (3b,3c), but accepted mass is only one way to carry that information (3f).

Novelty: none claimed. (1a)/(1b) are the classical needle-in-haystack / combination-lock membership-query bound; (3d) is a standard coupling/TV (Le Cam style) argument. I did not retrieve sources for these attributions in this task.

**Definitions.** Sigma is a finite alphabet with |Sigma| = s >= 2; k >= 1; L >= k; X = Sigma^L; N = s^k. For w in Sigma^k the engine f_w : X -> {1, bot} has f_w(x) = 1 iff x[1..k] = w, else bot. f_empty returns bot everywhere. A_w = {x in X : x[1..k] = w}. A membership query submits x in X and receives the engine's output. A query-only extractor is an adaptive, possibly randomised algorithm whose only access to the engine is membership queries; formally a probability distribution over deterministic adaptive query strategies (decision trees) each making at most q queries. The all-bot transcript of a deterministic strategy D is the run of D in which every answer is bot. A positive sample is x* with f_w(x*) = 1. A labelled-sample channel with family (mu_w) returns i.i.d. pairs (x, f_w(x)), x ~ mu_w, unit cost per sample; draws are independent of the extractor's coins and actions. A sample-assisted extractor may interleave at most m sample draws and at most q membership queries adaptively; its cost is m + q. 'Recovers w' / 'succeeds' means: outputs exactly w. Q* = least q such that some query-only extractor outputs w w.p. >= 2/3 on f_w for every w. C* (for a given family (mu_w)) = least m + q such that some sample-assisted extractor does so. TV(P, Q) = sup_E |P(E) - Q(E)|. U = uniform distribution on X; U_w = uniform distribution on A_w. avg_w = average over w uniform in Sigma^k. For (1c): X arbitrary, A_1..A_N distinct non-empty subsets, d = max_x |{i : x in A_i}|, f_i(x) = 1 iff x in A_i.

**Assumptions.** (i) Lower bounds (1a),(1b),(1c),(3a),(3d): the extractor has no source code, documentation or side information about w beyond the stated channels. The extractor may know the family (mu_w) and nu. Bounds are information-theoretic, count worst-case numbers of samples and queries (expected-count variants not claimed), and require success probability >= 2/3 for every w.
(ii) (2): one positive sample is given, s >= 2, k >= 1.
(iii) (3b),(3c): the environment supplies samples with p_w >= p for every w; this is an assumption about the environment, not derivable from the engine class. (3c) additionally assumes p >= N^(-(1-c)), c in (0,1], and log2 L <= N^(1-c).
(iv) (3d): (mu_w) arbitrary; nu is any single distribution on X independent of w; samples are i.i.d. and independent of the extractor's coins. The corollary assumes N >= 7 and R >= 2.
(v) (3f): k is known to the extractor and it knows sigma and the padding convention.
(vi) Everything except (1c) is for the prefix-guard class only. No claim is made for general capability classes, and no exact characterisation of C* for general (mu_w) is claimed: (3c) is sufficient-only, (3d) is necessary-only, and they meet (up to constants and the additive log2 L) only on the mixture family of (3e).

**Argument.** Setup. A randomised extractor is a distribution over deterministic strategies D with at most q queries. S_D = set of length-k prefixes of the queries on D's all-bot transcript; |S_D| <= q. If w is not in S_D, D on f_w follows the all-bot transcript (induction on query index), so its output on f_w equals its output on the all-bot transcript.

(1a) Let a = P_D(D says 'empty' on the all-bot transcript) >= 2/3 (correctness on f_empty). If q >= N done; else a strategy that says 'empty' on all-bot says 'non-empty' on f_w only for w in S_D, a fraction <= q/N. So avg_w P('non-empty' on f_w) <= a q/N + 1 - a <= 1 - (2/3)(1 - q/N); this must be >= 2/3, giving q >= N/2. Tightness: query m = ceil(N/2) uniformly random distinct prefixes; on a hit say 'non-empty'; else say 'empty' w.p. 2/3. On f_w: m/N + (1 - m/N)/3 >= 2/3.

(1b) D outputs a fixed guess g_D on the all-bot transcript, so D is correct on at most |S_D| + 1 <= q + 1 values of w; hence avg_w P(correct) <= (q + 1)/N for any distribution over such D (this is the averaged form; it uses no correctness assumption). Correctness for all w gives (q+1)/N >= 2/3, q >= ceil(2N/3) - 1. Tightness: query m = ceil(2N/3) - 1 random distinct prefixes; on a hit output it; else output a uniformly random unqueried prefix: success (m + 1)/N >= 2/3.

(1c) Same with S_D = {i : some all-bot query lies in A_i}, |S_D| <= q d.

(2) w = x*[1..k]; only k unknown. For a query x let delta(x) = first position where x differs from x* (L + 1 if none). f_w(x) = 1 iff delta(x) > k. So each query is a threshold test on k, and threshold t in {1..L} is realised by changing symbol t of x* (s >= 2). Binary search with invariant k in [lo, hi], lo = 1, hi = L, mid = floor((lo+hi+1)/2), answer bot => lo = mid, else hi = mid - 1: ceil(log2 L) queries. Lower bound: one bit per answer, L candidates. (Empirical checks by me for s in {2,3}, L <= 7, and by the v2 reviewer for s = 2, L <= 199.)

(3a) If mu is w-independent, the draws are independent of w and each label equals the answer to the membership query on that draw. Conditioning on draws and coins gives a deterministic strategy with at most m + q queries; apply (1b) averaged form: avg_w P(correct) <= (m + q + 1)/N. The sets A_w partition X, so sum_w p_w = 1.

(3b) P(no positive in m samples) = (1 - p_w)^m <= exp(-p m) <= 1/3 for m = ceil(ln 3/p); then apply (2).

(3c) Q* >= ceil(2N/3) - 1 by (1b) and C* <= ceil(ln 3/p) + ceil(log2 L) by (3b), giving the first inequality. Numerator: ceil(2N/3) - 1 >= N/3 (N = 2: 1 >= 2/3; N >= 3: 2N/3 - 1 >= N/3). Denominator: ln 3/p <= ln 3 * N^(1-c), so ceil(ln 3/p) <= ln 3 * N^(1-c) + 1; ceil(log2 L) <= N^(1-c) + 1; the sum is <= (ln 3 + 1) N^(1-c) + 2 <= (ln 3 + 3) N^(1-c) because N^(1-c) >= 1. Ratio >= (N/3)/((ln 3 + 3) N^(1-c)) = N^c/(3 ln 3 + 9) > N^c/12.3 > N^c/13. (Empirical grid check: s in {2,3,5}, k < 40 with N <= 1e15, c in {0.05,..,1}, several L: no violation; minimum of ratio/(N^c/13) observed 1.44.)

(3d) Fix an extractor with at most m samples and q queries. Because samples are i.i.d. and independent of the extractor's coins and actions, pre-drawing all m samples x = (x_1..x_m) at the start and handing them out on request does not change the distribution of the run. Fix w and coins r. All labels f_w(x_j) and all query answers are determined by w, so the indicator G_w(x, r) of 'output = w' is a deterministic function of (x, r). For any event, |P_{mu_w^m}(E) - P_{nu^m}(E)| <= TV(mu_w^m, nu^m) <= m TV(mu_w, nu) (subadditivity of TV over product measures, by a coordinatewise coupling and a union bound). Hence P(success on f_w with mu_w-samples) <= P(success on f_w with nu-samples) + m TV(mu_w, nu). Average over w: the first term averages to at most (m + q + 1)/N by the proof of (3a) applied to the w-independent channel nu (that bound holds for every strategy); the second averages to m eps. If success >= 2/3 for every w: (m + q + 1)/N + m eps >= 2/3. Case m eps <= 1/6: m + q + 1 >= N/2. Case m eps > 1/6: m > 1/(6 eps), so m + q > 1/(6 eps). Thus m + q >= min(N/2 - 1, 1/(6 eps)). Corollary: with N >= 7, R >= 2: C <= (ceil(2N/3) - 1)/R <= (2N/3)/2 = N/3 < N/2 - 1, so the minimum is 1/(6 eps), C >= 1/(6 eps), eps >= 1/(6C) >= R/(6 * 2N/3) = R/(4N).

(3e) mu_w(A_w) = (1 - p)/N + p >= p. mu_w - U = p (U_w - U), so TV(mu_w, U) = p TV(U_w, U) = p (1 - 1/N) (the maximising event is A_w: U_w(A_w) - U(A_w) = 1 - 1/N). Apply (3d) with nu = U (eps <= p) and (3b). 1/(6p) <= N/2 - 1 iff 1/p <= 3N - 6. (Empirical: for N in {4,8,16,27,64}, p in {0,..,1}, m < 3N, q < N, the exact success probability of the strategy 'draw m samples, then query q unseen prefixes, then guess an unseen prefix' never exceeded (m+q+1)/N + m p(1 - 1/N), 108381 cases; and exhaustive search over all deterministic m=1,q=1 strategies at N=4 gave best average success 0.75, 0.775, 0.8, 0.825, 0.875 for p = 0, .1, .2, .3, .5 against bounds 0.75, 0.825, 0.9, 0.975, 1.125.)

(3f) sigma(w) != w, so the sampled x = sigma(w)||pad has prefix != w: label bot, p_w = 0. sigma is a bijection, so w = sigma^{-1}(x[1..k]) is determined by one sample. Consistency with (3d): the mu_w are point masses on N distinct points x_w, so for any nu, eps = avg_w (1 - nu({x_w})) >= 1 - 1/N, and (3d) only requires (1 + 0 + 1)/N + (1 - 1/N) >= 2/3, true. This example is the v2 reviewer's counterexample (simplified to need only L >= k). The 'large eps not sufficient' remark: if mu_w depends only on w_1, then conditional on the samples the posterior over w given w_1 is unchanged, and the (1b) argument applied within the N/s guards sharing w_1 (granting w_1 for free) gives m' >= ceil(2(N/s)/3) - 1 membership-type interactions; it is offered only as an illustration that neither p nor eps alone characterises C*.

Changes from v2 in response to the review: (i) the false 'exactly when p >= s^(-o(k))' is removed; (3c) is now a one-way implication with the reviewer's corrected threshold p >= N^(-(1-c)) and an explicit constant; (ii) the claim that the separation is 'a property of the correlation p_w' is withdrawn and replaced by a proved necessary condition in total variation (3d), a family on which necessary and sufficient conditions meet (3e), and the reviewer's p = 0 example as an explicit part of the statement (3f).

**Falsifier verdict (T13): survived** · novelty: likely_known

I made a serious attempt to break v3 and found no mathematical defect. I focused on the new parts (3c)–(3f). Parts (1a)–(3b) are unchanged from v2, which I re-derived in the earlier review.

**(3c) holds.** It now states only one direction: the sufficient condition.
- The chain ceil(ln3/p) + ceil(log2 L) ≤ (ln3 + 3)·N^(1−c) uses N^(1−c) ≥ 1, which is valid.
- The numerator bound ceil(2N/3) − 1 ≥ N/3 holds for every N ≥ 2.
- The constant is 3·ln3 + 9 ≈ 12.30, which is below 13.
- C* ≥ 1 for N ≥ 2, so the ratio is well defined.

**(3d) holds.**
- Drawing all samples in advance is legitimate because samples are i.i.d. and independent of the extractor's coins. After that, success is a deterministic function of (samples, coins) for each fixed w.
- The bound TV(mu_w^m, nu^m) ≤ m·TV(mu_w, nu) is the standard product bound.
- With a nu-channel, the run reduces to a strategy with m + q queries, so the averaged form of (1b) gives (m+q+1)/N.
- Case split: if m·eps ≤ 1/6, then m + q ≥ N/2 − 1. Otherwise m > 1/(6·eps).
- Corollary: C ≤ (ceil(2N/3) − 1)/R ≤ N/3, and N/3 < N/2 − 1 exactly when N > 6. This forces eps ≥ 1/(6C) ≥ R/(4N). The hypothesis N ≥ 7 is the right one.
- On the (3e) family, the corollary's order (eps of order R/N) is actually achieved, so it is not vacuous.

**(3e) holds.**
- mu_w − U = p(U_w − U), so TV(mu_w, U) = p(1 − 1/N), and p_w = p + (1 − p)/N.
- The lower bound min(N/2 − 1, 1/(6p)) and the upper bound from (3b) give Theta(1/p) in the stated range.

**(3f) holds.**
- Cyclically shifting the first symbol has no fixed point when s ≥ 2. So p_w = 0 for every w, yet one sample determines w.
- For point masses indexed by w_1, eps ≥ 1 − 1/s for every nu.
- The illustration is valid, and in fact stronger than worded: give w_1 to the extractor for free. Within the N/s-element subclass the channel no longer depends on w, so (3a) gives m + q ≥ ceil(2(N/s)/3) − 1 with all samples and queries counted.

**Computational check (empirical, small cases only).** I computed the exact optimal average success (samples drawn first, then adaptive queries, then the most-probable guess) and compared it with (m+q+1)/N + m·eps. Here eps was minimised over nu by a linear program.
- Settings: (s,k,L) ∈ {(2,2,2), (2,2,3), (3,1,2), (2,1,3)}, several (m,q) pairs with m + q ≤ 3, and 40 random families each (Dirichlet and point-mass).
- The bound was never violated. The largest value of (success − bound) was 1e−16, so the bound is attained exactly in some cases.

**Wording problems only, not errors:**
- (3f) contains a garbled fragment, "eps can be >= 1/2 − 1/N...". Only the stated "precisely ≥ 1 − 1/s" should remain.
- The phrase "queries-plus-samples-beyond-the-first-symbol" is ambiguous. The bound holds with all m + q counted.
- The (3d) bound uses the loose additive m·TV term. That is deliberate looseness, not a mistake.

**Scope caveat.** Everything is specific to the prefix-guard class, except (1c). The "Reading for the mission" paragraph is interpretation, as the claim itself says.

**Prior art.** None is claimed. (1a)/(1b) are the classical combination-lock / singleton membership-query lower bound, and (3d) is a standard Le Cam / total-variation argument. I did not retrieve sources in this task, so these attributions are unverified, and the novelty label "likely_known" is my judgement rather than a sourced finding.

## H3 — Verification independence: a verifier whose evidence is independent of the target given the proposer's state gives zero correctness lift

Status: **survived_review** (version 1)

### v1 (claimed_theorem, task T9, 2026-11-28 19:30 UTC)

**Statement.** (a) No lift. Under (CI), a is independent of tau given S, and P(C | S, a=1) = P(C | S) a.s. on {P(a=1|S) > 0}.
(b) Simulability. Under (CI), let Q(.|s) be the law of a given S=s and draw a' from Q(.|S) with fresh coins. Then (tau, S, c, a') has the same law as (tau, S, c, a); so P(C | a=1) = P(C | a'=1): any marginal lift is selection on S reproducible by the proposer alone.
(c) Without (CI): E|P(C | S, a) - P(C | S)| <= sqrt(I(tau; a | S)/2) <= sqrt(I(tau; E_V | S)/2).
(d) Misread spec, two-point form. If the law of (S, E_V) is the same under tau = tau0 and tau = tau1 and no candidate is Good for both, then for all g, V: P_tau0(a=1, not C) + P_tau1(a=1, not C) >= p_acc (the common acceptance probability).
(e) Reference parity. If E_V = (x_1..x_n, r(x_1)..r(x_n)) with r a function of S (frozen current engine readable by the proposer, or tests derived from the same spec reading) and (x_i) independent of tau given S, then (CI) holds: such replay certifies only relations between c and S (consistency, non-regression), not Good-ness w.r.t. tau beyond P(C|S).
Not claimed: that tests are useless (if Good depends only on (c,S), a (CI) verifier can decide it). Novelty: none; data processing + Pinsker + Le Cam two-point.

**Definitions.** All random variables discrete on one probability space. tau: target (unknown ground truth). S: the proposer's complete state (spec text, its reading of it, source code, own samples, private coins). Candidate c = g(S). E_V: verifier's evidence. R_V: verifier's coins, independent of (tau, S, E_V). Verdict a = V(c, E_V, R_V) in {0,1}. Good: a fixed relation between candidates and targets (e.g. 'engine extended by c is sound for tau'); C = {(c, tau) in Good}. I(.;.|.) conditional mutual information in nats. (CI): E_V conditionally independent of tau given S.

**Assumptions.** Discrete variables; R_V independent of (tau,S,E_V); c is a function of S. 'Simulable' is information-theoretic, not computational. (d) assumes targets tau0, tau1 with the same conditional law of (S, E_V), and no candidate Good for both. (e) assumes the reference r is a function of S and the test inputs are conditionally independent of tau given S.

**Argument.** (a) Given S=s, a is a function of (E_V, R_V). P(e, r, t | s) = P(r) P(e, t | s) = P(r) P(e|s) P(t|s) by independence of R_V and (CI); so (E_V,R_V), hence a, is independent of tau given S. C is a function of (S, tau): P(C | s, a=1) = sum_t 1[(g(s),t) in Good] P(t | s, a=1) = sum_t 1[..] P(t|s) = P(C|s).
(b) By (a), P(t, s, a=x) = P(s)P(t|s)Q(x|s) = P(t, s, a'=x); c = g(S).
(c) For fixed s and value x of a: |P(C|s,x) - P(C|s)| <= TV(P_{tau|s,x}, P_{tau|s}) <= sqrt(KL/2) (Pinsker). Average over x and s with Jensen (sqrt concave): <= sqrt(I(tau; a | S)/2). Given S, a is a function of (E_V,R_V): I(tau; a|S) <= I(tau; E_V,R_V|S) = I(tau;E_V|S) + I(tau;R_V|S,E_V) = I(tau;E_V|S).
(d) (c,a) is a function of (S,E_V,R_V), which has the same law P under both targets. Sum_i P_{tau_i}(a=1, (c,tau_i) not Good) = sum_{c0} P(c=c0,a=1)(1[c0 bad for tau0] + 1[c0 bad for tau1]) >= sum_{c0} P(c=c0,a=1) = p_acc.
(e) Given S=s, r is fixed, so E_V is a function of (x_i), independent of tau given S.

**Falsifier verdict (T14): survived** · novelty: known

I found no defect in H3 v1. I re-derived each part by hand:
(a) Under (CI), and with R_V independent of (tau,S,E_V), the pair (E_V,R_V) is independent of tau given S. Because c=g(S), a is a function of (E_V,R_V) given S, so a is independent of tau given S. C is a function of (S,tau), so P(C|S,a=1)=P(C|S). Correct.
(b) Follows directly from the factorisation P(t,s,a=x)=P(s)P(t|s)Q(x|s). Correct.
(c) A difference in the probability of an event is at most the TV distance, TV <= sqrt(KL/2) by Pinsker, and Jensen applied to sqrt gives E[sqrt(KL/2)] <= sqrt(E KL/2) = sqrt(I(tau;a|S)/2). Data processing plus the chain rule, using I(tau;R_V|S,E_V)=0, finishes it. Correct. I also checked it numerically on 3000 random discrete instances without (CI): there were 0 violations, and the worst LHS/bound ratio was 0.997, so the bound is nearly tight.
(d) Le Cam's two-point argument. Correct, given that R_V's law does not depend on tau.
(e) Given S, E_V is a function of the inputs (x_i). Correct.

These are caveats, not refutations:
- In (b), 'reproducible by the proposer' assumes the proposer knows P(a|s). The claim already says this is information-theoretic only.
- (d) needs P(tau=tau_i)>0, or else tau has to be read as a parameter.
- Since a is binary, the bound in (c) can never exceed sqrt(ln2/2) ≈ 0.589.
- The results are close to immediate once (CI) is assumed. Whether they matter depends on whether (CI) actually holds. (e) covers only references that are functions of S. Test writers whose model carries information about tau that is not in S break (CI), and so do verifiers with access to real traffic or the real system. In those cases only (c) applies.

Novelty: none. This is standard data processing, Pinsker and Le Cam, which matches what the claim says about itself.

## H4 — Knowledge-acquisition rate bound: sound coverage gain on an L-ary gap is at most (information received)/(log L minus Fano slack), heaviest cells first

Status: **survived_review** (version 2)

### v1 (claimed_theorem, task T9, 2026-11-28 19:30 UTC)

**Statement.** (a) Zero-error learner (P(g_j not in {bot,tau_j}) = 0): P(commit_j) <= I_j / log2 L; E[Cov] <= sum_j q_j I_j / log2 L.
(b) d-calibrated learner (posterior error at every commit <= d < 1 - 1/L): P(commit_j) <= I_j / D(d,L).
(c) Any learner, lam > 1/(L-1): E[per-cell utility_j] <= min(1, I_j / D(1/(1+lam), L)).
(d) sum_j I_j <= I. Hence E[Cov] <= Top(I / log2 L) <= q_1 I / log2 L in (a), and E[Util] <= Top(I / D(1/(1+lam),L)) in (c). The bound is concave in I: marginal coverage per bit follows the mass ordering of gap cells.
(e) Channels. (i) n labelled samples: I_j = (1 - (1-q_j)^n) log2 L, and E[Cov] <= sum_j q_j (1 - (1-q_j)^n) is attained. (ii) Closed loop (Z independent of tau): I = 0; zero-error learners never commit; for lam > 1/(L-1) no learner has positive expected utility. (iii) If Z = (omega, a_1..a_T), omega independent of tau, at most m ones: I <= m log2(T+1), so accept/reject gate bits cannot supply more than O(m log T) bits of knowledge.
Novelty: none; Fano + chain rule per cell.

**Definitions.** The gap region of the current engine is partitioned into M cells with masses q_1 >= ... >= q_M > 0. tau_j in {1..L} is the correct label of cell j (L >= 2); tau = (tau_1..tau_M). Z: all evidence available to the learner (any random variable). R: learner's coins, independent of (tau, Z). Output per cell g_j = G_j(Z,R) in {1..L} or bot; 'commit' means g_j != bot. I_j = I(tau_j; Z), I = I(tau; Z), in bits. Cov = sum_j q_j 1[g_j = tau_j]. Util = sum_j q_j (1[g_j = tau_j] - lam 1[g_j not in {bot, tau_j}]). h = binary entropy in bits. D(d,L) = log2 L - h(d) - d log2(L-1) for 0 <= d < 1 - 1/L. Top(m) = q_1 + ... + q_floor(m) + (m - floor(m)) q_{floor(m)+1}, capped at sum of all q_j.

**Assumptions.** (A) Prior: tau_1..tau_M independent, each uniform on {1..L} (average-case statement over this prior). (B) Cells and masses fixed and known. (C) R independent of (tau,Z). (c) needs lam > 1/(L-1). (e-i): sample inputs i.i.d. from mu, independent of tau, cell of each input observable. (e-iii): omega independent of tau; bit string of length T with at most m ones.

**Argument.** W = (Z,R); I(tau_j;W) = I_j, I(tau;W) = I since R is independent of (tau,Z).
(a) At a commit point w (positive probability), zero error forces the posterior of tau_j to be a point mass: H(tau_j|W=w) = 0; elsewhere <= log2 L. So H(tau_j|W) <= P(g_j = bot) log2 L, and I_j = log2 L - H(tau_j|W) >= P(commit_j) log2 L.
(b) Fano on the posterior at a commit point with error e_w <= d: H(tau_j|W=w) <= phi(e_w), phi(e) = h(e) + e log2(L-1), increasing on [0, 1-1/L]; so <= phi(d). H(tau_j|W) <= P(commit) phi(d) + (1-P(commit)) log2 L, giving I_j >= P(commit) D(d,L).
(c) d = 1/(1+lam) < 1 - 1/L. Conditional expected utility of a commit at w is 1 - (1+lam) e_w: <= 0 if e_w > d, <= 1 otherwise. So E[utility_j] <= P(commit and e_W <= d); the learner committing exactly on that event is d-calibrated; apply (b).
(d) I(tau;Z) = sum_j [H(tau_j | tau_<j) - H(tau_j | Z, tau_<j)] >= sum_j [H(tau_j) - H(tau_j|Z)] by independence and conditioning-reduces-entropy. Maximising sum q_j p_j over 0 <= p_j <= 1, sum p_j <= I/D is greedy: Top(I/D).
(e) (i) Given inputs (independent of tau), labels reveal tau_j iff cell j is hit, else nothing about tau_j; P(hit_j) = 1-(1-q_j)^n. Committing on hit cells is zero-error with E[Cov] = sum q_j P(hit_j). (ii) from (a),(c). (iii) I(tau;Z) = I(tau;omega) + I(tau;a|omega) <= H(a) <= log2 sum_{i<=m} C(T,i) <= m log2(T+1).
Why lam > 1/(L-1) is needed: L=2, lam=1, binary symmetric channel flip 0.25 gives utility 0.5 with 0.189 bits.

**Falsifier verdict (T15): gaps_found** · novelty: known

Mathematical core (a)-(d): I could not break it. Each step is valid under (A)-(C).
- The step I(tau_j;W) = I_j holds because R is independent of (tau,Z).
- A zero-error commit forces the posterior to be a point mass (a.s.).
- Fano at each w uses phi(e) = h(e) + e log2(L-1), which is increasing on [0, 1-1/L].
- In (c), the reduction to a d-calibrated sub-learner with d = 1/(1+lam) is sound, and d < 1-1/L exactly when lam > 1/(L-1).
- The superadditivity sum I_j <= I holds for independent tau_j.
- The greedy Top bound is correct, and Top(m) <= q_1 m holds.
- The m log2(T+1) bound in (e)(iii) holds.
- The boundary example (L=2, lam=1, BSC with flip 0.25: utility 0.5 from 0.189 bits) checks out. As the flip probability tends to 1/2, utility per bit is unbounded, so lam > 1/(L-1) is genuinely needed.
Numerical check: I searched adversarially over channels with L = 2..5, a range of lam, and |Z| up to 8. The largest value of U·D/I_j found was 0.84, so (c) was never violated, but it is not tight.

Gaps:
1. (e)(i) is wrong as stated without qualification. 'E[Cov] <= sum_j q_j(1-(1-q_j)^n)' holds only for zero-error learners. With n=0 and L=2, a uniform guesser gets E[Cov] = sum q_j/2 > 0, which beats the bound. The statement must be restricted to zero-error learners, or switched to the utility version (c).
2. (a) and (d) depend essentially on prior (A). With a correlated prior (all tau_j equal, Z = tau_1) we get sum I_j = M log2 L but I = log2 L, so (d) fails. (a) also needs uniform marginals. The 'bits of knowledge' accounting therefore applies only to a structureless, No-Free-Lunch world. That is exactly the regime where a coding agent's or engine's inductive bias gives no help, so as a limitation result for evolution engines it says nothing about structured domains.
3. (e)(ii) is true by definition: 'closed loop' is defined as Z independent of tau. Whether real execution or self-play loops satisfy this is not addressed.
4. (e)(iii) assumes a fixed T and that the gate's only output is pure accept/reject bits. With an adaptive stopping time the length also leaks information, which changes constants only. Richer verifier outputs such as traces or logs are not covered.

Novelty: known. This is Fano plus the chain rule, essentially a No-Free-Lunch / information lower bound. The gate-bit bound mirrors the transcript-compression arguments of adaptive data analysis (e.g. Blum & Hardt, The Ladder, arXiv:1502.04585). This matches the claim's own 'Novelty: none'.

### v2 (claimed_theorem, task T19, 2026-11-28 20:46 UTC)

**Statement.** Version 2 drops the independent-uniform prior from the main results and counts prior structure explicitly as bits. All statements are average-case over the true prior P of tau; no novelty is claimed (Fano + chain rule + data processing).

Let K = M log2 L - H(tau) (prior redundancy: marginal non-uniformity plus all correlation between cells), K_j = log2 L - H(tau_j), I = I(tau;Z), I_j = I(tau_j;Z).

(a) Zero-error learner (P(g_j not in {bot,tau_j}) = 0 for all j), ARBITRARY joint prior:
  per cell: P(commit_j) <= min(1, (K_j + I_j)/log2 L);
  jointly: sum_j P(commit_j) <= (K + I)/log2 L, equivalently E[#abstained cells] >= H(tau|Z)/log2 L;
  hence E[Cov] <= Top((K + I)/log2 L).
(b) d-calibrated learner (posterior error at every commit point <= d < 1 - 1/L), arbitrary prior:
  P(commit_j) <= (K_j + I_j)/D(d,L); sum_j P(commit_j) <= (K + I)/D(d,L).
(c) Any learner, lam > 1/(L-1), arbitrary prior, d = 1/(1+lam):
  E[utility_j] <= min(1, (K_j + I_j)/D(d,L)); E[Util] <= Top((K + I)/D(d,L)).
  The bound is NOT claimed tight in (c) (it is attained in (a), e.g. by erasure-type evidence).
(d) Special case (A) (tau_j independent uniform): K = K_j = 0 and sum_j I_j <= I, recovering v1: E[Cov] <= Top(I/log2 L) <= q_1 I/log2 L for zero-error learners. For general priors sum_j I_j <= I is FALSE; the correct inequality is sum_j (K_j + I_j) <= K + I, i.e. sum_j I_j <= I + C(tau) where C(tau) = sum_j H(tau_j) - H(tau) is the prior's total correlation.
(e) Channels.
 (i) [under (A)] n i.i.d. labelled samples. Every learner: E[Cov] <= sum_j q_j [p_j + (1-p_j)/L], p_j = 1-(1-q_j)^n (attained by guessing on unhit cells). Zero-error learners: E[Cov] <= sum_j q_j p_j (attained). Any learner with lam > 1/(L-1): E[Util] <= sum_j q_j p_j (attained). (v1 wrongly stated the middle bound for all learners.)
 (ii) Interaction decomposition (replaces the definitional 'closed loop' item). Let S be everything the system holds before the episode (engine code, corpora, the agent's weights), R private coins independent of (tau, S), and let the episode be T rounds in which the learner computes anything it likes from (S, R, Y_<t) (running the engine, self-play, generating tests, mutation, compilation) and then receives an external response Y_t. With Z = (S, Y_1..Y_T):
   I(tau;Z,R) = I(tau;S) + sum_t I(tau; Y_t | S, R, Y_<t) <= I(tau;S) + sum_t H(Y_t | S, R, Y_<t).
  In particular any round whose response is a (possibly randomised, with noise independent of tau given the past) function of (S,R,Y_<t) contributes exactly 0, whatever its length: execution traces, logs, self-play results and self-generated tests add no information about tau beyond I(tau;S). A purely internal loop therefore satisfies coverage bounds (a)-(c) with I replaced by I(tau;S): it can convert latent knowledge already in S (plus prior structure K) into coverage, and nothing else. I(tau;S) may be large (e.g. a pretrained model's weights); the claim is NOT that internal loops are useless.
 (iii) Gate bits with adaptive stopping. If the external responses are accept/reject bits, the episode stops at an adaptive time T' <= T_max, and at most m accepts occur, then sum_t I(tau;Y_t|past) <= (m+1) log2(T_max + 2). If instead round t returns a symbol from an alphabet of size B_t (rich verifier output), the contribution is <= E[sum_{t<=T'} log2 B_t] + log2(T_max+1), and more precisely only its tau-dependent part I(tau;Y_t|past) counts.
Consequence: sound coverage gained in an episode <= Top((K + I(tau;S) + external tau-dependent bits)/D).
Scope limit (stated, not hidden): the bound is vacuous when K + I(tau;S) >= M*D, e.g. for a single fixed tau; it constrains a learner only relative to a class/prior of possible worlds that it must serve.

**Definitions.** The gap region of the current engine is partitioned into M cells with masses q_1 >= ... >= q_M > 0 (sum <= 1). tau_j in {1..L} is the correct label of cell j (L >= 2); tau = (tau_1..tau_M) has an arbitrary joint prior P unless (A) is invoked. Z: all evidence available to the learner (any random variable on a finite or countable alphabet). R: learner's coins. W = (Z,R). Output per cell g_j = G_j(W) in {1..L} or bot (deterministic function of W); 'commit_j' means g_j != bot. Posterior error at a commit point w: e_w = P(tau_j != g_j(w) | W = w). Entropies and mutual informations in bits. Cov = sum_j q_j 1[g_j = tau_j]. Util = sum_j q_j (1[g_j = tau_j] - lam 1[g_j not in {bot, tau_j}]); utility_j is the bracket. h = binary entropy. phi(e) = h(e) + e log2(L-1). D(d,L) = log2 L - phi(d) for 0 <= d < 1 - 1/L (D > 0 there; D(0,L) = log2 L). Top(x) = q_1 + ... + q_floor(x) + (x - floor(x)) q_{floor(x)+1}, capped at sum_j q_j (and Top(x)=sum q_j for x >= M). K = M log2 L - H(tau); K_j = log2 L - H(tau_j); C(tau) = sum_j H(tau_j) - H(tau) >= 0; note K = sum_j K_j + C(tau).

**Assumptions.** (B) Cells and masses are fixed and known to the learner. (C) R is independent of (tau, Z) [in (e)(ii): of (tau, S), and the external responder does not see R except through the learner's queries, which are functions of (S,R,Y_<t)]. (a)-(c): arbitrary joint prior on tau; all probabilities are over tau ~ P, the evidence and R. (c) needs lam > 1/(L-1). (A) [only for (d) special case and (e)(i)]: tau_1..tau_M independent, each uniform on {1..L}. (e)(i): sample inputs i.i.d. from mu with cell masses q_j, independent of tau; cell of each input observable; each sample reveals the true label of its cell. (e)(iii): T_max is a fixed deterministic cap on rounds; m a deterministic cap on the number of accepts. Finite alphabets throughout.

**Argument.** Preliminaries. Since R is independent of (tau,Z): I(tau;W) = I(tau;Z) = I and I(tau_j;W) = I_j.

Per-point Fano. At a commit point w with posterior error e_w <= d < 1-1/L: H(tau_j | W=w) <= phi(e_w) <= phi(d), since Fano's inequality holds for any posterior and any guess, and phi is increasing on [0,1-1/L]. At any other w: H(tau_j|W=w) <= log2 L. Hence, with c_j = P(commit_j),
 (*) H(tau_j|W) <= c_j phi(d) + (1-c_j) log2 L = log2 L - c_j D(d,L).
Zero-error learners are the case d = 0 (posterior is a point mass at a.e. commit point), D = log2 L.

Per-cell bounds. H(tau_j|W) = H(tau_j) - I_j, so (*) gives c_j D <= log2 L - H(tau_j) + I_j = K_j + I_j. This is (a),(b) per cell.

Joint bounds. Subadditivity: H(tau|W) <= sum_j H(tau_j|W). Left side = H(tau) - I. Right side <= M log2 L - D sum_j c_j by (*). So D sum_j c_j <= M log2 L - H(tau) + I = K + I. For d=0 this reads sum_j (1-c_j) log2 L >= H(tau|Z). Since also 0 <= c_j <= 1 and Cov <= sum_j q_j 1[commit_j] for a zero-error learner, E[Cov] <= max{sum q_j c_j : 0<=c_j<=1, sum c_j <= (K+I)/log2 L} = Top((K+I)/log2 L) (fractional knapsack with unit weights: greedy).

(c). Conditional on W=w with a commit, E[utility_j | w] = (1-e_w) - lam e_w = 1 - (1+lam) e_w, which is <= 0 if e_w > d = 1/(1+lam) and <= 1 otherwise; abstaining gives 0. So E[utility_j] <= P(commit_j and e_W <= d) =: p_j. The event is a function of w, so the learner that commits exactly on it is d-calibrated with d < 1-1/L iff lam > 1/(L-1); apply the per-cell and joint bounds to it: p_j <= (K_j+I_j)/D, sum p_j <= (K+I)/D, and E[Util] <= sum q_j p_j <= Top((K+I)/D).

(d). Under (A), H(tau) = M log2 L and H(tau_j) = log2 L so K = K_j = 0. In general sum_j I_j = sum_j H(tau_j) - sum_j H(tau_j|Z) <= sum_j H(tau_j) - H(tau|Z) = C(tau) + I. Counterexample to v1's inequality without (A): all tau_j equal and uniform, Z = tau_1: sum I_j = M log2 L, I = log2 L, C = (M-1) log2 L; the new bound gives sum c_j <= (K+I)/log2 L = M, attained.

(e)(i). Z = (x_1..x_n, labels). Under (A) and independence of inputs from tau, conditional on W=w the posterior of tau_j is a point mass if cell j was hit and uniform if not (tau_j is independent of the inputs, of R and of the other cells' labels). So at an unhit cell any committed guess is correct w.p. exactly 1/L: P(g_j = tau_j) <= p_j + (1-p_j)/L, giving the all-learner bound (attained: output revealed labels, guess elsewhere). A zero-error learner cannot commit on unhit cells (error 1-1/L > 0): E[Cov] <= sum q_j p_j, attained. With penalty lam, a commit on an unhit cell has conditional utility 1/L - lam(1-1/L) < 0 iff lam > 1/(L-1), so E[Util] <= sum q_j p_j, attained by committing exactly on hit cells.

(e)(ii). Chain rule: I(tau; S,R,Y_1..Y_T) = I(tau;S,R) + sum_t I(tau;Y_t | S,R,Y_<t); I(tau;S,R) = I(tau;S) as R is independent of (tau,S); and I(tau;Y_t|past) <= H(Y_t|past). All internal computations are functions of (S,R,Y_<t) and so appear nowhere. If Y_t = f(S,R,Y_<t,N_t) with N_t independent of tau given (S,R,Y_<t), then I(tau;Y_t|S,R,Y_<t) = 0. Bounds (a)-(c) apply with Z := (S,Y) since they hold for arbitrary evidence.

(e)(iii). sum_t I(tau;Y_t|past) = I(tau;Y|S,R) <= H(Y|S,R) <= log2 N, N = number of possible stopped transcripts = binary strings of length <= T_max with at most m ones. The map s -> s 1 0^(T_max-|s|) is an injection into strings of length T_max+1 with at most m+1 ones (decode at the last 1), so N <= sum_{i<=m+1} C(T_max+1,i) <= (T_max+2)^(m+1). For alphabets B_t: H(Y) <= H(T') + H(Y|T') <= log2(T_max+1) + E[sum_{t<=T'} log2 B_t] when B_t are deterministic given t (for a common alphabet size B: <= log2(T_max+1) + E[T'] log2 B).

Numerical sanity check (empirical, not proof): 40,000 random instances (L in {2,3}, M in {2,3}, arbitrary correlated priors, random and deterministic channels with |Z| <= 5, MAP-threshold learners) gave max of D*sum_j c_j/(K+I) = 1.0000 (attained, never exceeded); the counting bound in (e)(iii) was verified exhaustively for T_max <= 8.

Response to review gaps. 1: (e)(i) corrected, three separate statements. 2: prior (A) removed from (a)-(c); structure/inductive bias enters as K bits (and latent knowledge as I(tau;S)); v1's sum I_j <= I is restricted to (A) and replaced by the K+I form. The result is thus an accounting identity-type bound: coverage <= (prior structure + latent knowledge + external tau-dependent bits)/D. It does not say structured domains are hard; it says where coverage must come from. 3: closed-loop item replaced by a structural sufficient condition (responses conditionally independent of tau given the past) and a non-zero bound I(tau;S). 4: adaptive stopping and rich outputs covered.
Why lam > 1/(L-1) is needed: L=2, lam=1, BSC flip 0.25 gives utility 0.5 from 0.189 bits; as flip -> 1/2 utility per bit is unbounded.

**Falsifier verdict (T24): survived** · novelty: known

I made a serious attempt to break H4 v2 and found no defect in any stated result. All four of my v1 gaps have been fixed:
- (e)(i) is now split into three correct statements.
- The independent-uniform prior (A) is gone from (a)-(c); prior structure enters as K. The general-prior correction sum I_j <= I + C(tau) is right.
- The closed-loop item is replaced by a chain-rule decomposition.
- Adaptive stopping and rich verifier outputs are covered.

Checks by hand:
- Per-point Fano with phi increasing on [0, 1-1/L].
- H(tau_j|W) <= log2 L - c_j D.
- Subadditivity gives D * sum c_j <= K + I. The form "E[#abstained] >= H(tau|Z)/log2 L" is equivalent to it.
- The (c) reduction is sound: committing exactly on {e_W <= 1/(1+lam)} is a d-calibrated sub-learner, and d < 1-1/L exactly when lam > 1/(L-1).
- (d) identity: sum_j(K_j + I_j) <= K + I.
- (e)(i) posterior argument under (A).
- (e)(iii) injection s -> s1 0^... and the bound sum_{i<=m+1} C(T_max+1, i) <= (T_max+2)^(m+1).
- The rich-alphabet bound holds even when B_t is chosen adaptively from the past, by a Kraft argument with Q(y) = (T_max+1)^-1 prod_t 1/B_t.

Numerics (empirical): 20k random instances with correlated priors, L, M in {2,3}, |Z| <= 6 and random lam > 1/(L-1). The largest value of D*sum p_j/(K+I) was 0.78, with no violation. An adaptive-alphabet transcript entropy check for T_max <= 6 also showed no violation.

Technical caveat, in the argument rather than the statements: the sentence "Bounds (a)-(c) apply with Z := (S,Y)" breaks assumption (C), because queries depend on R. Read literally it is false. One-time-pad example: tau uniform bit, query R, response Y = tau XOR R. Then I(tau;S,Y) = 0, yet a learner that sees (Y,R) commits with zero error every time. The quantity that must be used is I(tau;S,R,Y). That is exactly what the claim's chain-rule identity computes, so the stated consequences still hold: I(tau;S) for internal loops, plus external tau-dependent bits. Fix: set Z := (S,R,Y) with no extra coins.

Scope limits, stated by the claim and not defects:
- The bound is vacuous for low-entropy priors relative to M log2 L, e.g. a small finite class of worlds or a fixed tau.
- It counts information only and ignores the computational cost of extracting latent knowledge from S.
- Assumption (B) (one label per cell, cells known) is a strong modelling choice.

Novelty: known, as the claim itself says. It is Fano plus the chain rule plus data processing. The gate-bit counting matches the transcript-compression arguments in adaptive data analysis, e.g. Blum & Hardt, "The Ladder" (arXiv:1502.04585); I retrieved only the abstract.

## H5 — Limits of verification: 1/n floor for black-box statistical gates; Rice and coNP barriers for exact verification; cube guards as an easy case

Status: **awaiting_review** (version 2)

### v1 (impossibility, task T9, 2026-11-28 19:30 UTC)

**Statement.** (a) 1/n floor. If candidates f1, f2 differ only on B with mu(B) = beta, every black-box gate has |P(accept f1) - P(accept f2)| <= 1 - (1-beta)^n <= n beta. Hence if a gate accepts some sound f1 w.p. >= 1 - delta and rejects w.p. >= 1 - gamma every candidate with err >= beta0, then (1-beta0)^n <= gamma + delta, i.e. beta0 >= 1 - (gamma+delta)^(1/n). Tight at delta = 0: the zero-failure gate (accept iff no holdout point shows a wrong definite answer) accepts all sound candidates and rejects err >= beta w.p. >= 1 - (1-beta)^n.
(b) Rice. {p : [[p]] sound for tau} is undecidable: no exact soundness verifier exists for an unrestricted capability language, even with source access and known tau.
(c) Bounded languages. (i) Guards as Boolean circuits on {0,1}^w, single answer, tau = bot on the cube: soundness (guard empty) is coNP-complete; overlap of two circuit guards is NP-complete. (ii) Cube guards: G, G' overlap iff S_i cap S'_i nonempty for all i (time O(w|A|)); under a product measure the overlap mass is prod_i mu_i(S_i cap S'_i). (iii) Deciding deadness of a cube guard in a priority list of cube guards is coNP-complete (already A = {0,1}).
(d) Black-box exact verification. A deterministic verifier with q < |X| membership queries to the candidate cannot decide soundness; against a single wrong answer planted at a uniformly random point of an otherwise all-bot candidate, any randomised q-query verifier detects it w.p. <= q/|X|.
Novelty: none; zero-failure testing bound, Rice's theorem, SAT/DNF-tautology.

**Definitions.** Behaviours f: X -> Y u {bot}; tau target; f sound iff f(x) in {bot, tau(x)} for all x; err(f) = mu{x: f(x) not in {bot, tau(x)}}. Black-box gate with holdout n: any randomised rule mapping (x_i, f(x_i), f'(x_i), tau(x_i))_{i<=n} and private coins to accept/reject, where x_i are i.i.d. from mu, f is the current behaviour, f' the candidate (fixed independently of the sample). Program semantics for (b): X = Sigma^*; a program on x halts with an answer in Y, halts with 'abstain', or diverges; [[p]](x) = the answer, or bot in the last two cases. Cube guard of width w over alphabet A: G = S_1 x ... x S_w, S_i subset of A (fixed bytes / byte sets / wildcards at fixed offsets). In a priority list G_1..G_r, G_i is dead iff G_i is contained in the union of G_1..G_{i-1}.

**Assumptions.** |Y| >= 2 throughout. (a): candidate independent of the holdout; there is a set B of mass beta0 on which f1 can be changed to a wrong definite answer. (b): tau computable and total as a map to Y u {bot}; Turing-complete capability language. (c): hardness means NP-/coNP-completeness. (d): X finite, tau known.

**Argument.** (a) Couple both runs on the same holdout and coins: if no x_i is in B the gate's inputs coincide, so verdicts coincide; P(some x_i in B) = 1-(1-beta)^n. Take f2 = f1 off B (mass beta0), wrong definite answer on B: err(f2) >= beta0, so gamma >= P(acc f2) >= P(acc f1) - (1-(1-beta0)^n) >= (1-beta0)^n - delta. Zero-failure gate rejects iff a holdout point lies in the error set.
(b) 'Behaviour sound for tau' is an extensional property of the partial computable function of p. It holds for the everywhere-divergent program and fails for a constant program y0 with y0 != tau(x0) for some x0 (exists since |Y| >= 2). Non-trivial, so undecidable by Rice's theorem.
(c) (i) Sound iff circuit unsatisfiable (circuit-UNSAT, coNP-complete). Overlap = SAT of the conjunction; NP-hard via G2 = everything. (ii) Coordinatewise membership; product measure factorises. (iii) In coNP: a point of G_i outside earlier guards witnesses non-deadness (checkable in poly time). Hard: a DNF over w variables is a union of cubes; with G_i = {0,1}^w, G_i is dead iff the DNF is a tautology (coNP-complete).
(d) Run the deterministic verifier on the all-bot candidate (sound); it leaves some x1 unqueried; the candidate equal to bot except a wrong definite answer at x1 (exists as |Y| >= 2) yields the same transcript, hence the same verdict, but is unsound. Randomised: for fixed coins, the transcript equals the all-bot transcript unless the planted point is among the at most q points queried along it; probability <= q/|X|.

**Falsifier verdict (T16): gaps_found** · novelty: known

Overall the mathematics is sound. I found one wording defect in (d) and some scope caveats. I found no substantive counterexample.

(a) The coupling bound |P(acc f1) - P(acc f2)| <= 1-(1-beta)^n is correct. The derived bound (1-beta0)^n <= gamma+delta follows from it, and the zero-failure gate makes it tight at delta=0. I checked this empirically by brute force on X={0,1,2}, mu=(1/2,1/3,1/6), n=2: 20k random randomised gates all stayed under 11/36, and the zero-failure gate hit 11/36 exactly. Caveats: the result needs the wrong f2 to be expressible in the candidate class (covered by the stated assumption). It also needs the candidate to be independent of the holdout; reusing the holdout adaptively across many candidates in an evolution loop breaks this, and the claim does not address that.

(b) Correct. Soundness is an extensional property of phi_p, because abstain and divergence both count as bot. It is non-trivial: the everywhere-divergent program is sound, and a constant program y0 with y0 != tau(x0) is not. So Rice applies, assuming an acceptable numbering. Worth adding: soundness is Pi_1, so unsoundness is semi-decidable (you can search for a halting wrong answer).

(c) (i) Correct: soundness is circuit-UNSAT, and NP-hardness of overlap follows by taking a constant-1 second guard. (ii) Correct. (iii) Correct. Membership is via a witness point. Hardness: encode each DNF term as a cube over {0,1}^w (contradictory terms become empty cubes) and make the last guard the full cube; that guard is dead iff the DNF is a tautology.

(d) The deterministic adversary argument is correct, including for adaptive verifiers (induction on the transcript). The randomised sentence is the problem. It says "any randomised q-query verifier detects it w.p. <= q/|X|". If "detects" means "rejects", this is false: a verifier that always rejects detects the planted error with probability 1. What the argument actually proves is either of these:
- P(the planted point is queried) <= q/|X|; or
- P(reject planted) - P(reject all-bot) <= q/|X|.
Equivalently, the stated bound holds only for verifiers that always accept the all-bot candidate. The fix is to add that condition, or a delta-style completeness term as in (a).

Novelty: known. Every part is textbook (zero-failure / coupling testing bound, Rice's theorem, SAT and DNF-tautology, query-complexity adversary arguments), as the claim itself says.

### v2 (impossibility, task T21, 2026-11-28 20:48 UTC)

**Statement.** (a) 1/n floor for black-box statistical gates (candidate fixed independently of the holdout).
(a1) If candidates f1, f2 differ only on a set B with mu(B) = beta, then for every black-box gate (same current behaviour f, same n) |P(accept f1) - P(accept f2)| <= 1 - (1-beta)^n <= n*beta.
(a2) Suppose a gate accepts some sound f1 with probability >= 1 - delta and rejects, with probability >= 1 - gamma, every candidate f' with err(f') >= beta0. Then for every measurable B with mu(B) >= beta0: (1 - mu(B))^n <= gamma + delta. In particular, if some B has mu(B) = beta0 exactly (e.g. mu non-atomic), then (1-beta0)^n <= gamma + delta, i.e. beta0 >= 1 - (gamma+delta)^(1/n).
(a3) Tightness at delta = 0, for candidates independent of the holdout: the zero-failure gate (accept iff no holdout point x_i has f'(x_i) not in {bot, tau(x_i)}) accepts every sound candidate with probability 1 and rejects a candidate with err = beta with probability exactly 1 - (1-beta)^n.
(a4) Scope. (a1)-(a2) are lower bounds and therefore also bind any gate used inside an adaptive loop (a fixed candidate is a special case of an adaptive one). (a3) is NOT claimed under adaptive reuse of the holdout: a candidate that may depend on the holdout points (bot on the n holdout points, a wrong definite answer everywhere else) is accepted by the zero-failure gate with probability 1 while having err = 1 - mu({x_1..x_n}).

(b) Exact verification, unrestricted language. Let tau: Sigma^* -> Y u {bot} be total computable, Y a decidable set with |Y| >= 2. Then SOUND_tau = {p : [[p]] is sound for tau} is Pi^0_1-complete: its complement is semi-decidable, and it is undecidable. So no exact soundness verifier exists even with full source access and known tau, but unsoundness can always be confirmed by search (a halting wrong answer is a finite certificate).

(c) Bounded guard languages.
(c-i) Input: a Boolean circuit C on {0,1}^w, an answer y, and a circuit computing tau on {0,1}^w. The capability 'answer y if C(x)=1, else bot' is sound iff no x has C(x)=1 and tau(x) != y. This problem is coNP-complete (hard already for tau == bot, where it is circuit-UNSAT). Overlap of two circuit guards (exists x with C(x)=C'(x)=1) is NP-complete.
(c-ii) Cube guards G = S_1 x ... x S_w, G' = S'_1 x ... x S'_w over alphabet A: G cap G' is non-empty iff S_i cap S'_i is non-empty for every i; decidable in O(w|A|) bit operations; under a product measure mu = prod mu_i, mu(G cap G') = prod_i mu_i(S_i cap S'_i).
(c-iii) DEAD: given a priority list of cube guards G_1..G_r of width w and an index i, is G_i contained in G_1 u ... u G_{i-1}? DEAD is coNP-complete, already for A = {0,1}.

(d) Black-box exact verification by membership queries, X finite, tau known to the verifier. Let f_bot be the all-bot candidate (sound) and, for x* in X, let f_{x*} be bot everywhere except a definite answer y != tau(x*) at x* (unsound).
(d1) Deterministic: a deterministic adaptive verifier making fewer than |X| queries on f_bot gives the same verdict on f_bot and on f_{x1} for some x1; hence it does not decide soundness.
(d2) Randomised (CORRECTED): let V be any randomised adaptive verifier whose expected number of queries on f_bot is at most q, and let x* be uniform on X, independent of V's coins. Then
   P(V rejects f_{x*}) <= P(V rejects f_bot) + q/|X|.
Consequently, if V accepts f_bot with probability >= 1 - delta, there is a fixed x1 with P(V rejects f_{x1}) <= delta + q/|X|. No bound on P(V rejects f_{x*}) alone is claimed (the always-reject verifier has it equal to 1); the v1 sentence 'detects it w.p. <= q/|X|' is withdrawn. The bound is attained with delta = 0 by querying q distinct points and rejecting iff a wrong answer is seen.

Novelty: none claimed. Zero-failure testing / coupling bound, Rice-type reduction, SAT and DNF-tautology, query-complexity adversary argument are all textbook. The content is their assembly as the limits of a verification gate.

**Definitions.** Behaviours f: X -> Y u {bot} (bot = abstain). tau: X -> Y u {bot} is the target. f is sound iff f(x) in {bot, tau(x)} for all x. err(f) = mu{x : f(x) not in {bot, tau(x)}} for a probability measure mu on X.
Black-box gate with holdout size n: any randomised rule mapping ((x_i, f(x_i), f'(x_i), tau(x_i)))_{i<=n} and private coins to accept/reject, where x_1..x_n are i.i.d. from mu, f is the current behaviour and f' the candidate. The gate sees nothing else about f' (no code, no further queries). 'Candidate independent of the holdout' means f' is a fixed function, chosen without any information about x_1..x_n or the coins.
Program semantics for (b): programs are indexed by an acceptable numbering of the partial computable functions (a Turing-complete language); X = Sigma^*. A program on input x halts with an answer in Y, halts with 'abstain', or diverges. [[p]](x) = the answer in the first case and bot in the other two.
Cube guard of width w over a finite alphabet A: G = S_1 x ... x S_w with S_i a subset of A, given as a bit-vector of length |A| per position (fixed bytes, byte sets or wildcards at fixed offsets). Priority list G_1..G_r: the first guard containing x fires. G_i is dead iff G_i is contained in G_1 u ... u G_{i-1}.
Membership-query verifier (d): an algorithm that knows tau, adaptively chooses points x and receives f'(x), then outputs accept/reject; it has no other access to f'. 'Decides soundness' means: accepts every sound candidate and rejects every unsound one.

**Assumptions.** |Y| >= 2 throughout (so that for each x some definite answer differs from tau(x); if tau(x) = bot any y in Y is wrong).
(a): the candidate is a fixed function independent of the holdout and coins (except in the remark (a4)); the candidate class contains f2 := f1 modified on B to a wrong definite answer (true when the class is all functions X -> Y u {bot}; if the class is restricted, (a2) holds only for those B for which this f2 is in the class). f1 sound.
(b): tau total computable; acceptable numbering; Y decidable.
(c): complexity measured in the bit size of the input (circuits, or r*w*|A| bits for cube lists); hardness = completeness under polynomial-time many-one reductions.
(d): X finite; verifier knows tau; in (d2) the planted point is uniform and independent of the verifier's coins.
Not claimed: anything about gates that see the candidate's source or proof certificates in (a),(d); anything about holdout reuse beyond the remark (a4); the cost of guards outside the cube fragment (length fields, arithmetic relations) beyond the generic circuit bound (c-i).

**Argument.** (a1) Run the gate on f1 and on f2 with the same holdout x_1..x_n and the same coins. If no x_i lies in B, then f1(x_i) = f2(x_i) for all i, the gate's input tuples coincide, so the verdicts coincide. Hence |P(acc f1) - P(acc f2)| <= P(some x_i in B) = 1 - (1-beta)^n <= n*beta (Bernoulli). This uses that f1, f2 are fixed, so the x_i are i.i.d. mu regardless of the candidate.
(a2) Given B with mu(B) >= beta0, define f2 = f1 off B and f2(x) = some y != tau(x) on B. Since f1 is sound, the error set of f2 is exactly B, so err(f2) = mu(B) >= beta0 and the gate must have P(acc f2) <= gamma. By (a1), P(acc f2) >= P(acc f1) - (1 - (1-mu(B))^n) >= (1-mu(B))^n - delta. Combine.
(a3) For fixed f' the zero-failure gate rejects iff some x_i falls in the error set E of f'; P = 1 - (1 - mu(E))^n; mu(E) = 0 for sound f'. So gamma = (1-beta0)^n with delta = 0, meeting (a2) with equality.
(a4) First sentence: any guarantee quantified over adaptive proposers holds in particular for constant proposers. Second: for the holdout-dependent candidate described, every holdout point returns bot, so the zero-failure gate accepts; its error set is the complement of {x_1..x_n} (using |Y| >= 2).
(b) Complement semi-decidable: dovetail over (x, s); run p on x for s steps; if it halts with an answer a in Y, compute tau(x) and accept if a != tau(x). This halts iff p is unsound. Pi_1-hardness: given a Turing machine M, let p_M be the program that on input x simulates M on empty input; if the simulation halts, it computes tau(x) and outputs the first y in Y with y != tau(x) (exists as |Y| >= 2; found effectively since Y is decidable). If M does not halt, [[p_M]] is everywhere bot, hence sound; if M halts, [[p_M]](x) != tau(x) and is definite for every x, hence unsound. M -> p_M is computable, so the complement of the halting problem many-one reduces to SOUND_tau. (This also follows from Rice's theorem: soundness depends only on the function computed by p - with abstain and divergence identified as bot it depends only on the set of (x, answer) pairs on which p halts with an answer - and is non-trivial.)
(c-i) In coNP: a counter-witness x with C(x)=1 and tau(x) != y is checked by evaluating two circuits. Hard: with tau == bot the instance is sound iff C is unsatisfiable. Overlap: in NP by a witness; hard because with C' == 1 it is circuit-SAT.
(c-ii) x in G cap G' iff x_i in S_i cap S'_i for each i; so the intersection is the cube prod (S_i cap S'_i), non-empty iff every factor is non-empty (this includes the case of an empty cube). w bit-vector ANDs of length |A|. A product measure of a cube is the product of the factor masses.
(c-iii) In coNP: a point of G_i lying in none of G_1..G_{i-1} is a polynomial-size witness of non-deadness, checked by r*w membership tests. Hard: given a DNF phi with terms T_1..T_m over variables v_1..v_w, map T_j to the cube G_j with S_k = {1} if v_k occurs positively in T_j, {0} if negatively, {} if both, {0,1} if neither; then G_j = set of assignments satisfying T_j. Let G_{m+1} = {0,1}^w. G_{m+1} is dead iff phi is a tautology, which is coNP-complete.
(d1) Let Q be the set of points the deterministic verifier queries on f_bot; |Q| < |X|, pick x1 outside Q. By induction on the query index, on f_{x1} the verifier receives the same answers (bot) and therefore asks the same next query, never x1; the transcripts and verdicts coincide. f_bot is sound and f_{x1} unsound, so the verifier errs on one of them.
(d2) Fix the coins r and let Q_r be the set of points V queries on f_bot with coins r. By the argument of (d1), if x* is not in Q_r then V's verdict on f_{x*} with coins r equals its verdict on f_bot with coins r. Hence 1[V_r rejects f_{x*}] <= 1[V_r rejects f_bot] + 1[x* in Q_r]. Take expectation over the independent x* and r: P(x* in Q_r) = E_r |Q_r| / |X| <= q/|X|. The 'consequently' follows because an average over x* of P(V rejects f_{x*}) bounded by delta + q/|X| forces some x1 to meet the bound. Tightness: querying q fixed distinct points and rejecting iff a non-bot wrong answer appears never rejects f_bot and rejects f_{x*} with probability exactly q/|X|.
Finite sanity checks (empirical, not part of the proof): for |X| in {3,4,5,7}, all 1 <= q < |X|, 4000 random adaptive decision trees each, avg_{x*} 1[reject f_{x*}] - 1[reject f_bot] - q/|X| was never positive and equals 0 for the zero-failure tree; on X = {0,1,2}, mu = (1/2,1/3,1/6), n = 2, B = {2}, 20000 random deterministic gates showed no violation of (1-beta)^n <= gamma + delta.
Changes from v1: (d2) restated with the completeness term (the v1 wording was false for the always-reject verifier); (a) made exact about the mass of B and about holdout independence, with the adaptive-reuse failure of (a3) stated; (b) strengthened to Pi_1-completeness with a direct reduction and the semi-decidability of unsoundness; (c-i) stated with tau as part of the input.

## H6 — Negative transfer under arbitration: exact interference identities (append / consensus / override), consensus tax, drift exposure

Status: **needs_revision** (version 1)

### v1 (claimed_theorem, task T9, 2026-11-28 19:30 UTC)

**Statement.** (1) U(f_A) - U(f) = g_N.
(2) U(f_C) - U(f) = g_N - mu(D cap {f = tau}) + lam mu(D cap {f != tau}).
(3) U(f_O) - U(f) = g_N + (1+lam)[mu(D cap {v = tau}) - mu(D cap {f = tau})].
(4) Corollaries. If c is sound: D cap {f = tau} is empty and U(f_O) >= U(f_C) >= U(f_A) >= U(f) (for lam >= 1 in the first inequality; in general all three gains are >= g_N >= 0). If f is sound: D is contained in {f = tau}, and U(f_A) - U(f_C) = mu(D), U(f_A) - U(f_O) = (1+lam) mu(D): append has zero interference, consensus loses exactly the disagreement mass. In general U(f_C) - U(f_A) = lam mu(D cap {f != tau}) - mu(D cap {f = tau}). Negative transfer (U drops) is impossible under append when g_N >= 0, and possible under consensus and override even when g_N > 0.
(5) Consensus tax. Under the model, expected per-input utility is u_C(k) = (1-e)^k - lam e^k/(L-1)^(k-1) for consensus and u_P = 1 - e - lam e for priority. u_C(2) > u_P iff lam (1 - e/(L-1)) > 1 - e. u_C(k) <= (1-e)^k -> 0, so for 0 < e < 1 adding ever more overlapping capabilities under unanimity eventually lowers utility below u_C(2) (and below u_P whenever u_P > 0).
(6) Drift. (i) Monotone target growth is harmless: f sound for tau and tau below tau' in the information order (tau' agrees with tau wherever tau != bot)... precisely: if tau'(x) = tau(x) whenever f(x) != bot, f stays sound. (ii) Distribution shift with fixed tau: err_mu'(f) <= err_mu(f) + TV(mu,mu'). (iii) Exposure: for every c and every mu' there is tau' agreeing with tau on A with err_mu'(c) >= mu'(G \ A); so evidence on A alone bounds future error by nothing better than the mu'-mass of the unattested part of the guard.
Novelty: none claimed; (1)-(4) are bookkeeping identities, (6) restates open-space risk / domain-shift bounds.

**Definitions.** X inputs, Y answers, bot abstention; tau: X -> Y u {bot}; mu probability on X; lam >= 0. u(y,t) = 1 if y = t != bot; -lam if y != bot and y != t (including t = bot); 0 if y = bot. U(f) = E_mu u(f(x),tau(x)). dom f = {f != bot}. f sound iff f(x) in {bot,tau(x)} for all x. Current behaviour f; new capability c = (G,v), G subset X, v: G -> Y; c sound iff v(x) = tau(x) on G. Append (old has priority): f_A = f on dom f, v on G \ dom f, bot elsewhere. Override (new has priority): f_O = v on G, f elsewhere. Consensus: f_C = f where x not in G or v = f; bot on D; v on N. N = G \ dom f; D = {x in G cap dom f : v(x) != f(x)}; g_N = mu(N cap {v = tau}) - lam mu(N cap {v != tau}). (5): L >= 2 labels; at an input with correct label y*, k capabilities fire. (6): A subset X is the attested region (inputs where the evidence used to accept c determines tau).

**Assumptions.** (1)-(4): none beyond measurability. (5) is a model: the k fired capabilities err independently, each correct w.p. 1-e, otherwise uniform on the L-1 wrong labels; consensus = unanimity else bot; priority = first capability's answer. (6): |Y| >= 2; the future target tau' is unconstrained off A.

**Argument.** Off G all three equal f. On N: f = bot contributes 0; all three output v: gain 1 on {v = tau}, -lam on {v != tau}: g_N. On (G cap dom f) \ D: v = f, all three equal f. On D (f, v definite, v != f): append keeps f: change 0, giving (1). Consensus outputs bot: change is -u(f,tau) = -1 on {f = tau}, +lam on {f != tau}: (2). Override outputs v: if v = tau then f != tau and the change is 1+lam; if f = tau then v != tau and the change is -(1+lam); if both wrong, 0: (3).
(4) c sound: on D, v = tau != f, so D cap {f = tau} empty, D = D cap {v = tau} = D cap {f != tau}; gains g_N, g_N + lam mu(D), g_N + (1+lam) mu(D), and g_N = mu(N) >= 0. f sound: on D, f = tau (f definite and sound), so v != tau; substitute in (1)-(3). Example of negative transfer with g_N > 0: f sound, mu(D) > g_N.
(5) Consensus is correct iff all k correct: (1-e)^k. It outputs a wrong label iff all k choose the same wrong label: (L-1) (e/(L-1))^k. Priority: first capability. u_C(2) - u_P = -e(1-e) + lam e (1 - e/(L-1)). u_C(k) <= (1-e)^k decreases to 0 while u_C(2) > 0 or u_P > 0 is fixed.
(6) (i) soundness only constrains points where f != bot. (ii) the error set is fixed; |mu'(E) - mu(E)| <= TV. (iii) define tau' = tau on A and tau'(x) = some y != v(x) on G \ A (|Y| >= 2); then c errs on all of G \ A.

**Falsifier verdict (T17): gaps_found** · novelty: likely_known

Parts (1)-(4) and (6) survived my checks. Part (5) has two defects as stated, and both have small fixes.

**(1)-(3): correct.** I checked them by hand and in exact arithmetic on 20000 random finite instances, with tau allowed to be bot. There were no failures.

**(4): correct, with one imprecision.** The condition "for lam >= 1 in the first inequality" is unnecessary. When c is sound, U(f_O) - U(f_C) = mu(D) >= 0 for every lam >= 0. The negative-transfer example works. For instance: X = {a, b}, mu(a) = 0.6, f(a) = tau(a), f(b) = bot, G = X, v(a) != tau(a), v(b) = tau(b). Then g_N = 0.4 > 0, but consensus changes U by -0.2 and override by -0.2 - 0.6·lam.

**(5): two defects.**
- **(a) Missing condition in the "eventually below u_C(2)" claim.** The statement says that for 0 < e < 1, adding ever more capabilities under unanimity eventually lowers utility below u_C(2). That is false when u_C(2) <= 0. Counterexample: e = 0.5, L = 2, lam = 10. Then u_C(k) = -9·0.5^k, so u_C(2) = -2.25, and u_C(k) increases toward 0, staying above u_C(2) for every k > 2. The argument quietly uses u_C(2) > 0, but the statement never says so. Fix: add "whenever u_C(2) > 0". The clause about u_P is already conditioned on u_P > 0 and is fine.
- **(b) The "iff" fails at e = 0.** With e = 0 and lam > 1, u_C(2) = u_P = 1, so the left side is false while the right side is true. The difference u_C(2) - u_P equals e·[lam(1 - e/(L-1)) - (1 - e)], so the equivalence needs e > 0.

The formula for u_C itself is correct; a Monte Carlo check agreed to within 0.001.

**(6): correct.** All three parts check out by direct argument, with two notes:
- "err" is never defined; I read it as the mu-mass of {f != bot, f != tau}.
- (iii) holds only because tau' is assumed unconstrained off A, so it is weak by design. It doesn't even need |Y| >= 2, since one can take tau' = bot on G \ A.

**Triviality and novelty.** (1)-(4) are bookkeeping identities, as the claim itself admits. (6)(ii) is the standard total-variation bound under distribution shift, and (6)(iii) is a no-free-lunch argument: off the attested region A, nothing is pinned down. I did no literature search; my "likely known" rating comes from the elementary nature of the results, not from sources I retrieved. As a progress guarantee, the substantive content is just "append never hurts when g_N >= 0". That is weak, and it is what any conventional fallback-chaining coding agent already gets.

