# MINIMUM VIABLE EXPERIMENT: proposal for the Phase C decision (Sonnet 1), revision 2

Status: **proposal**, revised after the falsifier's `research/falsification/MVE_REVIEW.md` (items T1-T10, and the
monotonicity objection to C-05). Revision 1 is in git history (`02a3dba`). All thresholds are fixed **before** any run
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
  (With |T| = 30: 0 hits gives upper limit 9.5 % → stop; 1 hit gives 15.7 % → not stop.)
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

### 5.2 Negatives (T3): unknown-path only, independent units
- Only traffic that **reaches the unknown path** can false-positive. Known-family dispatched traffic is excluded
  from FP counting (it cannot fail by construction; it belongs to Stage 1).
- Classes: **N1** first messages of *other* novel protocols (leave-one-protocol-out cross negatives); **N2** near-miss
  structured traffic (mutated or truncated known-family messages that dispatch to `Unknown`); **N3** high-entropy
  prefixes (random bytes, ciphertext behind an envelope that dispatches `Unknown`); **N4** scanner/garbage prefixes.
- **Unit = independent source/cluster**, not flow (A-03). Report n_units per class and pooled.
- **Bound at that n** (one-sided Clopper-Pearson, 0 failures, δ = 0.05): n = 50 → 5.8 %, 100 → 2.9 %, 300 → 0.99 %,
  1 000 → 0.30 %, 3 000 → 0.10 %. The FP claim is whatever the bound at the achieved n_units supports; nothing stronger.
  **A "supported" verdict on H-T-06′ requires n_units ≥ 300 unknown-path negatives (bound ≤ 1 %); below that the
  verdict is `inconclusive`**, with the bound stated. Selection and confirmation use disjoint units (A-15).

### 5.3 Systems compared (T9)
| ID | System | Note |
|---|---|---|
| B0 | do nothing | |
| B1g | longest common substring ≥ 7 bytes, anchored/unanchored, global | Autograph-style |
| B1o | B1 applied **per oracle cluster** (true message types given) | upper bound for the B1 family; fair in S_B |
| B2 | Hamsa-style noise-tolerant token conjunction **including regex tail and alternation forms the DSL allows** | |
| B5 | template class, model by cross-validation/BIC | |
| M | template class, two-part MDL with escape code | the hypothesis |
| BM | **memorization**: one `equal-to`/literal rule per distinct training prefix, within the DSL caps | leakage detector |
| BH | **human-written rule**: a person given the same samples and a fixed time limit writes the rule | answers the commercial question; **if no human is available it is reported "not run" and the commercial question stays open; never substituted** |
| B6 | LLM-proposed rule, same samples | optional; reproducibility caveats |

**Leakage rule.** If BM's held-out recall is ≥ 50 % of M's on held-out sources, the split is flagged leaky and is
re-done by implementation; no result from a flagged split is reported as evidence.

### 5.4 Splits and metrics
Leave-one-implementation-out and leave-one-session-out; never random message splits. With every number: n_eff
(distinct sources), n_distinct messages. Metrics per system, protocol, split: held-out recall (by source);
unknown-path FP count and CP upper bound on independent units (§5.2); DSL-expressible fraction; rule size (RE2
instruction estimate, `WorkPerByte`); training samples to 90 % held-out recall; Stage-1 differential on the final set.

### 5.5 Decisions by confidence limits (T6); `inconclusive` is a result
Unit of analysis: (protocol, held-out source); paired differences with a cluster bootstrap over protocols.
- **Deployability (H-T-06′).** Supported iff, **for the system tested**, held-out recall ≥ 90 % (lower 95 % limit
  ≥ 80 %), FP bound ≤ 1 % at n_units ≥ 300, rule ≤ 2 000 RE2 instructions, for ≥ 70 % of S_A ∪ S_B protocols. Refuted if
  < 40 % qualify. Otherwise inconclusive. **Stated for each system separately**; the supported statement for M in S_A
  is "M ≥ B1", never "M works".
- **Learning value (H-B1).** Δ = M − max(B1g, B1o, B2, B5, BH where run). *Learning value shown* iff the **lower** 95 %
  limit of Δ ≥ 0 and point Δ ≥ 5 pp, robust across ≥ 2 codes, in S_B. *No learning value shown* iff the **upper**
  95 % limit of Δ < 5 pp. **Anything else is inconclusive** and the decision rule records "inconclusive", not "MDL adds
  nothing". Units needed for the upper limit to fall below 5 pp when the true Δ = 0, with σ_d = 0.1: n ≈
  (1.645·0.1/0.05)² ≈ 11 independent units; for ±2 pp equivalence (TOST, power 0.8): ≈ 214 units (compute σ_d from a pilot).
- **Equivalence (H-T-02′).** TOST at ±2 pp, α = 0.05, power ≥ 0.8; below the required units: report the difference and
  CI, **no equivalence claim**.
**Decision rule after Stage 2 (Phase D, PI/Lee).** Only a *decided* outcome moves the project: learning value shown;
no learning value shown (then the next question is a richer landing format, an engine-lane decision); or "need ≥ N
more independent units", with N computed. **Prior that learning value is shown: 0.1** (the falsifier's number; mine
was "expected no").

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
  a match implies that literal occurs in some prefix, so FP ≤ 2000 · 2000 · 2⁻⁵⁶ ≈ 2⁻³⁴ even for `$`-anchored forms.
  The loss is the *constant*, not the order of magnitude. Rules whose only non-negated condition is a length condition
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
