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

Status: **survived_review** (version 2)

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

**Falsifier verdict (T25): survived** · novelty: known

I made a serious attempt to break H5 v2 and found no defect. Both problems from v1 are fixed. (d2) now includes the completeness term delta, so the always-reject verifier is no longer a counterexample. Independence of the holdout and how the adaptive-reuse case fails are now stated explicitly.

Checks:
(a1) The coupling is valid. With the same holdout and the same coins, the gate sees identical tuples unless some x_i lies in B. That gives a difference of at most 1-(1-beta)^n <= n*beta.
(a2) err(f2) = mu(B) exactly, because f1 is sound and f2 is wrong exactly on B. This gives (1-mu(B))^n - delta <= P(acc f2) <= gamma. The rearrangement to beta0 >= 1-(gamma+delta)^(1/n) is correct. A non-atomic mu attains every mass (Sierpinski).
(a3) The zero-failure gate is tight with delta = 0.
(a4) The holdout-dependent counterexample is correct. Minor wording point: "same n" in the adaptive-loop sentence must mean the total number of holdout points the gate ever sees, counted across rounds. Otherwise a stateful gate that draws fresh samples each round would be measured against the wrong n.
(b) The reduction from co-K via p_M is valid. It needs Y decidable, so that a wrong y can be found effectively, and |Y| >= 2. Unsoundness is semi-decidable because tau is total computable and equality in Y u {bot} is decidable. So SOUND_tau is Pi^0_1-complete.
(c-i) coNP-complete: with tau == bot it is circuit-UNSAT. Overlap is NP-complete: with C' == 1 it is circuit-SAT.
(c-ii) Trivially correct.
(c-iii) Correct. Membership in coNP uses a point of G_i lying in no earlier guard as a witness. Hardness: encode the DNF terms as cubes, with contradictory terms becoming empty cubes, and put the full cube last; that guard is dead iff the DNF is a tautology.
(d1) The adversary argument is correct, including for adaptive verifiers.
(d2) The pointwise inequality is correct, including when the verifier does not halt. Taking expectations gives the bound with E|Q_r| <= q. The averaging step and the tightness example are both correct.

Empirical check: I exhaustively enumerated all 52,730 deterministic adaptive trees of depth <= 2 on |X| = 3. The worst-case slack in (d2) was exactly 0, with no violation. Randomised verifiers are mixtures of such trees and the inequality is linear in the mixture, so this also covers them.

Novelty: known. Every part is textbook, as the claim itself says: zero-failure testing / coupling, Rice's theorem / Pi_1-completeness, circuit-SAT and DNF tautology, and query-complexity adversary arguments.

## H6 — Negative transfer under arbitration: exact interference identities (append / consensus / override), consensus tax, drift exposure

Status: **survived_review** (version 2)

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

### v2 (claimed_theorem, task T22, 2026-11-28 20:49 UTC)

**Statement.** (1) Append: U(f_A) - U(f) = g_N.
(2) Consensus: U(f_C) - U(f) = g_N - mu(D cap {f = tau}) + lam mu(D cap {f != tau}).
(3) Override: U(f_O) - U(f) = g_N + (1+lam)[mu(D cap {v = tau}) - mu(D cap {f = tau})].
(4) Corollaries.
 (4a) If c is sound: D cap {f = tau} is empty, g_N = mu(N) >= 0, and the three gains are mu(N) (append), mu(N) + lam mu(D) (consensus), mu(N) + (1+lam) mu(D) (override). Hence U(f_O) >= U(f_C) >= U(f_A) >= U(f) for EVERY lam >= 0 (v1's restriction 'lam >= 1' is withdrawn as unnecessary).
 (4b) If f is sound: D is contained in {f = tau}, and U(f_A) - U(f_C) = mu(D), U(f_A) - U(f_O) = (1+lam) mu(D).
 (4c) In general U(f_C) - U(f_A) = lam mu(D cap {f != tau}) - mu(D cap {f = tau}).
 (4d) Under append U cannot drop when g_N >= 0. Under consensus and override U can drop even when g_N > 0. Witness: X = {a,b}, mu(a) = 0.6, mu(b) = 0.4, f(a) = tau(a), f(b) = bot, G = X, v(a) != tau(a), v(b) = tau(b): g_N = 0.4, consensus change = -0.2, override change = -0.2 - 0.6 lam.
(5) Consensus tax (within the stated model only). For k >= 1 fired capabilities,
 u_C(k) = (1-e)^k - lam e^k/(L-1)^(k-1) (unanimity) and u_P = 1 - e - lam e (priority).
 (5a) u_C(2) - u_P = e [lam (1 - e/(L-1)) - (1 - e)]. Hence for 0 < e <= 1: u_C(2) > u_P iff lam (1 - e/(L-1)) > 1 - e. At e = 0, u_C(2) = u_P = 1 and the equivalence is NOT claimed.
 (5b) For 0 < e < 1: |u_C(k)| <= (1-e)^k + lam e^k -> 0 as k -> infinity. Consequently, for any reference value r > 0, u_C(k) < r for every integer k > ln(r)/ln(1-e). In particular: IF u_P > 0 then u_C(k) < u_P for all large k; IF u_C(2) > 0 then u_C(k) < u_C(2) for all large k. Nothing is claimed when the reference value is <= 0, and the v1 unconditional wording was false there (e = 0.5, L = 2, lam = 10: u_C(k) = -9 * 0.5^k increases to 0, so u_C(k) > u_C(2) = -2.25 for all k > 2). Monotonicity of u_C in k is not claimed.
(6) Drift.
 (i) If f is sound for tau and tau'(x) = tau(x) for every x with f(x) != bot, then f is sound for tau' and U computed with tau' equals U computed with tau (both equal mu(dom f)).
 (ii) For fixed tau and any probability mu' on X: err_mu'(f) <= err_mu(f) + TV(mu, mu').
 (iii) For every capability c = (G,v), every measurable A and every mu' there is a target tau' with tau' = tau on A such that the error of c against tau' satisfies err_mu'(c) >= mu'(G \ A).
Scope and novelty: none claimed. (1)-(4) are bookkeeping identities; (5) is an elementary computation in a stylised independence model; (6ii) is the standard total-variation shift bound; (6iii) is a no-free-lunch statement that holds only because tau' is unconstrained off A. As a progress guarantee the content is only 'append never lowers U when g_N >= 0', which a conventional coding agent that chains fallbacks already obtains.

**Definitions.** X measurable space of inputs, Y set of answers, bot an abstention symbol not in Y; target tau: X -> Y u {bot}; mu a probability on X; lam >= 0. All functions and sets are measurable.
u(y,t) = 1 if y = t and y != bot; -lam if y != bot and y != t (this includes t = bot); 0 if y = bot. U(f) = E_mu u(f(x), tau(x)).
dom f = {x : f(x) != bot}. f is sound iff f(x) in {bot, tau(x)} for all x.
err_mu(f) = mu{x : f(x) != bot and f(x) != tau(x)}. A capability c = (G,v) is read as the partial function equal to v on G and bot off G when its error is taken.
Current behaviour f: X -> Y u {bot}. New capability c = (G,v) with G subset X, v: G -> Y (definite on G). c is sound iff v(x) = tau(x) for all x in G.
N = G \ dom f. D = {x in G cap dom f : v(x) != f(x)}. g_N = mu(N cap {v = tau}) - lam mu(N cap {v != tau}).
Append (old has priority): f_A = f on dom f, v on N, bot elsewhere.
Override (new has priority): f_O = v on G, f on X \ G.
Consensus: f_C = f on X \ G and on (G cap dom f) \ D; bot on D; v on N.
(5) model: L >= 2 labels; at an input whose correct label is y* in Y, k >= 1 capabilities fire; u_C(k), u_P are expected utilities at that input for unanimity (output the common label if all k agree, else bot) and priority (output the first capability's label).
(6): A subset X is the attested region. TV(mu,mu') = sup over measurable E of |mu(E) - mu'(E)|.

**Assumptions.** (1)-(4), (6): measurability only. No assumption on |Y| is needed for (6iii).
(5) is a model, not a theorem about real engines: the k fired capabilities answer independently; each gives y* with probability 1-e, and otherwise a label uniform on the L-1 wrong labels; 0 <= e <= 1 for the formulas, 0 < e <= 1 for (5a), 0 < e < 1 for (5b). Correlated errors (the realistic case for capabilities synthesised by one proposer) are outside the model.
(6iii): the future target tau' is unconstrained off A.

**Argument.** Partition X into X\G, N, (G cap dom f)\D, D.
Off G all three combiners equal f: change 0. On (G cap dom f)\D, v = f and all three output f: change 0. On N, f = bot contributes 0 and all three output v: +1 on {v = tau}, -lam on {v != tau}; integrated: g_N.
On D (f and v both in Y, v != f): append keeps f: change 0, giving (1). Consensus outputs bot: change -u(f,tau) = -1 on {f = tau}, +lam on {f != tau} (this includes tau = bot): (2). Override outputs v: on {v = tau} we have f != tau, change 1-(-lam) = 1+lam; on {f = tau} we have v != tau, change -lam-1; where both differ from tau (including tau = bot), change -lam-(-lam) = 0: (3).
(4a) c sound: tau = v in Y on G. On N, v = tau, so g_N = mu(N). On D, v = tau != f, so D cap {f = tau} is empty and D = D cap {v = tau} = D cap {f != tau}; substitute in (1)-(3). Differences: consensus - append = lam mu(D) >= 0; override - consensus = mu(D) >= 0, for all lam >= 0.
(4b) f sound: on D, f is definite so f = tau, hence v != tau; (2) gives g_N - mu(D), (3) gives g_N - (1+lam) mu(D); subtract from (1).
(4c) is (2) minus (1). (4d) first part is (1). Witness: N = {b}, v(b) = tau(b): g_N = 0.4. D = {a} with f = tau: (2) gives 0.4 - 0.6 = -0.2; (3) gives 0.4 - (1+lam)0.6 = -0.2 - 0.6 lam.
(5) Unanimity outputs y* iff all k are correct: probability (1-e)^k. It outputs a wrong label iff all k choose the same wrong label: (L-1)(e/(L-1))^k = e^k/(L-1)^(k-1). Otherwise bot (utility 0). Priority: correct w.p. 1-e, wrong w.p. e.
(5a) u_C(2) - u_P = (1-e)^2 - (1-e) - lam e^2/(L-1) + lam e = -e(1-e) + lam e(1 - e/(L-1)) = e[lam(1-e/(L-1)) - (1-e)]. For e > 0 the sign is that of the bracket. At e = 0 the difference is 0 regardless of the bracket.
(5b) Since L-1 >= 1, e^k/(L-1)^(k-1) <= e^k; with 0 < e < 1 both (1-e)^k and e^k tend to 0. Also u_C(k) <= (1-e)^k, and (1-e)^k < r iff k ln(1-e) < ln r iff k > ln(r)/ln(1-e) (ln(1-e) < 0). Apply with r = u_P or r = u_C(2) when positive. Counterexample for nonpositive reference: e = 0.5, L = 2, lam = 10 gives u_C(k) = 0.5^k - 10 * 0.5^k = -9 * 0.5^k.
(6i) Soundness constrains only points with f != bot; there f = tau in Y and tau' = tau, so f = tau'. Utility is 1 on dom f and 0 off it under both targets.
(6ii) E = {f != bot, f != tau} does not depend on the measure; mu'(E) <= mu(E) + |mu'(E) - mu(E)| <= mu(E) + TV.
(6iii) Put tau' = tau on A and tau' = bot on X \ A. On G \ A, v(x) in Y differs from bot = tau'(x), so c errs on all of G \ A: err_mu'(c) >= mu'(G \ A).
Independent checks already on record: identities (1)-(3) verified in exact rational arithmetic on 20000 random finite instances (tau allowed to be bot) with no failure; the u_C formula agreed with Monte Carlo to 0.001. These are empirical checks, not part of the proof.

**Falsifier verdict (T26): survived** · novelty: likely_known

H6 v2 survived: I found no defect. Both defects from my v1 review are fixed.

**(1)-(3): survived.** I re-derived these on the partition X\G, N, (G∩dom f)\D, D. On D, the sets {v=tau} and {f=tau} don't overlap because v≠f. They also cover the case tau=bot, because v and f are definite there. In v1 I checked these identities in exact arithmetic on 20000 random instances; I did not repeat that this round.

**(4): survived.**
- **(4a):** if c is sound, then v=tau on D, so f≠tau there. All three ordering inequalities hold for every lam>=0, so withdrawing the "lam>=1" restriction is correct.
- **(4b):** if f is sound, f=tau on D, so D∩{v=tau} is empty. The differences are mu(D) and (1+lam)mu(D).
- **(4c):** follows directly.
- **(4d):** the witness works. dom f={a}, N={b}, D={a}, g_N=0.4, and the changes are -0.2 and -0.2-0.6·lam.

**(5): survived.**
- **(5a):** sympy confirms that u_C(2)-u_P = e[lam(1-e/(L-1))-(1-e)] and that u_C(1)=u_P. The claim now excludes e=0. At e=1 the formula still holds.
- **The u_C formula:** I enumerated every label tuple in exact arithmetic on 300 random instances (k<=4, L<=4, e in [0,1]). It matched every time.
- **(5b):** the claim now requires a positive reference r. The bound u_C(k) <= (1-e)^k < r holds for every k > ln r/ln(1-e); when r>=1 the threshold is <=0, so the bound holds trivially. A numerical check on 20000 random parameter sets found no failures. The v1 counterexample (-9·0.5^k) is stated correctly.

**(6): survived.** (i) and (ii) hold as argued. For (iii), setting tau'=bot off A gives err_mu'(c) >= mu'(G\A), and it needs no assumption on |Y|. The error function err is now defined.

**Caveats.** "Survived" means I made a serious attempt to break the claim and found no error; it does not mean the claim is proved. The content is elementary. Parts (1)-(4) are bookkeeping identities. Part (5) is a stylised model that assumes the fired capabilities err independently. (6ii) is the standard total-variation bound under distribution shift, and (6iii) is a no-free-lunch statement that is weak by design. The claim discloses all of this itself. As a progress guarantee, the only real content is "append never lowers U when g_N >= 0", which conventional fallback chaining already provides. I did no literature search; I rate novelty "likely known" because the results are elementary, not because I found a source.

## H7 — Gap self-knowledge: the unseen-capability mass is estimable label-free (Good-Turing), the unseen-capability count is not; Zipf progress law

Status: **survived_review** (version 1)

### v1 (claimed_theorem, task T23, 2026-11-28 20:55 UTC)

**Statement.** Let q = (q_j)_{j in J} be a probability vector on a countable set J of 'cells' and J_1..J_n i.i.d. from q (n >= 1). N_j = #{i : J_i = j}; missing mass M_0 = sum_j q_j 1[N_j = 0]; N_1 = #{j : N_j = 1}; Good-Turing statistic G = N_1/n (a function of the unlabelled keys only).
(a) E[M_0] = sum_j q_j (1-q_j)^n, E[G] = sum_j q_j (1-q_j)^(n-1), and 0 <= E[G] - E[M_0] <= 1/n.
(b) E[(G - M_0)^2] <= 18/n + 1/n^2 for every q (no assumption on the number of cells or on the tail). Hence P(|G - M_0| > t) <= (18/n + 1/n^2)/t^2.
(c) Discovery identity and diminishing returns: P(J_{n+1} falls in a cell unseen among J_1..J_n | J_1..J_n) = M_0. r(n) := E[M_0 at sample size n] is non-increasing and convex in n: r(n) - r(n+1) = sum_j q_j^2 (1-q_j)^n, which is non-increasing in n.
(d) Count is not estimable. Fix n >= 1, eps in (0,1), integer m >= 2. Let q have masses (1-eps, eps) on cells {0,1} and q' have masses (1-eps, eps/m, ..., eps/m) on cells {0,1,...,m}. Let U = #{j : q_j > 0, N_j = 0} be the number of unseen cells. For every (possibly randomised) estimator Uhat of U computed from J_1..J_n: P_q(|Uhat - U| >= (m-1)/2) + P_q'(|Uhat - U| >= (m-1)/2) >= (1-eps)^n. In both worlds the missing mass equals eps on the event that all samples fall in cell 0, yet covering mass eps/2 of the gap needs 1 new cell in world q and at least m/2 new cells in world q'. So no function of the sample bounds the number of capabilities still needed, uniformly, even when the missing mass is known.
(e) Zipf law. If q_j = j^(-s)/zeta(s), j = 1,2,..., with s > 1, then there are constants 0 < a_s <= b_s < infinity depending only on s with a_s n^(-(1-1/s)) <= E[M_0] <= b_s n^(-(1-1/s)) for all n >= 2. Consequently halving the expected residual gap requires multiplying the sample size by about 2^(s/(s-1)) (e.g. about 2048 for s = 1.1), up to the constants.
Interpretation (model statement, not part of the theorem): if abstention is observable and every abstained input has a computable cell key, and the best the engine can do after n samples is to cover exactly the cells it has seen (the zero-error sample-channel regime of the earlier acquisition bound), then the residual gap is M_0 and the engine can estimate it without any labels from the singleton count, with RMS error at most about 4.25/sqrt(n).

**Definitions.** J countable index set; q_j >= 0, sum_j q_j = 1. J_1..J_n i.i.d. with P(J_i = j) = q_j. N_j, M_0, N_1, G, U as in the statement. zeta(s) = sum_{j>=1} j^(-s). 'Estimator' = any measurable function of (J_1..J_n) and independent randomness; the estimator does not know q.

**Assumptions.** i.i.d. sampling from a fixed q (no drift). Nothing else: J may be infinite, q arbitrary. In (d) the estimator may know n, eps and m and the two candidate worlds. In (e) exact Zipf form with s > 1. No novelty is claimed: (a) is the classical Good-Turing/Robbins identity, (b) is a crude self-contained version of known concentration results (McAllester-Schapire type), (d) is a standard indistinguishability argument (support-size estimation is known to be hard), (e) is a routine tail computation.

**Argument.** (a) P(N_j = 0) = (1-q_j)^n and P(N_j = 1) = n q_j (1-q_j)^(n-1); sum (Tonelli). E[G]-E[M_0] = sum_j q_j * q_j (1-q_j)^(n-1) <= max_{x in [0,1]} x(1-x)^(n-1) * sum_j q_j = (1/n)(1-1/n)^(n-1) <= 1/n, and it is >= 0.
(b) Let D = G - M_0, a function of the n independent samples. Let D^(i) be D with J_i replaced by an independent copy J_i'. Efron-Stein: Var(D) <= (1/2) sum_i E[(D - D^(i))^2]. Replacing one sample moves one unit of count out of cell J_i and into cell J_i'; each of the two moves changes N_1 by at most 1, so |G - G^(i)| <= 2/n. M_0 increases by q_{J_i} only if N_{J_i} = 1 (cell becomes unseen), and decreases by q_{J_i'} only if in the replaced sample the cell J_i' has count exactly 1. So |D - D^(i)| <= 2/n + b_i + c_i with b_i = q_{J_i} 1[N_{J_i} = 1], c_i = q_{J_i'} 1[N^(i)_{J_i'} = 1]; (x+y+z)^2 <= 3(x^2+y^2+z^2). sum_i b_i^2 = sum_j q_j^2 1[N_j = 1] (each singleton cell is counted by exactly one i), with expectation sum_j q_j * [n q_j^2 (1-q_j)^(n-1)] <= max_x n x^2 (1-x)^(n-1) <= 4n/(n+1)^2 <= 4/n (maximiser x = 2/(n+1) for n >= 2; for n = 1 the value is <= 1 <= 4). By exchangeability of the original and the replaced sample, E[sum_i c_i^2] has the same bound. Hence Var(D) <= (3/2)(n*4/n^2 + 4/n + 4/n) = 18/n. E[D^2] = Var(D) + (E D)^2 <= 18/n + 1/n^2 by (a). Chebyshev/Markov gives the tail bound.
(c) Conditional on the first n samples the next sample lands in cell j with probability q_j; summing over unseen cells gives M_0. r(n) - r(n+1) = sum_j q_j (1-q_j)^n (1 - (1-q_j)) = sum_j q_j^2 (1-q_j)^n >= 0, termwise non-increasing in n.
(d) Let E0 = {all J_i = 0}. P_q(E0) = P_q'(E0) = (1-eps)^n and the sample is identical (all zeros) on E0, so Uhat has the same conditional law, call it L, on E0 in both worlds. On E0, U = 1 under q and U = m under q'. The events {|Uhat - 1| < (m-1)/2} and {|Uhat - m| < (m-1)/2} are disjoint, so L(|Uhat-1| >= (m-1)/2) + L(|Uhat-m| >= (m-1)/2) >= 1. Multiply by (1-eps)^n.
(e) Let c = 1/zeta(s), J* = ceil((c n)^(1/s)) so that q_j <= 1/n for j >= J*. Lower bound: for q_j <= 1/n and n >= 2, (1-q_j)^n >= (1-1/n)^n >= 1/4, so E[M_0] >= (1/4) sum_{j >= J*} c j^(-s) >= (c/4) (J*)^(1-s)/(s-1), and J* <= (cn)^(1/s) + 1 <= 2 max((cn)^(1/s),1), giving a_s n^(-(1-1/s)). Upper bound: split at J*. Tail: sum_{j >= J*} q_j <= c (J*)^(-s) + c (J*)^(1-s)/(s-1) <= const * n^(-(1-1/s)). Head: x(1-x)^n <= x e^(-nx) <= 1/(e n), so the head is at most (J*-1)/(e n) <= (cn)^(1/s)/(e n) = const * n^(-(1-1/s)).
Numerical sanity check (empirical, not proof): Monte Carlo on Zipf s in {1.1,1.5,2}, n in {10,100,1000} gave n*E[(G-M_0)^2] between 0.03 and 0.73 (bound 18), bias within [0,1/n], and simulated E[M_0] matching the formula.

**Falsifier verdict (T27): survived** · novelty: known

I found no defect in parts (a)–(d). Part (e) has one minor gap, in the 'halving' corollary.

What I checked by hand:
- (a) The identities follow from Tonelli. The bias is sum q_j^2(1-q_j)^{n-1}, which lies in [0, 1/n].
- (b) All the Efron-Stein steps hold:
  - One sample's replacement changes N_1 by at most 2, so |ΔG| <= 2/n.
  - The change in M0 is at most b_i + c_i. Here c_i is 'b_i' evaluated on the replaced sample, which has the same i.i.d. law, so the exchangeability step is valid.
  - E sum_j q_j^2 1[N_j=1] <= max_x n x^2(1-x)^{n-1} = 4n/(n+1)^2 · ((n-1)/(n+1))^{n-1} <= 4/n.
  - Total: (3/2)(4/n + 4/n + 4/n) = 18/n.
- (c) The identity and convexity are both immediate.
- (d) The sample is identical on E0 in both worlds, so Uhat has the same conditional law there. The open intervals of radius (m-1)/2 around 1 and m are disjoint. The argument is valid.
- (e) The split at J* = ceil((cn)^{1/s}) works for both bounds, including small n where cn < 1 (then the lower bound is a constant). The exponent arithmetic 2^{s/(s-1)} = 2048 for s = 1.1 is right.

Computation (empirical, not proof):
- Exact multinomial enumeration over 640 random q (n <= 8, support <= 6) matches the formulas in (a) to 1e-9 and confirms the bias range. The largest n·E[(G-M0)^2] found was 1.24, against the bound 18.
- Monte Carlo with uniform q, n up to 1000 and up to 4n cells: n·E[D^2] <= 0.58.
- Zipf: n^{1-1/s} E[M0] stays roughly constant for s = 1.5 and s = 2.

Gaps and caveats:
1. In (e), two-sided bounds with a_s < b_s do not by themselves show that halving the gap needs a factor of 'about 2^{s/(s-1)}'. They only bound the factor up to (b_s/a_s)^{s/(s-1)}-type slack. The exact factor needs the sharp asymptotic E[M0] ~ C_s n^{-(1-1/s)} (Karlin 1967 regular variation; I did not retrieve or verify that paper). The wording 'up to the constants' hides this.
2. Part (b) is correct but very loose. From abstracts I retrieved: Rajaraman–Thangaraj–Suresh (ISIT 2017, arXiv 1705.05006) put the worst-case Good-Turing MSE between 0.6080/n and 0.6179/n. Acharya et al. (ISIT 2018) give 0.608/n + o(1/n), and Skorski (2021) characterises the exact maximum. So the 'RMS about 4.25/sqrt(n)' in the interpretation could asymptotically be about 0.78/sqrt(n).
3. The interpretation depends on model assumptions that the theorem does not establish: i.i.d. sampling with no drift, observable abstention, computable cell keys, and coverage of exactly the seen cells. These are stated as a model statement, not as part of the theorem.

Novelty: the claim says itself that it claims none. Every part is classical or known: Good-Turing/Robbins for (a), the missing-mass MSE literature above for (b), support-size indistinguishability for (d), and Karlin-type occupancy asymptotics for (e).

## H8 — One accounting for zero-failure gates: certified error = (log candidate-set weight + log 1/delta)/k; fresh vs reused vs revealed holdouts; 1/q cost of global benchmarks; retry inflation is unavoidable

Status: **survived_review** (version 2)

### v1 (claimed_theorem, task T23, 2026-11-28 20:55 UTC)

**Statement.** Let N be a region of inputs with nu = mu(.|N), q = mu(N) > 0, and S = ((x_1,tau(x_1)),...,(x_k,tau(x_k))) with x_i i.i.d. from nu.
(1) Candidate-set lemma. Let (C, w) be a random countable set of candidates with weights w: C -> (0,1], sum_{c in C} w(c) <= 1, such that (C, w) is independent of S. Then for delta in (0,1): P( exists c in C : c passes S and rho(c) > (ln(1/w(c)) + ln(1/delta))/k ) <= delta.
(2) Three gate regimes, all for an arbitrary (adversarial, adaptive) proposer:
 (2i) Fresh labels, full feedback. At attempt t = 1..T the proposer picks a region N_t and candidate c_t as any function of the entire past, including all previously drawn labelled samples and outcomes; then a fresh S_t of k_t samples from mu(.|N_t) is drawn, independent of the past given (N_t, c_t); c_t is accepted iff it passes S_t. For any fixed positive weights with sum_t w_t <= 1 and k_t >= (ln(1/w_t) + ln(1/delta))/rho*: P(some accepted c_t has rho_t > rho*) <= delta. Label cost sum_t k_t (= T(ln T + ln(1/delta))/rho* for w_t = 1/T).
 (2ii) One reused holdout, bit-only feedback, stop at first accept. Fixed N, one S of size k, hidden. The proposer's t-th candidate is a function of randomness omega independent of S and of the fact that attempts 1..t-1 were rejected (it receives nothing else about S). Then with probability >= 1 - delta, if attempt t is the first accepted, rho(c_t) <= (ln(1/w_t) + ln(1/delta))/k. Label cost k in total, for any number of attempts; with w_t = 6/(pi^2 t^2) no horizon T is needed.
 (2iii) One reused holdout, fully revealed to the proposer. Fix, before S is drawn, a probability mass function P on a countable candidate language (for example a prefix-free code with P(c) = 2^(-len(c)), or the output distribution of a generative proposer whose context is independent of S). Then with probability >= 1 - delta, every candidate c that passes S, however it was found (including by a proposer that sees S in full), has rho(c) <= (ln(1/P(c)) + ln(1/delta))/k.
(3) Lower bounds showing the three penalties are not artefacts.
 (3a) Retry inflation. In regime (2i) with N_t = N and k_t = k for all t, let the proposer submit T candidates each with rho = rho_T := 1 - T^(-1/k), stopping at the first acceptance. Then P(some candidate is accepted) = 1 - (1 - 1/T)^T >= 1 - 1/e, so the expected conditional error of the installed behaviour on N is >= (1 - 1/e)(1 - T^(-1/k)) >= (1 - 1/e)(ln T / k)(1 - ln T/(2k)). So the ln T term cannot be removed.
 (3b) Reveal without a prior. If nu has no atoms, |Y| >= 2, and the proposer sees S and knows tau, the candidate 'answer tau(x_i) at the k sample points, answer some y != tau(x) elsewhere' passes S and has rho = 1. So in (2iii) no bound independent of the description length holds.
 (3c) Global benchmark versus region-conditional labels. Let a gate see n i.i.d. labelled samples from mu (not from nu) and decide accept/reject for a candidate that is definite only inside N (abstains outside N). Suppose it accepts with probability >= 1 - delta every candidate that is sound, and accepts with probability <= gamma every candidate with rho >= rho* (0 < rho* < 1, and assume some subset B of N has nu(B) = rho*, and |Y| >= 2). Then (1 - q rho*)^n <= gamma + delta, i.e. n >= ln(1/(gamma+delta)) / (-ln(1 - q rho*)) >= (1 - q rho*) ln(1/(gamma+delta))/(q rho*). The region-conditional zero-failure gate achieves delta = 0 and soundness gamma with k = ceil(ln(1/gamma)/(-ln(1-rho*))) <= 1 + ln(1/gamma)/rho* labels. So a global benchmark needs about 1/q times more labels for a capability whose guard has mass q; for K disjoint regions certified separately the costs are K*k (conditional) against about k/q_min (global, even with free reuse), and K*q_min <= 1 with equality only for K equiprobable regions that exhaust the mass.
(4) Aggregate guarantee under append arbitration. In regime (2i), let each accepted candidate be installed only on N_t := the part of its guard where the current engine abstains (append), so accepted regions are pairwise disjoint and contained in the initial abstention region A_1 with g = mu(A_1). On the event of (2i): err(f_final) - err(f_1) <= rho* * mu(union of accepted N_t) <= rho* g, with no dependence on the number of accepted capabilities. Moreover, with k_t = k for all t: E[err(f_final) - err(f_1)] <= g (1 + ln T)/k.

**Definitions.** X inputs, Y definite answers, bot = abstention; tau: X -> Y u {bot} fixed target; mu fixed distribution on X. A candidate on region N is a function c: N -> Y u {bot}. Error rate rho(c) = nu{x : c(x) != bot and c(x) != tau(x)} (a definite answer where tau = bot is an error). c 'passes' S iff for every i, c(x_i) = bot or c(x_i) = tau(x_i) (zero wrong definite answers on the sample). c is 'sound' iff rho(c) = 0. err(f) = mu{f != bot, f != tau}. Append installation of c on N_t: f_new = f on dom f, = c on N_t = guard(c) minus dom f. In (2i) rho_t denotes the error rate of c_t under mu(.|N_t).

**Assumptions.** mu and tau fixed (no drift); labels are exact (noise-free tau). In (2i) the engine can obtain labelled samples from mu(.|N_t) (e.g. by filtering an unlabelled stream to N_t and labelling only those points: expected k/mu(N_t) unlabelled draws, k labels); the fresh sample must be drawn after c_t is fixed. In (2ii) the only S-dependent information reaching the proposer is the sequence of reject bits. In (2iii) P is fixed before S is drawn (independent of S); a proposer context that already contains S-dependent feedback is not allowed in the definition of P. No novelty claimed: (1) is the Occam/union bound (Blumer et al. type), (2ii) is the Ladder/transcript idea specialised to stop-at-first-accept, (3a) is multiple testing, (3c) is the standard zero-failure sample bound applied to a sub-region.

**Argument.** (1) Condition on (C,w); S is still i.i.d. nu. For a fixed c with rho(c) > r_c := (ln(1/w(c)) + ln(1/delta))/k: P(c passes S) = (1 - rho(c))^k <= exp(-k rho(c)) < w(c) delta. Union over c in C: <= delta sum w(c) <= delta. Integrate over (C,w).
(2i) Let F_t be the sigma-field of everything before S_t is drawn (it determines N_t, c_t, rho_t). P(c_t passes S_t | F_t) = (1 - rho_t)^{k_t}, which on {rho_t > rho*} is <= exp(-k_t rho*) <= w_t delta. Sum over t.
(2ii) Conditional on omega, the candidate submitted at attempt t on the event 'attempts 1..t-1 rejected' is a fixed c_t(omega); the first accepted candidate therefore belongs to C = {c_1(omega), ..., } with weights w_t, and (C,w) is a function of omega, independent of S. Apply (1) (if c_s = c_t for s != t keep the larger weight; the sum stays <= 1).
(2iii) Apply (1) with C the whole language and w = P; the conclusion is simultaneous over all c, so it covers any selection rule, including rules that see S.
(3a) Each attempt passes independently with probability (1 - rho_T)^k = 1/T (fresh samples). P(at least one of T passes) = 1 - (1-1/T)^T >= 1 - 1/e. On that event the installed candidate has error rho_T. 1 - e^{-u} >= u - u^2/2 with u = ln T/k.
(3b) Passing is immediate; nu non-atomic implies the k sample points have nu-mass 0, so the candidate is wrong nu-almost everywhere. Its description needs the k labelled points, consistent with (2iii) being vacuous for it.
(3c) Take a sound candidate c that is definite on B and a candidate c' equal to c except that on B it outputs a wrong definite answer; rho(c') = nu(B) = rho*, mu(B) = q rho*. On the event E that no global sample falls in B (probability (1 - q rho*)^n) the gate's view (samples, labels, and the candidates' outputs on the samples) is identical for c and c' if the gate only evaluates candidates on sample points; for a gate that may inspect candidates arbitrarily, choose B uniformly-at-random among a family so that... [restriction: the gate is black-box, i.e. depends on the candidate only through its outputs on the n sample points]. Then P(accept c') >= P(accept c and E) >= 1 - delta - (1 - (1 - q rho*)^n) = (1 - q rho*)^n - delta, and P(accept c') <= gamma. -ln(1-x) <= x/(1-x) gives the last form. The conditional gate: accept iff zero failures on k samples from nu; a sound candidate always passes; rho >= rho* passes with probability <= (1-rho*)^k <= gamma. K q_min <= sum of masses <= 1.
(4) Under append, each accepted N_t is disjoint from dom f_t which contains all earlier accepted regions; all lie in A_1. err increases by exactly mu(N_t) rho_t at an accepted step and by 0 otherwise. On the good event rho_t <= rho* for accepted steps: sum <= rho* mu(union). Expectation: for any rho* in (0,1], Bad = {some accepted c_t has rho_t > rho*} has P(Bad) <= T (1-rho*)^k <= T exp(-rho* k); err added <= rho* g off Bad and <= g on Bad; so E <= g(rho* + T exp(-rho* k)); take rho* = ln T/k if ln T <= k (giving g(ln T + 1)/k), otherwise the bound g(1+ln T)/k exceeds g and is trivial.
Numerical sanity check (empirical, not proof): for k in {100,1000}, T in {10,1e3,1e6} the adversary of (3a) achieves 0.45-0.59 of the upper bound (1+ln T)/k; a grid search of sup_rho rho*min(1, T(1-rho)^k) never exceeded 0.87 of (1+ln T)/k.
Scope note for (3c): it is stated for black-box gates (the gate depends on a candidate only through its outputs on the n sampled inputs).

**Falsifier verdict (T28): refuted** · novelty: known

Parts (1), (2i), (2ii), (2iii), (3a), (3b) and (3c) checked out; I found no defect. They are standard: Occam/union bound, Ladder-style transcript, multiple testing, and the zero-failure sample bound, which the claim itself acknowledges. (3c) has one minor gap: a sound candidate that is definite on B need not exist when tau=bot on B. Replacing it with c≡bot fixes this.

Part (4) is false as written. Candidates are allowed to abstain inside their region, and N_t is defined as "the part of its guard where the current engine abstains". So any point where an earlier accepted candidate abstained can be claimed again later. That makes the stated pairwise disjointness false. Counterexample: mu uniform on [0,1], tau≡0, f_1≡bot so g=1. Each candidate answers wrongly on a fraction r=1/(k+1) of the current abstention region and abstains elsewhere. Every accepted candidate has rho_t=r≤rho*, so the good event of (2i) holds. Yet the error added is 1-(1-r)^A after A acceptances, which goes to g. So both the pathwise bound rho*·g and the "no dependence on the number of accepted capabilities" claim fail. The expectation bound also fails. I checked it with an exact dynamic-programming calculation of the adversary's best strategy and a 2000-run Monte Carlo check:
- k=100, T=1000: E=0.974 against the claimed 0.079
- k=100, T=100: E=0.307 against 0.056
- k=1000, T=1000: E=0.308 against 0.0079

Separately, the proof of the expectation bound has an arithmetic error. With rho*=lnT/k, T·exp(-rho*·k)=1, so the argument gives g(1+lnT/k), which is trivial, not g(1+lnT)/k. A correct choice, rho*=ln(Tk)/k, gives g(1+lnT+lnk)/k.

Repair: make installation reserve N_t as owned region even where c_t abstains, or restrict N_t to c_t's definite set. Under that repair the pathwise bound holds. The stated expectation bound also appears true: the exact DP gives values below (1+lnT)/k in all tested cases, and a continuum analysis gives k·E ≤ ln(e+1.445T)−1. But a valid proof has to be written; the registered one does not establish it. Recorded as E38 in COUNTEREXAMPLES.

### v2 (claimed_theorem, task T30, 2026-11-28 21:03 UTC)

**Statement.** Parts (1)-(3) are v1 unchanged except for the repair of the witness in (3c). Part (4) is replaced: installation now RESERVES the whole claimed region (ownership), and the expectation bound is replaced by an exact game value with a new proof.

Let N be a region with q = mu(N) > 0, nu = mu(.|N), S = ((x_1,tau(x_1)),...,(x_k,tau(x_k))), x_i i.i.d. nu.

(1) Candidate-set lemma. Let (C,w) be a random countable candidate set with weights w: C -> (0,1], sum_{c in C} w(c) <= 1, (C,w) independent of S. For delta in (0,1): P( exists c in C: c passes S and rho(c) > (ln(1/w(c)) + ln(1/delta))/k ) <= delta.

(2) Gate regimes, arbitrary adaptive proposer.
(2i) Fresh labels, full feedback. At attempt t = 1..T the proposer picks (N_t, c_t) with mu(N_t) > 0 as any function of the entire past (all earlier samples, labels, outcomes, own randomness); then S_t of k_t i.i.d. samples from mu(.|N_t) is drawn, independent of the past given (N_t,c_t); c_t is accepted iff it passes S_t. For fixed w_t > 0 with sum_t w_t <= 1 and k_t >= (ln(1/w_t)+ln(1/delta))/rho*: P(some accepted c_t has rho_t > rho*) <= delta.
(2ii) One hidden reused holdout, bit-only feedback, stop at first accept. Fixed N, one S of size k. The t-th candidate is a function of randomness omega independent of S and of the fact that attempts 1..t-1 were rejected. Then with probability >= 1-delta: if attempt t is the first accepted, rho(c_t) <= (ln(1/w_t)+ln(1/delta))/k (e.g. w_t = 6/(pi^2 t^2)).
(2iii) Holdout fully revealed. Fix, independently of S, a probability mass function P on a countable candidate language. With probability >= 1-delta every candidate c that passes S (however found, including by a proposer that sees S) has rho(c) <= (ln(1/P(c))+ln(1/delta))/k.

(3) Lower bounds.
(3a) Retry inflation. In (2i) with N_t = N, k_t = k, T candidates each of error rate rho_T = 1 - T^(-1/k), stop at first acceptance: P(some acceptance) = 1-(1-1/T)^T >= 1-1/e, so E[error rate on N of the installed candidate] >= (1-1/e)(1-T^(-1/k)) >= (1-1/e)(ln T/k)(1 - ln T/(2k)).
(3b) Reveal without a prior. If nu has no atoms, |Y| >= 2, the proposer sees S and knows tau, the candidate 'tau(x_i) at the k sample points, a wrong definite answer elsewhere' passes S with rho = 1.
(3c) Global benchmark vs region-conditional labels, BLACK-BOX gates. A gate draws n i.i.d. points x_1..x_n from mu and outputs accept/reject as a (possibly randomized) function of (x_i, tau(x_i), c~(x_i))_{i<=n} only, where c~ = c on N and bot outside N. Suppose it accepts every sound candidate with probability >= 1-delta and every candidate with rho >= rho* with probability <= gamma, where 0 < rho* < 1, gamma+delta < 1, |Y| >= 2, and some measurable B subset of N has nu(B) = rho*. Then (1 - q rho*)^n <= gamma + delta, hence n >= ln(1/(gamma+delta)) / (-ln(1 - q rho*)) >= (1 - q rho*) ln(1/(gamma+delta)) / (q rho*). The region-conditional zero-failure gate has delta = 0 and soundness gamma with k = ceil( ln(1/gamma) / (-ln(1-rho*)) ) <= 1 + ln(1/gamma)/rho* labels.

(4) Aggregate guarantee under OWNED-REGION append, and the exact value of the retry game.
Setting. Each candidate c comes with a declared measurable guard G(c) subset of X and is a function c: G(c) -> Y u {bot}. The engine state is (f_t, O_t): O_t is the owned region, O_1 := {f_1 != bot}, A_1 := X \ O_1, g := mu(A_1). At attempt t the proposer (adaptive as in (2i)) submits c_t; put N_t := G(c_t) \ O_t. If mu(N_t) = 0 the attempt is void (nothing changes). Otherwise k fresh i.i.d. samples from mu(.|N_t) are drawn; if c_t passes, f_{t+1} := c_t on N_t, f_t elsewhere, and O_{t+1} := O_t u N_t (the WHOLE of N_t becomes owned, including points where c_t abstains); if c_t fails, (f_{t+1},O_{t+1}) := (f_t,O_t). rho_t := error rate of c_t under mu(.|N_t). Let D_T := err(f_{T+1}) - err(f_1) after T attempts. Then:
(4a) Pathwise. Accepted regions N_t are pairwise disjoint subsets of A_1, and D_T = sum over accepted t of mu(N_t) rho_t. Hence on the event of (2i) (every accepted c_t has rho_t <= rho*): D_T <= rho* mu(union of accepted N_t) <= rho* g, whatever the number of accepted candidates.
(4b) Exact game value. Define v_0 := 0 and v_n := v_{n-1} + max_{r in [0,1]} (1-r)^k (r - v_{n-1}) = v_{n-1} + kappa_k (1 - v_{n-1})^(k+1), with kappa_k := k^k/(k+1)^(k+1). Equivalently z_n := 1 - v_n satisfies z_0 = 1, z_n = z_{n-1} - kappa_k z_{n-1}^(k+1). Then for EVERY proposer strategy, E[D_T] <= g v_T. If moreover mu restricted to A_1 has no atoms, |Y| >= 2 and the proposer knows tau, there is a proposer strategy with E[D_T] = g v_T. So g v_T is the exact value of the T-attempt game 'proposer maximises installed error against a k-sample zero-failure gate with owned-region append'.
(4c) Explicit two-sided bounds, for all integers k >= 1, T >= 1:
 (1 - T^(-1/k)) (1 - (1-1/T)^T) <= v_T <= ln(1 + T/(e-1)) / k <= (1 + ln T)/k.
(4d) Ownership is necessary (this is the refuted v1 form). If instead N_t := G(c_t) \ {f_t != bot} (points where an accepted candidate abstained may be claimed again), then (4a) and the upper bound in (4b) are false: with mu uniform on [0,1], tau = 0, f_1 = bot, candidates that give a wrong answer on a fraction r = 1/(k+1) of the current abstention set and abstain on the rest have rho_t = r each, yet after A acceptances D = 1 - (1-r)^A -> g = 1.

**Definitions.** X inputs, Y definite answers, bot = abstention; tau: X -> Y u {bot} a fixed target; mu a fixed probability distribution on X. A candidate on a region N is a measurable function c: N -> Y u {bot}. Error rate rho(c) = nu{x in N: c(x) != bot and c(x) != tau(x)} with nu = mu(.|N) (a definite answer where tau = bot counts as an error). c 'passes' a labelled sample S iff for every i, c(x_i) = bot or c(x_i) = tau(x_i). c is 'sound' iff rho(c) = 0. err(f) = mu{x: f(x) != bot and f(x) != tau(x)}. In (2i) and (4), rho_t is the error rate of c_t under mu(.|N_t). 'Proposer strategy' in (4): any rule, possibly randomized, mapping the entire past (all drawn samples with labels, accept/reject outcomes, own randomness) to the next candidate with its guard; in the upper bounds the proposer may know tau and mu. In (4) the gate uses the same k at every attempt. e = exp(1).

**Assumptions.** mu and tau fixed (no drift); labels exact. In (2i)/(4) labelled samples from mu(.|N_t) can be drawn, fresh, after c_t is fixed. In (2ii) the only S-dependent information reaching the proposer is the sequence of reject bits. In (2iii) P is independent of S. (3c) is for black-box gates only (decision depends on the candidate only through its outputs at the n sampled points). The achievability half of (4b) needs: mu restricted to A_1 non-atomic, |Y| >= 2, proposer knows tau. Novelty: none claimed for (1)-(3) (Occam/union bound, Ladder-type transcript argument, multiple testing, zero-failure sample size; the reviewer of v1 confirmed 'known'). (4b)-(4c) are an elementary finite-horizon dynamic program; I have not searched for prior art on this exact recursion and claim no novelty.

**Argument.** (1) Condition on (C,w); S is still i.i.d. nu. For fixed c with rho(c) > r_c := (ln(1/w(c))+ln(1/delta))/k: P(c passes) = (1-rho(c))^k <= exp(-k rho(c)) < w(c) delta. Union bound over C gives <= delta; integrate over (C,w).
(2i) Let F_t be the sigma-field of everything before S_t is drawn. P(c_t passes | F_t) = (1-rho_t)^(k_t) <= exp(-k_t rho*) <= w_t delta on {rho_t > rho*}. Sum over t.
(2ii) Given omega, the candidate submitted at attempt t on the event 'all earlier rejected' is a fixed c_t(omega); the first accepted candidate lies in C = {c_t(omega)} with weights w_t (merge duplicates keeping the larger weight); (C,w) is independent of S; apply (1).
(2iii) Apply (1) with C the whole language, w = P; the conclusion is simultaneous over all c.
(3a) Fresh samples: each attempt passes independently with probability (1-rho_T)^k = 1/T. 1 - e^(-u) >= u - u^2/2 with u = ln T/k.
(3b) The k sample points have nu-mass 0.
(3c) Let c0 = bot on all of N (sound). Let c' = bot on N \ B and c'(x) = y'(x) on B with y'(x) in Y, y'(x) != tau(x) (exists since |Y| >= 2; if tau(x) = bot any y works). rho(c') = nu(B) = rho*, mu(B) = q rho*. Let E = {no x_i in B}, P(E) = (1 - q rho*)^n. Couple the two runs with the same sample and the same internal randomness: on E the gate's inputs for c0 and c' coincide, so its outputs coincide. P(accept c') >= P(E and accept c0) >= P(E) - P(reject c0) >= (1 - q rho*)^n - delta; and P(accept c') <= gamma. The last inequality uses -ln(1-x) <= x/(1-x). Conditional gate: a sound candidate always passes; rho >= rho* passes with probability <= (1-rho*)^k <= gamma.
(4a) By construction N_t is disjoint from O_t, and O_t contains O_1 and every earlier accepted N_s; so accepted regions are pairwise disjoint subsets of A_1. f_{t+1} differs from f_t only on N_t, where f_t = bot (N_t is disjoint from O_1 = {f_1 != bot} and from earlier accepted regions, the only places where f was ever changed), so err increases by exactly mu{x in N_t: c_t wrong} = mu(N_t) rho_t. Sum and use rho_t <= rho*, disjointness, and union subset of A_1.
(4b) Closed form of the max: d/dr [(1-r)^k (r-v)] = (1-r)^(k-1) [(1-r) - k(r-v)], zero at r* = (1+kv)/(k+1) in [v,1]; there 1-r* = k(1-v)/(k+1), r*-v = (1-v)/(k+1), giving kappa_k (1-v)^(k+1) >= 0. So v_n is nondecreasing and stays in [0,1) (z_n = z_{n-1}(1 - kappa_k z_{n-1}^k) in (0,1]).
Upper bound. Let G_t := g - mu(O_t \ O_1) = mass of A_1 not yet owned before attempt t, and R_t := sum over accepted s >= t of mu(N_s) rho_s (error added from attempt t on). Claim: E[R_t | F_t] <= G_t v_{T-t+1} for t = T+1, T, ..., 1 (F_t = everything before attempt t's sample, which determines N_t, c_t, rho_t, G_t). For t = T+1 both sides are 0. Induction step, with n = T-t+1, a = mu(N_t) <= G_t (N_t subset of unowned part of A_1), p = (1-rho_t)^k = P(accept | F_t) (if a = 0 the attempt is void and the claim follows from v_{n-1} <= v_n): on acceptance G_{t+1} = G_t - a, on rejection G_{t+1} = G_t, and by the tower property and the induction hypothesis at F_{t+1},
E[R_t | F_t] <= p (a rho_t + (G_t - a) v_{n-1}) + (1-p) G_t v_{n-1} = G_t v_{n-1} + p a (rho_t - v_{n-1}).
If rho_t <= v_{n-1} this is <= G_t v_{n-1} <= G_t v_n. Otherwise use a <= G_t: <= G_t (v_{n-1} + (1-rho_t)^k (rho_t - v_{n-1})) <= G_t v_n by definition of v_n. At t = 1: E[D_T] = E[R_1] <= G_1 v_T = g v_T.
Achievability. With n attempts left and nothing yet accepted, the proposer submits guard = A_1 (so N_t = A_1), and c_t = a wrong definite answer on a set B_n subset of A_1 with mu(B_n) = r_n g, r_n := (1 + k v_{n-1})/(k+1) (exists by non-atomicity; wrong answer exists since |Y| >= 2 and tau is known), bot on A_1 \ B_n. Then rho_t = r_n. On acceptance all of A_1 is owned, later attempts are void, and D = g r_n. On rejection nothing changes. The value W_n of this strategy satisfies W_n = (1-r_n)^k g r_n + (1 - (1-r_n)^k) W_{n-1}, W_0 = 0, which with W_{n-1} = g v_{n-1} gives W_n = g (v_{n-1} + (1-r_n)^k (r_n - v_{n-1})) = g v_n.
(4c) Upper bound. (1-r)^k <= e^(-kr), and for real r, e^(-kr)(r - v) is maximised at r = v + 1/k with value e^(-kv-1)/k. So u_n := k v_n satisfies u_n <= phi(u_{n-1}), phi(u) := u + e^(-u-1), phi increasing on [0,inf) (phi' = 1 - e^(-u-1) > 0). Let b := 1/(e-1). Claim u_n <= ln(1 + b n). n = 0: equality. Step: with m := 1 + b(n-1) >= 1, u_n <= phi(u_{n-1}) <= phi(ln m) = ln m + 1/(e m). It suffices that 1/(e m) <= ln(1 + b/m). Since ln(1+x) >= x/(1+x), ln(1 + b/m) >= b/(m+b), and b/(m+b) >= 1/(e m) iff m(e b - 1) >= b iff m b >= b (because e b - 1 = 1/(e-1) = b) iff m >= 1. Hence v_T <= ln(1 + T/(e-1))/k. Finally 1 + T/(e-1) <= e T for T >= 1, giving <= (1 + ln T)/k.
Lower bound. By (4b) v_T is at least the value (per unit g) of any particular strategy in the non-atomic setting; the recursion itself does not depend on mu, so the inequality is a statement about the numbers v_T. Take the strategy 'guard A_1, wrong on a fraction r = 1 - T^(-1/k), bot elsewhere, repeat until accepted': each attempt before the first acceptance passes independently with probability (1-r)^k = 1/T; value r (1 - (1-1/T)^T). (Purely analytic version: induction shows v_n >= r (1 - (1-p)^n) with p = (1-r)^k, because v_n >= v_{n-1} + p (r - v_{n-1}) = (1-p) v_{n-1} + p r.)
(4d) Counterexample of the v1 reviewer: under the non-owning rule the abstention set after A acceptances has mass (1-r)^A and each accepted candidate adds error r times the current abstention mass, so D = 1 - (1-r)^A; every accepted candidate has rho_t = r, so the event of (2i) holds for any rho* >= r, but D -> 1 > rho* g. The reviewer's exact DP gave E[D] = 0.974 at k = 100, T = 1000.
Numerical checks (empirical, not proof): recursion evaluated for k in {1,2,3,5,10,30,100,1000,10000}, T in {1,...,3000}: both bounds of (4c) hold in all cases; v_T / (ln(1+T/(e-1))/k) ranged from 0.13 (k = 1, large T, where the e^(-kr) relaxation is loose) to 0.94. Values: k=100,T=100: v = 0.03580 (bounds 0.0285, 0.0408); k=100,T=1000: 0.05737 (0.0422, 0.0637); k=1000,T=1000: 0.005896 (0.00435, 0.00637) - these match the reviewer's independent DP values 0.036, 0.057, 0.0059. Monte Carlo of the optimal strategy (k=100, T=100, 200000 runs): 0.035805 against v_T = 0.035799.

**Falsifier verdict (T31): survived** · novelty: likely_known

I tried seriously to break H8 v2 and found no defect.

**Parts (1)–(3).** I re-derived each part and found no gap.
- (1): conditional union bound, (1-rho)^k <= e^{-k rho} < w delta.
- (2i): per attempt, P(pass | F_t) = (1-rho_t)^{k_t}, then summed.
- (2ii): the candidate set {c_t(omega)} with merged weights is independent of S, and the merged weight is at least w_t.
- (2iii) and (3a) hold. In (3a), 1 - e^{-u} >= u - u^2/2.
- (3b): sample points have mass 0.
- (3c): the repaired witness c0 = bot is sound. The coupling on E = {no point in B} gives (1 - q rho*)^n <= gamma + delta, and -ln(1-x) <= x/(1-x) gives the stated bound on n.

**Part (4).**
- (4a): N_t is disjoint from O_t, and O_t contains O_1 and every earlier accepted region. So f_t = bot on N_t and the error increment is exactly mu(N_t) rho_t. Correct.
- (4b), closed form: the maximiser r* = (1+kv)/(k+1) and the value kappa_k (1-v)^{k+1} are correct.
- (4b), upper bound: the induction is valid. It gives E[R_t|F_t] <= G_t v_{n-1} + p a (rho_t - v_{n-1}); either rho_t <= v_{n-1}, or one uses a <= G_t. Adaptivity is handled through F_t and F_{t+1}, and void attempts through v_{n-1} <= v_n.
- (4b), achievability: guard = A_1, wrong on a fraction r_n, bot elsewhere. This gives W_n = g v_n. It needs non-atomicity and a measurable wrong-label choice; the latter is fine with two fixed labels y1, y2.
- (4c), upper bound: the e^{-kr} relaxation is valid because the max is attained at r >= v. phi is increasing. The key step, 1/(em) <= ln(1 + b/m), follows from eb - 1 = b and m >= 1. And 1 + T/(e-1) <= eT for T >= 1.
- (4c), lower bound: follows from v_n >= (1-p) v_{n-1} + p r.
- (4d): matches my v1 counterexample.

**Computation (empirical, not proof).**
- The recursion reproduces the stated values: 0.0357993 (k=100, T=100), 0.0573738 (k=100, T=1000), 0.0058955 (k=1000, T=1000).
- Both bounds in (4c) hold for k in {1,2,3,5,10,30,100,1000,10000} and all T <= 3000. The ratio v_T / upper bound lies in [0.134, 0.938], as stated.
- I also ran a grid DP over general strategies (k=3, T=6), allowing partial claims a <= G and any r. It matches g v_n to grid accuracy (n=6: 0.318822 vs 0.318824). So no multi-claim strategy beats the bound in that test.

**Caveats (not defects).**
1. Ownership buys the harm bound by allowing freezing. A sound but useless candidate (c = bot on guard X) is accepted with probability 1 and permanently reserves all of A_1, which blocks all future improvement. v2 makes no progress claim, but anyone citing (4) should say so.
2. In (3c), the gap between n and k is only the 1/q overhead of sampling from mu instead of mu(.|N). The expected number of labelled points inside N (about nq) matches the conditional gate's ~ln(1/gamma)/rho*. This is not a deeper separation.
3. (1)–(3) are standard, as the claim itself says.

**Novelty.** The (4b) recursion v_n = v_{n-1} + max_r P(accept at r)(r - v_{n-1}) has the form of the standard one-unit, discrete-time, finite-horizon posted-price dynamic-pricing DP. Here the acceptance probability is (1-r)^k, i.e. buyer values distributed Beta(1,k). See e.g. Gallego & van Ryzin 1994, doi:10.1287/mnsc.40.8.999. I found that paper only by title search and did not read it; the mapping is my own observation. That is why I rate novelty "likely_known". No novelty is claimed in any case.

Recorded as E42 in COUNTEREXAMPLES.

## H9 — Statistical mechanics of gated evolution: Barker gate => Gibbs equilibrium, free-energy H-theorem, T-independent holdout reuse, Fermi-Dirac occupation law

Status: **survived_review** (version 3)

### v1 (claimed_theorem, task T23, 2026-11-28 21:13 UTC)

**Statement.** Setting. KB is a countable set of knowledge bases. Each K has a score u(K,z) in [-lam,1] on a labelled example z (lam >= 0). H = (z_1..z_n) i.i.d. from a fixed law; U_hat_H(K) = (1/n) sum_i u(K,z_i); U(K) = E u(K,z). p0 is a probability on KB with full support; Q is a Markov kernel on KB (the proposer). BARKER GATE at inverse temperature beta > 0: from K_t draw K' ~ Q(K_t,.), set K_{t+1} = K' with probability sigma(beta (U_hat_H(K') - U_hat_H(K_t))), sigma(x) = 1/(1+e^{-x}); otherwise K_{t+1} = K_t. K_1 is fixed independently of H. Write Delta = (1+lam)/n, pi_H(K) = p0(K) exp(beta U_hat_H(K))/Z_H, and F_H(rho) = -E_rho[U_hat_H] + (1/beta) KL(rho || p0) (free energy of a law rho on KB).
(T1) Equilibrium. If Q is reversible w.r.t. p0 (p0(K)Q(K,K') = p0(K')Q(K',K); e.g. independent proposals Q(K,.) = p0, or a symmetric mutation kernel with p0 uniform on a finite KB), then the gated chain is reversible w.r.t. pi_H. The gate never evaluates p0 or Q.
(T2) H-theorem. Under (T1), for every law rho with KL(rho||p0) finite: F_H(rho) - F_H(pi_H) = (1/beta) KL(rho || pi_H) >= 0, and if rho_t is the law of K_t given H then F_H(rho_{t+1}) <= F_H(rho_t) for all t. So free energy is a Lyapunov function of the evolution loop for every reversible proposer, with no competence assumption.
(T3) Reuse and overfitting. (a) Equilibrium: if K ~ pi_H then |E[U_hat_H(K)] - E[U(K)]| <= (1+lam)(e^{2 beta Delta} - 1), with no dependence on the number of evolution steps or on |KB|. (b) Finite time, any proposer: let the proposal at step t be drawn from any kernel that may depend on the whole past trajectory and accept bits but depends on H only through them (Q need not be reversible). Then |E[U_hat_H(K_T)] - E[U(K_T)]| <= (1+lam)(e^{2 beta Delta (T-1)} - 1). (c) Combined, under (T1): with D_T = E_H[TV(law(K_T | H), pi_H)], |E[U_hat_H(K_T)] - E[U(K_T)]| <= (1+lam) min{ e^{2 beta Delta (T-1)} - 1, e^{2 beta Delta} - 1 + 2 D_T }. Hence the overfitting bound is not monotone in T: it grows while the trajectory is being recorded and falls back to the equilibrium value as the chain forgets its path.
(T4) Oracle inequality at equilibrium. For K ~ pi_H: E[U(K)] >= sup_rho { E_rho[U] - KL(rho||p0)/beta } - (1+lam)(e^{2 beta Delta} - 1), the sup over H-independent laws rho. In particular for any K* with l = ln(1/p0(K*)) <= 0.86 n and beta = sqrt(n l/3.44)/(1+lam): E[U(K)] >= U(K*) - 3.71 (1+lam) sqrt(l/n).
(T5) Ideal gas of capabilities (exactly solvable case). Let KB = {0,1}^M, p0 = product of Bernoulli(p_j), 0 < p_j < 1, and suppose the score is additive, u(K,z) = sum_j K_j u_j(z) (this holds when capability j is installed by append on pairwise disjoint guards). Put g_hat_j = (1/n) sum_i u_j(z_i), g_j = E u_j(z). Then pi_H is a product law with occupation probabilities P(K_j = 1) = sigma(beta g_hat_j + ln(p_j/(1-p_j))) (a Fermi-Dirac law with energy -g_hat_j and chemical potential (1/beta) ln(p_j/(1-p_j))), and E[U(K) | H] = sum_j g_j sigma(beta g_hat_j + ln(p_j/(1-p_j))). A capability is held with probability >= 1/2 iff g_hat_j >= (1/beta) ln((1-p_j)/p_j).
(T6) Zero-temperature contrast. Take lam = 1, N candidates whose scores u(K,z_i) are i.i.d. uniform on {-1,+1} across K and i (so U = 0 for all K), and a greedy gate that ends at argmax_K U_hat_H(K). Then P(U_hat_H(K_final) = 1) = 1 - (1 - 2^{-n})^N >= 1 - exp(-N 2^{-n}), i.e. overfitting gap 1 with probability >= 1 - 1/e once N >= 2^n; whereas by (T3a) the Barker equilibrium on the same instance has expected gap <= 2(e^{4 beta/n} - 1) for every N.
(T7) Cost (limitation). For independent proposals Q(K,.) = p0: TV(law(K_T|H), pi_H) <= (1 - c)^{T-1} with c = 1/(1 + e^{beta(1+lam)}). This bound needs T of order e^{beta(1+lam)}; nothing better is claimed for uninformed proposers.

**Definitions.** KL(rho||p) = sum_K rho(K) ln(rho(K)/p(K)). TV(rho,pi) = sup_A |rho(A) - pi(A)|. 'Law of K_t given H' is over the proposer's and the gate's internal randomness. Z_H = sum_K p0(K) exp(beta U_hat_H(K)) <= e^beta < infinity. Expectations E[.] without subscript are over H and all internal randomness. Greedy gate in (T6): any procedure whose final state is a maximiser of U_hat_H over the N candidates (e.g. accept iff U_hat strictly increases, with independent uniform proposals, run until every candidate has been proposed). In (T5), 'append on disjoint guards' means K_j = 1 installs capability j whose answers are definite only on a region G_j, the G_j pairwise disjoint and disjoint from the base engine's domain, and u_j(z) is the score contribution of capability j on z (zero if the input of z is outside G_j).

**Assumptions.** Fixed example law (no drift); H i.i.d.; K_1 independent of H; the proposer receives no H-dependent information other than the accept/reject bits (in T1, T2, T7 the kernel Q is a fixed H-independent kernel). Scores bounded in [-lam,1]. Reversibility of Q w.r.t. p0 is assumed in T1, T2, T3c, T4, T7 and NOT in T3b. For convergence of law(K_t|H) to pi_H one additionally needs irreducibility (the Barker gate gives aperiodicity whenever some proposal can be rejected); T1-T6 do not assert convergence, T7 proves it for independent proposals. Novelty: the ingredients are classical (Barker 1965 acceptance rule; Gibbs posterior and its variational characterisation; exponential mechanism and DP-implies-generalisation; data-processing H-theorem for Markov chains; Doeblin minorisation). What is proposed as possibly new is the assembled formalism for self-evolving engines (gate temperature as the single control parameter, free energy as the progress functional, equilibrium reuse bound independent of T, occupation law for capabilities). Prior-art check is pending and no priority is claimed.

**Argument.** (T1) For K != K': pi_H(K) Q(K,K') sigma(beta(Uh' - Uh)) = [p0(K)Q(K,K')/Z_H] * e^{beta Uh} e^{beta Uh'}/(e^{beta Uh} + e^{beta Uh'}), which is symmetric in (K,K') because p0(K)Q(K,K') is. So detailed balance holds.
(T2) KL(rho||pi_H) = sum rho ln(rho/p0) - beta E_rho[Uh] + ln Z_H = beta F_H(rho) + ln Z_H, and F_H(pi_H) = -(1/beta) ln Z_H (put rho = pi_H). Let P_H be the gated kernel; pi_H P_H = pi_H, and KL(rho P || pi P) <= KL(rho || pi) (data processing), so KL(rho_{t+1}||pi_H) <= KL(rho_t||pi_H); translate by the identity.
(T3a) If H and H' differ in one example then |Uh_H(K) - Uh_H'(K)| <= Delta for all K, so pi_H(K)/pi_H'(K) <= e^{beta Delta} * Z_H'/Z_H <= e^{2 beta Delta}. Put ut = u + lam in [0,1+lam], eps = 2 beta Delta. Let H^(i) be H with z_i replaced by an independent copy. E_{K~pi_H}[ut(K,z_i)] <= e^{eps} E_{K~pi_{H^(i)}}[ut(K,z_i)] pointwise. Taking expectations, z_i is independent of H^(i), which is distributed as H, so the right side is e^{eps} E[U(K)+lam]. Averaging over i: E[Uh_H(K)+lam] <= e^{eps} E[U(K)+lam]; symmetrically >= e^{-eps} E[U(K)+lam]. Since 0 <= E[U(K)+lam] <= 1+lam, both differences are at most (1+lam)(e^{eps}-1).
(T3b) Given the past and the proposal K', the accept probability is sigma(beta d) with d = Uh_H(K') - Uh_H(K_t); changing one example moves d by at most 2 Delta, and sigma(x+s)/sigma(x) <= e^{s}, (1-sigma(x-s))/(1-sigma(x)) <= e^{s} for s >= 0. So the law of the whole trajectory (proposals and bits) over T-1 steps changes by a factor at most e^{2 beta Delta (T-1)} when one example is replaced (proposals have H-independent conditional laws given the past). The marginal law of K_T inherits the factor; repeat the argument of (T3a) with eps = 2 beta Delta (T-1).
(T3c) The function K -> Uh_H(K) - U(K) takes values in an interval of length at most 2(1+lam), so replacing law(K_T|H) by pi_H changes its expectation by at most 2(1+lam) TV; then apply (T3a).
(T4) From (T2), F_H(pi_H) <= F_H(rho), hence E_{pi_H}[Uh_H] >= E_rho[Uh_H] - KL(rho||p0)/beta (drop KL(pi_H||p0) >= 0). Take E over H with rho fixed: E[Uh_H(K)] >= E_rho[U] - KL(rho||p0)/beta. Subtract the gap bound (T3a). For rho = point mass at K*: KL = l. If x = 2 beta Delta <= 1 then e^x - 1 <= (e-1)x <= 1.72 x, so the loss is at most l/beta + 3.44 beta (1+lam)^2/n; beta = sqrt(n l/3.44)/(1+lam) gives 2(1+lam) sqrt(3.44 l/n) <= 3.71(1+lam) sqrt(l/n), and x <= 1 iff l <= 0.86 n.
(T5) pi_H(K) is proportional to prod_j [p_j e^{beta g_hat_j}]^{K_j} (1-p_j)^{1-K_j}, a product measure; normalise each factor. E[U(K)|H] = sum_j g_j P(K_j = 1 | H). Threshold: sigma(a) >= 1/2 iff a >= 0.
(T6) P(candidate K has all n scores +1) = 2^{-n}, independent across K. On that event the argmax has Uh = 1 while U = 0. The Barker bound is (T3a) with lam = 1, Delta = 2/n.
(T7) P_H(K,A) >= sum_{K' in A, K' != K} p0(K') sigma(beta(Uh(K') - Uh(K))) + (stay mass) >= c p0(A) for all K, A, because |Uh(K') - Uh(K)| <= 1+lam and the stay mass covers K itself (if K in A, P_H(K,{K}) >= p0(K) >= c p0(K)). Doeblin's theorem gives TV(rho P^t, pi) <= (1-c)^t.
Numerical sanity check (empirical, not proof): on 300 random instances (3-7 states, random reversible Q, random scores, beta in [0.1,20]) detailed balance held to 3e-17, free energy never increased along 30 steps (max increase 4e-16), and max |ln(pi_H/pi_H')|/(2 beta Delta) was 0.9998; the occupation formula of (T5) matched exact enumeration for M = 6 to 8 digits.

**Falsifier verdict (T32): gaps_found** · novelty: likely_known

The mathematical core of H9 v1 survived. I re-derived every part by hand and found no counterexample. I also checked T3a and T3b by exact computation over every dataset H, across 300 random small instances including non-reversible proposers: the worst ratio of gap to bound was 0.046 (T3a) and 0.009 (T3b). Detailed balance (T1), the KL identity and its use as a Lyapunov function (T2), the e^{2 beta Delta} density-ratio and DP-transfer argument (T3a), the per-step factor e^{2 beta Delta} for the Barker accept probability (T3b), the TV transfer (T3c), the constants in T4 (2 sqrt(3.44) = 3.709 <= 3.71; x <= 1 iff l <= 0.86 n), the product/Fermi-Dirac law (T5), the greedy argmax probability (T6) and the Doeblin constant c = sigma(-beta(1+lam)) (T7) are all correct.

Gaps found:
1. T5 parenthetical. Appending capabilities on disjoint guards gives the affine form u = u_0 + sum_j K_j u_j, not the linear form, where u_0 is the base engine's score. pi_H and the occupation law are unchanged. But E[U(K)|H] is missing the term g_0 = E u_0 unless the base engine scores 0 everywhere. That condition is not stated.
2. T3c "falls back to the equilibrium value". This needs D_T -> 0, i.e. irreducibility or mixing, which T3c does not assume. With a reducible Q the min-bound can be monotone. Also, a non-monotone bound says nothing about whether the true gap is non-monotone.
3. Edge case in T4: l = 0 gives beta = 0, which is outside the allowed beta > 0. This only happens when KB is a single point.
4. Substantive caveat, not an error. T4 holds only at exact equilibrium. With uninformed proposers, T7 certifies mixing only after T ~ exp(sqrt(n l / 3.44)) steps at the T4 temperature. The finite-time bound T3b is vacuous for T >> n/beta. So no oracle guarantee in feasible time is established.
5. T2 needs only stationarity of pi_H; this is the standard decrease of relative entropy for any Markov chain. Calling it a "Lyapunov function of the evolution loop" says nothing about E[U_hat] increasing.

Novelty: the claim already concedes that the ingredients are classical: exponential mechanism / Gibbs posterior, the DP-to-generalisation transfer, PAC-Bayes oracle inequalities, the Markov-chain H-theorem, Doeblin minorisation. Barker-acceptance MCMC has been studied under differential privacy (Yildirim & Ermis 2019, Statistics and Computing, doi:10.1007/s11222-018-9847-x); I saw only the metadata, not the paper. I judge the assembled results to be a straightforward combination, so: likely_known.

### v2 (claimed_theorem, task T33, 2026-11-28 21:17 UTC)

**Statement.** Setting. KB is a countable set of knowledge bases. Each K has a score u(K,z) in [-lam,1] on a labelled example z (lam >= 0). H = (z_1..z_n) i.i.d. from a fixed law; U_hat_H(K) = (1/n) sum_i u(K,z_i); U(K) = E u(K,z). p0 is a probability on KB with full support; Q is a Markov kernel on KB (the proposer). BARKER GATE at inverse temperature beta > 0: from K_t draw K' ~ Q(K_t,.), set K_{t+1} = K' with probability sigma(beta (U_hat_H(K') - U_hat_H(K_t))), sigma(x) = 1/(1+e^{-x}); otherwise K_{t+1} = K_t. K_1 is fixed independently of H. Write Delta = (1+lam)/n, pi_H(K) = p0(K) exp(beta U_hat_H(K))/Z_H, and F_H(rho) = -E_rho[U_hat_H] + (1/beta) KL(rho || p0).

(T1) Equilibrium. If Q is reversible w.r.t. p0 (p0(K)Q(K,K') = p0(K')Q(K',K)), the gated chain is reversible w.r.t. pi_H. The gate never evaluates p0 or Q.

(T2) Relative-entropy monotonicity (changed wording). For every law rho with KL(rho||p0) finite, F_H(rho) - F_H(pi_H) = (1/beta) KL(rho || pi_H) >= 0. If pi_H is stationary for the gated chain (in particular under T1) and rho_t is the law of K_t given H, then F_H(rho_{t+1}) <= F_H(rho_t). Equivalently E_{rho_t}[U_hat_H] - (1/beta) KL(rho_t||p0) is nondecreasing in t. This is the standard relative-entropy decrease of a Markov chain towards its stationary law; it does NOT say that E_{rho_t}[U_hat_H] alone is nondecreasing, and no such claim is made.

(T3) Reuse and overfitting. (a) Equilibrium: if K ~ pi_H then |E[U_hat_H(K)] - E[U(K)]| <= (1+lam)(e^{2 beta Delta} - 1), independent of the number of steps and of |KB|. (b) Finite time, any proposer: if the proposal at step t is drawn from any kernel depending on the past trajectory and accept bits but on H only through them, then |E[U_hat_H(K_T)] - E[U(K_T)]| <= (1+lam)(e^{2 beta Delta (T-1)} - 1). (c) Under (T1), with D_T = E_H[TV(law(K_T | H), pi_H)]: |E[U_hat_H(K_T)] - E[U(K_T)]| <= (1+lam) min{ e^{2 beta Delta (T-1)} - 1, e^{2 beta Delta} - 1 + 2 D_T }. (c') Only when D_T -> 0 does the right side of (c) return to the equilibrium value; e.g. for independent proposals Q(K,.) = p0, (T7) gives the explicit bound (1+lam) min{ e^{2 beta Delta (T-1)} - 1, e^{2 beta Delta} - 1 + 2(1-c)^{T-1} }. With a reducible Q, D_T need not vanish and (c) gives nothing beyond (b). (c) is a statement about the BOUND; no claim is made that the true gap is non-monotone in T (in the model of T5/T8 the true gap is in fact nondecreasing in T, see T8c).

(T4) Oracle inequality at exact equilibrium. For K ~ pi_H: E[U(K)] >= sup_rho { E_rho[U] - KL(rho||p0)/beta } - (1+lam)(e^{2 beta Delta} - 1), the sup over H-independent laws rho. In particular for any K* with l = ln(1/p0(K*)) satisfying 0 < l <= 0.86 n and beta = sqrt(n l/3.44)/(1+lam): E[U(K)] >= U(K*) - 3.71 (1+lam) sqrt(l/n). LIMITATION (stated as part of the claim): T4 concerns the exact equilibrium law. For a general KB with uninformed proposers the only mixing certificate offered is T7, which at this beta needs T of order exp(sqrt(n l/3.44)) steps, while T3b is vacuous for T >> n/beta. So in general NO oracle guarantee in feasible time is established. T8 below gives one in the exactly solvable additive model only.

(T5) Ideal gas of capabilities. Let KB = {0,1}^M, p0 = product of Bernoulli(p_j), 0 < p_j < 1, and suppose the score is affine: u(K,z) = u_0(z) + sum_j K_j u_j(z) (u_0 = score of the base engine; this form holds when capability j is installed by append on pairwise disjoint guards disjoint from the base domain). Put g_hat_j = (1/n) sum_i u_j(z_i), g_j = E u_j(z), g_0 = E u_0(z), mu_j = ln(p_j/(1-p_j)), n_j(H) = sigma(beta g_hat_j + mu_j). Then
(a) pi_H is a product law with P(K_j = 1 | H) = n_j(H) (Fermi-Dirac form, energy -g_hat_j, chemical potential mu_j/beta); u_0 does not affect pi_H; E[U(K) | H] = g_0 + sum_j g_j n_j(H). A capability is held with probability >= 1/2 iff g_hat_j >= -mu_j/beta.
(b) Exact overfitting identity: for K ~ pi_H, E[U_hat_H(K)] - E[U(K)] = sum_j Cov_H(g_hat_j, n_j(H)), and 0 <= sum_j Cov_H(g_hat_j, n_j(H)) <= (beta/(4n)) sum_j Var(u_j(z)). If moreover the u_j have disjoint supports (u_j(z) u_k(z) = 0 for j != k) then sum_j Var(u_j(z)) <= (1+lam)^2, so the equilibrium gap lies in [0, beta (1+lam)^2/(4n)]: it is one-signed (optimistic), linear in beta, and independent of M.

(T6) Zero-temperature contrast. Take lam = 1, N candidates whose scores u(K,z_i) are i.i.d. uniform on {-1,+1} across K and i (so U = 0), and a greedy gate ending at argmax_K U_hat_H(K). Then P(U_hat_H(K_final) = 1) = 1 - (1 - 2^{-n})^N >= 1 - exp(-N 2^{-n}); whereas by (T3a) the Barker equilibrium on the same instance has expected gap <= 2(e^{4 beta/n} - 1) for every N.

(T7) Cost. For independent proposals Q(K,.) = p0: TV(law(K_T|H), pi_H) <= (1 - c)^{T-1}, c = 1/(1 + e^{beta(1+lam)}).

(T8) NEW in v2: exact finite-time equilibration in the ideal gas. In the setting of T5 with p_j = 1/2 for all j (p0 uniform), let the proposer flip one coordinate j_t of K_t, where the index sequence (j_t) is independent of H and of the gate's randomness.
(a) Heat-bath property: after any step in which coordinate j is proposed, K_j = 1 with probability sigma(beta g_hat_j), whatever the previous state; conditionally on (j_t) and H, the coordinates proposed at least once before time T are independent with these marginals and the others equal their K_1 values.
(b) Systematic scan j_t = t (t = 1..M): law(K_{M+1} | H) = pi_H EXACTLY, for every K_1 and every H. Random scan (j_t i.i.d. uniform on [M]; then Q is symmetric, hence reversible w.r.t. p0): TV(law(K_T|H), pi_H) <= M (1 - 1/M)^{T-1} <= M e^{-(T-1)/M}.
(c) Exact finite-time gap: E[U_hat_H(K_T)] - E[U(K_T)] = sum_j q_j(T) Cov_H(g_hat_j, sigma(beta g_hat_j)), where q_j(T) = P(coordinate j proposed before time T) (= 1 - (1-1/M)^{T-1} for random scan). Hence in this model the true gap is nonnegative, nondecreasing in T, and saturates at the equilibrium value of T5(b); it never exceeds beta (1+lam)^2/(4n) under disjoint supports, whereas the trajectory bound (T3b) for the same run is (1+lam)(e^{2 beta Delta (T-1)} - 1), which diverges.
(d) Feasible-time oracle inequality: after one systematic sweep (M gate evaluations), T3a and T4 hold for K_{M+1} with p0 uniform; in particular if 0 < M ln 2 <= 0.86 n and beta = sqrt(n M ln 2/3.44)/(1+lam), then E[U(K_{M+1})] >= max_K U(K) - 3.71 (1+lam) sqrt(M ln 2 / n).

**Definitions.** KL(rho||p) = sum_K rho(K) ln(rho(K)/p(K)). TV(rho,pi) = sup_A |rho(A) - pi(A)|. 'Law of K_t given H' is over the proposer's and the gate's internal randomness. Z_H = sum_K p0(K) exp(beta U_hat_H(K)) <= e^beta < infinity. E[.] without subscript is over H and all internal randomness; Cov_H and Var are over H (resp. over a single example z). Greedy gate in (T6): any procedure whose final state is a maximiser of U_hat_H over the N candidates. In (T5), 'append on disjoint guards' means K_j = 1 installs capability j whose answers are definite only on a region G_j, the G_j pairwise disjoint and disjoint from the base engine's domain; u_0(z) is the base engine's score on z and u_j(z) the score change caused by capability j on z (zero if the input of z is outside G_j, which gives disjoint supports). In (T8) the systematic-scan proposer is time-inhomogeneous (not a fixed kernel Q); (T8b) for it is proved directly and does not go through T1. 'Feasible time' means a number of gate evaluations polynomial in M and n.

**Assumptions.** Fixed example law (no drift); H i.i.d.; K_1 independent of H; the proposer receives no H-dependent information other than the accept/reject bits (in T1, T2, T7 the kernel Q is fixed and H-independent; in T8 the index sequence is independent of H and of the gate). Scores bounded in [-lam,1] for every K (in T5/T8 this constrains u_0 and the u_j jointly; the identities T5a, T5b-equality, T8a-c need only integrability, the bounded-score assumption is used for the (1+lam)^2 bound and for T8d). Reversibility of Q w.r.t. p0 is assumed in T1, T3c, T4 (through pi_H being the law of K), T7, and NOT in T3b; T2 needs only stationarity of pi_H. Convergence of law(K_t|H) to pi_H is NOT asserted except in T7 (independent proposals) and T8 (ideal gas, p0 uniform). T8 requires the affine score AND p_j = 1/2; for p_j != 1/2 a symmetric flip proposer is not reversible w.r.t. p0 and T8 is not claimed.
Changes from v1 in response to the review: (1) T5 now uses the affine form with base score u_0 and E[U(K)|H] includes g_0; (2) 'falls back to the equilibrium value' is now conditional on D_T -> 0 and explicitly a statement about the bound only; (3) T4 requires l > 0; (4) the feasible-time limitation is part of the statement of T4; (5) T2 no longer uses the phrase 'Lyapunov function of the evolution loop' and disclaims monotonicity of E[U_hat]. Added: T5(b) exact covariance identity for the gap, and T8.
Novelty (honest status): the reviewer rated v1 'likely_known' and I agree for T1-T4, T6, T7: Barker acceptance (1965), Gibbs posterior / exponential mechanism, DP-implies-generalisation and holdout reuse (Dwork et al., arXiv:1506.02629 - abstract retrieved), PAC-Bayes-type oracle inequalities, relative-entropy decrease for Markov chains, Doeblin minorisation. Barker acceptance under differential privacy was studied by Yildirim & Ermis, 'Exact MCMC with differentially private moves', Statistics and Computing 2019, DOI 10.1007/s11222-018-9847-x (bibliographic record retrieved; paper NOT read). T8(a) is the classical fact that a Barker update of a two-state conditional is a heat-bath (Glauber) update, and T8(b) is a coupon-collector strong-uniform-time argument; both are folklore. What I have not located in prior art is the application: the capability-occupation law with the exact covariance formula for holdout overfitting (T5b, T8c) and the M-evaluation oracle inequality for append-on-disjoint-guards engines (T8d). No priority is claimed; these are modest, and a targeted prior-art search for T5b/T8c has not been done.

**Argument.** (T1) For K != K': pi_H(K) Q(K,K') sigma(beta(Uh' - Uh)) = [p0(K)Q(K,K')/Z_H] * e^{beta Uh} e^{beta Uh'}/(e^{beta Uh} + e^{beta Uh'}), symmetric in (K,K') because p0(K)Q(K,K') is.
(T2) KL(rho||pi_H) = sum rho ln(rho/p0) - beta E_rho[Uh] + ln Z_H = beta F_H(rho) + ln Z_H, and F_H(pi_H) = -(1/beta) ln Z_H. If pi_H P_H = pi_H then KL(rho P_H || pi_H) = KL(rho P_H || pi_H P_H) <= KL(rho || pi_H) (data processing); translate by the identity.
(T3a) If H, H' differ in one example then |Uh_H(K) - Uh_H'(K)| <= Delta for all K, so pi_H(K)/pi_H'(K) <= e^{beta Delta} Z_H'/Z_H <= e^{2 beta Delta}. Put ut = u + lam in [0,1+lam], eps = 2 beta Delta, H^(i) = H with z_i replaced by an independent copy. E_{K~pi_H}[ut(K,z_i)] <= e^{eps} E_{K~pi_{H^(i)}}[ut(K,z_i)] pointwise; in expectation z_i is independent of H^(i) ~ H, so the right side is e^{eps} E[U(K)+lam]. Averaging over i: E[Uh_H(K)+lam] <= e^{eps} E[U(K)+lam]; symmetrically >= e^{-eps} E[U(K)+lam]. Since 0 <= E[U(K)+lam] <= 1+lam both differences are at most (1+lam)(e^{eps}-1).
(T3b) Given the past and the proposal K', the accept probability is sigma(beta d), d = Uh_H(K') - Uh_H(K_t); one example moves d by at most 2 Delta; sigma(x+s)/sigma(x) <= e^{s} and (1-sigma(x-s))/(1-sigma(x)) <= e^{s} for s >= 0. So the law of the whole trajectory over T-1 steps changes by a factor at most e^{2 beta Delta (T-1)} when one example is replaced; the marginal of K_T inherits it; repeat (T3a) with eps = 2 beta Delta (T-1).
(T3c) K -> Uh_H(K) - U(K) ranges in an interval of length <= 2(1+lam), so replacing law(K_T|H) by pi_H changes its expectation by at most 2(1+lam) TV; apply (T3a). (c') substitutes D_T <= (1-c)^{T-1} from T7.
(T4) From (T2), F_H(pi_H) <= F_H(rho), so E_{pi_H}[Uh_H] >= E_rho[Uh_H] - KL(rho||p0)/beta. Take E over H with rho fixed and subtract (T3a). For rho = delta_{K*}: KL = l. If x = 2 beta Delta <= 1 then e^x - 1 <= 1.72 x, loss <= l/beta + 3.44 beta (1+lam)^2/n; beta = sqrt(n l/3.44)/(1+lam) (> 0 since l > 0) gives 2(1+lam) sqrt(3.44 l/n) <= 3.71(1+lam) sqrt(l/n); x <= 1 iff l <= 0.86 n.
(T5a) U_hat_H(K) = g_hat_0 + sum_j K_j g_hat_j, so pi_H(K) is proportional to prod_j [p_j e^{beta g_hat_j}]^{K_j} (1-p_j)^{1-K_j} (the factor e^{beta g_hat_0} cancels in the normalisation): a product measure with the stated marginals. E[U(K)|H] = g_0 + sum_j g_j n_j(H).
(T5b) E[U_hat_H(K)|H] = g_hat_0 + sum_j g_hat_j n_j(H). Subtract and take E over H: E[g_hat_0] = g_0 and E[g_hat_j] = g_j, so the gap is sum_j E[(g_hat_j - g_j) n_j(H)] = sum_j Cov(g_hat_j, n_j(H)). n_j is a nondecreasing (beta/4)-Lipschitz function f of X = g_hat_j (sigma' <= 1/4). With X' an independent copy, Cov(X,f(X)) = (1/2) E[(X-X')(f(X)-f(X'))], which is >= 0 and <= (beta/8) E(X-X')^2 = (beta/4) Var(X) = (beta/(4n)) Var(u_j(z)). Disjoint supports: sum_j Var(u_j) <= sum_j E[u_j^2] = E[(sum_j u_j)^2] = E[(u(1,z) - u(0,z))^2] <= (1+lam)^2, where 1 and 0 are the all-ones and all-zeros knowledge bases.
(T6) P(candidate has all n scores +1) = 2^{-n}, independent across K; on that event the argmax has Uh = 1 while U = 0. Barker bound: (T3a) with lam = 1, Delta = 2/n.
(T7) P_H(K,A) >= c p0(A) for all K, A, since |Uh(K') - Uh(K)| <= 1+lam gives accept probability >= c and the stay mass covers K itself; Doeblin gives TV(rho P^t, pi) <= (1-c)^t.
(T8a) Flipping coordinate j changes U_hat_H by +g_hat_j (0 -> 1) or -g_hat_j (1 -> 0), independently of the other coordinates (affine score). From K_j = 0 the new value is 1 w.p. sigma(beta g_hat_j). From K_j = 1 the flip is accepted w.p. sigma(-beta g_hat_j), so the new value is 1 w.p. 1 - sigma(-beta g_hat_j) = sigma(beta g_hat_j). The two rows coincide: the update resamples K_j from Bernoulli(sigma(beta g_hat_j)) using the fresh gate randomness of that step, independent of the current state. Conditioning sequentially on (j_t), the final values of the coordinates proposed at least once are determined by the gate randomness at their last proposal times, each Bernoulli(sigma(beta g_hat_j)) given everything earlier, hence jointly independent; unproposed coordinates are untouched.
(T8b) With p_j = 1/2, pi_H is the product of Bernoulli(sigma(beta g_hat_j)) by T5a. Systematic scan proposes every coordinate once in M steps, so K_{M+1} ~ pi_H. Random scan: with S the set of coordinates proposed in T-1 steps, law(K_T|H) = P(S=[M]) pi_H + P(S != [M]) nu for some law nu, so TV <= P(S != [M]) <= M(1-1/M)^{T-1} (union bound).
(T8c) Given (j_t), E[U_hat_H(K_T) - U(K_T) | H] = (g_hat_0 - g_0) + sum_{j in S} (g_hat_j - g_j) sigma(beta g_hat_j) + sum_{j not in S} (g_hat_j - g_j) K_{1,j}. K_1 and S are independent of H, so the first and last terms have zero mean; the middle gives sum_j P(j in S) Cov(g_hat_j, sigma(beta g_hat_j)). Each covariance is >= 0 by T5b and q_j(T) is nondecreasing in T.
(T8d) K_{M+1} ~ pi_H exactly, so T3a and T4 apply verbatim with p0 uniform, l = M ln 2 for every K*.
Numerical checks (empirical, not proof). v1 checks: 300 random instances, detailed balance to 3e-17, no free-energy increase, max |ln(pi_H/pi_H')|/(2 beta Delta) = 0.9998; the reviewer independently enumerated every H on 300 small instances (worst gap/bound 0.046 for T3a, 0.009 for T3b). New for v2: on 200 random affine instances (M = 2..4, beta in [0.1,15], random g_j and g_0, random start) the law after one systematic Barker sweep equalled pi_H to 2.6e-16 in TV, and the random-scan TV never exceeded M(1-1/M)^{T-1} for T = 2..39. T5b and T8c were not separately simulated.

**Falsifier verdict (T34): gaps_found** · novelty: likely_known

The mathematical core of H9 v2 survived again; T1–T7 are as in v1. I checked the new parts by hand and by exact enumeration over every dataset H.
- T5b: the covariance identity is correct, and the bound Cov <= beta Var/(4n) holds and is tight (worst ratio 0.99993).
- T8a: the heat-bath argument is correct.
- T8b: the random-scan TV bound is correct.
- T8c: the closed form sum_j q_j(T) Cov matches exact computation to 1.5e-16 on 200 instances.
- T8d: follows from T8b plus T3a/T4.

Defects:
1. False parenthetical in T3(c'). The claim says "in the model of T5/T8 the true gap is in fact nondecreasing in T". This fails for the T5 model with the independent proposer Q=p0, which T3c and T7 explicitly cover.
   - Instance: lam=1, M=2; z in {a,b,c} with probabilities (.1,.4,.5); u_0=0; u_1=+1 on b; u_2=-1 on c; n=3, beta=20; K_1=(0,0).
   - The exact gap for T=1..6 is 0, .0742, .0982, .1033, .1013, .0972, and it then decays to the equilibrium value .0746.
   - So the gap is non-monotone, and the finite-time gap exceeds the equilibrium gap by 38%. Monotonicity is a property of the T8 single-flip heat-bath proposer, not of the T5 model. The T5b equilibrium bound does not hold before mixing under other proposers.
2. T8d is dominated by a trivial baseline (hand proof, not checked numerically). In the affine model, greedy coordinatewise selection (K_j = 1 iff g_hat_j > 0) is the beta=infinity limit of the same sweep and uses the same M evaluations.
   - By Chebyshev plus Cauchy-Schwarz its loss is <= 2(1+lam) sqrt(M/n) in general, and <= (1+lam) sqrt(M/n) under disjoint supports. This uses sum_j |u_j(z)| <= 2(1+lam), which follows from bounded subset sums.
   - T8d's guarantee is 3.09(1+lam) sqrt(M/n), which is weaker. So the only feasible-time guarantee offered is beaten by the zero-temperature gate that T6 presents as the bad case.
   - Minor side result: T5b's (1+lam)^2 bound extends to 4(1+lam)^2 without disjoint supports.

Novelty: likely_known.
- T5b is a product-case instance of the known exact characterisation of the Gibbs algorithm's generalisation error by symmetrized KL information, which also implies the error is nonnegative. Source: Aminian, Bu, Toni, Rodrigues, Wornell, arXiv:2107.13656. I read the abstract only.
- T8a/b are folklore: heat-bath updates and a coupon-collector argument.

### v3 (claimed_theorem, task T35, 2026-11-28 21:23 UTC)

**Statement.** Setting. KB is a countable set of knowledge bases. Each K has a score u(K,z) in [-lam,1] on a labelled example z (lam >= 0). H = (z_1..z_n) i.i.d. from a fixed law; Uh_H(K) = (1/n) sum_i u(K,z_i); U(K) = E u(K,z). p0 is a full-support probability on KB; Q is a Markov kernel on KB (the proposer). BARKER GATE at inverse temperature beta > 0: from K_t draw K' ~ Q(K_t,.), set K_{t+1} = K' with probability sigma(beta(Uh_H(K') - Uh_H(K_t))), sigma(x) = 1/(1+e^{-x}); otherwise K_{t+1} = K_t. K_1 is fixed independently of H. Write B = 1+lam, Delta = B/n, pi_H(K) = p0(K) exp(beta Uh_H(K))/Z_H, F_H(rho) = -E_rho[Uh_H] + (1/beta) KL(rho||p0). 'Gap' of a random K means E[Uh_H(K)] - E[U(K)] (optimism of the reported holdout score).

(T1) Equilibrium. If Q is reversible w.r.t. p0, the gated chain is reversible w.r.t. pi_H. The gate never evaluates p0 or Q.

(T2) Relative-entropy monotonicity. For every rho with KL(rho||p0) finite, F_H(rho) - F_H(pi_H) = (1/beta) KL(rho||pi_H) >= 0. If pi_H is stationary for the gated chain and rho_t is the law of K_t given H, then F_H(rho_{t+1}) <= F_H(rho_t). No claim that E_{rho_t}[Uh_H] alone is monotone.

(T3) Reuse and overfitting.
(a) Equilibrium bound: if K ~ pi_H then |gap| <= B(e^{2 beta Delta} - 1), independent of the number of steps and of |KB|.
(a') Equilibrium identity (KNOWN: Aminian, Bu, Toni, Rodrigues, Wornell, arXiv:2107.13656; restated here for countable KB): if K ~ pi_H then gap = I_SKL(K;H)/beta >= 0, where I_SKL(K;H) = KL(P_{K,H} || P_K x P_H) + KL(P_K x P_H || P_{K,H}). So the equilibrium gap is one-signed (optimistic) for EVERY KB, and 0 <= gap <= B(e^{2 beta Delta} - 1).
(b) Finite time, any proposer: if the proposal at step t is drawn from any kernel depending on the past trajectory and accept bits but on H only through them, then |gap of K_T| <= B(e^{2 beta Delta (T-1)} - 1).
(c) Under (T1), with D_T = E_H[TV(law(K_T|H), pi_H)]: |gap of K_T| <= B min{ e^{2 beta Delta (T-1)} - 1, e^{2 beta Delta} - 1 + 2 D_T }. For independent proposals Q(K,.) = p0, D_T <= (1-c)^{T-1} by (T7). With a reducible Q, D_T need not vanish and (c) gives nothing beyond (b).
(c') CORRECTED in v3. (c) is a statement about the BOUND. The TRUE gap of K_T is in general NOT monotone in T and CAN EXCEED the equilibrium gap before mixing, even in the additive model of T5: instance lam = 1, M = 2, z in {a,b,c} with probabilities (.1,.4,.5), u_0 = 0, u_1 = +1 on b and 0 elsewhere, u_2 = -1 on c and 0 elsewhere, n = 3, beta = 20, p0 uniform, independent proposals Q(K,.) = p0, K_1 = (0,0): the exact gap for T = 1..6 is 0, .0742, .0982, .1033, .1013, .0972, decreasing afterwards to the equilibrium value .0746. Hence equilibrium gap bounds ((a), (a'), T5b) do NOT transfer to pre-equilibrium times for general reversible proposers; monotonicity of the gap is claimed only for the specific proposer of T8 (see T8c).

(T4) Oracle inequality at exact equilibrium. For K ~ pi_H: E[U(K)] >= sup_rho { E_rho[U] - KL(rho||p0)/beta } - B(e^{2 beta Delta} - 1), sup over H-independent laws rho. For any K* with l = ln(1/p0(K*)), 0 < l <= 0.86 n, and beta = sqrt(n l/3.44)/B: E[U(K)] >= U(K*) - 3.71 B sqrt(l/n). LIMITATION (part of the claim): this concerns the exact equilibrium law. For a general KB with uninformed proposers the only mixing certificate offered is T7, which at this beta needs about exp(sqrt(n l/3.44)) steps, while T3b is vacuous for T >> n/beta. No oracle guarantee in feasible time is established for general KB.

(T5) Ideal gas of capabilities. KB = {0,1}^M, p0 = product of Bernoulli(p_j), 0 < p_j < 1, affine score u(K,z) = u_0(z) + sum_j K_j u_j(z) with u(K,z) in [-lam,1] for all K, z. Put gh_j = (1/n) sum_i u_j(z_i), g_j = E u_j(z), g_0 = E u_0(z), s_j^2 = Var(u_j(z)), mu_j = ln(p_j/(1-p_j)), n_j(H) = sigma(beta gh_j + mu_j).
(a) pi_H is a product law with P(K_j = 1 | H) = n_j(H) (Fermi-Dirac form); E[U(K)|H] = g_0 + sum_j g_j n_j(H).
(b) For K ~ pi_H: gap = sum_j Cov_H(gh_j, n_j(H)) (this is the specialisation of (a') to a product Gibbs law, so it is NOT new), and 0 <= gap <= (beta/(4n)) sum_j s_j^2.
(b') STRENGTHENED in v3: sum_j |u_j(z)| <= B for every z, hence sum_j s_j^2 <= B^2 WITHOUT any disjoint-support assumption. So the equilibrium gap lies in [0, beta B^2/(4n)], independent of M.

(T6) Zero-temperature contrast, UNSTRUCTURED KB only. lam = 1, N candidates whose scores u(K,z_i) are i.i.d. uniform on {-1,+1} across K and i (so U = 0), greedy gate ending at argmax_K Uh_H(K): P(Uh_H(K_final) = 1) = 1 - (1 - 2^{-n})^N >= 1 - exp(-N 2^{-n}); the Barker equilibrium on the same instance has gap <= 2(e^{4 beta/n} - 1) for every N. This contrast concerns an unstructured candidate set and the reported-score gap only; it does NOT show that finite temperature gives better true utility, and in the additive model it does not (T8d).

(T7) Cost. For independent proposals Q(K,.) = p0: TV(law(K_T|H), pi_H) <= (1-c)^{T-1}, c = 1/(1 + e^{beta B}).

(T8) Exact finite-time behaviour in the ideal gas. Setting of T5 with p_j = 1/2 for all j. The proposer flips one coordinate j_t of K_t; the index sequence (j_t) is independent of H and of the gate's randomness.
(a) Heat-bath property: after any step in which coordinate j is proposed, K_j = 1 with probability sigma(beta gh_j) whatever the previous state; given (j_t) and H, coordinates proposed at least once before time T are independent with these marginals, the others keep their K_1 values.
(b) Systematic scan j_t = t (t = 1..M): law(K_{M+1}|H) = pi_H exactly. Random scan: TV(law(K_T|H), pi_H) <= M(1-1/M)^{T-1}.
(c) Exact finite-time gap FOR THIS PROPOSER: gap of K_T = sum_j q_j(T) Cov_H(gh_j, sigma(beta gh_j)), q_j(T) = P(coordinate j proposed before time T). For this proposer the gap is nonnegative, nondecreasing in T, and never exceeds beta B^2/(4n). (Contrast with (T3c'): this is a property of the heat-bath single-flip proposer with p_j = 1/2, not of the model T5.)
(d) REPLACED in v3 (the v2 claim suggested an advantage of finite temperature; it has none in utility). Let K^g be the result of one systematic sweep of the GREEDY gate (accept a flip iff Uh_H strictly increases), i.e. K^g_j = 1 if gh_j > 0, 0 if gh_j < 0, K_{1,j} if gh_j = 0. Then
 (d1) max_K U(K) - E[U(K^g)] <= sum_j s_j/sqrt(n) <= B sqrt(M/n);
 (d2) one Barker sweep with p0 uniform, 0 < M ln 2 <= 0.86 n, beta = sqrt(n M ln 2/3.44)/B satisfies, via T4, max_K U(K) - E[U(K_{M+1})] <= 3.71 B sqrt(M ln 2/n) = 3.09 B sqrt(M/n), a WEAKER guarantee than (d1) for the same M gate evaluations. No utility advantage of the Barker gate over the greedy gate is claimed in the additive model.
 (d3) What temperature changes is the optimism of the reported score: 0 <= gap(K^g) <= sum_j s_j/(2 sqrt(n)) <= (B/2) sqrt(M/n), and this order is attained: for lam = 1, u_0 = 0, z = (cell J uniform on [M], sign S uniform on {-1,+1}), u_j(z) = S 1[J = j], and n >= M, gap(K^g) >= (1/4) sqrt(M/n) (with K_1 = 0), while the Barker sweep at any beta has gap <= beta B^2/(4n) = beta/n, independent of M. On this instance both gates have zero loss (all g_j = 0).

**Definitions.** KL(rho||p) = sum_K rho(K) ln(rho(K)/p(K)). TV(rho,pi) = sup_A |rho(A) - pi(A)|. 'Law of K_t given H' is over the proposer's and gate's internal randomness. Z_H = sum_K p0(K) exp(beta Uh_H(K)) <= e^beta. E[.] without subscript is over H and all internal randomness; Cov_H is over H; Var(u_j(z)) is over one example z. P_{K,H} is the joint law of (K,H) when K ~ pi_H given H; P_K, P_H its marginals. Greedy gate in (T6): any procedure whose final state maximises Uh_H over the N candidates. Greedy gate in (T8d): the beta -> infinity limit of the Barker gate with ties rejected. In (T5) the affine form holds, e.g., when capability j is installed by append on pairwise disjoint guards disjoint from the base engine's domain (u_0 = base engine's score, u_j = score change caused by capability j); T5-T8 use only the affine form and the range constraint. In (T8) the systematic-scan proposer is time-inhomogeneous; (T8b) is proved directly, not via T1. 'Feasible time' = number of gate evaluations polynomial in M and n. 'Loss' of a random K = max_K' U(K') - E[U(K)].

**Assumptions.** Fixed example law (no drift); H i.i.d.; K_1 independent of H; the proposer receives no H-dependent information other than accept/reject bits (in T1, T2, T7 the kernel Q is fixed and H-independent; in T8 the index sequence is independent of H and of the gate). Scores in [-lam,1] for every K and z. Reversibility of Q w.r.t. p0 is assumed in T1, T3c, T7; T3a, T3a', T4, T5 are statements about K drawn exactly from pi_H; T3b assumes no reversibility; T2 needs only stationarity of pi_H. Convergence of law(K_t|H) to pi_H is NOT asserted except in T7 and T8. T8a-c require the affine score AND p_j = 1/2.

Changes from v2 in response to the review (verdict gaps_found, two defects): (1) The false parenthetical in T3(c') ('in the model of T5/T8 the true gap is nondecreasing in T') is withdrawn; the reviewer's exact counterexample is now part of the statement, and monotonicity is claimed only for the T8 proposer. (2) v2-T8d is demoted: the reviewer showed that the greedy sweep satisfies a stronger loss guarantee in the same model; this is now (d1)-(d2), the T6 contrast is restricted to unstructured KBs, and what remains of the role of temperature is (d3), a statement about score optimism only. (3) The disjoint-support hypothesis in T5b is removed (b'). (4) T3a' added with attribution.

Novelty (honest status): reviewer rating 'likely_known'; I agree. T1-T4, T6, T7 are textbook (Barker 1965; Gibbs posterior / exponential mechanism; DP-implies-generalisation, Dwork et al. arXiv:1506.02629 - abstract retrieved; PAC-Bayes; Doeblin). T3a' and hence the T5b identity are a known exact characterisation (Aminian et al., arXiv:2107.13656 - only the abstract was retrieved; I re-derive the identity below and did not check their regularity conditions against mine). T8a-b are folklore (Barker update of a two-state conditional = heat-bath; coupon collector). Not located in prior art, but modest and elementary: the pre-equilibrium overshoot (T3c'), the exact finite-time gap formula (T8c), and the greedy-versus-Barker comparison (T8d). No priority claimed; no dedicated prior-art search for these three was done.

**Argument.** (T1) For K != K': pi_H(K) Q(K,K') sigma(beta(Uh' - Uh)) = [p0(K)Q(K,K')/Z_H] e^{beta Uh} e^{beta Uh'}/(e^{beta Uh} + e^{beta Uh'}), symmetric in (K,K') since p0(K)Q(K,K') is.
(T2) KL(rho||pi_H) = sum rho ln(rho/p0) - beta E_rho[Uh] + ln Z_H = beta F_H(rho) + ln Z_H, and F_H(pi_H) = -(1/beta) ln Z_H. If pi_H P_H = pi_H then KL(rho P_H||pi_H) <= KL(rho||pi_H) (data processing).
(T3a) If H, H' differ in one example then |Uh_H(K) - Uh_H'(K)| <= Delta for all K, so pi_H(K)/pi_H'(K) <= e^{beta Delta} Z_H'/Z_H <= e^{2 beta Delta} =: e^eps. Put ut = u + lam in [0,B], H^(i) = H with z_i replaced by an independent copy. E_{K~pi_H}[ut(K,z_i)] <= e^eps E_{K~pi_{H^(i)}}[ut(K,z_i)]; z_i is independent of H^(i) ~ H, so the expectation of the right side is e^eps E[U(K)+lam]. Averaging over i: E[Uh_H(K)+lam] <= e^eps E[U(K)+lam]; symmetrically >= e^{-eps} E[U(K)+lam]. As 0 <= E[U(K)+lam] <= B, |gap| <= B(e^eps - 1).
(T3a') Let pibar = E_H[pi_H] = P_K. Since Uh in [-lam,1], pi_H(K)/pi_H'(K) is in [e^{-2 beta B}, e^{2 beta B}] for all H, H', so L(K,H) = ln(pi_H(K)/pibar(K)) is bounded and both KL terms are finite. I_SKL = E_{P_{K,H}}[L] - E_{P_K x P_H}[L]. Write L = beta Uh_H(K) - ln Z_H + ln p0(K) - ln pibar(K). The terms -ln Z_H (function of H only) and ln p0(K) - ln pibar(K) (function of K only; the difference of its two expectations is 0 because both measures have K-marginal pibar, and the difference is taken of the bounded sum L minus bounded terms beta Uh and ln Z_H, hence is itself bounded) have equal expectation under P_{K,H} and under P_K x P_H. So I_SKL = beta (E_{P_{K,H}}[Uh_H(K)] - E_{P_K x P_H}[Uh_H(K)]). Under the product measure K is independent of H, so E[Uh_H(K)] = E[U(K)] with K ~ pibar, which equals E[U(K)] under the joint. Hence I_SKL = beta * gap; I_SKL >= 0 as a sum of two KL divergences.
(T3b) Given the past and the proposal K', the accept probability is sigma(beta d), d = Uh_H(K') - Uh_H(K_t); replacing one example moves d by at most 2 Delta; sigma(x+s)/sigma(x) <= e^s and (1-sigma(x-s))/(1-sigma(x)) <= e^s for s >= 0. So the law of the trajectory over T-1 steps changes by a factor at most e^{2 beta Delta (T-1)}; the marginal of K_T inherits it; repeat (T3a) with eps = 2 beta Delta (T-1).
(T3c) K -> Uh_H(K) - U(K) ranges in an interval of length <= 2B, so replacing law(K_T|H) by pi_H changes the expectation by at most 2B TV; apply (T3a).
(T3c') Exact enumeration of all 27 datasets H and matrix powers of the 4-state gated kernel; computed independently by the reviewer and by me (same numbers to 4 digits). Evidence class for the numbers: exact finite computation.
(T4) Gibbs variational principle: pi_H maximises E_rho[Uh_H] - KL(rho||p0)/beta, so E_{pi_H}[Uh_H] >= E_rho[Uh_H] - KL(rho||p0)/beta for every rho. For H-independent rho take E over H: E[Uh_H(K)] >= E_rho[U] - KL(rho||p0)/beta. Combine with (T3a): E[U(K)] >= E[Uh_H(K)] - B(e^{2 beta Delta}-1). For rho = delta_{K*}: KL = l. With beta = sqrt(n l/3.44)/B: l/beta = B sqrt(3.44 l/n); x = 2 beta Delta = 2 sqrt(l/(3.44 n)) <= 1 iff l <= 0.86 n; e^x - 1 <= (e-1)x <= 1.72 x = sqrt(3.44 l/n). Total 2 sqrt(3.44) B sqrt(l/n) <= 3.71 B sqrt(l/n).
(T5a) pi_H(K) is proportional to prod_j [p_j e^{beta gh_j}]^{K_j} (1-p_j)^{1-K_j} (the factor e^{beta uh_0} cancels), a product law with odds e^{beta gh_j + mu_j}.
(T5b) gap = E[uh_0 - g_0] + sum_j E[(gh_j - g_j) n_j(H)] = sum_j Cov(gh_j, n_j(H)). f(x) = sigma(beta x + mu_j) is nondecreasing and (beta/4)-Lipschitz, so with X' an independent copy of X = gh_j: Cov(X,f(X)) = (1/2)E[(X-X')(f(X)-f(X'))] in [0, (beta/4) Var(X)], Var(gh_j) = s_j^2/n.
(T5b') Fix z; let K+ = {j: u_j(z) > 0}, K- = {j: u_j(z) < 0}. u(K+,z) - u(K-,z) = sum_j |u_j(z)|, and both scores lie in [-lam,1], so sum_j |u_j(z)| <= B. Then sum_j u_j(z)^2 <= (sum_j |u_j(z)|)^2 <= B^2 and sum_j s_j^2 <= E sum_j u_j(z)^2 <= B^2.
(T6) For each K, P(Uh_H(K) = 1) = 2^{-n} independently across K.
(T7) Each step moves to a fresh p0-draw with probability >= sigma(-beta B) = c whatever the state, so P_H(K,.) >= c p0(.) (Doeblin); TV to the stationary law contracts by (1-c) per step.
(T8a) With p0 uniform and a flip of coordinate j, Uh(K') - Uh(K) = gh_j (K'_j - K_j). From K_j = 0 the new value is 1 w.p. sigma(beta gh_j); from K_j = 1 it stays 1 w.p. 1 - sigma(-beta gh_j) = sigma(beta gh_j). The two rows coincide, so the new K_j is a fresh Bernoulli(sigma(beta gh_j)) independent of the past given H; other coordinates are untouched.
(T8b) Systematic scan: every coordinate refreshed once, product of the T5a marginals (mu_j = 0). Random scan: by (a) the law equals pi_H on the event that all coordinates were proposed; union bound M(1-1/M)^{T-1}.
(T8c) By (a) and independence of (j_t) from H: E[K_{T,j} | H] = q_j sigma(beta gh_j) + (1-q_j) K_{1,j}. gap = sum_j E[(gh_j - g_j) K_{T,j}] = sum_j q_j Cov(gh_j, sigma(beta gh_j)) (the K_1 term has zero covariance). Each covariance is in [0, beta s_j^2/(4n)] by (T5b); q_j(T) is nondecreasing in T and <= 1; use (T5b').
(T8d1) max_K U(K) = g_0 + sum_j max(g_j,0). Loss = sum_{g_j>0} g_j P(K^g_j = 0) + sum_{g_j<0} |g_j| P(K^g_j = 1). In both cases the error event implies |gh_j - g_j| >= |g_j|, of probability <= min(1, s_j^2/(n g_j^2)) (Chebyshev). |g_j| min(1, s_j^2/(n g_j^2)) <= s_j/sqrt(n) (if |g_j| <= s_j/sqrt(n) use the first term, otherwise the second). Cauchy-Schwarz and (T5b'): sum_j s_j <= sqrt(M sum s_j^2) <= B sqrt(M).
(T8d2) (T8b) gives K_{M+1} ~ pi_H with p0 uniform, l = M ln 2 for every K*; apply (T4). 3.71 sqrt(ln 2) = 3.089.
(T8d3) K^g_j = h_j(gh_j) with h_j nondecreasing, values in [0,1] (K_{1,j} in {0,1} at the tie point 0). gap = sum_j E[(gh_j - g_j) h_j(gh_j)] = sum_j Cov(gh_j, h_j(gh_j)) >= 0, and E[(X-g)h(X)] <= E[(X-g)_+] = (1/2)E|X-g| <= s_j/(2 sqrt(n)). Instance: scores are in {-1,0,1}, within [-lam,1] for lam = 1; g_j = 0; gh_j = S_j/n where S_j is a sum of n i.i.d. steps equal to +1, -1 w.p. 1/(2M) each and 0 otherwise. With K_1 = 0, gap = sum_j E[(gh_j)_+] = (M/(2n)) E|S_1|. E S^2 = n/M; E S^4 = n/M + 3n(n-1)/M^2 <= 4n^2/M^2 when n >= M. Hoelder: E S^2 <= (E|S|)^{2/3} (E S^4)^{1/3}, so E|S| >= (E S^2)^{3/2}/(E S^4)^{1/2} >= (n/M)^{3/2}/(2n/M) = (1/2) sqrt(n/M). Hence gap >= (M/(2n)) (1/2) sqrt(n/M) = (1/4) sqrt(M/n). Barker gap bound: (T8c) with B = 2: beta B^2/(4n) = beta/n.
Numerical cross-checks (empirical, exact enumeration over all H on 300 random affine instances with overlapping supports, M <= 3, n <= 4): T3a' identity holds to 3e-16; T5b' ratio gap/(beta B^2/(4n)) max 0.15; sum s_j^2/B^2 max 0.36; (d1) ratio max 0.09; (d3) upper-bound ratio max 0.49; greedy gap never negative.

**Falsifier verdict (T36): survived** · novelty: likely_known

I made a serious attempt to break H9 v3 and found no defect. Both defects from my v2 review have been fixed: the false monotonicity parenthetical is withdrawn and replaced by the correct overshoot example, and v2-T8d is now demoted to (d1)–(d3).

Hand checks of the new or changed parts:
- **T3a'.** I_SKL = E_P[L] − E_{P_K×P_H}[L], with L = ln(pi_H(K)/pibar(K)). The terms that depend only on H, or only on K, cancel because the two measures share their marginals. L is bounded, since pibar/p0 lies in [e^{−βB}, e^{βB}], so this holds for countable KB. Under the product measure, E[Uh_H(K)] = E_{pibar}[U] = E_joint[U]. Hence gap = I_SKL/β ≥ 0. Correct.
- **T5b'.** u(K+,z) − u(K−,z) = Σ_j |u_j(z)|, and both scores lie in [−λ,1], so the sum is ≤ B. This gives Σ s_j² ≤ B². Correct, and tight already at M=1 (u_1 = ±B).
- **T8d1.** The error event implies |gh_j − g_j| ≥ |g_j|, including the tie case. Then Chebyshev, the case split |g_j|·min(1, s_j²/(n g_j²)) ≤ s_j/√n, and Cauchy–Schwarz with T5b'. Correct.
- **T8d2.** T8b gives exact pi_H after one sweep. T4 with l = M ln 2 then applies, and 3.71·√(ln 2) = 3.089. Correct, and it is indeed a weaker bound than (d1).
- **T8d3, upper bound.** Since h_j ∈ [0,1], (X−g)·h(X) ≤ (X−g)_+, and E(X−g)_+ = ½·E|X−g| ≤ s_j/(2√n). Correct.
- **T8d3, lower-bound instance.**
  - Scores lie in {−1,0,1} and g_j = 0.
  - E S⁴ = n/M + 3n(n−1)/M² ≤ 4n²/M² if and only if n ≥ M − 3, so the stated n ≥ M is enough.
  - Hölder with exponents (3/2, 3) is applied correctly, giving gap ≥ ¼·√(M/n).
- **Unchanged parts.** T1–T4, T6, T7 and T8a–c are as I verified in v1/v2. I re-checked the T4 constants, the T3c range 2B, the T7 Doeblin minorisation, and the T8b union bound.

Exact computations:
- **T3c' example.** I reproduced the sequence 0, .0742, .0982, .1033, .1013, .0972, … It decreases strictly for T = 5..79 to the equilibrium value 0.074566, with no undershoot, so "decreasing afterwards" holds.
- **Random instances.** I enumerated every dataset H on 400 random affine instances (M ≤ 3, n ≤ 4, discrete and continuous scores, frequent ties, λ ∈ {0, .5, 1, 2}).

| Check | Worst case |
|---|---|
| SKL identity, absolute error | 4.7e−16 |
| (d1) loss / bound | 0.48 |
| (d3) gap / upper bound | 0.9996 (nearly tight, never exceeded) |
| Greedy gap, minimum | −3e−16 (i.e. ≥ 0 up to rounding) |
| T5b' gap / (βB²/(4n)) | 0.74 |

- **(d3) lower-bound instance, computed exactly** for M ≤ 29 and M ≤ n < 80: the ratio gap / (¼·√(M/n)) is never below 1.356.

Remaining caveats (all disclosed in the claim; none is a defect):
- T4 and T8d2 hold only at exact equilibrium. For general KB there is no guarantee in feasible time.
- T2 is only the standard decrease of relative entropy for a Markov chain.
- The "greedy gate" of T8d rejects ties, so it is not literally the β → ∞ limit of Barker, which accepts ties with probability ½. This is stated in the definitions.
- The claimed (B/2)·√(M/n) order in (d3) is attained only up to a constant factor of 4.

Novelty: likely_known.
- T1–T4, T6 and T7 are textbook results.
- T3a' and the T5b identity are the known characterisation of the Gibbs algorithm's gap by symmetrized KL information (Aminian et al., arXiv:2107.13656; I have read only the abstract).
- T8a–b are folklore: heat-bath updates and a coupon-collector argument.
- The overshoot example, the T8c formula and the comparison in T8d are elementary. I did no dedicated prior-art search for them, so their novelty is unverified.

## H10 — Arbitration topology: priority-list regret of a rule base lives on the cycles of the rule–atom incidence graph (vanishing criterion, exception count, 1/k law, Hodge bound)

Status: **survived_review** (version 2)

### v1 (claimed_theorem, task T37, 2026-11-28 21:30 UTC)

**Statement.** T1 (exact four-term error identity). 1 - A_lin = mu(E_empty) + W + Amb + R, all four terms >= 0, where W = sum_{sigma in P} mu(E_sigma \ ∪_{i in sigma} A_i) (covered, every firing rule wrong), Amb = sum_sigma [ mu(E_sigma ∩ ∪_{i in sigma} A_i) - max_{i in sigma} a_i(sigma) ] (some firing rule right, but not resolvable from the pattern), R = priority regret.

T2 (pairwise case = feedback arc set). For every pi, A_all - Acc(s_pi) = sum of |w_ij| over edges {i,j} whose w-loser is pi-first. Hence R(K,c) = minimum weight of a feedback arc set of D. Every finite digraph with positive rational arc weights is (up to a common scale) the preference digraph of some K, so deciding R <= theta is NP-hard.

T3 (vanishing criterion; general overlaps). (a) Equivalent: (i) B(K) is a forest; (ii) R(K',c') = 0 for every (K',c') with the same geometry. (b) For any F ⊆ P_2 such that B with the pattern vertices F deleted is a forest: R(K,c) <= sum_{sigma in F} [max_i a_i(sigma) - min_i a_i(sigma)] <= sum_{sigma in F} mu(E_sigma). (c) Such an F exists with |F| <= beta(K). (d) The first Betti number of the nerve (downward closure of P) is NOT the right invariant: there is K with contractible nerve and R > 0.

T4 (exceptions / synthesized restrictions). With F as in T3(b) and t(sigma) in argmax_i a_i(sigma): there is pi with s_pi(sigma) = t(sigma) for all sigma in P \ F; so the 'list + |F| exceptions' arbitration attains A_all. Equivalently the knowledge base K+ = K ∪ {(E_sigma, f_{t(sigma)}|E_sigma) : sigma in F} has a priority list with accuracy A_all(K). Hence at most beta(K) synthesized restriction rules (or exception entries) remove the whole priority regret, and the class L_q of lists with <= q exceptions has log-cardinality <= ln m! + q ln(|P_2| k), k = max |sigma|, versus sum_sigma ln|sigma| for unrestricted pattern arbitration.

T5 (1/k law). (a) For all K, c: A_lin >= E_{pi uniform} Acc(s_pi) = sum_sigma (1/|sigma|) sum_{i in sigma} a_i(sigma). (b) For every k >= 2 and eps > 0 there is a finite K, c in which every x has exactly k firing rules, exactly one firing rule is correct at x, A_all = 1, and A_lin <= 1/k + eps. (c) Consequently an engine that uses chronological priority with a uniformly random discovery order has expected accuracy equal to that of uniformly random arbitration among firing rules, and in the worst case no priority list beats this by more than eps.

T6 (Hodge bound, pairwise case). For every phi in R^m: A_all - Acc(s_{pi_phi}) <= sum_{e : |w_e - (d phi)_e| >= |w_e|} |w_e| <= ||w - d phi||_1. Hence R <= min_phi ||w - d phi||_1 (the l1 quotient norm of the class of w in H^1(G;R) = C^1/im d) <= ||h||_1, where h is the l2-orthogonal projection of w on (im d)^perp (the cyclic component, a circulation in a space of dimension b_1(G)). Lower bound: for directed cycles C of D and lambda_C >= 0 with sum_{C ∋ e} lambda_C <= |w_e| for every arc e, R >= sum_C lambda_C.

Novelty claim is modest: T2 and T6 apply known linear-ordering / HodgeRank (Jiang-Lim-Yao-Ye) ideas to rule arbitration; T3-T5 are, as far as shallow searches show, not stated for capability/rule bases, but are close to Berge-acyclicity and rationalizable-choice folklore.

**Definitions.** (X, mu) probability space; Y finite label set, |Y| >= 2; target c: X -> Y measurable.
Knowledge base K = (r_1..r_m), rule r_i = (U_i, f_i), U_i measurable guard, f_i: U_i -> Y measurable. A_i = {x in U_i : f_i(x) = c(x)}.
Firing pattern sigma(x) = {i : x in U_i}. Atom E_sigma = {x : sigma(x) = sigma}. P = {sigma nonempty : mu(E_sigma) > 0} (finite); P_2 = {sigma in P : |sigma| >= 2}. Atom weights a_i(sigma) = mu(A_i ∩ E_sigma) for i in sigma.
Pattern arbitration: s: P -> [m] with s(sigma) in sigma; engine e_s(x) = f_{s(sigma(x))}(x) (abstain if sigma(x) empty). Acc(s) = mu{e_s = c} = sum_{sigma in P} a_{s(sigma)}(sigma).
Priority list: a linear order pi on [m]; s_pi(sigma) = pi-first element of sigma. (Append = oldest-first and override = newest-first are two particular pi.)
A_all = max over all s = sum_sigma max_{i in sigma} a_i(sigma). A_lin = max_pi Acc(s_pi). Priority regret R(K,c) = A_all - A_lin >= 0.
Incidence graph B(K): bipartite graph with vertex set [m] ⊔ P_2 and an edge (i, sigma) iff i in sigma. beta(K) = |E(B)| - |V(B)| + #components(B) (cyclomatic number = first Betti number of B).
Pairwise case: every sigma in P has |sigma| <= 2. Then G = ([m], P_2) is a graph (the 1-dimensional nerve), B is its subdivision, beta = b_1(G). Edge flow w_ij = a_i({i,j}) - a_j({i,j}) = -w_ji. Preference digraph D: arc i->j with weight w_ij whenever w_ij > 0. Coboundary (d phi)_ij = phi_i - phi_j for phi in R^m. For phi in R^m, pi_phi = any order sorting by decreasing phi.
'Same geometry' = same guards U_i and mu (hence same P, B), with f_i and c free.

**Assumptions.** P finite (m finite). All sets measurable. No assumption on c, f_i beyond measurability. T2 and T6 assume the pairwise case; T1, T3, T4, T5 do not. T5(b) is an existence statement (finite X, uniform mu). Arbitration is allowed to depend on x only through the firing pattern sigma(x) (this is the definition of the comparison class A_all, not of the pointwise oracle mu(∪A_i)).

**Argument.** T1. Atoms partition X, so 1 = mu(E_empty) + sum_{sigma in P} mu(E_sigma). For each sigma: mu(E_sigma) = mu(E_sigma \ ∪A_i) + [mu(E_sigma ∩ ∪_{i in sigma}A_i) - max_i a_i(sigma)] + max_i a_i(sigma). Sum over sigma and use A_all = A_lin + R. Nonnegativity: a_i(sigma) <= mu(E_sigma ∩ ∪A_i); R >= 0 since priority lists are pattern arbitrations.

T2. On atom {i,j} the list picks the pi-first rule; loss against max is |w_ij| if the pi-first rule has the smaller a, else 0; singleton atoms give no loss. So loss(pi) = weight of arcs of D that point backward in pi. The backward arcs of any order form a feedback arc set; conversely for a feedback arc set F' a topological order of D - F' has backward arcs ⊆ F'. So min_pi loss = min FAS weight. Realisation: given digraph with arc weights q_e > 0, let X = arcs, mu(e) = q_e / sum q, U_i = arcs incident to i, c = y0, f_i(e) = y0 iff i is the tail of e, else y1. Then P_2 = arcs as 2-sets (parallel/antiparallel arcs merge into one atom with net flow, so start from a simple oriented graph, for which FAS is still NP-hard — standard, Karp; not re-proved here), w_e = mu(e) oriented tail->head.

T3(a) (i)=>(ii) and (b), T4. Let F ⊆ P_2 with B - F a forest and t(sigma) in argmax a_i(sigma). Digraph Gamma on [m]: arcs t(sigma) -> j for sigma in P_2 \ F, j in sigma \ {t(sigma)}. Claim Gamma is acyclic. Take a shortest directed cycle u_1 -> ... -> u_k -> u_1; k >= 2 and the u_i are distinct. Arc u_i -> u_{i+1} comes from some sigma_i with t(sigma_i) = u_i and u_{i+1} in sigma_i. The t-values u_i are distinct, so the sigma_i are distinct. Then u_1, sigma_1, u_2, sigma_2, ..., u_k, sigma_k, u_1 is a closed walk in B - F through 2k >= 4 distinct vertices, i.e. a cycle, contradiction. A topological order pi of Gamma has t(sigma) pi-first in sigma for every sigma in P_2 \ F. On singleton patterns there is no choice. On sigma in F the list loses at most max - min <= mu(E_sigma). With F empty this gives R = 0 for every weight profile. T4: override the list on F by t (exceptions), or add rules (E_sigma, f_t(sigma)) at top priority: such a rule fires exactly on E_sigma, where it outputs f_{t(sigma)}; elsewhere the list is unchanged.
(ii)=>(i). Suppose B has a cycle u_1, sigma_1, ..., u_k, sigma_k (k >= 2, all distinct, u_i, u_{i+1} in sigma_i, indices mod k). Atoms are disjoint, so define c = y0 and f_{u_i} = y0 on E_{sigma_i}, f_j = y1 on E_{sigma_i} for j in sigma_i, j != u_i (elsewhere arbitrary). Then a_{u_i}(sigma_i) = mu(E_{sigma_i}) > 0 and other weights on sigma_i are 0. No linear order has u_i before u_{i+1} for all i cyclically, so some sigma_i is lost entirely: R >= min_i mu(E_{sigma_i}) > 0 (other atoms can be made neutral by setting all f_j = c there).
(c) While B has a cycle, delete a pattern vertex v on a cycle (every cycle of a bipartite graph contains pattern vertices). If deg v = d: edges drop by d, vertices by 1, components rise by at most d - 2 (two neighbours of v stay connected through the rest of the cycle). So beta drops by at least 1. After at most beta deletions B is a forest.
(d) m = 3, atoms {1,2}, {2,3}, {1,3}, {1,2,3} of equal mass, t = 1, 2, 3, 1 respectively with 0/1 weights. Nerve = full triangle (contractible); A_all = 1, A_lin = 3/4 (exhaustive check), beta(B) = 3.

T5. (a) Under uniform pi the pi-first element of sigma is uniform on sigma; linearity of expectation; max >= mean. (b) X = all k-subsets of [m], uniform mu, N = C(m,k); U_i = {sigma ∋ i}, so the pattern of point sigma is sigma. Draw t(sigma) uniformly and independently; c = y0, f_i(sigma) = y0 iff i = t(sigma). For fixed pi, Z_pi = #{sigma : t(sigma) = pi-first of sigma} is Binomial(N, 1/k); Hoeffding gives P(Z_pi >= (1/k + eps)N) <= exp(-2 eps^2 N). Union bound over m! <= m^m orders: failure probability < 1 when 2 eps^2 C(m,k) > m ln m, which holds for m >= k+2 with eps^2 (m-1) > ln m since C(m,k) >= m(m-1)/2. So some profile t has A_lin <= 1/k + eps while A_all = 1. (c) Chronological priority under a uniformly random arrival order is a uniformly random pi; apply (a) with equality and (b).

T6. Edge {i,j} incurs loss |w_ij| under pi_phi only if the w-loser is first: say w_ij > 0 and phi_i <= phi_j; then (d phi)_ij <= 0 < w_ij so |w_ij - (d phi)_ij| >= |w_ij|. Sum over such edges. Minimise over phi; phi* (least squares) gives ||h||_1. Lower bound: any feedback arc set F' meets every directed cycle, so weight(F') >= sum_{e in F'} sum_{C ∋ e} lambda_C >= sum_C lambda_C; use T2.

Numerical check (empirical, exact brute force over all orders): 400 random geometries with m <= 5 and patterns of size 2-3: 'forest iff worst-case regret 0' held in all 400 (231 non-forest, 169 forest); 300 random weighted instances: |F| <= beta and the T3(b) bound never violated; 300 pairwise instances: R = min FAS and R <= R(pi_phi*) <= certificate <= ||h||_1 never violated (max R(pi_phi*)/||h||_1 = 0.57).

**Falsifier verdict (T38): gaps_found** · novelty: likely_known

I made a serious attempt to break H10 v1. I found no mathematical error in T1–T6. I hand-checked every argument and ran brute-force checks over all orders on 7500 random instances for T3(a)/(b)/(c) and 2000 random pairwise instances for T6; there were no violations. Key steps that hold:
- T3: the shortest-cycle argument in B−F is valid. Distinct t-values give distinct patterns, and k=2 already gives a 4-cycle. The beta-drop bookkeeping in (c) is right. The T3(d) example is right (beta=3, A_lin=3/4).
- T5(b): Hoeffding plus a union bound over m! orders works for m≥k+2.
- T6: correct, including the lower bound from cycle packings.

Gaps, all minor and repairable:
1. T2 says "every finite digraph with positive rational weights is a preference digraph". As stated this is false. Since w_ij = −w_ji, D is always an oriented graph, with no 2-cycles or loops. The argument already restricts to oriented graphs, and NP-hardness survives because FAS stays NP-hard on oriented graphs (subdivide arcs, or use tournaments).
2. The T4 log-cardinality bound holds only if L_q is the set of distinct arbitration functions. Proof: sum_{j≤q} C(n,j)(k−1)^j ≤ (nk)^q for n≥1. It fails for syntactic list+exception objects, which can repeat the list's own choice. Example: |P_2|=1, k=2, q=1 gives 3 > 2. It is also undefined when |P_2|=0, where ln 0 appears.
3. T5(c) silently assumes the rule set does not depend on the discovery order.
4. T1 is a tautological decomposition with no content beyond bookkeeping.

Novelty:
- T2 is the linear-ordering / FAS correspondence.
- T6 is HodgeRank-style (Jiang–Lim–Yao–Ye 2010, DOI verified via Crossref).
- T5 is the standard random-instance bound for the ordering CSP "t is first among sigma". Random ordering gives 1/k, and random instances have optimum ≤1/k+eps; for k=2 this is Max-Acyclic-Subgraph on random tournaments. Singer–Sudan–Velusamy (arXiv 2105.01782) treat OCSPs including MAS. I cite the Guruswami–Håstad–Manokaran–Raghavendra–Charikar approximation-resistance result from memory; I did not retrieve it.
- T3(a) is a Berge-acyclicity fact.
The packaging for rule/capability bases may be new, but the mathematics is likely known.

### v2 (claimed_theorem, task T39, 2026-11-28 21:36 UTC)

**Statement.** Changes from v1: T2 narrowed to oriented graphs (review item 1); T4 cardinality bound restated for distinct arbitration functions and for |P_2| >= 1 (item 2); T5(c) restated as an explicit conditional with its independence hypothesis (item 3, as far as I could read it: the review text I received was cut off after 'T5(c) si...'; any fourth item was not visible to me, so I re-audited every sentence and tightened the ones marked [tightened]). New, not in v1: T4(b),(c) and T7. T1, T3, T5(a),(b), T6 are unchanged in content.

T1 (exact four-term error identity). 1 - A_lin = mu(E_empty) + W + Amb + R, all four terms >= 0, where W = sum_{sigma in P} mu(E_sigma \ ∪_{i in sigma} A_i), Amb = sum_{sigma in P} [ mu(E_sigma ∩ ∪_{i in sigma} A_i) - max_{i in sigma} a_i(sigma) ], R = priority regret.

T2 (pairwise case = feedback arc set). For every pi, A_all - Acc(s_pi) = sum of |w_ij| over edges {i,j} of G whose w-loser is pi-first. Hence R(K,c) = minimum weight of a feedback arc set of D. D is always an oriented graph (no loops, no 2-cycles, no parallel arcs). Conversely every finite ORIENTED graph with positive rational arc weights is, up to a common positive scale, the preference digraph of some pairwise (K,c) on a finite X. Consequently, for K given explicitly (finite X, rational mu, tables for f_i and c), deciding R <= theta is NP-hard.

T3 (vanishing criterion; general overlaps). (a) Equivalent: (i) B(K) is a forest; (ii) R(K',c') = 0 for every (K',c') with the same geometry. (b) For any F ⊆ P_2 such that B - F (pattern vertices F deleted) is a forest: R(K,c) <= sum_{sigma in F} [max_{i in sigma} a_i(sigma) - min_{i in sigma} a_i(sigma)] <= sum_{sigma in F} mu(E_sigma). (c) Such an F exists with |F| <= beta(K). (d) The first Betti number of the nerve (downward closure of P) is not the right invariant: there is K with contractible nerve and R > 0.

T4 (exceptions). Fix a top-choice map t: P -> [m], t(sigma) in argmax_{i in sigma} a_i(sigma). For F ⊆ P_2 let Gamma_t(F) be the digraph on [m] with arcs t(sigma) -> j for sigma in P_2 \ F, j in sigma \ {t(sigma)}. A 'list with exception set F' is the arbitration s_{pi,F,t} equal to t on F and to s_pi elsewhere.
(a) If B - F is a forest then Gamma_t(F) is acyclic for every t, and if Gamma_t(F) is acyclic then some pi has Acc(s_{pi,F,t}) = A_all. Hence q*(K,c) := min{ |F| : some list with exception set F attains A_all } <= tau_P(B) <= beta(K), where tau_P(B) = min{|F| : F ⊆ P_2, B - F forest}. [tightened] The same accuracy is obtained without exceptions by the enlarged base K+ = K ∪ {(E_sigma, f_{t(sigma)}|E_sigma) : sigma in F} with the new rules at top priority; this uses that E_sigma is an admissible guard, i.e. the guard language is closed under the Boolean combination E_sigma = ∩_{i in sigma} U_i \ ∪_{j notin sigma} U_j (true in the measurable setting of this claim; an extra requirement for a concrete engine).
(b) [new] If every argmax is unique (strict profile), then: a list with exception set F attains A_all iff Gamma_t(F) is acyclic. So q* = min{|F| : Gamma_t(F) acyclic}.
(c) [new] For every (K,c): q* <= floor( sum_{sigma in P_2} (1 - 1/|sigma|) ). In the pairwise case this reads q* <= |P_2|/2, which can be far below beta: for G = K_4 one has beta = 3 but q* <= 1 for every content (exhaustive check), so beta is an upper bound, not the exact exception count.
(d) [corrected] Let L_q = set of DISTINCT arbitration functions s: P -> [m] for which some pi has |{sigma in P_2 : s(sigma) != s_pi(sigma)}| <= q. With n = |P_2| and k = max_{sigma in P} |sigma|: if n = 0 then |L_q| = 1; if n >= 1 then |L_q| <= m! * sum_{j<=q} C(n,j)(k-1)^j <= m! (nk)^q, i.e. ln|L_q| <= ln m! + q ln(nk). The number of all pattern arbitrations is exactly prod_{sigma in P} |sigma|.

T5 (1/k law). (a) For all K, c: A_lin >= E_{pi uniform} Acc(s_pi) = sum_{sigma in P} (1/|sigma|) sum_{i in sigma} a_i(sigma). (b) For every k >= 2 and eps in (0,1) there is a finite (K, c) in which every x has exactly k firing rules, exactly one firing rule is correct at x, A_all = 1, and A_lin <= 1/k + eps. (c) [restated] IF the priority order pi is a random variable that is uniform on the m! orders and independent of (c, f_1..f_m) — equivalently, K is fixed and only the order is randomized — THEN E Acc(s_pi) = sum_sigma (1/|sigma|) sum_{i in sigma} a_i(sigma), which is also the accuracy of the randomized arbitration that picks a uniformly random firing rule independently at each x. In the instance of (b) this common value is exactly 1/k and every priority list has accuracy <= 1/k + eps. Nothing is claimed when the discovery order depends on rule quality (e.g. gated or curated insertion).

T6 (Hodge bound, pairwise case). For every phi in R^m and every order pi_phi sorting by decreasing phi (ties broken arbitrarily): A_all - Acc(s_{pi_phi}) <= sum_{e : |w_e - (d phi)_e| >= |w_e|} |w_e| <= ||w - d phi||_1. Hence R <= min_phi ||w - d phi||_1 <= ||h||_1, where h = w - d phi* is the l2-orthogonal projection of w onto (im d)^perp. Lower bound: for directed cycles C of D and lambda_C >= 0 with sum_{C ∋ e} lambda_C <= |w_e| for every arc e, R >= sum_C lambda_C.

T7 [new] (packing–covering sandwich for the worst-case regret of a geometry). Fix the geometry (guards U_i and mu; hence P, B and the masses mu_sigma = mu(E_sigma)). Let R_max = sup of R(K',c') over all contents (f_i, c) on that geometry. A cycle of B is written by its set of pattern vertices; call two cycles pattern-disjoint if they share no pattern vertex (they may share rule vertices). Define
  nu_mu(B) = max over families C of pairwise pattern-disjoint cycles of B of sum_{C in C} min_{sigma in C} mu_sigma,
  tau_mu(B) = min over F ⊆ P_2 with B - F a forest of sum_{sigma in F} mu_sigma.
Then  nu_mu(B) <= R_max <= min{ tau_mu(B), sum_{sigma in P_2} (1 - 1/|sigma|) mu_sigma }.
Also, with nu_P(B) = max number of pairwise pattern-disjoint cycles: there is a strict content with q* >= nu_P(B); so nu_P(B) <= max over contents of q* <= tau_P(B) <= beta(K). Both outer inequalities of the sandwich can be strict (observed by enumeration; e.g. K_4 with equal masses has tau_P = 3 but max q* = 1). T3(a) is the special case nu_mu = 0 iff tau_mu = 0 iff B is a forest.

Novelty claim (modest, unchanged): T2 and T6 apply known linear-ordering / feedback-arc-set / HodgeRank ideas to rule arbitration. T3, T4, T5, T7 were not found stated for rule or capability bases in the shallow searches done in the previous task, but they are close to Berge-acyclicity of hypergraphs, rationalizable choice functions, and cycle packing vs feedback sets (Erdős–Pósa type duality); I have not retrieved a source for those and do not claim priority. No Omega(beta/log beta) lower bound on exceptions is claimed.

**Definitions.** (X, mu) probability space; Y finite label set, |Y| >= 2, with two fixed distinct labels y0, y1; target c: X -> Y measurable.
Knowledge base K = (r_1..r_m), rule r_i = (U_i, f_i), U_i measurable guard, f_i: U_i -> Y measurable. A_i = {x in U_i : f_i(x) = c(x)}.
Firing pattern sigma(x) = {i : x in U_i}. Atom E_sigma = {x : sigma(x) = sigma}. P = {sigma nonempty : mu(E_sigma) > 0} (finite); P_2 = {sigma in P : |sigma| >= 2}. Atom weights a_i(sigma) = mu(A_i ∩ E_sigma) for i in sigma.
Pattern arbitration: s: P -> [m] with s(sigma) in sigma; engine e_s(x) = f_{s(sigma(x))}(x) (abstain, counted as an error, if sigma(x) is empty). Acc(s) = mu{e_s = c} = sum_{sigma in P} a_{s(sigma)}(sigma).
Priority list: a linear order pi on [m]; s_pi(sigma) = pi-first element of sigma.
A_all = max over all s of Acc(s) = sum_{sigma in P} max_{i in sigma} a_i(sigma). A_lin = max_pi Acc(s_pi). Priority regret R(K,c) = A_all - A_lin >= 0.
Incidence graph B(K): bipartite simple graph with vertex set [m] ⊔ P_2 and an edge (i, sigma) iff i in sigma. beta(K) = |E(B)| - |V(B)| + #components(B). B - F = B with the pattern vertices in F (and their edges) deleted. A cycle of B has length >= 4 and alternates rule vertices and pattern vertices: u_1, sigma_1, u_2, sigma_2, ..., u_k, sigma_k (k >= 2, all 2k vertices distinct, u_i and u_{i+1} in sigma_i, indices mod k).
Pairwise case: every sigma in P has |sigma| <= 2. Then G = ([m], P_2) is a simple graph, B is its subdivision, beta = b_1(G). Edge flow w_ij = a_i({i,j}) - a_j({i,j}) = -w_ji for {i,j} in P_2. Preference digraph D: arc i -> j with weight w_ij whenever w_ij > 0. Feedback arc set of D: a set of arcs meeting every directed cycle; weight = sum of arc weights. Coboundary (d phi)_ij = phi_i - phi_j for phi in R^m.
'Same geometry' = same guards U_i and same mu (hence same P, P_2, B, mu_sigma), with f_i and c arbitrary measurable ('content').
Strict content: for every sigma in P_2 the maximum of a_i(sigma) over i in sigma is attained by exactly one i.
Oriented graph: a digraph without loops, without parallel arcs and without a pair of opposite arcs.

**Assumptions.** m finite, so P is finite. All sets and maps measurable. No assumption on c, f_i beyond measurability. T2 and T6 assume the pairwise case; T1, T3, T4, T5, T7 do not. T5(b) is an existence statement (finite X, uniform mu). T5(c) assumes the order is uniform and independent of the content. T2's hardness statement assumes an explicit finite encoding of (K,c) and uses, without re-proving it, that minimum feedback arc set is NP-hard on general digraphs (Karp 1972; cited from memory, not retrieved in this task); the reduction to oriented graphs is proved below. Arbitration may depend on x only through sigma(x): A_all is the best PATTERN arbitration, not the pointwise oracle mu(∪A_i); the difference is the term Amb of T1. In T4(a) the rules of K+ use guards E_sigma, i.e. Boolean combinations of the original guards.

**Argument.** T1. Atoms partition X: 1 = mu(E_empty) + sum_{sigma in P} mu(E_sigma) (null atoms contribute 0). For each sigma: mu(E_sigma) = mu(E_sigma \ ∪A_i) + [mu(E_sigma ∩ ∪_{i in sigma}A_i) - max_i a_i(sigma)] + max_i a_i(sigma). Sum over sigma and use A_all = A_lin + R. Nonnegativity: a_i(sigma) <= mu(E_sigma ∩ ∪A_i); R >= 0 because every s_pi is a pattern arbitration.

T2. On atom {i,j} the list picks the pi-first rule; the loss against the max is |w_ij| if the pi-first rule has the strictly smaller weight, else 0; singleton atoms give no loss. So loss(pi) = total weight of the arcs of D that point backward in pi. Backward arcs of any order form a feedback arc set; conversely for a feedback arc set F' a topological order of D - F' has all its backward arcs inside F'. So min_pi loss = min FAS weight. D is oriented: one atom {i,j} yields at most one arc, since w_ij = -w_ji. Realisation: given an oriented graph on [m] with arc weights q_e > 0, let X = arc set, mu(e) = q_e / sum q, U_i = arcs incident to i, c = y0, f_i(e) = y0 if i is the tail of e, y1 if i is the head. Each point e=(i->j) has pattern {i,j}; distinct arcs have distinct patterns (no parallel or opposite arcs), so w_ij = mu(e) > 0 and D is the given graph scaled by 1/sum q. Hardness on oriented graphs: take a digraph H (delete loops first; each loop lies in every FAS, lowering the budget by its weight). Replace each arc e = (u -> v) by a new vertex x_e and arcs u -> x_e -> v, both of weight q_e. The result H' has no loops, no parallel arcs and no 2-cycles (x_e has exactly one in-neighbour u and one out-neighbour v != u; old vertices are not adjacent to each other). Directed cycles of H and H' correspond bijectively; mapping either half-arc to e maps a FAS of H' to a FAS of H of no larger weight, and choosing one half-arc per arc maps back with equal weight. So min FAS(H') = min FAS(H), and the problem is NP-hard on oriented graphs.

T3(a) (i)=>(ii), T3(b), T4(a). Let F ⊆ P_2 with B - F a forest and t any top-choice map. Claim: Gamma_t(F) is acyclic. Take a shortest directed cycle u_1 -> ... -> u_k -> u_1; arcs join distinct vertices, so k >= 2, and the u_i are distinct. Arc u_i -> u_{i+1} comes from some sigma_i in P_2 \ F with t(sigma_i) = u_i and u_{i+1} in sigma_i. Since t is a function and the u_i are distinct, the sigma_i are distinct. Then u_1, sigma_1, u_2, ..., u_k, sigma_k, u_1 is a closed walk in B - F through 2k >= 4 distinct vertices, i.e. a cycle: contradiction. If Gamma_t(F) is acyclic, a topological order pi has t(sigma) pi-first in sigma for every sigma in P_2 \ F; on singleton patterns there is no choice; so s_{pi,F,t} = t on all of P and Acc = A_all. Without the exceptions, the list pi loses on sigma in F at most max_i a_i(sigma) - min_i a_i(sigma) <= mu(E_sigma): T3(b). With F empty: R = 0 for every content: (i)=>(ii). K+: the rule (E_sigma, f_{t(sigma)}|E_sigma), sigma in F, fires exactly on E_sigma; put these rules first (any order among them; their guards are disjoint), then pi. On E_sigma, sigma in F, the output is f_{t(sigma)}; elsewhere the output is that of pi. Accuracy = A_all(K).
T3(a) (ii)=>(i). Let B have a cycle u_1, sigma_1, ..., u_k, sigma_k. Define c = y0; on E_{sigma_i}: f_{u_i} = y0 and f_j = y1 for j in sigma_i, j != u_i; on every other atom all f_j = y0. (Atoms are disjoint, so this is consistent.) Then a_{u_i}(sigma_i) = mu(E_{sigma_i}) > 0, other weights on sigma_i are 0. No linear order has u_i before u_{i+1} for all i mod k, so for some i the pi-first element of sigma_i is not u_i and E_{sigma_i} is lost: R >= min_i mu(E_{sigma_i}) > 0.
T3(c). While B has a cycle, delete a pattern vertex v on a cycle (every cycle of the bipartite graph B contains one). If deg v = d: edges drop by d, vertices by 1, components rise by at most d - 2 (two neighbours of v remain connected through the rest of the cycle). So beta drops by at least 1; after at most beta deletions the graph is a forest.
T3(d). m = 3, atoms {1,2}, {2,3}, {1,3}, {1,2,3} of mass 1/4, 0/1 weights with top choices 1, 2, 3, 1. The nerve is the full 2-simplex (contractible). A_all = 1, A_lin = 3/4 (the first three atoms need 1<2<3<1), beta(B) = 9 - 7 + 1 = 3.

T4(b). (<=) is in (a). (=>) Let pi with exception set F attain A_all. For sigma in P_2 \ F the arbitration uses s_pi(sigma), and attaining A_all = sum_sigma max_i a_i(sigma) forces a_{s_pi(sigma)}(sigma) = max for every sigma; by strictness s_pi(sigma) = t(sigma). So t(sigma) precedes every other element of sigma in pi, i.e. pi is a topological order of Gamma_t(F), which is therefore acyclic.
T4(c). Under a uniformly random order, P(t(sigma) is pi-first in sigma) = 1/|sigma|. So E #{sigma in P_2 : s_pi(sigma) != t(sigma)} = sum_{sigma in P_2} (1 - 1/|sigma|); some pi has at most that many (hence at most its floor) mismatches; take F = the mismatch set of that pi. K_4: the 6 edges of K_4 as patterns; a strict content is a tournament on 4 vertices; every 4-vertex tournament has a feedback arc set of size <= 1 (exhaustive enumeration of all 64 orientations: maximum 1).
T4(d). A function in L_q is determined by (pi, a set J ⊆ P_2 of size j <= q where it differs from s_pi, and for each sigma in J one of the at most k-1 other elements). So |L_q| <= m! sum_{j<=q} C(n,j)(k-1)^j. For j <= q: C(n,j) <= n^j <= C(q,j) n^j, so the sum is <= (1 + n(k-1))^q <= (nk)^q when n >= 1. If n = 0 every pattern is a singleton and there is exactly one arbitration.

T5(a). Under uniform pi the pi-first element of sigma is uniform on sigma; linearity of expectation; max >= mean. (b) Take m >= k+2 with eps^2 (m-1) > ln m. X = all k-subsets of [m], uniform mu, N = C(m,k); U_i = {sigma ∋ i}, so the pattern of the point sigma is sigma. Draw t(sigma) uniformly and independently; c = y0, f_i(sigma) = y0 iff i = t(sigma), else y1. For fixed pi, Z_pi = #{sigma : t(sigma) = pi-first of sigma} is Binomial(N, 1/k); Hoeffding: P(Z_pi >= (1/k + eps)N) <= exp(-2 eps^2 N). Union bound over m! <= m^m orders: failure probability <= exp(m ln m - 2 eps^2 N) < 1 because N >= C(m,2) (as 2 <= k <= m-2) and 2 eps^2 m(m-1)/2 > m ln m. So some t has A_lin <= 1/k + eps, with A_all = 1. (c) With pi uniform and independent of the content, condition on the content and apply (a) (equality part). The pointwise-uniform randomized arbitration is correct at x in E_sigma with probability (1/|sigma|) #{i in sigma : x in A_i}; integrating gives the same sum. In the instance of (b) exactly one of k firing rules is right at each x, giving 1/k.

T6. Edge {i,j} with w_ij > 0 incurs loss under pi_phi only if j precedes i, which requires phi_i <= phi_j; then (d phi)_ij <= 0 < w_ij, so |w_ij - (d phi)_ij| >= |w_ij|. Edges with w = 0 incur no loss. Sum over such edges; each summand is <= |w_e - (d phi)_e|. Minimise over phi; the least-squares phi* gives h. Lower bound: any feedback arc set F' meets every directed cycle, so weight(F') = sum_{e in F'} |w_e| >= sum_{e in F'} sum_{C ∋ e} lambda_C >= sum_C lambda_C; then use T2.

T7. Upper bounds: tau_mu from T3(b) (second inequality, minimised over F). The other: R = A_all - A_lin <= A_all - E_pi Acc(s_pi) = sum_{sigma in P_2} [max_i a_i - mean_i a_i] <= sum_{sigma in P_2} (1 - 1/|sigma|) max_i a_i(sigma) <= sum (1 - 1/|sigma|) mu_sigma (singletons contribute 0; mean >= max/|sigma|). Lower bound: let C_1..C_r be pairwise pattern-disjoint cycles, C_l = (u^l_1, sigma^l_1, ..., u^l_{k_l}, sigma^l_{k_l}). Content: c = y0; on E_{sigma^l_i}: f_{u^l_i} = y0, f_j = y1 for the other j in sigma^l_i; on all other atoms every f_j = y0. Well defined because each pattern lies on at most one of the cycles. Then A_all = sum_{sigma in P} mu_sigma, and for any pi and any l some sigma^l_i has pi-first element != u^l_i (else u^l_1 < u^l_2 < ... < u^l_1 in pi), losing mu(E_{sigma^l_i}) >= min_{sigma in C_l} mu_sigma. Lost patterns for different l are different, so A_all - Acc(s_pi) >= sum_l min_{sigma in C_l} mu_sigma for every pi. This content is strict with t(sigma^l_i) = u^l_i (on non-cycle patterns in P_2 it is not strict; perturb: on such an atom let one chosen rule be right everywhere and the others wrong — this only changes neutral atoms into strict ones and cannot decrease the loss count on cycle patterns). For it, any F with Gamma_t(F) acyclic contains a pattern of each C_l (otherwise u^l_1 -> ... -> u^l_{k_l} -> u^l_1 is a directed cycle of Gamma_t(F)), so by T4(b) q* >= r. Taking r = nu_P gives the count statement; q* <= tau_P is T4(a).

Computation (empirical, exact enumeration over all orders, small cases only; not a proof). v1 checks (mine and the reviewer's 7500 + 2000 instances) found no violation of T2, T3, T6. New for v2 (seed 7): 250 random geometries with m in 3..5 and 1..5 patterns of size 2 or 3 (173 non-forest), all 0/1 single-top contents enumerated: q* computed by brute force over orders always equalled min{|F| : Gamma_t(F) acyclic}; q* <= tau_P and q* <= sum(1 - 1/|sigma|) always; max over these contents of R was >= nu_mu and <= min(tau_mu, sum(1-1/|sigma|) mu_sigma) always; with 5 random real-valued weight profiles per geometry the two upper bounds were never violated. The max over 0/1 contents exceeded nu_mu in 82 geometries and was below tau_mu in 41, so neither side of the sandwich is an equality in general. K_4: max q* = 1.

**Falsifier verdict (T40): survived** · novelty: likely_known

H10 v2 survived a serious attempt to break it. I found no mathematical defect. The three v1 gaps are repaired:
- T2 is now restricted to oriented graphs. The subdivision u->x_e->v correctly shows that minimum feedback arc set (FAS) stays NP-hard on oriented graphs.
- T4(d) is now stated for distinct arbitration functions, with n=0 handled separately. The bound sum_{j<=q} C(n,j)(k-1)^j <= (1+n(k-1))^q <= (nk)^q holds for n>=1.
- T5(c) is now an explicit conditional.

**Hand checks of the new parts:**
- **T4(b):** with a strict profile, t is unique, and attaining A_all forces s_pi = t outside F. So pi is a topological order of Gamma_t(F).
- **T4(c):** some order has at most the expected number of mismatches. Its mismatch set is a valid exception set.
- **T7 lower bound:** the cycle-packing argument holds cycle by cycle, even when cycles share rule vertices. The lost patterns are distinct because the cycles are pattern-disjoint.
- **T7 upper bounds:** both follow from T3(b) and from mean >= max/|sigma|.
- **T7 strictness:** perturbing the non-cycle atoms to make the content strict is fine.

**Computation (empirical, exact enumeration):**
- 300 random geometries (m = 3..5, up to 5 patterns of size 2–3), all 0/1 contents with multiple correct rules allowed. I checked the sandwich nu_mu <= R_max <= min(tau_mu, sum(1-1/|s|) mu_s), the count chain nu_P <= max q* <= tau_P, the identity q* = min{|F| : Gamma_t(F) acyclic} for strict contents, and the floor bound. There were 0 violations.
- 200 small cases computing |L_q| exactly against the T4(d) bound: 0 violations.
- The maximum over tournaments of the minimum FAS is 1 for 4 vertices, which confirms the K_4 claim, and 3 for 5 vertices.
- The lower sandwich inequality is strictly attained. Example: patterns {0,2},{1,2},{0,1,2} with masses 1,1,3 give nu_mu = 1, R_max = 2, tau_mu = 2.

**Minor wording issues (not defects):**
1. T5(c) asks for independence from (c, f_1..f_m) but does not mention the guards U_i. "Equivalently, K is fixed" is a stronger hypothesis than the one stated. If the guards depend on the discovery order, the formula fails, so the hypothesis should include the guards.
2. The example T7 cites for "both outer inequalities can be strict" (K_4: tau_P = 3 vs max q* = 1) applies only to the count version. In the mass-weighted sandwich, K_4 with equal masses has the lower inequality tight (R_max = nu_mu = 1/6). Strictness of the mass-weighted version is supported by enumeration and by the example above, not by K_4.
3. As before, T1 is pure bookkeeping.

**Novelty:** likely known in substance.
- T2 is the linear-ordering / FAS correspondence, and T6 is HodgeRank-style (Jiang–Lim–Yao–Ye 2010).
- T5 is the random-instance / random-ordering bound for ordering CSPs.
- T3 is close to Berge acyclicity.
- T7 is the standard cycle-packing vs feedback-set sandwich applied to the incidence graph.

Applying these to rule arbitration may be new packaging. I did not search the literature again in this task.

## H11 — Metamorphic connections: holonomy classifies label-invisible errors; isoperimetric label-free error certificate; transport-plurality evolution converges with zero labels

Status: **survived_review** (version 1)

### v1 (claimed_theorem, task T41, 2026-11-28 21:45 UTC)

**Statement.** T1 (label-invisible engines = holonomy fixed points). Fix x_0. The map s -> s(x_0) is a bijection from flat sections onto Fix(Hol(x_0)). Two distinct flat sections disagree at every point of X. Consequently: (i) min_f |D(f)| = 0 iff Fix(Hol(x_0)) is non-empty; if it is empty every engine violates at least one relation (the relations do not glue); (ii) the engines that pass every metamorphic relation are exactly |Fix(Hol(x_0))| in number, pairwise at Hamming distance n.

T2 (defect sandwich; label-free certificate). Under A2, for every f: X -> Y,
   h * min(e(f), n - e(f)) <= |D(f)| <= sum_{x in Err(f)} deg(x).
The left inequality is attained with equality whenever |Fix(Hol)| >= 2 (for a set S attaining h, take f = t off S and f = another flat section on S).
T2' (imperfect relations). If t is not flat and N is the set of edges violated by t, then for every f: h * min(e(f), n - e(f)) <= |D(f)| + |N|.

T3 (labels needed). (a) Label-free data cannot remove the min: if |Fix(Hol)| >= 2 and f is flat, then (Gamma, c, f) is consistent both with err(f) = 0 and with err(f) = 1. (b) Let a = |D(f)|/(h n) < 1/2. By T2, err(f) <= a or err(f) >= 1 - a. Drawing m i.i.d. uniform labelled inputs and declaring 'err(f) <= a' iff fewer than half are misclassified is wrong with probability at most exp(-2 m (1/2 - a)^2). So the number of labels needed to certify err(f) <= a at confidence 1 - delta is at most ln(1/delta) / (2 (1/2 - a)^2), independent of how small a is; when |Fix(Hol)| = 1 and ... (no claim) . (c) If |Fix(Hol)| = 1, the unique flat section is t and t is computable from K with zero labels.

T4 (zero-label evolution operator with attractors). Under A2, A3: every flat section is a fixed point of M. If err(f) = eps < 1/2, then err(Mf) <= kappa(eps) * eps. Hence if eps_0 = err(f) < 1/2 - lambda/d, then err(M^r f) <= kappa(eps_0)^r eps_0 for all r, and M^r f = t for every r > ln(eps_0 n) / ln(1/kappa(eps_0)). Each flat section s is thus an attractor of M whose basin contains the Hamming ball of radius (1/2 - lambda/d) n around s; these balls are disjoint.

**Definitions.** X: finite input set, |X| = n. Y: finite output (label) set, |Y| = k >= 2. An engine (section) is any f: X -> Y.
Metamorphic connection K = (Gamma, c): Gamma = (X, E) is a connected simple undirected graph; for every ordered adjacent pair (x, x') there is a bijection c_{x'<-x}: Y -> Y with c_{x<-x'} = (c_{x'<-x})^{-1}. Reading: 'if input x has label y, then the transformed input x' has label c_{x'<-x}(y)' (a metamorphic relation with bijective label action).
f is flat if f(x') = c_{x'<-x}(f(x)) for every edge. Defect set D(f) = set of (unordered) edges {x,x'} with f(x') != c_{x'<-x}(f(x)); well defined because the two orientations are mutually inverse. D(f) is computable from f and K alone (no labels).
Transport along a walk x_0, x_1, ..., x_r is the composite c_{x_r<-x_{r-1}} ... c_{x_1<-x_0}. Hol(x_0) <= Sym(Y) is the group of transports along closed walks based at x_0. Fix(Hol(x_0)) = labels fixed by every element.
Target t: X -> Y. Err(f) = {x : f(x) != t(x)}, e(f) = |Err(f)|, err(f) = e(f)/n.
Edge expansion h = h(Gamma) = min over S with 0 < |S| <= n/2 of |dS|/|S|, where dS = edges with exactly one endpoint in S.
For d-regular Gamma: lambda = max(|lambda_2|, |lambda_n|) of the adjacency matrix.
Transport-plurality operator M (d-regular case): (Mf)(x) = a most frequent element of the multiset { c_{x<-u}(f(u)) : u adjacent to x }, ties broken by any rule (possibly adversarial).
kappa(eps) = ( lambda / (d (1/2 - eps)) )^2 for eps < 1/2.

**Assumptions.** A1. Gamma is connected, finite, simple. All c are bijections with the inverse-orientation convention above.
A2. (T2, T3, T4 only) The target t is flat for K, i.e. the metamorphic knowledge is correct. T2' relaxes this to: t violates exactly the edges in a set N.
A3. (T4 only) Gamma is d-regular.
No probabilistic assumption is used in T1, T2, T2', T4. T3(b) uses i.i.d. uniform labelled samples from X.
Scope caveat stated as part of the claim: nothing is claimed for non-bijective label actions, and no novelty is claimed for the underlying techniques (the constraint structure is a Unique-Games instance; T1 is the standard flat-section/holonomy correspondence; T4 uses the expander mixing lemma as in majority decoding).

**Argument.** T1. If s is flat, s(end of walk) = transport(s(start)), so s(x_0) is fixed by every closed-walk transport, and s is determined by s(x_0) by connectivity (injective). Conversely for y in Fix(Hol(x_0)) define s(x) = transport along any walk from x_0 to x applied to y; two walks differ by a closed walk at x_0 whose transport fixes y, so s is well defined, and it is flat by construction (surjective). If flat s, s' agree at one x, transporting back to x_0 (bijections) gives s(x_0) = s'(x_0), so s = s'; hence distinct flat sections disagree everywhere. (i),(ii) follow.

T2 left. Let A = X \ Err(f). Take an edge {x,x'} with x in A, x' in Err. Then c_{x'<-x}(f(x)) = c_{x'<-x}(t(x)) = t(x') != f(x'), so the edge is in D(f). Thus dA is a subset of D(f) and |D(f)| >= |dA| >= h min(|A|, n-|A|). Right: an edge with both endpoints in A satisfies f(x') = t(x') = c(t(x)) = c(f(x)), so every edge of D(f) has an endpoint in Err. Equality: with S attaining h, s' flat and != t, f = s' on S and t elsewhere: edges inside S and inside the complement are satisfied (both s' and t are flat), edges of dS are violated since s' != t everywhere; Err(f) = S, so |D(f)| = |dS| = h|S|.
T2'. For a crossing edge not in N, the same computation gives a violation; so dA is a subset of D(f) union N.

T3. (a) Both 't = f' and 't = another flat section' satisfy A2 and give the same (Gamma, c, f); by T1 the second gives err = 1. (b) By T2, min(err, 1-err) <= a. Under err <= a the number of misclassified samples is Binomial(m, p) with p <= a; Hoeffding gives P(fraction >= 1/2) <= exp(-2m(1/2-a)^2); symmetric for err >= 1-a. (c) is T1 with A2.

T4. If s is flat every vote at x equals s(x). Let B = Err(f), |B| = eps n, B' = Err(Mf). If x has more than d/2 neighbours outside B, then more than d/2 of the votes equal c_{x<-u}(t(u)) = t(x), a strict majority, so (Mf)(x) = t(x) under any tie rule. Hence each x in B' has at least d/2 neighbours in B, and the number of ordered adjacent pairs (x,u) with x in B', u in B is >= d|B'|/2. The expander mixing lemma (valid for arbitrary, possibly overlapping vertex sets of a d-regular graph) gives that this number is <= d|B||B'|/n + lambda sqrt(|B||B'|). So d|B'|(1/2 - eps) <= lambda sqrt(|B||B'|), i.e. |B'| <= kappa(eps)|B|. kappa is increasing in eps, so if eps_0 < 1/2 - lambda/d then kappa(eps_0) < 1, errors decrease, and by induction eps_r <= kappa(eps_0)^r eps_0. When eps_r n < 1 the error set is empty. Disjointness of the balls: distinct flat sections are at distance n and the radius is < n/2.

Numerical checks (finite, not a proof): 18,900 random (graph, connection, f) cases on 3-regular graphs with n in {8,10}, k in {2,3,4}, trivial and non-trivial holonomy: T2 never violated, equality reached in 80 cases; brute-force count of zero-defect engines equalled |Fix(Hol)| in 41/41 cases. T4 on random regular graphs (n=2000,d=16; n=3000,d=8): convergence to t in 1-4 rounds from error 0.05-0.45; the proved bound is very loose there (lambda/d was 0.48 and 0.66, so the proved basin is tiny or empty), i.e. T4 is a worst-case guarantee needing lambda/d < 1/2.

**Falsifier verdict (T42): survived** · novelty: likely_known

I checked every proof by hand: T1, T2, T2', T3(a,b) and T4 are each correct under the stated assumptions.
- T1: the bijection is the standard holonomy/flat-section correspondence, and connectivity plus bijective transports give disagreement everywhere.
- T2: the crossing edges dA all lie in D(f), using that t is flat.
- T2': the same argument works with N.
- T3(b): Hoeffding is applied correctly to the dichotomy err <= a or err >= 1-a.
- T4: a strict majority from correct neighbours fixes x under any tie rule, and the expander mixing lemma holds for overlapping sets. If you use the sharp form of the lemma, errors strictly decrease even at eps = 1/2 - lambda/d, so the closed ball is in the basin too.

Computational checks, all with 0 violations (finite, so empirical):
- 333,404 cases checking T1 counts, distance n between flat sections, and T2/T2' over all f, with h computed exactly. Graphs were random connected (including non-regular), n = 5 to 7, k = 2 or 3, with flat and non-flat targets.
- T4 with an adversarial tie rule on K6, K8, Paley(13), Paley(17), complement(C9) and complement(C10), covering contraction e(Mf) <= kappa*e and convergence.

Gaps (not refutations):
1. The certificate in T3(b) needs h, and computing h exactly is NP-hard. A usable version must substitute a computable lower bound, such as the spectral bound (d - lambda_2)/2, which gives a weaker a.
2. The "label-free certificate" is valid only under A2 (t flat), and A2 cannot be verified without labels. T2' needs |N|, which also needs labels.
3. T4 is non-vacuous only when lambda/d < 1/2. That needs d >= about 15 even for Ramanujan graphs, and it never holds for bipartite graphs. The claim already says this.
4. Cosmetic: h is undefined when n=1, and T3(b) contains a garbled fragment, "when |Fix(Hol)| = 1 and ... (no claim)".

Prior art: this is Unique Games / group synchronization with permutation constraints. See Arora et al., STOC 2008 (UG on expanding constraint graphs); Bandeira–Singer–Spielman, arXiv:1204.3873 (Cheeger inequality for the connection Laplacian); Li–Sun–Zanetti, arXiv:1811.10909. T4 is majority decoding via the expander mixing lemma. The claim itself disclaims novelty of the techniques.

## H12 — Galois theory of engine interfaces: symmetry floor for interface-agnostic evolution (exact error/coverage formulas, closed-system impossibility, lattice monotonicity)

Status: **survived_review** (version 2)

### v1 (claimed_theorem, task T43, 2026-11-28 21:53 UTC)

**Statement.** T1 (symmetry is conserved). For an agnostic Phi, the law of Phi(sigma) is H_sigma-invariant. For any agnostic trajectory, the law of f_s is H_{sigma_0}-invariant for every s >= 0. If all Phi_j are deterministic, f_s in Fix_{H_0} and Aut(I, f_s, S) contains H_{sigma_0} for all s.
T2 (exact floor). Let F be a random engine with H-invariant law. Then for EVERY target t: E acc(F,t) = (1/n) sum_x sum_y P[F(x)=y] q_x(y) <= 1 - A_H(t), and equality holds for the H-invariant law 'F(x) uniform on argmax_y q_x(y), independently over x'. If F is sound for t almost surely, then its coverage is <= Cov_H(t) surely, with equality for the deterministic H-invariant engine g(x) = t(x) if Omega(x,t(x)) subset gr(t), else bot.
T3 (closed-system impossibility). Along any agnostic trajectory from sigma_0 (any number of steps, any randomization, any amount of computation), E err(f_s, t) >= A_{H_0}(t) for all s and all t; if f_s is a.s. sound then coverage(f_s) <= Cov_{H_0}(t). Hence the floor can be lowered only by events that shrink the Galois group: new evidence, a new interface relation, or a non-agnostic component (one whose output depends on the names of points/labels, e.g. a pretrained prior).
T4 (lattice monotonicity; no structural negative transfer). If H' <= H then A_{H'}(t) <= A_H(t) and Cov_{H'}(t) >= Cov_H(t) for every t. In particular for two states on the same X,Y: A_{H_1 ∩ H_2}(t) <= min(A_{H_1}(t), A_{H_2}(t)); adding relations to I, or keeping a second engine's output as an extra relation, never raises the floor, and the inequality can be strict against both (synergy).
T5 (Galois criterion for exact reachability). The following are equivalent: (i) A_{H_sigma}(t) = 0; (ii) Cov_{H_sigma}(t) = 1; (iii) H_sigma <= Gamma_t; (iv) there is a deterministic agnostic operator Phi with Phi(sigma) = t.
T6 (size of the reachable class). |Fix_H| = product over H-orbits O on X of (1 + #{y in Y : rho y = y for all (pi,rho) in H with pi x_O = x_O}), x_O any representative of O. If H acts trivially on Y this is (|Y|+1)^{orb_X(H)}, with orb_X(H) = (1/|H|) sum_h |Fix_X(h)|.

**Definitions.** X finite input set (|X|=n), Y finite label set, bot = abstention, Y_bot = Y u {bot}. An engine is a map f: X -> Y_bot; a target is t: X -> Y; gr(g) = {(x,g(x)) : g(x) != bot} subset of X x Y. acc(g,t) = |gr(g) ∩ gr(t)|/n, err = 1 - acc (abstention counts as error). g is sound for t if gr(g) subset gr(t); its coverage is |gr(g)|/n.
Interface I: a finite list of relations, each a subset of X^a x Y^b (features, input-to-input relations, label-coupled relations, ...). Evidence S subset X x Y. A state is sigma = (I, f, S).
Gamma = Sym(X) x Sym(Y) acts on X x Y by (pi,rho)(x,y) = (pi x, rho y), on relations elementwise, and on engines by (g.f)(pi x) = rho f(x) with rho(bot)=bot (so gr(g.f) = g.gr(f)).
Galois group of a state: H_sigma = Aut(sigma) = {g in Gamma : g.R = R for every relation R of I, g.f = f, g.S = S (setwise)}. Gamma_t = {g : g.t = t}.
Interface-agnostic operator: a Markov kernel Phi from states to engines with Phi(g.sigma, g.A) = Phi(sigma, A) for all g in Gamma and all sets A of engines (the output law commutes with renaming inputs and labels). An agnostic trajectory: f_0 = f, f_{j+1} ~ Phi_j(I, f_j, S) with each Phi_j agnostic, same I and S throughout (no new evidence, no new interface relation).
For a subgroup H <= Gamma and target t: Omega(x,y) = H-orbit of (x,y) in X x Y; q_x(y) = |Omega(x,y) ∩ gr(t)| / |Omega(x,y)|.
Galois ambiguity: A_H(t) = 1 - (1/n) sum_x max_{y in Y} q_x(y).
Definable coverage: Cov_H(t) = |{x : Omega(x,t(x)) subset gr(t)}| / n.
Fix_H = set of engines g with h.g = g for all h in H.

**Assumptions.** All sets finite. Operators may be randomized and computationally unbounded; the only restriction is equivariance under Gamma (they access points and labels only through I, f, S; internal tie-breaking by handle names must be randomized). t is arbitrary in T1-T3 (S subset gr(t) is not needed for the inequalities). The 'existence' halves (attainment, T5 converse) are oracle statements: the operator achieving them may depend on t up to isomorphism; they show the bounds are exact, not that a learning algorithm reaches them.

**Argument.** T1. For h in H_sigma, h.sigma = sigma, so Phi(sigma, hA) = Phi(h^{-1}.sigma, A)... precisely Phi(sigma,hA) = Phi(h.sigma,hA) = Phi(sigma,A). Induction: suppose law of f_j is H_0-invariant. P(f_{j+1} in hA) = E Phi_j((I,f_j,S), hA) = E Phi_j(h^{-1}.(I,f_j,S), A) = E Phi_j((I, h^{-1}.f_j, S), A) (h fixes I and S) = E Phi_j((I,f_j,S),A) since h^{-1}.f_j has the same law as f_j. Deterministic case: a point-mass law invariant under H is an H-fixed engine; then every h in H_0 fixes I, f_s, S.
T2. p(x,y) := P[F(x)=y] for y in Y. Invariance gives p(h(x,y)) = p(x,y), so p is constant (= p_Omega) on each orbit. n E acc = sum_{(x,y) in gr t} p(x,y) = sum_Omega p_Omega |Omega ∩ gr t| = sum_Omega sum_{(x,y) in Omega} p(x,y) q_x(y) (q is constant on Omega by definition) = sum_x sum_y p(x,y) q_x(y) <= sum_x max_y q_x(y), because sum_y p(x,y) <= 1. Attainment: M(x) = argmax_y q_x(y) satisfies M(pi x) = rho M(x) for (pi,rho) in H because q is orbit-constant; independent uniform choices from M(x) give an H-invariant law with sum_y p(x,y) q_x(y) = max_y q_x(y). Soundness: if P[F(x)=y] > 0 then p > 0 on all of Omega(x,y), so a.s.-soundness forces Omega(x,y) subset gr(t), which forces y = t(x) and x in the definable set; so gr(F) lies over the definable set surely. The engine g in the statement is H-fixed since the set {(x,t(x)) : Omega(x,t(x)) subset gr t} is a union of orbits.
T3. T1 + T2.
T4. An H-invariant law is H'-invariant, so sup over H'-invariant laws of E acc >= sup over H-invariant laws; by T2 these suprema are 1 - A_{H'} and 1 - A_H. Same for sound coverage (H'-orbits are contained in H-orbits). Strict synergy example: X = [a] x [b], Y = [ab], I empty, f_1 = row index, f_2 = column index (labels coded in Y), t a bijection: with both engines kept the group fixing f_1, f_2 pointwise on X is trivial on X.
T5. (i)=>(iii): A = 0 forces max_y q_x(y) = 1 for all x, and since sum over y of |Omega(x,y) ∩ gr t| considerations give q_x(y) = 1 only if the whole orbit lies in gr(t), the y is t(x) and gr(t) is a union of orbits, i.e. H fixes t. (iii)=>(ii),(i): gr(t) is H-invariant so every Omega(x,t(x)) subset gr t. (ii)=>(iii): gr(t) is then a union of orbits. (iii)=>(iv): define Phi(sigma') = g.t if sigma' = g.sigma for some g in Gamma, and the all-bot engine otherwise; g.t is independent of the choice of g exactly because H_sigma <= Gamma_t; Phi is equivariant by construction (the all-bot engine is Gamma-fixed). (iv)=>(iii): T1 deterministic case.
T6. An H-equivariant map is determined on each orbit O by the image y of x_O, which must be fixed by rho for every (pi,rho) in the stabilizer of x_O (bot always qualifies); conversely every such choice extends uniquely and consistently. Burnside for the orbit count.
Numerical check (finite, not a proof): 400 random instances (n in 4..6, |Y| in 2..3, interface = random graph + optional feature + optional label-coupled relation, random f, t, S), groups by brute force: the best H-invariant deterministic accuracy never exceeded 1 - A_H; best sound invariant coverage equalled Cov_H; the product formula of T6 equalled the brute-force count; A = 0 iff H <= Gamma_t; monotonicity held; strict synergy occurred in 8 instances. 0 violations.
Prior-art caveat stated by the author: the ingredients are classical (Curie's principle; Hunt-Stein invariance; 'invariant = definable' on finite structures / Krasner; impossibility of symmetry breaking in anonymous networks; orbit limits of equivariant graph networks). Novelty of the packaging for engine evolution is unverified.

**Falsifier verdict (T44): gaps_found** · novelty: likely_known

I attacked every part of the claim. I checked each argument line by line and ran brute-force tests on small cases. The main results hold up. One piece of supporting text is wrong.

T1 holds. For h in H_sigma, equivariance gives Phi(sigma,hA)=Phi(sigma,A). The induction step needs h to fix I and S, which holds by definition. The proof covers Markov trajectories. It extends to operators that see the whole history, because the joint law of the history is also H_0-invariant.

T2 holds. Invariance gives P[F(pi x)=rho y]=P[F(x)=y], so p is constant on each orbit. The orbit-sum identity is correct. For attainment, M(pi x)=rho M(x), and the product of uniform choices is H-invariant. For a.s.-soundness, positive probability on one pair spreads to its whole orbit. The engine g is H-fixed in both directions.

T3 follows from T1 and T2. T5 holds: H_sigma<=Gamma_t is exactly what makes the oracle Phi well defined. T6 holds: the stabilizer condition and the extension argument are correct, and Burnside's lemma applies.

Computational check (empirical, 150 random instances with n in {3,4}, |Y| in {2,3}, using graph relations, label-coupled relations, label unary relations, f and S):
- The best deterministic H-fixed accuracy was at most 1-A_H.
- The uniform-argmax law attained exactly 1-A_H.
- The best sound coverage equalled Cov_H.
- The T6 product equalled |Fix_H|.
- A=0, Cov=1 and H<=Gamma_t always coincided.
There were 0 violations.

Defects:
1. The T4 synergy example is wrongly justified. Its claim that the group fixing f1 and f2 is trivial on X is false. Gamma includes Sym(Y), so (pi,rho) with pi(i,j)=(s(i),u(j)) and a matching relabelling rho fixes both engines. I enumerated all 24 bijections t with a=b=2:
   - If rows and columns use disjoint code labels, H12 is transitive on X and strict synergy occurs for 0/24 bijections.
   - If they share code labels, strict synergy occurs for 8/24 bijections, but A12 is still at least 0.25.
   So the example as written does not prove strict synergy against both engines. The existential claim survives through other instances. The example needs a corrected construction, for instance adding evidence or label relations that pin down the labels.
2. The wording "no structural negative transfer" is too broad. T4 compares best-case bounds that an oracle could reach. It does not show that a real learner's error cannot rise when relations or engines are added. The claim says "structural", but readers should not take it as ruling out negative transfer for actual learners.
3. The result can be vacuous in practice, which limits how far it applies. If the interface exposes raw inputs (for example packet bytes as unary relations) or the evidence pins the labels, H_0 is trivial and A=0, so the bound says nothing. It is also only as strong as the equivariance assumption. Real coding agents and pretrained models use the meaning of names, so the bound does not apply to them. The author acknowledges this.

Prior art: the core statement, that equivariant (including randomized) maps preserve symmetry and cannot break it, is known. It appears in Curie's principle and in the equivariant-network literature, e.g. Kaba & Ravanbakhsh, "Symmetry Breaking and Equivariant Neural Networks", arXiv:2312.09016 (I saw only the abstract). The orbit-based floor and the counting formula are standard finite group arguments. The packaging for engine evolution may be new but contributes little technically.

### v2 (claimed_theorem, task T46, 2026-11-28 21:57 UTC)

**Statement.** (v2. Changes from v1: T4 retitled and its false synergy example replaced by a proved one; new T4' showing that T4 does NOT exclude negative transfer for a fixed learner; new T7 giving the exact vacuity criterion; T1 extended to history-dependent operators; T5 proof cleaned. T2, T3, T5, T6 statements unchanged.)

T1 (symmetry is conserved). For an agnostic Phi, the law of Phi(sigma) is H_sigma-invariant. For any agnostic trajectory from sigma_0 = (I, f, S), including history-dependent ones, the joint law of (f_0,...,f_s) is invariant under the diagonal action of H_0 := H_{sigma_0}; in particular the law of each f_s is H_0-invariant. If all Phi_j are deterministic, f_s in Fix_{H_0} and Aut(I, f_s, S) contains H_0 for all s.

T2 (exact floor). Let F be a random engine with H-invariant law. Then for EVERY target t: E acc(F,t) = (1/n) sum_x sum_{y in Y} P[F(x)=y] q_x(y) <= 1 - A_H(t), and equality holds for the H-invariant law 'F(x) uniform on argmax_y q_x(y), independently over x'. If F is sound for t almost surely, then its coverage is <= Cov_H(t) almost surely, with equality for the deterministic H-fixed engine g(x) = t(x) if Omega(x,t(x)) subset gr(t), else bot.

T3 (closed-system impossibility). Along any agnostic trajectory from sigma_0 (any number of steps, any randomization, any amount of computation, any dependence on history), E err(f_s, t) >= A_{H_0}(t) for all s and all t; if f_s is a.s. sound for t then coverage(f_s) <= Cov_{H_0}(t) a.s. Hence the floor can be lowered only by an event outside the closed system: new evidence, a new interface relation, or a non-agnostic component (one whose output depends on the names of points/labels, e.g. a pretrained prior).

T4 (monotonicity of the FLOOR in the subgroup lattice; an oracle-level statement). If H' <= H then A_{H'}(t) <= A_H(t) and Cov_{H'}(t) >= Cov_H(t) for every t. In particular, for two states sigma_1 = (I, f_1, S), sigma_2 = (I, f_2, S) on the same X, Y, the state (I + [gr(f_2)], f_1, S) has group H_1 ∩ H_2 and A_{H_1 ∩ H_2}(t) <= min(A_{H_1}(t), A_{H_2}(t)). The inequality can be strict against both, and maximally so:
  Example (synergy). a, b >= 2, X = [a] x [b], Y = {0,...,ab-1}, I = [L] with L = {(y,z) in Y^2 : y < z}, S empty, f_1(i,j) = i, f_2(i,j) = j, t any bijection X -> Y. Then A_{H_1}(t) = 1 - 1/b, A_{H_2}(t) = 1 - 1/a, A_{H_1 ∩ H_2}(t) = 0.
T4 is a statement about the best achievable value only. It is NOT a statement that a given learner improves:

T4' (no monotonicity for a fixed operator). There exist an agnostic deterministic operator Phi, a target t and states sigma = (I, f, S), sigma+ = (I + [R], f, S) with H_{sigma+} <= H_sigma (so the floor of sigma+ is no higher) and err(Phi(sigma+), t) > err(Phi(sigma), t). So negative transfer of actual learners is compatible with T4; T4 only says the cause is never the symmetry floor.

T5 (Galois criterion for exact reachability). Equivalent: (i) A_{H_sigma}(t) = 0; (ii) Cov_{H_sigma}(t) = 1; (iii) H_sigma <= Gamma_t; (iv) there is a deterministic agnostic operator Phi with Phi(sigma) = t.

T6 (size of the reachable class). |Fix_H| = product over H-orbits O on X of (1 + #{y in Y : rho y = y for all (pi,rho) in H with pi x_O = x_O}), x_O any representative of O. If H acts trivially on Y this is (|Y|+1)^{orb_X(H)}, with orb_X(H) = (1/|H|) sum_h |Fix_X(h)|.

T7 (exact vacuity criterion; scope limit). Let |Y| >= 2. Then A_H(t) = 0 for every target t if and only if H is the trivial group. Consequently T3 is non-vacuous for a state sigma exactly when sigma is not rigid. Sufficient condition for rigidity (hence vacuity): I contains unary relations on X separating every pair of points (e.g. raw input bytes exposed as features) and relations on Y, or evidence, separating every pair of labels (e.g. a linear order on Y). T1-T6 say nothing about such states, and nothing about non-equivariant operators.

**Definitions.** X finite input set (|X|=n), Y finite label set, bot = abstention, Y_bot = Y u {bot}. An engine is a map f: X -> Y_bot; a target is t: X -> Y; gr(g) = {(x,g(x)) : g(x) != bot} subset of X x Y. acc(g,t) = |gr(g) ∩ gr(t)|/n, err = 1 - acc (abstention counts as error). g is sound for t if gr(g) subset gr(t); its coverage is |gr(g)|/n.
Interface I: a finite list of relations, each a subset of X^a x Y^b for some a, b >= 0 (features, input-to-input relations, label relations, label-coupled relations). I + [R] is the list with R appended. Evidence S subset X x Y. A state is sigma = (I, f, S).
Gamma = Sym(X) x Sym(Y) acts on X x Y by (pi,rho)(x,y) = (pi x, rho y), on relations elementwise (position by position in the list), and on engines by (g.f)(pi x) = rho f(x) with rho(bot)=bot (so gr(g.f) = g.gr(f)). On histories (f_0,...,f_j) it acts diagonally.
Galois group of a state: H_sigma = Aut(sigma) = {g in Gamma : g.R = R for every relation R of I, g.f = f, g.S = S (setwise)}. Gamma_t = {g : g.t = t}. A state is rigid if H_sigma = {e}.
Interface-agnostic operator: a Markov kernel Phi from states to engines with Phi(g.sigma, g.A) = Phi(sigma, A) for all g in Gamma and all sets A of engines (the output law commutes with renaming inputs and labels). History-dependent version: a kernel Phi_j from (I, (f_0,...,f_j), S) to engines with Phi_j((g.I, g.f_0,...,g.f_j, g.S), g.A) = Phi_j((I, f_0,...,f_j, S), A). An agnostic trajectory: f_0 = f, f_{j+1} ~ Phi_j(I, (f_0..f_j), S) with each Phi_j agnostic, same I and S throughout (no new evidence, no new interface relation).
For a subgroup H <= Gamma and target t: Omega(x,y) = H-orbit of (x,y) in X x Y; q_x(y) = |Omega(x,y) ∩ gr(t)| / |Omega(x,y)|.
Galois ambiguity: A_H(t) = 1 - (1/n) sum_x max_{y in Y} q_x(y).
Definable coverage: Cov_H(t) = |{x : Omega(x,t(x)) subset gr(t)}| / n.
Fix_H = set of engines g with h.g = g for all h in H.

**Assumptions.** All sets finite. Operators may be randomized, history-dependent and computationally unbounded; the only restriction is equivariance under Gamma (they access points and labels only through I, f, S; any internal tie-breaking by handle names must be randomized uniformly). t is arbitrary in T1-T4 (S subset gr(t) is not needed for the inequalities).
The 'existence' halves (attainment in T2, T5 (iii)=>(iv)) are oracle statements: the operator achieving them may depend on t up to isomorphism. They show the bounds are exact; they do not show that any learning algorithm reaches them. T4 inherits this: it compares best-case values.
Scope limits acknowledged: (1) by T7 the floor is zero for every target as soon as the state is rigid, which is the typical case when raw inputs are exposed as features and labels are pinned; the theory is informative only for genuinely abstract (handle-level) interfaces. (2) Real coding agents and pretrained models are not equivariant (they use the meaning of names); T3 does not bound them, it classifies them as 'symmetry-breaking inputs'.
Novelty: NOT claimed for the core. That equivariant (also randomized) maps cannot break symmetry is known (Curie's principle; equivariant-network literature, e.g. Kaba & Ravanbakhsh arXiv:2312.09016 as cited by the reviewer, which I have not read beyond that citation); the orbit floor and the counting formula are standard finite-group arguments. What is offered is the exact formulas A_H, Cov_H, the reachability criterion T5 and the vacuity criterion T7 in the engine-evolution setting.

**Argument.** T1. For h in H_sigma, h.sigma = sigma, so Phi(sigma, hA) = Phi(h.sigma, hA) = Phi(sigma, A). Trajectories: write U_j = (f_0,...,f_j). Base: U_0 = (f) is a point mass at an H_0-fixed point. Step: assume the law of U_j is H_0-invariant, let h in H_0 and B a set of histories of length j+2, B_u = {v : (u,v) in B}. Then P(U_{j+1} in hB) = sum_u P(U_j = u) Phi_j((I,u,S), (hB)_u). Now (hB)_u = h.(B_{h^{-1}u}), and by equivariance with g = h^{-1} together with h^{-1}.I = I, h^{-1}.S = S: Phi_j((I,u,S), h.B_{h^{-1}u}) = Phi_j((I,h^{-1}u,S), B_{h^{-1}u}). Substituting u' = h^{-1}u and using P(U_j = h u') = P(U_j = u') gives sum_{u'} P(U_j = u') Phi_j((I,u',S), B_{u'}) = P(U_{j+1} in B). Marginals of an invariant joint law are invariant. Deterministic case: a point mass invariant under H_0 sits on an H_0-fixed engine, and then every h in H_0 fixes I, f_s, S.

T2. p(x,y) := P[F(x)=y], y in Y. Invariance gives p(h(x,y)) = p(x,y), so p is constant on each orbit Omega. n E acc = sum_{(x,y) in gr t} p(x,y) = sum_Omega p_Omega |Omega ∩ gr t| = sum_Omega sum_{(x,y) in Omega} p(x,y) q_x(y) (q is constant on Omega) = sum_x sum_y p(x,y) q_x(y) <= sum_x max_y q_x(y), because sum_y p(x,y) <= 1. Attainment: M(x) = argmax_y q_x(y) satisfies M(pi x) = rho M(x) for (pi,rho) in H since q is orbit-constant; independent uniform choices from M(x) form an H-invariant law with sum_y p(x,y) q_x(y) = max_y q_x(y). Soundness: if p(x,y) > 0 then p > 0 on all of Omega(x,y), so a.s.-soundness forces Omega(x,y) subset gr(t); since (x,y) in Omega(x,y) this gives y = t(x) and x in the definable set D = {x : Omega(x,t(x)) subset gr t}; so gr(F) lies over D a.s. The set {(x,t(x)) : x in D} is a union of orbits, hence the engine g is H-fixed, sound, with coverage |D|/n.

T3. T1 + T2 with H = H_0.

T4. An H-invariant law is H'-invariant, so the supremum of E acc over H'-invariant laws is >= that over H-invariant laws; by T2 these suprema equal 1 - A_{H'} and 1 - A_H. For coverage, H'-orbits are contained in H-orbits, so the definable set grows. Aut(I + [gr f_2], f_1, S) = H_1 ∩ H_2 by definition of Aut.
Example. (pi,rho) preserves L iff rho is an order-automorphism of the finite chain Y, i.e. rho = id. With rho = id, (pi,id) preserves gr(f_1) iff f_1(pi x) = f_1(x), i.e. pi maps each row {i} x [b] to itself. So H_1 = {(pi,id): pi preserves every row}, and Omega_1(x,y) = row(x) x {y}, of size b. t is injective, so |Omega_1(x,y) ∩ gr t| <= 1, with equality iff y in t(row(x)); hence max_y q_x(y) = 1/b for all x and A_{H_1}(t) = 1 - 1/b. Symmetrically H_2 = {(pi,id): pi preserves every column} and A_{H_2}(t) = 1 - 1/a. A pi preserving every row and every column fixes every point (i,j), so H_1 ∩ H_2 is trivial, orbits are singletons, q_x(t(x)) = 1, A = 0. (v1's example omitted L; without it label renamings survive in H_1 ∩ H_2 and the claim 'trivial on X' was false, as the reviewer showed.)
Brute-force confirmation over all of Sym(X) x Sym(Y) (empirical): (a,b) = (2,2), all 24 bijections t: (A_1, A_2, A_12) = (1/2, 1/2, 0); (2,3), 30 random bijections: (2/3, 1/2, 0); (3,2): (1/2, 2/3, 0); |H_1 ∩ H_2| = 1 in each case; 0 monotonicity violations on 120 random non-bijective targets.

T4'. Define Phi(I, f, S) = f if the list I has at most one relation, and the all-bot engine otherwise. The number of relations is unchanged by renaming, (g.sigma has engine g.f), and the all-bot engine is Gamma-fixed, so Phi(g.sigma) = g.Phi(sigma): Phi is agnostic and deterministic. Take any I with one relation, any f sound for t with gr(f) nonempty, any R. Then err(Phi(sigma),t) = 1 - |gr f|/n < 1 = err(Phi(sigma+),t), while H_{sigma+} = H_sigma ∩ Aut(R) <= H_sigma.

T5. (i)=>(iii): A = 0 forces max_y q_x(y) = 1 for every x. q_x(y) = 1 means Omega(x,y) subset gr(t); as (x,y) in Omega(x,y), y = t(x). So Omega(x,t(x)) subset gr(t) for every x, gr(t) is a union of H-orbits, so every h in H maps gr(t) into, hence (finite, injective) onto, gr(t): h.t = t. (iii)=>(ii): gr(t) is H-invariant so every Omega(x,t(x)) subset gr t. (ii)=>(i): then q_x(t(x)) = 1 for all x. (iii)=>(iv): define Phi(sigma') = g.t if sigma' = g.sigma for some g in Gamma, and the all-bot engine otherwise; if g.sigma = g'.sigma then g^{-1}g' in H_sigma <= Gamma_t so g.t = g'.t; Phi is equivariant by construction. (iv)=>(iii): T1, deterministic case (Phi(sigma) = t is H_sigma-fixed).

T6. An H-fixed engine is determined on each X-orbit O by the image y of x_O, which must satisfy rho y = y for every (pi,rho) in H with pi x_O = x_O (bot always qualifies); conversely each such choice extends uniquely by g(pi x_O) := rho y, well defined exactly because of the stabilizer condition. Choices on different orbits are independent. Burnside's lemma gives the orbit count.

T7. If H is trivial, orbits are singletons and q_x(t(x)) = 1, so A = 0 for all t. Conversely let (pi,rho) in H be non-identity. If pi != id pick x with x' := pi x != x and (|Y| >= 2) a target t with t(x') != rho(t(x)); if pi = id then rho y != y for some y, pick t with t(x) = y for some x, so t(pi x) = y != rho t(x). Either way (pi,rho).t != t, so H is not contained in Gamma_t and by T5 A_H(t) > 0. Sufficient condition: if unary relations on X separate all pairs of points then every (pi,rho) in H has pi = id (pi preserves each unary relation, so pi x and x lie in the same relations); likewise separating relations on Y (or a linear order) force rho = id.

Numerical check (finite, not a proof; from v1, reproduced independently by the reviewer on 150 instances): 400 random instances (n in 4..6, |Y| in 2..3): best H-invariant deterministic accuracy never exceeded 1 - A_H; best sound invariant coverage equalled Cov_H; T6 product equalled the brute-force count; A = 0 iff H <= Gamma_t. 0 violations.

**Falsifier verdict (T47): survived** · novelty: likely_known

I tried seriously to break v2 and found no mathematical defect. The three problems from my v1 review are fixed: the T4 example is corrected, T4' now separates the bound from what a learner actually does, and T7 states the scope limit exactly. This means the claim held up under attack, not that it is proved.

Line-by-line checks:
- **T1, history-dependent case.** The identity (hB)_u = h.B_{h^{-1}u} is correct. Equivariance with g = h^{-1}, together with h^{-1}I = I and h^{-1}S = S, gives the substitution step. The engine space is finite, so the sums are fine. The deterministic corollary follows.
- **T2, T3, T5, T6.** These are unchanged from v1 and I re-checked them. In particular, the uniform-argmax product law is H-invariant because rho M(pi^{-1}x') = M(x'). The T5 oracle Phi is well defined because of H_sigma <= Gamma_t.
- **T4 monotonicity.** An H-invariant law is also H'-invariant, so the supremum can only grow when H shrinks to H'. H'-orbits sit inside H-orbits, so coverage can only grow. Aut(I+[gr f_2], f_1, S) = H_1∩H_2 because gr(g.f) = g.gr(f).
- **T4 synergy example.** L forces rho = id. With rho = id, H_1 consists of the permutations that preserve each row, so the orbits are row×{y} and A = 1−1/b. Symmetrically A = 1−1/a for columns, and H_1∩H_2 is trivial. I confirmed this by brute force over all of Sym(X)×Sym(Y) for (a,b) = (2,2), (2,3), (3,2):
  - |H_1∩H_2| = 1 in every case.
  - (A_1, A_2, A_12) = (1/2, 1/2, 0), (2/3, 1/2, 0) and (1/2, 2/3, 0), matching the claim.
- **T4'.** The operator returns f if the list I has at most one relation, and the all-bot engine otherwise. It is equivariant because renaming does not change the length of the list and the all-bot engine is fixed by Gamma. The counterexample works, though the construction is trivial.
- **T7.** The case split (pi ≠ id, or pi = id with rho ≠ id) produces a target t not fixed by (pi,rho), and that needs |Y| >= 2. T5 then gives A > 0. Empirical check: for every non-identity element with n <= 3 and |Y| in {2,3}, the cyclic group it generates has a target with A > 0. There were 0 violations, and because A is monotone this covers every nontrivial subgroup.

Minor issues (not defects):
1. In T7's sufficient condition, "relations on Y separating every pair of labels" is only unambiguous for unary relations or a linear order. A non-rigid binary relation, such as a directed cycle on Y, does not force rho = id. The wording should say "unary or rigid".
2. The sentence in T4' that "the cause is never the symmetry floor" is interpretation, not a proved statement.
3. The scope limits still hold, and the author acknowledges them:
   - The results are vacuous for rigid states, which is the typical case when raw bytes are exposed as features or labels are pinned.
   - They say nothing about operators that are not equivariant, such as coding agents or pretrained priors.
   - The attainment halves are oracle statements.

Novelty: likely known. Symmetry conservation under equivariant maps is Curie's principle and is also standard in the equivariant-network literature (Kaba & Ravanbakhsh, arXiv:2312.09016; I have seen only the abstract). The orbit floor, the Burnside count and T7 are elementary finite-group arguments. The author correctly does not claim novelty for the core.

