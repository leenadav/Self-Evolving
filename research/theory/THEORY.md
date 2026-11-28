# THEORY (Sonnet 1, Phase A)

> **Phase B amendment.** Parts of this file were challenged and conceded; see `RESPONSE_TO_CHALLENGE.md` and `../HYPOTHESIS_REGISTRY.md` for the current statements (notably H-T-10, H-T-06, H-T-05, H-T-11, H-T-02, H-T-01, H-T-03, H-T-08, H-T-12, H-T-13, A-11 and MATH Lemma 3 for TCP). Text below is the Phase A record and is **not** edited.


Overview of the strongest defensible version of the hypothesis. Details: MATHEMATICAL_FORMULATION.md (formal),
ASSUMPTIONS.md (`A-nn`), RESEARCH_HYPOTHESES.md (`H-T-nn`), THEORETICAL_LIMITATIONS.md (`L-nn`),
LITERATURE_REVIEW.md. **Bottom line first.**

## 1. Verdict of the theory (before any experiment)

1. **Not defensible as stated:** "an engine reconstructs unknown protocols from passive observation". Impossible in
   general (L-01, L-03, L-04), and the learning methods involved are not new (LITERATURE §3, §4).
2. **Defensible and testable:** a *narrow* loop. Treat the engine's structured unknown reasons as the knowledge
   boundary; learn first-message **templates** from the residual; synthesize **rules in the existing signature
   DSL** under *certified hard constraints*; ship only what is certified specific, resource-bounded and
   regression-free, with human gating. The theory's firm results are about **certifying** a detector (exact uniform
   specificity, Clopper–Pearson, union bounds, non-regression by ordering). The theory's results about **learning**
   (MDL advantage, automata, generalization) are conditional and may well be null (H-T-02, H-T-07, H-T-12).
3. **Expected scientific outcome (my prior):** gap detection and certification work on cleartext protocols
   (H-T-01,05,06,10,11 likely hold); MDL gives little over cross-validation (H-T-02); state-machine learning is
   unnecessary for first-message detection (H-T-07); encrypted/low-structure protocols are *infeasible by theorem*,
   not by engineering (H-T-05). A negative or partial result is the likely, and still publishable, outcome.

## 2. The model of the system  (pipeline of the theory)

```
engine E ──► residual R (by reason code) ──► gap test (§4.2 MATH) ──► cluster into message types
   ▲                                                                         │
   │                                                                         ▼
 parity gates ◄── certify (§5 MATH) ◄── constrained synthesis ◄── template induction (MDL-scored)
   (no regression)   specificity, cost, support   (§4.4 MATH, DSL target)   (align + type fields)
                                   │
                                   ▼
                       proposal for human decision (never auto-deployed)
```

- **Stage 0 Residual** uses the closed reason vocabulary: `no-dispatch` = Type-II (novel) gap; `profile-unsupported`/
  `malformed` with a selected family = Type-I (extension/drift) gap. This distinction is the repository-specific
  insight the generic literature lacks: the engine already knows *which* family rejected the message.
- **Stage 1 Gap test:** compression gain over a stated null with false-alarm ≤ 2^{−k} (Lemma 1). Measures "has
  structure", nothing more.
- **Stage 2 Message types:** cluster residual by keyword fields / template similarity (NetPlier-style alignment is
  the practical tool; we do not claim a new algorithm).
- **Stage 3 Template induction:** segment typing from per-position entropy and dependence tests (§11 MATH), accepted
  or rejected by the MDL score including the escape code.
- **Stage 4 Constrained synthesis:** compile templates into DSL rules, select a rule set by budgeted coverage
  under additive certified FP (§4.4).
- **Stage 5 Certification:** exact uniform-null count (Lemma 2), flow multiplicity (Lemma 3), empirical negative
  set with multiplicity correction (Lemma 4), independent-source support (C4), resource caps from the engine's own
  limits (C2), ordering-based non-regression (§6).
- **Stage 6 Gate:** output is a *proposal* with its certificates; Lee/owners decide. No auto-merge; the repository
  itself forbids agents merging.

## 3. What is mathematically necessary (the brief asks to justify each component)

| Component | Verdict | Reason |
|---|---|---|
| Entropy / mutual information | **Necessary (small)** | Types positions, finds length/dependent fields. Elementary estimators suffice. |
| MDL / compression gain | **Necessary for the gap test; unproven for model selection** | Lemma 1 gives a calibrated alarm with any search. For *selecting* among templates a CV/BIC criterion may do equally well (H-T-02). Keep MDL only if it beats B5 under ≥ 2 codes. |
| Constrained program synthesis | **Necessary** | The deliverable *is* a rule under hard constraints; target is the DSL, so synthesis is search over a small finite class. |
| Automata learning (passive) | **Optional / likely unnecessary** | First message may carry ≥ 80 % of info (H-T-07); passive guarantees are weak (L-06). Defer unless H-T-07 fails. |
| Active automata learning | **Excluded** | Needs queries; A-08. |
| Statistical learning theory (Occam/PAC) | **Useful as a sanity bound** | Links L(M) to miss rate; conditions rarely hold (iid, realizable). Report as an upper-bound check, not a guarantee. |
| Bayesian inference | **Equivalent to MDL with an explicit prior** | No separate machinery. |
| Good–Turing / missing mass | **Necessary (small)** | Predicts recall ceiling of enumerations; costs nothing. |
| Formal verification | **Only the thin form** | Exact DFA counting + the engine's RE2 cost caps + parity replay. No theorem prover needed. |
| Computational complexity | **Needed to bound claims** | Hardness results justify heuristics and forbid optimality claims. |
| Open-set recognition | **Reduces to the residual test** | The engine's hard structural rejection is the open-set decision; learned open-set scoring is H-T-12. |
| Conformal prediction | **Optional, probably drop** | Narrow guarantee; expected no gain (H-T-12). |
| JS divergence / change-point | **Needed only for evolution (Type-I)** | Drift detection; CUSUM with delay formula is enough. |
| HMM / probabilistic automata | **Not needed** | Nothing in the first-message setting requires hidden state. |

"Do not introduce complexity without measurable justification": the design is the **minimal** one: entropy +
alignment + a small template class + MDL-as-gap-test + certificates. Everything marked optional enters only if a
named hypothesis is refuted.

## 4. Why the specific hypotheses (how this connects to the brief's research question)

- *"Recognize boundaries of existing knowledge"* → H-T-01, H-T-03 (what a calibrated alarm can and cannot say).
- *"Form hypotheses, infer structures and transitions"* → H-T-02, H-T-04, H-T-07.
- *"Synthesize detection modules / constrained optimization with hard safety limits"* → H-T-05, H-T-06, H-T-11.
- *"Independently validate / without degrading existing capabilities"* → H-T-10 plus certificates; held-out by the falsifier.
- *"Adapt to evolving protocols"* → H-T-08.
- *"Robust to misleading observations"* → H-T-09 (and the threat model).
- *"Is the combination a contribution? Commercial?"* → H-T-13; commercial value is *not* addressed by theory (L-17).

## 5. Predictions summary table (for the CLAIM_EVIDENCE_MATRIX)

| H | One-line prediction | Prior |
|---|---|---|
| T-01 | Gain linear in sources for structure; ≤ 2^{−20} false alarms on noise | 0.85 synth / 0.5 real |
| T-02 | MDL ≈ CV at n_eff ≥ 100 (null); beats B1/B2 only for multi-type | 0.7 |
| T-03 | Alarms calibrated under uniform null; cannot separate new from known-unrouted | 0.9 / 0.75 |
| T-04 | Recall ≤ Good–Turing ceiling; const claims need ln(1/δ)/ε | 0.8 |
| T-05 | Specificity capped by cleartext bits; encrypted payload yields no gain | 0.95 |
| T-06 | ≥ 70 % of ≥ 24-bit protocols feasible with certificates | 0.6 |
| T-07 | First message ≥ 80 % of the information | 0.65 |
| T-08 | Drift detectable with delay ≈ ln(1/α)/D | 0.7 |
| T-09 | MDL tolerates η ≤ 0.1; consistent poison defeats it | 0.8 / 0.9 |
| T-10 | Parity delta = 0 | 0.9 |
| T-11 | Exact certificate = Monte Carlo; filters ≥ 90 % of failures | 0.85 |
| T-12 | Conformal no gain | 0.7 |
| T-13 | Contribution is only the certified integration; unsure it stands | 0.5 |

## 6. What the first experiment should (and should not) try  — advice to Phase B/C, not a plan

- Smallest meaningful experiment: **H-T-10 + H-T-11 + H-T-05 + H-T-06** on 3–5 cleartext synthetic protocols
  with a generator *independent of the template class* (A-12), plus a leave-one-source-out split (A-03). These test
  the claims where theory is strongest and cheapest.
- Include baselines B0–B5 from day one; B6 optional.
- Do **not** claim anything about encrypted protocols except the specificity floor (H-T-05).
- Pre-register thresholds (they are in RESEARCH_HYPOTHESES.md) and the code-sensitivity sweep (A-05).
- Falsifier should own the held-out protocols and the negative set; the engineer must not see them (brief).

## 7. Things that would change this theory

An unexpected MDL win over CV across codes (H-T-02); real captures showing structure in "encrypted" payloads
(A-07); a first-message information ratio < 0.8 (H-T-07); a published system already doing certified synthesis
(H-T-13); a repository change that breaks the unknown-context ordering (MATH §6).
