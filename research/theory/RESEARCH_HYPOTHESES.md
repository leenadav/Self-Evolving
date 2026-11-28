# RESEARCH HYPOTHESES (Sonnet 1, Phase A)

> **Phase B amendment.** Parts of this file were challenged and conceded; see `RESPONSE_TO_CHALLENGE.md` and `../HYPOTHESIS_REGISTRY.md` for the current statements (notably H-T-10, H-T-06, H-T-05, H-T-11, H-T-02, H-T-01, H-T-03, H-T-08, H-T-12, H-T-13, A-11 and MATH Lemma 3 for TCP). Text below is the Phase A record and is **not** edited.


Each hypothesis has an ID `H-T-nn`, explicit assumptions (`A-nn`, ASSUMPTIONS.md), measurable predictions with
thresholds fixed **before** any experiment, a *refutation condition*, and a prior probability that the prediction
holds (my honest forecast, recorded so later results can be scored against it). "Expected null" marks hypotheses
where the theory predicts *no* advantage; confirming those is as valuable as confirming a gain.

Baselines referred to below (all must be implemented by the engineer, held-out sets by the falsifier):

- **B0** do nothing (traffic stays `unknown`);
- **B1** longest common prefix / constant-byte signature (Autograph/Earlybird style);
- **B2** token-subsequence / conjunction signature (Polygraph style);
- **B3** one-class anomaly detector over byte n-grams (PAYL/McPAD style);
- **B4** alignment + field typing without MDL (Netzob/NetPlier-style template, fixed thresholds);
- **B5** same template class as MDL but model selected by held-out cross-validation / BIC;
- **B6** LLM-proposed signature from the same samples (modern baseline; reproducibility caveats).

Common metrics: held-out recall on the target protocol (by independent source), certified FP upper bound (MATH
§5), flow-level FP on the independent negative set, rule size (bits, RE2 instructions), compile + match cost,
training samples to reach 90 % held-out recall (`n90`), engine parity delta (must be 0).

---

## H-T-01 Residual structure is detectable  *(core gap-detection claim)*
**Statement.** For a residual set containing a protocol with cleartext first-message structure carrying ≥ b₀ bits of
invariant/typed structure, the compression gain G(M̂; D) (MATH §4.2) rises *linearly* in the number of independent
sources n_eff (slope ≈ per-message bits saved), whereas for uniform-noise residual it stays ≤ 20 bits with
probability ≥ 1−10⁻⁶.
**Assumptions.** A-01, A-02, A-03, A-04, A-06, A-09.
**Predictions.** (a) On residual consisting of one synthetic structured protocol (≥ 16 bits of structure) + noise,
G exceeds 20 bits by n_eff ≤ 5 sources. (b) On pure uniform noise (≥ 10⁶ trials) the fraction with G ≥ 20 bits is
≤ 10⁻⁶·(1+tolerance 3σ). (c) G(n) fits a straight line for structure (R² ≥ 0.9) and grows ≤ O(log n) for noise-
with-nuisance-structure.
**Refutation.** (b) fails (false-alarm rate above bound ⇒ implementation or code error), or (a) needs far more
sources than structure bits imply.
**Prior.** 0.85 for (a)/(b) on synthetic; 0.5 that it transfers to non-synthetic captures (A-12).

## H-T-02 MDL model selection vs simpler alternatives  *(Expected null at moderate n)*
**Statement.** Under the same template class, MDL-selected models do **not** differ materially in held-out recall at
matched certified FP from B5 (CV/BIC) when n_eff ≥ 100, and beat B1/B2 only when the protocol has ≥ 2 message
types or variable-length fields; MDL's advantage, if any, appears at n_eff < 30.
**Assumptions.** A-03, A-04, A-05, A-12.
**Predictions.** (a) |recall(MDL) − recall(B5)| ≤ 2 pp at n_eff ≥ 100, paired bootstrap 95 % CI contains 0.
(b) recall(MDL) − recall(B1) ≥ 10 pp for multi-type protocols, ≤ 2 pp for single-constant-prefix protocols.
(c) at n_eff ≤ 30, MDL's rank over B5 depends on the code (A-05): the sign flips under at least one alternative
code in ≥ 20 % of replicate datasets. (d) Occam bound (MATH §8) holds on held-out miss rate in ≥ 95 % of replicates
when training is clean and iid by source; it is loose by ≥ 3× typically.
**Refutation.** MDL beats B5 by ≥ 5 pp at n_eff ≥ 100 with CI excluding 0 *and* robust across ≥ 2 codes: then MDL has a
genuine edge here (surprising; would warrant the "MDL necessary" claim).
**Prior.** 0.7 that (a) holds. This is where the theory is most doubtful of itself.

## H-T-03 Calibrated open-set gap alarms
**Statement.** A gap alarm at threshold k bits fires on *held-out known-family traffic fed to a model trained without
that family's rules* at a rate ≤ 2^{−k} under the uniform null, and in practice a calibrated multiple of it for
real-but-structured known traffic; the alarm discriminates a held-out *new* family from known traffic with AUROC
≥ 0.9 at k = 20 on cleartext protocols.
**Assumptions.** A-02, A-06, A-12.
**Predictions.** (a) uniform-null false-alarm ≤ 2^{−k} for k ∈ {10, 15, 20}. (b) on known-family traffic treated as
residual (leave-one-family-out), alarms are *correct* (it is structure) — and therefore the test **cannot** separate
"new" from "known but not routed": mismatch rate ≥ 50 % unless known-family models are included in the null
(MATH §4.3). Predicts the necessity of Type-I/Type-II separation.
**Refutation.** (a) violated.
**Prior.** 0.9 for (a); 0.75 for (b)'s pessimistic prediction.

## H-T-04 Sample complexity of template induction
**Statement.** Held-out recall of a synthesized `SET`/`CONST`-based detector is bounded by the Good–Turing missing
mass of its enumerated fields: recall ≤ 1 − E[N₁]/(n+1) per field, and `CONST` claims need n_eff ≥ ln(1/δ)/ε (Lemma 5).
**Assumptions.** A-03, A-04.
**Predictions.** (a) Measured held-out miss rate per enumerated field is within ±30 % of the N₁/n estimate. (b) for
fields with ε-variable values (ε ∈ {0.01, 0.05}) the false-"constant" rate at n samples is ≤ (1−ε)ⁿ (± sampling error).
(c) `n90` grows ≥ linearly in log of the enumerated-value count v (coupon-collector v ln v scaling for uniform
enumerations).
**Refutation.** Miss rate exceeds the Good–Turing estimate by ≥ 2× systematically ⇒ non-iid structure (A-03).
**Prior.** 0.8.

## H-T-05 Specificity budget and the encrypted limit
**Statement.** (i) For payloads whose post-envelope bytes are pseudorandom (A-07), the compression gain of any
model from those bytes is ≈ 0 and the achievable specificity of a detector is bounded by the *cleartext* structure bits
I(M); flow-level FP follows 1−(1−2^{−I})ᵏ. (ii) A rule below log₂(k/ε) bits **cannot** meet an ε flow-level FP on
encrypted residual of k inspected messages per flow.
**Assumptions.** A-01, A-06, A-07, A-10.
**Predictions.** (a) On AEAD/ciphertext regions, per-byte entropy ≥ 7.99 bits and G ≤ 5 bits over 10⁵ bytes. (b) Observed
flow FP of synthesized rules on random flows matches Lemma 3 within sampling error. (c) The repository's CoAP/OpenVPN
rates (≈12.9 and ≈13.2 bits) reproduce under the exact DP of Lemma 2 within 5 %.
**Refutation.** Payload bytes of a real encrypted protocol show gain > 20 bits (weak cipher: then A-07 fails for that
protocol: still a finding).
**Prior.** 0.95 on synthetic; real protocols vary (low-quality ciphers exist).

## H-T-06 Constrained synthesis with certificates is feasible in the existing DSL
**Statement.** For protocols whose structure is expressible in the signature DSL (A-11), a synthesizer can produce a
rule set meeting (C1)–(C5) with (a) certified UB_FP ≤ ε_FP = 10⁻⁴ per flow, (b) ≤ 2,000 RE2 instructions total, (c)
held-out recall ≥ 90 % at n_eff ≥ 100.
**Assumptions.** A-04, A-10, A-11, A-15.
**Predictions.** (a)–(c) hold for ≥ 70 % of test protocols that have ≥ 24 bits of cleartext structure; ≤ 20 % of those
that have < 16 bits (infeasible region: correct output is "no proposal"). Greedy coverage ≥ 63 % of the exhaustive
optimum on small instances (MATH §4.4).
**Refutation.** Fewer than 40 % of ≥ 24-bit protocols are feasible, or certified FP bound is violated on the falsifier's
independent negative set (certificate unsound).
**Prior.** 0.6.

## H-T-07 First message carries most of the discriminative information  *(simpler-alternative claim)*
**Statement.** For the protocols tested, ≥ 80 % of the total classification information (bits of mutual information
between first-message features and protocol label, versus full-session features) is already present in the first
message of each direction; adding a learned multi-message automaton (MATH §7) improves held-out recall/FP by
< 2 pp.
**Assumptions.** A-01, A-08.
**Predictions.** (a) The information ratio ≥ 0.8 on ≥ 75 % of protocols. (b) State-merging automata learned from ≤ 200
traces over/under-merge in ≥ 30 % of replicate datasets (compared to a ground-truth automaton).
**Refutation.** Protocols exist (≥ 25 %) where the second message is essential to separate them from a known family.
**Prior.** 0.65. If refuted, the initial-message design is a limit of the engine, not of the theory.

## H-T-08 Drift is detectable as a codelength change
**Statement.** A version change that alters one segment of a known family's template (new enumerated value, field
widening) is detectable by CUSUM on L(x | M_f) with detection delay ≈ ln(1/α)/D and false-alarm rate ≤ α, and by
windowed JS divergence with AUROC ≥ 0.9, from the Type-I gap channel (`profile-unsupported`/`malformed`).
**Assumptions.** A-02, A-09.
**Predictions.** (a) Observed delay within 2× of ln(1/α)/D. (b) α-calibration holds on stationary replicate streams. (c)
When the change is a single new enumerated value used in < 1 % of messages, detection delay ≥ 10³ observations (the
theory says rare changes are slow).
**Refutation.** Delay ≥ 5× the formula, or false alarms ≫ α under stationarity (A-03: dependent streams).
**Prior.** 0.7.

## H-T-09 Robustness to contaminated training data
**Statement.** With the escape code (MATH §3), the MDL objective tolerates a contamination fraction η up to η* ≈ 0.1–0.2
before a spurious generalization (dropping a true constant or adding a false class) appears, while "all samples must
agree" signatures (B1/B2) fail at η > 0 (a single contaminated sample removes a true constant). Adversarial injection
that is *consistent* (an attacker repeats the same crafted structure from many apparent sources, A-14) defeats
compression-based selection regardless of η, because it is genuinely compressible structure.
**Assumptions.** A-03, A-14.
**Predictions.** (a) recall of MDL stays ≥ 85 % up to η = 0.1; B1/B2 drop ≥ 30 pp at η = 0.02. (b) A crafted, repeated
benign-lookalike structure from ≥ n_min apparent sources is *accepted* as a rule by the unconstrained learner
(attack succeeds) and is stopped only by the (C1)/(C4) certificates and human gating.
**Refutation.** (b) fails (learner rejects consistent poison): would need an explanation (unexpected robustness).
**Prior.** 0.8 for (a); 0.9 for (b). (b) is a *threat finding*; it feeds Sonnet 2's THREAT_MODEL.

## H-T-10 No-regression by construction
**Statement.** Adding any synthesized rule set that only uses `unknown-req-*` contexts changes the verdict of **zero**
frozen-fixture observations in the repository's parity gates (migration fixtures, committed parity cases), and
changes the verdict of at most the residual.
**Assumptions.** A-11 and the SIGNATURES.md ordering property (MATH §6).
**Predictions.** Parity delta = 0 across all frozen cases for ≥ 10³ randomly generated admissible rule sets (including
rules that match everything in the residual); the only changed verdicts are ⊥→identification for residual inputs.
**Refutation.** Any parity delta. That would be a bug or a documented-ordering violation, not a theory failure.
**Prior.** 0.9. (Cheap, and the single most important safety property.)

## H-T-11 Cheap exact certificates match Monte Carlo
**Statement.** The exact uniform-null acceptance probability (MATH Lemma 2) agrees with Monte-Carlo estimates and with
the engine's recorded measurements, and its use as a *pre-filter* removes ≥ 90 % of candidate rules that would
have failed a later empirical FP test, at < 1 % of the cost.
**Assumptions.** A-06, A-10, A-15.
**Predictions.** (a) |exact − MC| within 3σ over ≥ 500 random patterns. (b) candidate rejection recall ≥ 0.9. (c) Certificate
cost < 1 ms per pattern for ≤ 10³-instruction programs.
**Refutation.** Mismatch beyond 3σ (bug) or pre-filter removes < 50 % of eventual failures.
**Prior.** 0.85. The uniform null is optimistic; this hypothesis is only about the *analytic part* of C1.

## H-T-12 Conformal add-on  *(Expected null)*
**Statement.** Split-conformal p-values on L(x|M_f) provide valid coverage 1−α for exchangeable within-family data but
do **not** improve over raw codelength thresholding in drift or novelty detection AUROC by more than 0.02.
**Assumptions.** A-03, A-09.
**Predictions.** (a) empirical coverage within ±1 pp of 1−α under exchangeability; (b) degrades ≥ 5 pp under version drift;
(c) AUROC gain ≤ 0.02 over thresholding.
**Refutation.** (c) fails with gain ≥ 0.05 (conformal earns its place).
**Prior.** 0.7 that (c) holds. If so, drop conformal from the design ("do not introduce mathematical complexity
without measurable justification").

## H-T-13 Contribution assessment
**Statement.** The research contribution, if any, is **not** any learning component (templates, alignment, MDL,
state merging all exist; see LITERATURE_REVIEW) but the *integration under certified hard constraints in a
parity-gated engine*, with the Type-I/Type-II gap separation driven by structured unknown reasons.
**Assumptions.** A-12, A-13.
**Predictions.** Falsifier's prior-art search finds (a) each component published, (b) at least one system doing
automated rule generation from unknown traffic (e.g. Polygraph/Honeycomb-style), (c) no published system combining
certified uniform-null specificity bounds with a regression-gated deployment loop. Falsifiable by (c).
**Refutation.** A published system doing (c).
**Prior.** 0.5 that (c) stands (low confidence: my search was shallow; patents not searched).
