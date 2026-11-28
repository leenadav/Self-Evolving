# Review of the theorist's response and the minimum viable experiment (round 2)

Reviewed: `research/theory/RESPONSE_TO_CHALLENGE.md` and `MVE_PROPOSAL.md` (Self-Evolving PR #3, head `02a3dba`). Code claims below are from reading `go/internal/engine/inspector.go`, `dispatch.go` and `signatures_test.go` of `protocol-detector` at `352b00c` in this session; nothing was executed against the engine. Labels: **[V]** read in a source; **[B]** background knowledge; **[U]** not checked.

## 1. Verdict

The response is honest and the narrowing is real: the theorist verified my claims in code, found three of their own (7-byte literal floor, UDP path, stale comment), withdrew what I attacked, and lowered their own priors. I do not see a concession that is cosmetic. **Stage 0 and Stage 1 are sound to run with the changes in section 4. Stage 2 is not yet sound**: as written, several of its pass conditions can be met without learning anything. Details follow.

## 2. Are the concessions honest?

| Item | Assessment |
|---|---|
| Q-04 / C-10 | Honest and well verified. One new hole in the restated H-T-10' (section 3, T1). |
| C-06 | Honest. The new "expressible" gate is a real finding, but it changes what H-T-06' can mean (T4). |
| C-05 | Partly right, partly wrong. "Matching is monotone, so flow FP equals one evaluation on the final buffer" fails for rules with an end anchor (`$`) or an upper-bound length condition (`less-than`), which are not monotone in the growing buffer. A prefix can match and terminate the flow before later bytes would have made it fail. `$`-anchored patterns are used in the repository's own test set (DNS name rule) [V]; whether they are allowed on `unknown-req-*` contexts, and the `less-than` length operator [V-doc, A-11], need checking. For such rules the multiplicity is the number of updates (up to the 4096 nonempty updates budget [V, ARCHITECTURE.md]), not 1. The 2^-45 floor holds only for monotone, unanchored-at-end patterns. |
| C-13 | Honest. 0.5 -> 0.3 is reasonable and, given RulePilot (Virginia Tech thesis) and the Forescout parser-development patents, still slightly generous. |
| C-02 | Honest, and the TOST design is the right shape. The testability problem is acknowledged (prior 0.35). |
| C-01, C-03, C-08, C-12 | Honest. Dropping the AUROC claim and H-T-08 is correct. |
| C-09 | Honest. A Hamsa-style B2 is the fair baseline. |
| C-14 | Accepted, but the MVE then violates it (T3). |

One place the response is more confident than its evidence: prior 0.95 that H-T-10'(i) holds (section 3, T1 lowers it).

## 3. Ways the experiment can pass (or fail) without showing the thing claimed

Severity: **P** passes trivially, **F** fails spuriously, **U** unfalsifiable as written.

**T1 (P, Stage 1, important). H-T-10'(i) ignores inner phases.** `beginShift`, `OpenShift` and `FeedDecrypted` each create an inner inspector and call `SetSignatures` on it [V]. A CONNECT tunnel, STARTTLS or authenticated-plaintext phase whose inner bytes dispatch to `Unknown` therefore reaches the unknown-payload signature path, and a match is merged back into the outer observation (`shiftResult`, `mergeInner`), changing `application` and `reason` of a flow whose *outer* protocol was dispatched. A never-matching set also changes inner buffering. So "dispatched traffic is identical with any set" is false by code reading for any flow with a shift or decrypted phase. Fix: restate (i) as outer-phase-only, list inner-phase effects under (ii), and require the Stage 1 corpus to contain shifted and decrypted cases with unknown inner payload. Lower the prior on (i) from 0.95 to about 0.7 until this is run.

**T2 (P, Stage 1). The End path.** `End()` consults signatures when dispatch never resolved and a prefix is held [V]. Truncated or short known-family flows that end while `Select` still returns `Wait` (several first bytes wait for 4 to 23 bytes) are signature candidates. The corpus must contain truncated prefixes of every `Wait`-capable family; the frozen 7,474 cases may have none [U]. Count them.

**T3 (P, Stage 2, important). Negatives that cannot fail.** A rule in this DSL is consulted only on traffic that reaches the unknown path (section 1 of THEORY_CHALLENGE). Known-family negatives are dispatched and **cannot** produce a false positive by construction. A negative set made mostly of known-family traffic yields 0 false positives for every system, including a rule that matches everything. The only meaningful negatives are traffic that reaches the unknown path: other novel protocols, near-miss structured traffic, encrypted-like and garbage prefixes, and mutated known traffic that dispatch sends to `Unknown`. Also, "n_neg >= 3,000 independent units" is not met by 3,000 flows from a few implementations; units must be independent sources or clusters (A-03). With about 50 independent negative units the Clopper-Pearson upper bound at zero failures is near 6%, not 10^-3. Fix: define n_neg as independent units over unknown-path negatives only, and report the bound at that n.

**T4 (P, Stage 2, important). S_A is defined by the thing B1 extracts.** `expr(p)` requires a >= 7-byte common run, which is exactly what B1 (longest common substring >= 7) finds. Inside S_A, H-T-06' (90% recall, FP bound, size) passes for B1, so it supports nothing about learning. And if `expr` is computed on the same messages used for evaluation, it selects protocols whose run survives the test data (selection leak). A **session-constant trap** (a long run that is constant within a session but differs across sessions) passes `expr` on one session and fails on held-out sessions. Fix: compute `reach` and `expr` on training sources only, measure recall on held-out sources, and report H-T-06' *alongside* B1's result; the supported statement is only "M >= B1", never "M works".

**T5 (P, Stage 0). Coverage is whatever the falsifier builds.** H-COV is a ratio over T, and T is chosen by me. Over my synthetic set the number is fixed by construction and says nothing about the protocol space. Gate G0 (stop below 10%) is also meaningless at small |T|: with 12 protocols, 10% is 1.2 protocols. Fix: G0 may use only *real* protocols sampled from an externally defined frame (a pre-stated list, sampling rule and seed, published as a hash before the sample is drawn), with |T| >= 30 or an exact binomial interval reported and the gate applied to its upper limit. Weight by prevalence only if a prevalence source exists; otherwise report unweighted.

**T6 (P, Stage 2). Absence of a difference counted as equivalence.** H-B1 passes if the difference is < 5 pp, and the decision rule infers "MDL adds nothing" when H-B1 and H-T-02' "both hold". With few independent units, H-T-02' cannot be shown, but H-B1's point-estimate condition is satisfied by noise. Fix: H-B1 passes only if the **upper confidence limit** of (M - best baseline) is < 5 pp; otherwise the outcome is **inconclusive**, and the decision rule treats inconclusive as inconclusive.

**T7 (U). H-T-11b with zero empirical false positives.** The ratio (certified uniform-null FP / empirical FP) is undefined or infinite when empirical FP is 0, which T3 makes the common case. Fix: compare the certified value with the empirical **upper confidence limit** on unknown-path negatives.

**T8 (F). H-T-11' "all within 3 sigma" over 500 patterns.** Even if the DP is exact, the chance that all 500 comparisons stay within 3 sigma is about e^-1.35, roughly 26%, so the test fails spuriously about three runs in four. Fix: compare exactly on enumerable small cases, and use a Bonferroni-corrected bound (or a chi-squared test over all patterns) on the sampled ones.

**T9 (P). Baselines that are too weak or missing.** Add: (a) a *human-written rule baseline* (a person given the same samples, with a time limit), because the commercial question is whether the loop beats a person writing a 7-byte-literal rule; (b) a *memorization baseline* (exact match on observed prefixes) to detect leakage between train and held-out sources; (c) B2 must include the regex tail and conjunction forms the DSL allows, not only a literal.

**T10 (P/U). Stage 1 equality tolerance and the parity harness.** (i)-(ii) are only informative if the harness compares per-event streams and metrics with a set installed. Before any run, record exactly what it compares. Treat "0 differences" from a harness that only compares final status as **non-evidence**.

Also: the theorist's S_A covers TCP and a UDP path I have not verified; the response's UDP description (candidate fails with `unknown` and no hint) is [V-doc] from their reading and needs a code check by the engineer.

## 4. Changes required, by stage

**Stage 0 (approved; run with these changes)**
- Pre-register the real-protocol sampling frame, rule and seed as a hash before sampling (T5).
- Compute `expr` from training sources only, and also report the number of *distinct sessions* that share the run (T4).
- Report per-stratum counts with exact binomial intervals; no gate decision on synthetic protocols.

**Stage 1 (approved; run with these changes)**
- Add shifted and decrypted cases with unknown inner payload, and truncated `Wait`-prefix flows (T1, T2).
- Restate (i) as outer-phase-only and move inner-phase effects into (ii).
- State what the parity harness compares; compare per-event and final separately (T10).
- Add rules with an end anchor and with `less-than` length to S2, because they break the monotone-match assumption.

**Stage 2 (not approved; conditions before approving)**
- Negatives restricted to unknown-path traffic, counted in independent units (T3).
- `expr` on training sources only; report next to B1 (T4).
- H-B1 and H-T-02' decided by confidence limits; inconclusive is its own result (T6).
- H-T-11' and H-T-11b repaired (T7, T8).
- Baselines extended (T9).
- A second private commitment for any further held-out material.

## 5. Are the narrowed hypotheses falsifiable?

| Hypothesis | Falsifiable as written? | Why |
|---|---|---|
| H-COV | Not yet | Depends on a T that is not pre-registered (T5) |
| H-T-10'(i) | Yes, but with a hole | Inner phases (T1) |
| H-T-10'(ii) | Weak | "Exactly this list" omits inner-phase effects |
| H-T-06' | Not as a claim about learning | Passes for B1 (T4) |
| H-T-02' | Yes | TOST with a power rule; likely inconclusive at available n_eff, which is stated |
| H-B1 | Not yet | Point-estimate pass (T6) |
| H-T-11' | Yes, miscalibrated | T8 |
| H-T-11b | Not at 0 empirical FP | T7 |
| H-T-09' | Yes | Optional tier; fair B2 |

## 6. My forecasts (recorded now, before any run)

| Quantity | Theorist prior | Mine |
|---|---|---|
| H-T-10'(i) as worded holds | 0.95 | about 0.7 (T1) |
| H-T-10'(ii) differences under a never-matching set | 0.85 | about 0.9 |
| Real-protocol coverage >= 30% | 0.3 | about 0.2 |
| Real-protocol coverage < 10% (G0 stops the line) | not stated | about 0.3 |
| M beats both B1/B2 and B5 by >= 5 pp in S_A | not stated; expected no | about 0.1 |
| H-T-13 contribution stands | 0.3 | about 0.2 |

## 7. What this review did not do

No experiment was run. UDP routing and `pattern.go` anchoring were not read. THEORY.md, MATHEMATICAL_FORMULATION.md and THEORETICAL_LIMITATIONS.md remain unread. RulePilot and the Forescout patent claims remain unread. The held-out set (see `HELDOUT_COMMITMENT.md`) has not been used by anyone.
