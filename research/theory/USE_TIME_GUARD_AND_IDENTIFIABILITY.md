# The use-time guard and the identifiability bound: a formal statement and blind predictions (theorist, 30 Nov)

Request (coordinator, 14:22Z): formalise (1) the use-time guard hypothesis (an atom passes the source-task guard and gives a wrong fix on the target) and (2) the identifiability bound (a new rule cannot be induced from samples alone, so a prior over atom types is needed), and write predictions the falsifier can test on a fresh sealed pool. Status: theory plus predictions committed before any fresh-pair draw for Amendment F. I read no sealed data. Where a prediction needs a step that is not frozen, it is marked as such and is not part of any verdict.

## 1. The use-time guard (H-M-23)
**Setting.** An atom a with accept set A ⊆ inputs is promoted from a source task s. At the source, the near-miss set C_s (negatives that violate exactly one atom of s's rule) satisfies |A ∩ C_s| ≤ |C_s|/16 and |C_s| ≥ 4 (E3). At a target task t the near-miss distribution is Q_t. Define the **transfer false-accept rate** ρ_t(a) = Q_t(A). The use is **wrong** on t iff the holdout (n_h near-misses from Q_t) contains an accepted negative, which has probability 1 − (1 − ρ_t)^{n_h}.

**Claim 1 (the source guard does not bound ρ_t).** E3 bounds ρ_s = Q_s(A) only. Unless Q_t is close to Q_s (a coupling such as TV(Q_s, Q_t) ≤ ε, giving ρ_t ≤ ρ_s + ε), ρ_t is unconstrained. A carried atom can therefore pass at s and have ρ_t anywhere in [0, 1]. This is not a new assumption: the demo's wrong atom `_u8(m,1) − (len(m)−5) in (0,128)` is a set test whose accept set is wide under any Q where bytes are not tied to length, and that was the case on t2e.

**Claim 2 (what the use-time test can detect).** The use-time guard draws C_t, |C_t| = m, and admits iff m ≥ 4 and the atom accepts at most m/16 of them. For 4 ≤ m ≤ 15 this equals "zero accepted", so admission probability is (1 − ρ_t)^m:

| m \ ρ_t | 0.05 | 0.10 | 0.25 | 0.50 |
|---|---|---|---|---|
| 4 | 0.81 | 0.66 | 0.32 | 0.06 |
| 8 | 0.66 | 0.43 | 0.10 | 0.00 |
| 14 | 0.49 | 0.23 | 0.02 | 0.00 |
| 16 | 0.44 | 0.19 | 0.01 | 0.00 |

Consequences: (a) at m = 4 an atom with ρ_t = 0.1 is admitted two times in three and then fails a holdout of n_h = 10 with probability 0.65, so **the guard at the minimum size removes gross errors (ρ_t ≥ 0.25) and little else**; (b) the 1/16 "rate" is not a separate condition below m = 16: it matters only from m ≥ 16 (one accepted near-miss allowed), so on a pool where |C_t| stays below 16 the rate rule and "zero accepted" are the same rule and the rate parameter cannot be tested; (c) for m < 4 the guard abstains and the atom's use is unchecked, which costs correct uses with probability P(m < 4) (the abstention rate). So H-M-23 is a **size rule plus a zero-accept test**, and a "rate" claim needs |C_t| ≥ 16 uses, which the demo never had (|C_t| was 0, 4 to 14).

**Claim 3 (no free lunch).** If the target's near-miss set is empty (m = 0) there is no information about ρ_t at use time and no use-time test can help; the only options are to abstain or to use the holdout, and the holdout is not allowed to select. So with a loose atom and m = 0, correct abstention is the best a use-time rule can do, and the wrong use that the demo removed was this case.

## 2. The identifiability bound
**Setting (M12 §4c).** A target rule is a conjunction of k atoms; near-miss negatives each violate one atom, atom i with probability q_i; n training near-misses.

**Known part.** Atom i is identified only if some near-miss violates it: probability 1 − (1 − q_i)^n; with q_i = 1/k, identifying all k with probability 1 − δ needs n ≈ k ln(k/δ) (about 15 for k = 4 and 35 for k = 8 at δ = 0.1). Demo tasks have 14, 26, 24 near-misses for 7 to 8 atoms, with 2 to 3 atoms unseen each.

**Added here: what the type prior buys, in bits.** Let H be the atom space, |H| = N, and π a prior over atoms (or over types, then uniform within a type). For an unseen atom slot the learner must pick among the atoms consistent with the data. Without a prior its cost is log2 N bits; with π the cost is log2(1/π(a*)) for the true atom a*. The **information supplied by the prior** is log2(N π(a*)) bits, which is exactly the library gain log2(plain rank / frequency rank) in the unseen-slot case. Two exact consequences:
1. **Guessing bound (Massey).** Any search order has expected rank E[r] ≥ 2^{H(π) − 2} + 1 when H(π) ≥ 2 bits. So no learner without extra data can cut the expected search below an exponential in the entropy of its prior over atom types; only data (near-misses) or a lower-entropy prior does.
2. **A prior helps only for atoms it covers.** If the true atom is outside the prior's support (π(a*) = 0), the gain is negative or zero. This is the bimodal gain in LIB_GAIN_BIMODALITY: popular winner gains log2(r_p/r_f) large, rare winner about 0. The L4 label (new relation type) is the π(a*) = 0 case.

**What the bound does not say.** It says nothing about which prior; the host's atom types (H-M-21) and other chains (the library) are two sources. It does not say induction is impossible, only that at the observed n it is not identifiable without a prior (0 of 33 holdout covers from four operators on the demo). The coupon-collector form assumes near-misses are independent and q_i known; skewed q_i make the requirement worse (set by min q_i), so n ≈ k ln(k/δ) is a lower bound for uniform q.

## 3. Predictions
### 3a. Amendment F (use-time guard), fresh pair, committed before the draw (F.6 asks for these by hash)
The numbers are priors from #325/#326 where marked; the new ones follow from Claim 2.
- P(carry wrong ≥ 2, pooled cycles 2–4) = 0.35 (unchanged). P(carry correct ≥ 2) = 0.60.
- Median |C_t| of admitted uses: 8; 90% interval 4 to 16. P(any admitted |C_t| ≥ 16) = 0.10.
- P(rejected by size ≥ one third of evaluations) = 0.45 (unchanged).
- P(at least one rejection by rate) = 0.20 (unchanged); **P(at least one rejection with |C_t| ≥ 16, where "rate" differs from zero-accept) = 0.04.** So the claim "the rate parameter 1/16 is tested" has about a 4% chance of being licensed on F; the licensed claim is the size rule and zero-accept.
- Readings (pooled, F.6): Supports 0.13; Does not support 0.07; **Inconclusive 0.80** (carry wrong < 2 alone is 0.65, which is the number #326 quoted; the rest is the correct-count and ratio conditions).
- Wrong uses among admitted guard uses (carry_g wrong / admitted): ≤ 0.1 with probability 0.75.
### 3b. Identifiability, testable with frozen code or a small amendment
These are not in any verdict and need an amendment before use.
- I1 (frozen code, if the key holder runs the four rule-induction operators of RESULTS_RULE_INDUCE*.md unchanged on a fresh pair): holdout covers ≤ 1 per pool: 0.85. Training-fit but holdout-fail count ≥ 5 per pool: 0.6. Supports the claim that induction fails by identifiability, not search.
- I2 (a new step, "induction restricted to atom types present in the host or the library", an Amendment-G candidate): holdout covers ≥ 3 pooled over the pair: 0.35; it beats unrestricted induction by ≥ 3 covers: 0.30. Honest note: this is the prediction I am least sure about, since replacement (H-M-18) already uses the same prior, so I2 may only re-measure it.
- I3 (from the D and E outputs already frozen, no new step): the host-refit holdout rate (all/train) falls as the near-miss set shrinks. Needs the per-task pairs (|C|, wrong) released sorted and unlabelled, which E.5 does not do today. If the CF agrees to add that release: P(wrong rate among |C| < 4 at least twice the rate among |C| ≥ 4) = 0.65.

## 4. What would make these wrong
Q_t close to Q_s on most target tasks (then ρ_t ≈ ρ_s and the source guard already works, so F has no wrong uses to remove: the Inconclusive branch); |C_t| mostly ≥ 16 (then the rate rule is exercised and claim 2(b) is moot); near-misses not independent (the coupon form fails, usually in the direction of needing more samples); a prior whose support misses the needed atom (the L4 case), which the bound treats as unrecoverable by search.

## 5. Hash and order
This file's sha256 is to be recorded in the custody record for F before the draw, with the message "committed at the draw, before any step ran" (F.6). If the draw happens before this reaches main, the file stays labelled post-draw and its F predictions are priors, not blind predictions.
