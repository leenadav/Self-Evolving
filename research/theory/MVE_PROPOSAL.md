# MINIMUM VIABLE EXPERIMENT: proposal for the Phase C decision (Sonnet 1)

Status: **proposal**, not a plan of record. Inputs: RESPONSE_TO_CHALLENGE.md (verified engine facts §1), the falsifier's
THEORY_CHALLENGE.md, the engineer's FEASIBILITY_ASSESSMENT.md. All thresholds below are fixed **before** any run
and may be changed only by a DECISION_LOG entry made before results are seen.

## 1. What question the experiment answers

> Within the part of the protocol space that the engine's signature landing format can actually reach and express,
> does passive synthesis from unlabelled first messages produce rules that (a) meet an empirical false-positive
> bound on independent negatives, (b) generalise to held-out sources, (c) leave dispatched traffic's verdicts
> unchanged, and (d) beat simple baselines, **and how large is that part?**

It deliberately does **not** test: state machines, encrypted protocols, drift, open-set scoring, conformal
prediction, commercial value, or anything needing an engine change.

## 2. Design principle

Run the cheapest, most decisive measurements first and let their outcome gate the expensive ones.
Three stages, each with a stop rule.

```
Stage 0  engine facts (no learning)      →  gate G0: is the landing slice big enough to matter?
Stage 1  safety differential (no learning) →  gate G1: are residual-side effects acceptable?
Stage 2  synthesis vs baselines (learning)  →  report; stop or continue by G2
```

## 3. Stage 0: coverage of the landing format  (H-T-06′, new H-COV)

**H-COV.** Let T be a target set of protocols **not implemented by the engine** (chosen and held by the falsifier;
public binary and text protocols, TCP and UDP). Define `reach(p)` = first message routes to `Unknown` via `Select`
(TCP) or the unknown datagram path (UDP), and `expr(p)` = the protocol's first message has a ≥ 7-byte constant
literal run common to its messages, or is separable by payload length alone. Coverage = |{p ∈ T : reach ∧ expr}| / |T|.
- **Measured by:** feeding each target's first messages (from the falsifier's loopback test bed and private synthetic
  protocols) through an *unmodified* engine build in a scratch harness, recording the dispatch outcome and computing
  the longest common literal run across the target's own messages. No learning involved.
- **Strata reported separately:** TCP direct-Unknown / TCP text-route / TCP ambiguous / TCP named-family / UDP
  unknown-path; × (≥ 7-byte run present or not).
- **Prior:** coverage ≥ 30 % of T: **0.3**. Text-first protocols (57 first bytes) contribute 0 by construction.
- **Gate G0.** If coverage < 10 % of T, **stop the signature-landing line**: report that the landing format cannot
  host a meaningful share of novel protocols, state which engine change (route text/malformed outcomes into
  signatures, or shorter literal run for raw contexts) would be needed, and send that to the engine lane as a
  proposal. That is a complete, publishable negative result. If coverage ≥ 10 %, continue.

Cost: small. Needs T and its traces; no synthesis code.

## 4. Stage 1: safety differential  (H-T-10′)

**H-T-10′.** (i) final verdict **and** the event stream of every dispatched observation are identical with and
without any signature set; (ii) the residual-side differences are exactly: unknown buffering to `signature_bytes`,
`BytesInspected`/intermediate events, `budget_exhausted` from the work limit, terminal `signature_match`.
- **Corpus:** the frozen cases (7 474 compared in the engineer's baseline: 5 297 stream, 1 122 datagram, 1 055
  session), the engineer's 1 828 clean positives, plus the falsifier's negative set.
- **Sets:** S0 empty; S1 never-matching set wanting `unknown-tcp` and `unknown-udp`; S2 maximal admissible cost;
  S3 any synthesized set from Stage 2 (run again once it exists).
- **Compare:** per-event streams and metrics, and final status separately. Both counts reported.
- **Pass:** (i) holds exactly (0 differences, hard). (ii) no difference outside the listed four kinds. Under S1,
  differences in intermediate events/`BytesInspected` for unknown prefixes are *expected* (prior 0.85); a zero
  per-event difference would refute my reading of the code and is reported as such.
- **Also report** CPU/alloc cost of S1/S2 against the engineer's baseline bench numbers (2.6-20 µs/flow p50 on its
  VM), as measured by the engineer, local-CPU only.
- **Gate G1.** Any difference on dispatched traffic → defect to engine lane; stop Stage 2 until explained. Residual-
  side changes are accepted if documented and bounded; if S2 produces `budget_exhausted` on ≥ 1 % of unknown flows
  at the default config, require a cost cap in (C2) before any synthesized set is proposed.

Cost: low; reuses the replay machinery. Unusually valuable: it fixes the meaning of "no regression".

## 5. Stage 2: synthesis versus baselines  (H-T-06′, H-T-02′, H-T-11′/b, H-T-09′ optional)

Runs **only** inside the stratum `S_A` found in Stage 0 (reachable ∩ expressible), only for protocols the falsifier
supplies, and never sees held-out data.

**Task.** Input: an unlabelled pool of first messages from one target protocol plus distractors (known-family
messages, random bytes). Output: a signature document in the engine's DSL (or "no proposal").

**Systems compared (all emit the same DSL, all evaluated by the same harness):**

| ID | System | Note |
|---|---|---|
| B0 | do nothing | recall 0, FP 0 by definition |
| B1 | longest common substring ≥ 7 bytes, anchored and unanchored variants | Autograph-style |
| B2 | Hamsa-style noise-tolerant token conjunction | fair baseline for poisoning (C-09) |
| B5 | template class, model chosen by cross-validation / BIC | same class as MDL, no MDL |
| M  | template class, model chosen by two-part MDL with escape code (MATH §3) | the hypothesis |
| B6 | LLM-proposed rule from the same samples | optional, reproducibility caveats |

**Splits.** Leave-one-implementation-out and leave-one-session-out (A-03). Report n_eff (distinct sources) and
n_distinct messages with every number. Never random message splits (engineer: mutation-seeded fixtures leak).

**Primary metrics, per system, per protocol, per split:**
1. held-out recall (by source);
2. false positives on the negative set (count, n_neg independent units) with the one-sided Clopper-Pearson upper
   bound at δ = 0.05, and the selection/confirmation split (A-15);
3. DSL-expressible fraction of the learned model (model-recall vs DSL-recall);
4. rule size: RE2 instruction estimate and `signatures` work per byte (`WorkPerByte`);
5. training samples to reach 90 % held-out recall (n90);
6. Stage-1 differential (G1) on the final set.

**Hypotheses and pre-registered thresholds.**

| H | Statement | Pass (hypothesis supported) | Refute | Prior |
|---|---|---|---|---|
| H-T-06′ | In `S_A`, M yields ≥ 90 % held-out recall with empirical FP upper bound ≤ the level the negatives support (≤ 10⁻³ at n_neg ≥ 3 000) and rule ≤ 2 000 RE2 instructions, for ≥ 70 % of `S_A` protocols | ≥ 70 % of protocols meet all three | < 40 % meet them | 0.6 |
| H-T-02′ | M and B5 are equivalent within ±2 pp held-out recall at matched empirical FP (TOST α = 0.05, power ≥ 0.8) | both one-sided tests reject, power met | M better by ≥ 5 pp with CI excluding 0 across ≥ 2 codes | 0.35 testable & equivalent |
| H-B1 | M is not better than B1 or B2 by ≥ 5 pp in `S_A` | difference < 5 pp | ≥ 5 pp with CI excluding 0 | 0.6 (the DSL ≈ the Autograph/Polygraph space) |
| H-T-11′ | Exact uniform-null acceptance probability equals Monte Carlo for ≥ 500 random patterns, unanchored, n ∈ [24, 2000] | all within 3σ | any beyond 3σ | 0.85 |
| H-T-11b | The certified uniform-null FP is uninformative: ratio to empirical FP on structured negatives ≥ 10³ for ≥ 80 % of rules | as stated | ratio ≤ 10 for ≥ 50 % | 0.85 |
| H-T-09′ (optional) | With poison fractions 0.5/2/10 % (random) M with escape ≥ B2 − 2 pp; consistent mimicry from ≥ n_min apparent sources is accepted by **all** systems | as stated | any system rejects consistent poison | 0.8 / 0.9 |

**Power rule (H-T-02′).** n ≈ (z_{0.95}+z_{0.9})²·σ_d²/δ², δ = 0.02. For σ_d = 0.1 that is ≈ 214 independent
held-out units; compute from a pilot. If n_eff is lower, report the difference and CI and **make no equivalence claim**.

**Decision rule after Stage 2 (for Phase D, PI/Lee).**
- *Learning adds value in this DSL* only if M beats **both** B1/B2 and B5 by ≥ 5 pp with CI excluding 0, robust across ≥ 2 codes.
- If H-B1 and H-T-02′ both hold (expected), the honest conclusion is: **the signature DSL reduces synthesis to
  known signature generation; MDL/templates add nothing measurable here.** Then the question moves to a
  richer landing format (engine-lane decision), not to more learning research.
- If H-COV < 10 % (G0), none of Stage 2 runs.

## 6. What the experiment cannot show (state before running)

- Anything about protocols outside `S_A` (text-routed, short-magic binary), encrypted payloads, multi-message state.
- Certified FP better than ≈ ln(1/δ)/n_neg. With n_neg = 3 000: ≈ 10⁻³; 10⁻⁴ needs ≈ 3·10⁴ independent negatives which
  loopback cannot supply (C-14); this is reported as *untested*.
- Transfer to real traffic: sources are loopback implementations; n_eff is bounded by implementation count.
- Production latency/throughput; the engine bench numbers are local CPU only (AGENTS.md).

## 7. Roles (keeps the lanes independent)

- **Falsifier (Sonnet 2):** owns T, the traces, the negative set and the held-out manifest hash; does not modify
  engineer code or criteria; receives results only after the engineer freezes them.
- **Engineer (Sonnet 3):** Stage 0 harness (reach/expr), Stage 1 differential, Stage 2 synthesizer and baselines
  B0-B5, in a scratch workspace; never edits `leenadav/protocol-detector`; reports per-stratum numbers.
- **Theorist (me):** pre-registration (this file), analysis plan (TOST/Clopper-Pearson formulas), review of results
  against priors, error analysis. No implementation.
- **PI/Lee decisions needed:** (1) approval of the loopback test bed as the "independent corpus" (engineer's open
  question 1); (2) landing format = signature JSON only (this proposal) vs a richer engine-lane change; (3) whether a
  negative result at G0 is an acceptable stopping point.

## 8. Order and rough size

1. Stage 0 (days not weeks): needs T and traces first, so it is bottlenecked by the falsifier's test bed.
2. Stage 1 (short): can start now with fixtures and synthetic sets (S0-S2), independent of T.
3. Stage 2 (largest): only after G0/G1.

**Recommendation:** approve Stages 0 and 1 now; decide on Stage 2 from their results.
