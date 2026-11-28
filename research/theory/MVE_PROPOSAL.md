# MINIMUM VIABLE EXPERIMENT: proposal for the Phase C decision (Sonnet 1), revision 3

Status: **proposal**, revised after the falsifier's `research/falsification/MVE_REVIEW.md` (round 2 items T1-T10 and the
monotonicity objection to C-05; round 3 §8: N-A..N-F and the parent-unit rule). Revision 1: `02a3dba`; revision 2: `fb9d032`.
Revision 3 also adds §10 (architectural variants A-D, Lee's scope change). Variant predictions are pre-registered by the
commit that adds §10. All thresholds are fixed **before** any run
and may be changed only by a DECISION_LOG entry made before results are seen. Stage 2 stays **blocked** until the
PI/falsifier accept this revision.

## 0. Revision log (what changed and why)

| Review item | Disposition | Where |
|---|---|---|
| T1 inner phases (`SetSignatures` on shift/decrypted inner inspectors) | **Concede, verified** `inspector.go:344, 788, 1080`. (i) restated as outer-phase-only; inner effects moved to (ii); prior 0.95 → 0.7 | §4 |
| T2 `End()` path / truncated `Wait` prefixes | **Accept**: truncation corpus added | §4 |
| T3 negatives that cannot fail; n_neg ≠ flows | **Concede**: unknown-path negatives only, counted in independent units, bounds stated at that n | §5.2 |
| T4 scope defined by what B1 extracts; selection leak | **Concede**: scope fixed from public specifications before sampling; nothing computed on test messages; learning value claimed only against the best baseline | §5.1, §5.4 |
| T5 coverage depends on a falsifier-built T; G0 at small |T| | **Concede**: pre-registered real-protocol sample, \|T\| ≥ 30, gate on the exact upper limit | §3 |
| T6 absence of a difference counted as equivalence | **Concede**: decisions by confidence limits; `inconclusive` is a result | §5.5 |
| T7 ratio with zero empirical FP | **Concede**: H-T-11b replaced | §5.6 |
| T8 3σ over 500 patterns fails ≈ 74 % of runs | **Concede**: exact cross-check + corrected global test | §5.6 |
| T9 weak/missing baselines | **Accept**: human-written rule, memorization, oracle-cluster B1, full-form B2 | §5.3 |
| T10 harness comparison | **Accept**: recorded before any run; final-status-only equality is non-evidence | §4 |
| C-05 monotonicity (`$`, `less-than`, negation) | **Concede**: Lemma 3′ replaces the "one final evaluation" claim | §6 |
| UDP path needs a code check | I read it (`datagram.go:289-291, 430-437`); engineer must re-verify independently | §4 |
| R3 N-A padding with random units | **Concede**: structured units must be ≥ 2/3 of counted units; N3+N4 ≤ 1/3 | §5.2 |
| R3 N-B meaning of the bound | **Concede**: wording "on the test mixture", per class, two bounds (real independent units; synthetic parent-clusters) | §5.2 |
| R3 N-C oracle comparator, biased max | **Concede**: H-B1 against non-oracle baselines, best chosen on selection units; B1o only a ceiling; BH/B-AGENT separate | §5.5 |
| R3 N-D sample size | **Concede, my figure was a 50 %-power number**: n = ((z₀.₉₅+z₀.₈)σ_d/δ)² = 25 (σ_d 0.1), 223 (σ_d 0.3); unit = protocol | §5.5 |
| R3 N-E leakage rule | **Concede**: leakage index and 5 pp margin, S_B only; S_A reports MEM next to B1 | §5.3 |
| R3 N-F refutation by missing data | **Concede**: refutation only on recall/size or an *observed* FP lower limit > 1 % | §5.5 |
| R3 mutated traffic unit | **Adopt**: one unit per parent message (family-level tally as the conservative second number) | §5.2 |
| R3 minor: 1 hit in 30 → 14.9 % | **Concede** (I recomputed 14.86 %) | §3 |
| R3 minor: `2000·2000·2⁻⁵⁶` | **Concede**: a prefix match implies the literal occurs in the final buffer, so the bound is 2000·2⁻⁵⁶ ≈ 2⁻⁴⁵ | §6 |

## 1. What question the experiment answers

> Within the part of the protocol space that the engine's signature landing format can reach and express, can
> passive synthesis from unlabelled first messages produce rules with a stated, honestly-bounded false-positive rate
> on **unknown-path** traffic, that generalise to held-out sources, leave dispatched traffic unchanged, and beat the
> best simple baseline, **and how large is that part?**

Not tested: state machines, encrypted protocols, drift, open-set scoring, conformal prediction, commercial value
(except through the human-rule baseline, §5.3), anything needing an engine change.

## 2. Design principle

Cheapest decisive measurements first; each stage has a stop rule; **an `inconclusive` outcome is reported as
inconclusive and never rounded to a conclusion.**

```
Stage 0  coverage of the landing format (no learning)  →  G0 (decided on an exact upper limit)
Stage 1  safety differential (no learning)             →  G1
Stage 2  synthesis vs baselines (learning)             →  BLOCKED until this revision is accepted
```

## 3. Stage 0: coverage of the landing format (H-COV)

**Definitions.** `reach(p)`: the protocol's first message routes to `Unknown` via `Select` (TCP) or reaches the
unknown datagram path (UDP: no candidate selected, or every candidate failed `unknown` and no hint). `expr_spec(p)`:
the protocol's **public specification** defines a constant byte sequence of ≥ 7 contiguous bytes in the first message of
at least one message type (or the protocol is separable by payload length alone). `expr_spec` is read off the spec
by the falsifier; **no message is consulted**.

**Sample (T5).** T is a random sample of **real** protocols from an externally defined frame (a public protocol list
named in advance, minus the engine's families). The frame, the sampling rule and the random seed are committed as a
hash **before** drawing. |T| ≥ 30. Protocols for which no server/client can be run on loopback are recorded as
*unobtainable* and **reported**, not silently dropped; the obtainable fraction is stated, so the selection effect is
visible. Coverage is **unweighted** unless a prevalence source is committed in advance.
Synthetic protocols (the falsifier's private set) may test the *mechanism* (strata sanity) and are reported
separately; they carry **no** gate.

**Measurement.** Feed each target's first messages through an unmodified engine build in a scratch harness; record
the dispatch outcome. `reach` is measured; `expr_spec` is read from the spec; an *empirical* `expr` (longest common
literal run) is computed **on training sources only** and reported next to `expr_spec`, with the number of distinct
sessions sharing the run (session-constant trap).

**Report.** Per-stratum counts (TCP direct-Unknown / text-route / ambiguous / named-family / UDP unknown path) ×
(`expr_spec`), each with an exact Clopper-Pearson interval.

**Gate G0 (decided on the interval, not the point estimate).**
- *Stop* the signature-landing line if the **upper 95 % limit** of coverage = |reach ∧ expr_spec|/|T| is < 10 %.
  (With |T| = 30: 0 hits gives upper limit 9.5 % → stop; 1 hit gives 14.9 % → not stop.)
- *Proceed* if the point estimate ≥ 10 % and |T| ≥ 30.
- Otherwise *inconclusive*: enlarge T once (to ≤ 60, same frame, same pre-committed rule) and re-evaluate; if still
  inconclusive, the decision goes to Lee with the interval stated.
**Priors (accepting the falsifier's lower numbers):** coverage ≥ 30 %: **0.2**; coverage upper limit < 10 % (stop): **0.3**.

## 4. Stage 1: safety differential (H-T-10′, revised)

**H-T-10′.**
(i) **Outer-phase equivalence.** For every flow whose outer protocol dispatches and that contains **no shift,
STARTTLS-style, CONNECT-tunnel or decrypted inner phase**, the final verdict **and** the complete event stream are
identical with and without any signature set.
(ii) **Enumerated effects.** The *only* differences, anywhere, are: (a) unknown-path buffering to `signature_bytes`
instead of finishing at 0/512 bytes; `BytesInspected`/intermediate events; (b) `budget_exhausted` from the signature
work limit; (c) terminal `signature_match` (first match wins); (d) **inner-phase effects**: `beginShift`, `OpenShift`
and `FeedDecrypted` create inner inspectors with `SetSignatures` (`inspector.go:344, 788, 1080`), so an inner payload
dispatching to `Unknown` is buffered and may match, and a match is merged into the outer observation (`mergeInner`),
changing `application`/`reason` of a flow whose outer protocol dispatched; (e) the `End()` path: a flow that ends
while `Select` still returns `Wait` with a held prefix consults signatures (`inspector.go:905-910`).
**Priors:** (i) holds as restated: **0.7** (falsifier's number; I lowered from 0.95). Under a never-matching set,
(ii)(a) differences occur on unknown prefixes at default config: 0.9.

**Corpus (additions per T1, T2).** The frozen cases (7 474 in the engineer's baseline: 5 297 stream, 1 122 datagram,
1 055 session) plus the engineer's 1 828 clean positives, **plus**: (1) shifted/CONNECT/STARTTLS/decrypted cases whose
inner payload dispatches to `Unknown`; (2) every `Wait`-capable family truncated at every prefix length 1..23 (the
frozen cases may contain none; count them); (3) the falsifier's unknown-path negatives.

**Sets.** S0 empty; S1 never-matching, wants `unknown-tcp` and `unknown-udp`; S2 maximal-cost admissible; S3 any
synthesized set (re-run once it exists); S4 **non-monotone rules**: `$`-anchored patterns (allowed by the compiler,
`pattern.go:448-449`), `less-than` and `equal-to` on payload length, negated conditions with ≥ 1 non-negated condition.

**Harness record (T10), written before any run.** Exactly what the Go parity/replay harness compares with a set
installed (per-event stream, metrics incl. `BytesInspected`, final status). **If it compares final status only,
"0 differences" is non-evidence** and the experiment must add its own per-event comparison; both counts are reported
separately.

**Gate G1.** Any difference on outer-phase dispatched flows (i) → defect to the engine lane; Stage 2 waits. Inner-
phase effects and (ii)(a)-(c),(e) are accepted if documented and bounded; if S2 produces `budget_exhausted` on ≥ 1 %
of unknown flows at default config, a cost cap in (C2) is required before any synthesized set is proposed. CPU/alloc
numbers come from the engineer against the baseline bench (local-CPU only).

## 5. Stage 2: synthesis versus baselines (blocked pending acceptance)

### 5.1 Scope (T4): fixed from specifications, never from test messages
Two strata, both assigned **by the falsifier from public specifications, hashed before data is collected**:
- **S_A (single-run):** reachable, and one ≥ 7-byte constant run is common to every first-message type. B1 is
  expected to succeed here, by construction. Results in S_A are a **deployability** statement about *every* system
  and give **no credit to learning**.
- **S_B (multi-type / non-global-run):** reachable, ≥ 2 first-message types and no single run shared by all, but each
  type has a ≥ 7-byte run (expressible as a rule *set*, one rule per type), plus **session-constant traps**
  (long runs constant within a session, different across sessions). B1-global is expected to fail here; **this is
  where learning could add value** and where H-B1 is decided.
Nothing is computed on held-out messages to assign a protocol to a stratum. An empirical `expr` computed on training
sources is reported but never used to select protocols.

### 5.2 Negatives (T3, N-A, N-B): unknown-path only, independent units, honest wording
- Only traffic that **reaches the unknown path** can false-positive (in variants with shadow evaluation, §10, known-family
  units are a *separate* negative set with its own bound). In the original architecture known-family dispatched traffic is
  excluded from FP counting (it cannot fail; it belongs to Stage 1).
- Classes: **N1** first messages of *other* novel protocols (real, leave-one-protocol-out cross negatives); **N2** near-miss
  structured traffic (mutated or truncated known-family messages that dispatch to `Unknown`); **N3** high-entropy prefixes
  (random bytes, ciphertext behind an envelope that dispatches `Unknown`); **N4** scanner/garbage prefixes (synthetic only).
- **Unit.** Independent source/cluster, not flow (A-03). For N2 the unit is the **parent message** (all mutations and
  truncations of one parent are one unit); the family-level tally is reported as the conservative second number.
- **Composition (N-A).** Units counted toward any verdict threshold must be **≥ 2/3 structured (N1 + N2)**; N3 + N4 may
  supply at most 1/3 of the counted total. Excess random/garbage units are run and reported but not counted.
- **Two bounds, always (N-B).** (i) on **independent real units** (N1 real protocols and real independent sources);
  (ii) on **synthetic parent-clusters** (N2 parents and synthetic protocols). A strong claim is never made from (ii)
  alone. Both are one-sided Clopper-Pearson, δ = 0.05, per class and pooled, and every verdict states **"on the test
  mixture"**: a designed mixture is not a draw from deployment traffic.
- **Ladder (zero failures).** n = 59 units → ≤ 4.95 % ("supported at 5 %"); n = 299 → ≤ 1 % ("supported at 1 %");
  one failure at n = 300 already gives 1.57 %. **Expected (stated up front): independent real units will number roughly
  10-25 (bound ≈ 12-26 %), so the FP criterion is expected to end `inconclusive`, with the additional independent units
  required stated.** A 1 % bound on deployment traffic needs real unknown-path traffic that the repository's
  no-external-capture rule forbids collecting here; say so to the PI.
- Selection and confirmation use disjoint units (A-15).

### 5.3 Systems compared (T9)
| ID | System | Note |
|---|---|---|
| B0 | do nothing | |
| B1g | longest common substring ≥ 7 bytes, anchored/unanchored, global | Autograph-style |
| B1o | B1 applied **per oracle cluster** (true message types given) | upper bound for the B1 family; fair in S_B |
| B2 | Hamsa-style noise-tolerant token conjunction **including regex tail and alternation forms the DSL allows** | |
| B5 | template class, model by cross-validation/BIC | |
| M | template class, two-part MDL with escape code | the hypothesis |
| BM | **memorization**: MEM-k (k ∈ {8,16,32,full}, outside the DSL, diagnostic) and MEM-DSL (literal-prefix rules within the DSL caps) | leakage detector and floor |
| BH | **human-written rule**: a person given the same samples and a fixed time limit writes the rule | answers the commercial question; **if no human is available it is reported "not run" and the commercial question stays open; never substituted** |
| B6 | LLM-proposed rule, same samples | optional; reproducibility caveats |

**Leakage rule (N-E; aligned with `STAGE2_BASELINES.md`).** Leakage index LI = fraction of held-out first messages whose
first 16 bytes occur in the training pool, reported beside every recall. **In S_B only:** a protocol is `leaky` if
MEM-16 held-out recall ≥ M's recall − 5 pp, or LI ≥ 0.5; leaky protocols are reported but excluded from learning claims.
**In S_A** the correct rule *is* the constant prefix, so BM ≈ M is expected: no exclusion; BM is reported next to B1 as a
floor. BH, if no person is available, is run as **B-AGENT**, labelled "agent-written, not human", never used for the
commercial claim.

### 5.4 Splits and metrics
Leave-one-implementation-out and leave-one-session-out; never random message splits. With every number: n_eff
(distinct sources), n_distinct messages. Metrics per system, protocol, split: held-out recall (by source);
unknown-path FP count and CP upper bound on independent units (§5.2); DSL-expressible fraction; rule size (RE2
instruction estimate, `WorkPerByte`); training samples to 90 % held-out recall; Stage-1 differential on the final set.

### 5.5 Decisions by confidence limits (T6, N-C, N-D, N-F); `inconclusive` is a result
Unit of analysis: **the protocol** (cluster bootstrap over protocols; paired differences on held-out sources inside).
- **Deployability (H-T-06′).** Per system. *Supported* iff, for ≥ 70 % of S_A ∪ S_B protocols, held-out recall ≥ 90 %
  (lower 95 % limit ≥ 80 %), rule ≤ 2 000 RE2 instructions, **and** the FP bound ≤ the ladder level at the achieved
  independent units (§5.2). *Refuted* **only** if (a) < 40 % of protocols meet the recall and size criteria, or (b) the
  **lower** 95 % limit of the observed FP rate on real independent units exceeds 1 % (failures actually observed).
  **Missing data never refutes**: below the unit requirement the verdict is `inconclusive` with the required units stated.
  "Supported at 1 %" requires zero failures at ≥ 299 units.
- **Learning value (H-B1).** Compared with **non-oracle** baselines only: B1g, B1c (B1 with its own clustering), B2, B5.
  The best baseline is **chosen on the selection units and evaluated on the held-out units** (removes max-bias). B1o
  (true message types) is a **ceiling**, reported to separate "clustering" from "rule selection", never part of the
  comparator; BH/B-AGENT are reported separately on their own protocols. M must discover message types. *Learning value
  shown* iff the lower 95 % limit of Δ ≥ 0 and point Δ ≥ 5 pp in S_B, robust across ≥ 2 codes; *no learning value shown*
  iff the upper 95 % limit < 5 pp; otherwise **inconclusive**.
- **Sample size (corrected).** n = ((z₁₋α + z₁₋β)·σ_d/δ)². With α = 0.05 one-sided, power 0.8: for "upper limit < 5 pp when
  the true Δ = 0": **n = 25 protocols at σ_d = 0.1, n = 223 at σ_d = 0.3**. TOST ±2 pp, power 0.8: n ≈ 214 at σ_d = 0.1.
  (Revision 2's "≈ 11" was a 50 %-power figure.) The units are **protocols**, probably < 30, so **expect `inconclusive`
  for H-B1** unless protocol-level differences are consistent; pilot σ_d first. My forecast that H-B1 is decided: 0.35 (the falsifier's).
- **Equivalence (H-T-02′).** TOST at ±2 pp; below the required protocols, report the difference with its interval and make
  **no equivalence claim**.
**Decision rule after Stage 2 (Phase D, PI/Lee).** Only a *decided* outcome moves the project: learning value shown; no
learning value shown (the next question is a richer landing format); or "need N more independent units/protocols", with
N computed. Priors: learning value shown 0.1; FP "supported at 1 %" 0.05; "supported at 5 %" on real units 0.2.

### 5.6 Certificate checks (T7, T8), repaired
- **H-T-11′ (code check).** (a) *Exact* agreement, 0 mismatches, between the DP and a second, independent exact
  computation (brute-force enumeration over a small alphabet/length grid, and the autocorrelation/KMP-DP formula for
  literal occurrence in n random bytes), relative tolerance 10⁻¹². (b) For relaxed test patterns where
  p ∈ [10⁻⁴, 10⁻¹] (the compiler's 7-byte rule bypassed; the real patterns have p ≤ 2⁻³⁰ and Monte Carlo cannot reach
  them), a **global** χ² test over the m sampled patterns (Σz² ~ χ²_m) at α = 0.01, plus Bonferroni |z| < 4.
  Prior 0.85. (Per-pattern "3σ for all 500" would fail by chance ~74 % of runs.)
- **H-T-11b′ (informativeness, replaces the ratio).** Among rules whose certified uniform-null FP ≤ 10⁻⁹, count those
  with **≥ 1 empirical false positive** on unknown-path negatives (N2 especially). Hypothesis: ≥ 10 % of B1g rules do
  (e.g. 7-byte zero/padding runs that are common in structured binary data, absent under the uniform null).
  Prior **0.6**. The comparison to an empirical *upper limit* is reported per rule but is not a pass/fail ratio.

## 6. Lemma 3′ (replaces "one final evaluation", per C-05 and T-monotonicity)
Let a rule be a conjunction with ≥ 1 non-negated `pattern-match` on the raw payload. The engine re-evaluates it on the
growing TCP buffer after each update, terminating at the first match.
- **MONO class:** every non-negated condition is a `pattern-match` **without `$`** or an integer condition of the
  form `greater-than`, and no condition is negated. Truth is monotone in the prefix, so the flow-level uniform-null FP
  equals one evaluation on the final buffer.
- **Non-MONO** (any `$`, `less-than`, `equal-to` on length, or negation): a prefix can match and terminate the flow
  before later bytes would have falsified it. The multiplicity is the number of **distinct buffer states**
  ≤ min(#nonempty updates ≤ `MaxUpdates` = 4096, `signature_bytes` = 2000), so FP ≤ min(1, N_states · p_eval).
- **Uniform-null floor still holds** for any conjunction containing a non-negated pattern with a ≥ 7-byte literal run:
  a match implies that literal occurs in some prefix, hence in the final buffer, so FP ≤ 2000 · 2⁻⁵⁶ ≈ 2⁻⁴⁵ even for
  `$`-anchored forms (round 3 corrected my looser 2⁻³⁴; the non-monotone rules lose nothing on this floor). Rules whose only non-negated condition is a length condition
  have no literal floor and fall outside the claim.
- **UDP:** one evaluation per datagram; flows with k inspected datagrams see 1 − (1−p)^k (repository measurement).
This only matters for the uniform-null part (H-T-05); it does not change that the empirical negative set binds.

## 7. What the experiment cannot show (before running)
- Anything about protocols outside the reachable ∩ expressible region, encrypted payloads, multi-message state.
- A false-positive bound better than ln(1/δ)/n_units (§5.2). The loopback test bed may supply few units; then claims
  are `inconclusive` rather than weakened.
- Transfer to real traffic: sources are loopback implementations.
- Human-rule value if no human runs BH.
- Production latency/throughput (local CPU only).

## 8. Roles (lane independence kept)
- **Falsifier:** the real-protocol frame/hash, spec-derived strata, negatives (units), held-out manifest hash;
  does not modify engineer code or criteria; sees results after the engineer freezes them.
- **Engineer:** Stage 0 harness, Stage 1 differential (per-event and final reported separately), Stage 2 synthesizer
  and B0-BM baselines in a scratch workspace; never edits `leenadav/protocol-detector`; independently re-verifies
  the UDP path and the three inner-phase `SetSignatures` sites.
- **Theorist:** pre-registration (this file), analysis formulas, review against priors. No implementation.
- **PI/Lee decisions:** (1) loopback test bed as the independent corpus; (2) landing format = signature JSON only
  vs an engine-lane extension; (3) whether a G0 stop is an acceptable end; (4) whether a human is available for BH.

## 9. Order and recommendation
Stage 1 can start now (fixtures + synthetic sets, no T needed). Stage 0 is bottlenecked by the pre-registered
real-protocol sample. Stage 2 waits for both gates and for acceptance of this revision.
**Recommendation:** run Stages 0 and 1 as revised; decide Stage 2 from their results.

## 10. Architectural variants A-D (Lee's scope change, 2026-11-28): pre-registered predictions

**Authority and limits.** Lee authorised an isolated local research clone of `leenadav/protocol-detector`, pinned to an
exact SHA, modified for experiments; the original repository is never modified, pushed to or merged into. The stopping
threshold G0 stays valid **for variant A only** and does not terminate the wider programme. Experimental detector outputs
stay in a **separate channel** from authoritative verdicts until independently validated. The falsifier evaluates **each
variant** on held-out data. Synthesis (Stage 2) remains blocked by its own gates. Theory: `LIMITATION_CLASSIFICATION.md`
(which limits are fundamental) and `BOUNDED_MATCHING_THEORY.md` (mechanisms, certificates, cost bounds).

**Amendments before any variant run:** D-009 (V11, V12, V19) and D-010 (priors of V1, V3, V4, V5, V6 rebased on held-out coverage, table in `VARIANT_DESIGN_REVIEW_R2.md` §5; the V1 row above carries its new threshold, the others their new priors there).

**Status of this section.** No variant has been measured. These predictions are fixed by the commit that adds this
section; any later change needs a DECISION_LOG entry made before results are seen. The engineer records the pinned SHA
and the tree hash of the clone in the DECISION_LOG before the first variant run.

### 10.1 Variants
| Variant | Definition (all in the isolated clone, pinned SHA; experimental channel only) |
|---|---|
| **A** | Unmodified engine. Baseline for everything. Its coverage/safety numbers are Stage 0 and Stage 1. |
| **B** | **Eligibility expansion**, existing DSL and 7-literal rule unchanged. Levels: **E1** + flows whose selected parser failed (malformed / unsupported / ambiguous / budget); **E2** + text-route flows; **E3** shadow evaluation on **all** flows. **TCP and UDP are separate** (B-TCP, B-UDP; UDP E1 = + candidate failed `malformed`/`budget`). |
| **C** | **Alternative matching at current eligibility (E0)**: C1 multi-anchor, C2 typed fixed-offset atoms (`SET/INT/LEN/MASK/CLS/LIT`), C3 = C1 + C2 under the robust-null bit-budget I_robust ≥ I_min with tri-state evaluation and ambiguity abstention, stable single evaluation, retained P bytes. C4 (bounded walker) optional. |
| **D** | **B(E3) + C3**: shadow evaluation of bit-budget rules on all flows, with an indexed prefilter; C4 optional. |

Invariants of every variant (Lee: replace, do not remove): bounded CPU (work budget; exhaustion → **abstain**), bounded
memory (P bytes/flow, rule-set caps), collision handling (prefilter hit → exact verification; keyed or exact structures),
reliable abstention (U never promoted to T; ambiguity between classes → abstain with candidates), authoritative isolation.

### 10.2 Architecture first, learning second: oracle rules
To separate architecture from learning, variants are measured with **oracle rules**: the falsifier writes, per target
protocol, a **structural description** of the first message from the public spec (constants, ranges, enumerations,
length-consistency, offsets). A deterministic **compiler per mechanism** (written and frozen by the engineer, hashed
before data) turns the description into that variant's rule or reports `inexpressible`. The falsifier independently
derives the expected expressibility to catch compiler bugs. Held-out messages come from the loopback test bed and the
negatives from §5.2. No learning is involved; Stage 2 gates are untouched. Learned rules are evaluated in Stage 2 only,
in whichever variants pass the variant gates (§10.5).

### 10.3 Measurements per variant
Cov_X (reachable ∧ expressible ∧ I_robust ≥ I_min ∧ held-out recall ≥ 90 % with lower limit ≥ 80 %), reported
unweighted over the obtainable real sample T (|T| ≥ 30, TCP and UDP separately), with exact intervals. Recall by held-out
source. FP: unknown-path negatives (§5.2, two bounds), **and for shadow variants known-family units as a second set**.
Conflict rate (experimental identifies a different class than the authoritative verdict), ambiguity and abstention
rates (insufficient-bytes / budget / ambiguity), bit efficiency η = I_rule/b_spec, CPU ns/flow on the dispatched and
unknown paths at R ∈ {10, 100, 1000}, allocations/flow, retained bytes/flow (mean and peak), bytes-to-decision and
time-to-decision, **segmentation sensitivity** (1-byte feeding vs whole), **authoritative isolation** (byte-identical
authoritative event streams; count of differences), Stage 1 differential. Cost claims: paired, interleaved runs, ≥ 5
repeats, medians; the baseline shows noise up to ±60 % (http_small 2.6-4.2 µs), so a cost difference is claimed only if
the ratio's 95 % interval excludes 1 **and** the median ratio is ≥ 1.2 or ≤ 0.8. Local CPU only (AGENTS.md).

### 10.4 Pre-registered predictions
Notation: Δ_X = Cov_X − Cov_A, in percentage points of the obtainable sample T. The basis for the coverage numbers is
weak (no measurement exists); they are priors with the stated confidence, and the `Refuted if` column is what ends them.

| ID | Prediction | Prior | Refuted if |
|---|---|---|---|
| V1 | **Reach (B-TCP).** *(rebased D-010: 0.6 → 0.5, +10 → +5 pp)* Δ_B(E3) ≥ +5 pp, mostly text-first protocols with a ≥ 7-byte literal; E1 alone adds ≤ +5 pp (failed parsers carry little *novel* traffic) | 0.6 / 0.6 | Δ_B(E3) < +5 pp with upper limit < 10 pp |
| V2 | **Reach (B-UDP).** Δ_B-UDP ≤ +5 pp (the UDP path already reaches signatures after `unknown` failures) | 0.6 | Δ_B-UDP ≥ +10 pp |
| V3 | **Matching (C).** Δ_C ≥ +10 pp (typed-header binary protocols without a 7-byte run); C2 accounts for ≥ 70 % of Δ_C, C1 alone ≤ 30 % | 0.6 / 0.6 | Δ_C < +5 pp |
| V4 | **Combined (D).** Δ_D ≥ max(Δ_B, Δ_C) + 5 pp; interaction term Δ_D − Δ_B − Δ_C ≥ 0 | 0.7 / 0.6 | Δ_D ≤ max(Δ_B, Δ_C) |
| V5 | **Loss attribution.** (Cov_D − Cov_A)/(Cov_fund − Cov_A) ≥ 0.6, i.e. most of the measured loss is implementation, not fundamental | 0.5 | ratio < 0.3 (the limits are mostly fundamental *for this T*) |
| V6 | **Fundamental ceiling.** Cov_fund (b_spec ≥ I_min) ≥ 0.5 and Cov_D ≥ 0.8·Cov_fund | 0.65 / 0.55 | Cov_D < 0.5·Cov_fund |
| V7 | **Bits predict collisions (F1 check).** With admissibility *switched off*, rules with I_robust < 20 bits have ≥ 1 empirical FP (known-family or unknown-path units) in ≥ 70 % of cases; rules with I_robust ≥ I_min in ≤ 10 %; AUROC(I_robust → FP present) ≥ 0.8 | 0.7 / 0.7 / 0.6 | AUROC < 0.65 (bits do not predict collisions, the bit-budget theory is wrong) |
| V8 | **Robust null beats uniform null.** Number of rules with a certified-uniform FP ≤ 1e-9 that show an empirical FP drops by ≥ 3× when the robust null is the gate | 0.7 | < 1.5× |
| V9 | **Efficiency.** Among protocols expressible in both A and C3, median η_A ≤ 0.6 and median η_C3 ≥ 0.85 | 0.6 | η_C3 − η_A < 0.1 |
| V10 | **CPU, unknown path.** Per flow, A/C2 cost ratio ≥ 3 with whole-segment feeding and ≥ 20 with 1-byte feeding; segmentation sensitivity (1-byte vs whole) ≤ 1.5× for C2, ≥ 20× for A | 0.65 / 0.8 | ratio < 1.2 |
| V11 | **Memory.** *(amended D-009 before any run: design allows offsets ≤ 63 and windows ≤ 256, so P_max ≈ 320)* Retained bytes per unknown flow = P of the rule set: ≤ 320 (≤ 256 without windows) vs A 2 000 (≥ 6× lower); D adds ≤ P per live dispatched flow | 0.9 / 0.7 | C > 320 B |
| V12 | **Latency.** *(needs `ExpVerdict.decision_offset`, see VARIANT_DESIGN_REVIEW M5)* Bytes-to-decision p50 for flows with an expressible rule: C ≤ P (≤ 320) vs A = buffer-full/End; time-to-decision ≤ A | 0.85 / 0.8 | C worse than A |
| V13 | **Overhead on dispatched flows (D, shadow all).** Naive per-rule evaluation at R = 100 adds ≥ +30 % to the baseline p50 per flow; the **indexed** prefilter adds ≤ +10 % at R = 100 and ≤ +25 % at R = 1 000 | 0.6 / 0.55 / 0.5 | indexed > +25 % at R = 100 |
| V14 | **Authoritative isolation.** Authoritative event streams byte-identical in A vs B, C, D with the experimental channel on, over the whole corpus: 0 differences | 0.95 | any difference (an implementation defect, to the clone's owner) |
| V15 | **Conflicts.** ≤ 0.5 % of known-family units trigger any conflicting admissible rule at R = 100; forced sub-threshold rules ≥ 5× higher | 0.7 / 0.7 | > 2 % |
| V16 | **Abstention.** Ambiguity abstentions ≤ 1 % of matches; budget abstentions ≤ 0.1 % at default caps; insufficient-bytes abstention costs ≤ 2 pp recall | 0.7 / 0.8 / 0.7 | any exceeds twice its bound |
| V17 | **UDP multiplicity.** Measured flow-level FP of UDP rules vs 1 − (1 − p)^k within a factor 2 for k up to 1 000 (random payloads) | 0.8 | factor > 5 |
| V18 | **Stable evaluation.** For fixed-offset atoms the verdict is independent of segmentation (0 differences between 1-byte and whole feeding); for the legacy regex it is not required | 0.95 | any difference for C |
| V19 | **Worst-case cost (added with the engineer's prior).** For the maximal admissible rule set at equal rule count, the C per-message worst-case CPU is ≥ 100× lower than A's measured worst case (Stage 1: ≈ 1.2 s, `budget_exhausted`) | 0.8 | ratio < 10 |

### 10.5 Variant gates
- **G-V1 safety (hard):** V14 must hold; ambiguity/budget abstention must not convert to a match (U ≠ T, tested by
  injection). Failure stops the variant until explained.
- **G-V2 worth carrying to synthesis:** lower 95 % limit of Δ_X > 0 **and** V11/V13/V15/V16 inside their bounds. A variant that
  fails G-V2 is reported, not hidden, and may be modified into a *new labelled variant*.
- **A's G0** (upper limit of Cov_A < 10 %) closes architecture A only. If Cov_D ≈ Cov_A within the interval, the limits are
  **not** artificial for this T and the programme says so.

### 10.6 Falsifier independence and held-out discipline
Each variant's configuration (I_min, ε, R, P, J, caps, compilers) is **frozen and hashed before** the falsifier's
held-out evaluation; the engineer sees no held-out data. **One held-out look per frozen configuration**; any change after
a look creates a new variant label and the held-out reuse count is reported (adaptive reuse degrades evidence). The
falsifier runs the same compiled rules and reports its numbers separately from the engineer's. Disagreements are findings.

### 10.7 Order
Stage 0 and Stage 1 on A (approved) → variant measurements B, C, D with oracle rules (needs the real sample T and the
spec descriptions) → Stage 2 learned rules only for variants passing G-V1/G-V2 and only after the Stage 2 acceptance.
