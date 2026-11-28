# REVIEW OF `VARIANT_DESIGN.md` AGAINST THE THEORY (Sonnet 1)

> **Erratum (see VARIANT_DESIGN_REVIEW_R2.md §5).** The "≈ 12.5 %" reading of the 227 Stage 0 flows in M8/§6 is withdrawn: 223 are carrier naming, 4 of 1 822 (0.22 %) are real errors.

Reviewed: `research/engineering/VARIANT_DESIGN.md` (PR #2, branch head `8fc43e6`), `STAGE0_RESULTS.md`, `STAGE1_RESULTS.md`,
against `BOUNDED_MATCHING_THEORY.md` (BMT), `LIMITATION_CLASSIFICATION.md` and MVE §10 predictions V1-V18. Design review
only: I ran nothing and read no engine code this round. Where I rely on the engineer's numbers they are quoted, not verified.

## 1. Verdict
- **B** implements eligibility expansion cleanly and keeps the original guard. One defect breaks its isolation claim (M1).
- **C** replaces the 7-literal proxy with a *bits* gate, which is the right quantity, but **it is not yet a certified
  specificity budget**: the bits are computed under the uniform null only, the threshold (32) is a constant not derived from
  rule count/evaluations/target FP, and the empirical gate is stated in messages, not independent units. As written it *lowers*
  the guard from 56 to 32 uniform bits and relies on an empirical bound that cannot be strong (M2).
- **D** inherits both and lacks the index the cost predictions assume (M6).
- **Measurability (§4):** of my 18 predictions, 8 are measurable as built (V14 compromised by M1), 2 partly (V13, V18), and 8 need
  the missing rule source, the spec bit counts, the robust-null computation or `decision_offset`. No mismatch is a theory
  refutation; all are fixable before any variant runs.

## 2. Does each variant keep a bounded, certified guard instead of removing it?

| Variant | Specificity guard | Cost bound | Memory bound | Collisions | Abstention | Isolation |
|---|---|---|---|---|---|---|
| B | **kept** (R4 7-literal, unchanged) | one evaluation at terminal state; own work meter ✓ | K = 256 bytes/direction, **charged to the shared `parsing.Credit`** ✗ (M1) | experimental-vs-authoritative counted; all matches reported; ≥ 2 protocol ids → abstain ✓ | typed reasons ✓ | separate `ExpVerdict`, flag default off ✓ (but see M1) |
| C | **replaced by bits gate, partly**: θ = 32 under **uniform null**; empirical bound with undefined f, n_neg ✗ (M2) | static function of rule-set size and K, AC prefilter, conjunction only ✓ | immutable tables ≤ 4 MiB, K-byte capture ✓ | duplicate fingerprints rejected, subsumption warned, verification of every prefilter hit ✓ | below θ / too short / work → abstain, distinct from `no_match` ✓ | same as B |
| D | B + C | as C, plus R-fold cost on **all** flows with no index for fixed-offset rules ✗ (M6) | K per live flow, all flows | as B + C | as C | as B |

## 3. Mismatches, most important first

**M1. Isolation is broken by charging the tap to the authoritative credit meter.** (BMT §7, MVE V14.) The design charges the
K-byte capture to `parsing.Credit` / `MaxRetainedPerFlow` and says a refused charge disables the tap. But *every successful
charge also reduces the credit available to the authoritative path*: a flow near its retained-bytes cap can reach
`budget_exhausted` earlier with the flag on. That is an authoritative change caused by the experimental channel, and it
would be misread as a defect or hidden by a corpus too small to hit the cap. **Fix:** a separate experimental meter (own cap),
or add K to the authoritative cap *and prove* the authoritative path never sees the difference; test with a flow that sits
at the cap. V14 must include that test.

**M2. The C gate is not a certified budget.** Three separate gaps against BMT §4-§5.
1. *Uniform null only.* The design composes per-primitive probabilities "under a uniform byte null". Padding, zero runs and
   small-domain fields (version=1, flags=0) have tiny uniform probability and large real probability; this is exactly the
   defect found in Phase B (C-11, H-T-11b′). Seven zero bytes would be admitted at 56 bits.
   **Fix:** compute I_robust = −log₂ max(Q_unif, Q_marg, Q_markov) with per-position marginals/bigrams estimated, with
   upper confidence limits, from known-family negatives. The engineer already has the data (the 7 474 frozen cases and the
   4 769 identified public messages; unit-count caveats in M7).
2. *θ is a constant.* BMT §5: I_min = log₂(R·N_states/ε_flow). Notably **θ = 32 is exactly the right number for
   R = 4 096, N_states = 1, ε_flow = 10⁻⁶** (log₂(4.096·10⁹) = 31.93), so 32 is defensible *as an a priori choice for a full
   rule set evaluated once and measured under the robust null*; it is not defensible under the uniform null, and it must grow
   with windowing: a windowed literal (≤ 256 positions) costs log₂|W| ≤ 8 bits, so rules containing a window need ≈ 40.
   Also, `payload_length ∈ [lo,hi]` carries **0 bits** when the null is conditioned on n (the design's own convention);
   it must be counted as 0 (or against an empirical length marginal), never as a probability of a random length.
3. *Empirical gate in messages.* "match count ≤ ceil(f·n_neg)" with f, n_neg unspecified. By F2 the best bound is
   ≈ 3/n_independent; counting messages from a few capture files reproduces review item T3. **Fix:** units = independent
   source (capture file) or parent message (mutated fixtures); two bounds (real units / synthetic clusters); composition rule
   (MVE §5.2). Define f and the n_units floor.
**Answer to open question 1:** use **both** gates (robust-bits ≥ I_min and the empirical bound), not the empirical bound
alone (F2: it is weak at realistic n) and not uniform bits alone (F2: its tail is unverified). Report I_unif, I_marg,
I_markov separately; gate on the minimum.

**M3. The design has no source of rules for B/C/D coverage.** Section 8 says no learning happens. Coverage of variant C needs a
rule per protocol. Stage 0 "covered" used a 7-byte string common to ≥ 80 % of the *same* reaching messages, an upper bound
with the selection leak the engineer already flags. For C a data-derived miner on the same messages would repeat it.
**Fix:** adopt MVE §10.2: falsifier-written spec descriptions + a deterministic compiler per mechanism, frozen and hashed.
An *interim* dev miner (offset-wise constancy/ranges from dev messages) is acceptable if labelled **dev** and never used
for a claim. Without this, V3-V6, V9 cannot be measured, and the headline "Cov_C" would be circular.

**M4. K = 256 changes the comparison B-T0 vs A and conflicts with V11.**
- B-T0 is supposed to check shadow = A. A evaluates up to `signature_bytes` = 2 000 bytes; K = 256 hides matches beyond byte 256,
  so shadow ≠ A can be a window effect, not a bug. **Fix:** K = 2 000 for B (isolates eligibility), and a K sweep reported as
  a separate result.
- V11 predicted "C retains ≤ 64 bytes". The design's primitives allow offsets up to 63 + length ≤ 8 and windows up to 256, so
  P_max ≈ 320. **My V11 was mis-calibrated, not the design.** Amended: V11 = retained bytes = P of the rule set (≤ 320, ≤ 256
  for rule sets without windows) vs A's 2 000, i.e. ≥ 6× lower; D adds ≤ P per live flow. (D-009, before any run.)

**M5. Evaluation at the authoritative terminal state makes time-to-decision unmeasurable (V12) and segmentation tests trivial
(V18).** Stable atoms are determinable as soon as P bytes are present; the design waits for the authoritative terminal state,
so "bytes/time to decision" measures the authoritative parser, not the mechanism. **Fix:** record
`ExpVerdict.decision_offset` = the first byte count at which the rule set's verdict is determinable (stable evaluation), and
add an **eager mode** (evaluate on every update) used only for the V18 segmentation-invariance test (1-byte vs whole feeding).

**M6. No index for fixed-offset-only rules (V13).** AC prefilters only the windowed literal primitive. A rule made of
fixed-offset primitives has no anchor, so the design evaluates all R rules per message: with R = 4 096 on *every* flow (D)
this is plausibly several µs per flow against a 2.6-3.5 µs baseline (my estimate, unmeasured). **Fix:** a decision index
(group rules by their first constant/masked byte or u16; a trie or hash on the leading atoms) or drop V13's indexed arm and
report naive scaling at R ∈ {10, 100, 1 000, 4 096}. Both are acceptable; claiming "indexed overhead" is not without the index.

**M7. Negative-set units (T3/N-A/N-B).** §7.2 lists (a) frozen fixtures (mutation-seeded), (b) 4 769 identified public messages
(few capture files), (c) falsifier negatives, with "counts, Clopper-Pearson bounds". Counts must be in **independent units**:
parent message for mutated fixtures, capture file/source for public messages. Report two bounds, "on the test mixture", with
the ≥ 2/3 structured composition. Also keep the **load-time gate corpus disjoint from the falsifier's evaluation set**
(A-15; answer to open question 4: load-time uses known-family fixtures and public implemented-class messages; the falsifier's
negatives are for evaluation only).

**M8. Conflicts in B-T4/B-U2 are ambiguous without labels (V15).** "DNScrypt validated as DNS" (337 messages, Stage 0) is an
*authoritative* false identification; an experimental DNScrypt rule firing there is a **correct** experimental detection and
an authoritative error, not an experimental FP. Recording these as `collision` mixes the two. **Fix:** adjudicate each conflict
with the independent label: *exp-correct/auth-wrong*, *exp-wrong/auth-right*, *both-wrong*, *unlabelled* (nDPI labels are
unverified; say so). V15's FP statement uses only *exp-wrong/auth-right*. This also gives the first direct estimate of how
often the authoritative verdict is wrong (Stage 0: 227 of 1 822 labelled unimplemented-protocol flows, ≈ 12.5 %, labels
unverified), which confirms limitation L-16 (the gap channel is blind to false identifications) and **contradicts my earlier
reading that gap detection is "nearly free"**; I withdraw that remark in this file's scope.

**M9. Minor, and answers to open questions 2-3.**
- *Kleene short-circuit:* a rule whose evaluable primitive is already F should return `no_match`, not `too_short` abstain
  (BMT §7). Over-abstaining costs recall in V16 for no safety gain.
- *Rule language (Q3):* conjunction-only at rule level is enough **if** the primitives include a bounded `SET` (|V| ≤ 16) and `CLS`.
  Ranges over-approximate enumerations (the certificate must use the actual accepted set, not the range). Disjunction is
  expressed as several rules and counts in R. No regex alternation.
- *Direction (Q2):* keep directions independent in the first pass. A flow-level conjunction across directions (client + server
  evidence, bits additive when independent) is a later option (C5) with its own certificate; not now.

## 4. Are my predictions measurable as built?

| Prediction | As built | Needs |
|---|---|---|
| V1 reach B-TCP | **Yes** (reach, B-T1..T3), reported separately from expressibility | report reach, expr, Cov, with the stricter Cov_X definition |
| V2 reach B-UDP | **Yes** (B-U1) | — |
| V3 matching C | **No** | M3 (rule source) |
| V4 combined D | **Yes once V1, V3 exist** | M3 |
| V5 loss attribution, V6 fundamental ceiling | **No** | b_spec from falsifier descriptions (M3) |
| V7 bits predict collisions | **No** | I_robust (M2) and a *forced* mode (admissibility off) |
| V8 robust vs uniform null | **No** | I_robust (M2) |
| V9 efficiency η | **No** | b_spec (M3) |
| V10 CPU unknown path | **Yes** for typical; the engineer's A worst case (1.2 s) is measured | segmentation sweep incl. eager mode (M5); added V19 below |
| V11 memory | **Yes** with the amended number | separate meter (M1) |
| V12 latency | **No** | `decision_offset` (M5) |
| V13 overhead on dispatched flows | **Partly** (naive arm) | index or drop the indexed arm (M6) |
| V14 isolation | **Yes**, but compromised | separate meter and a cap-edge test (M1) |
| V15 conflicts | **Yes** | label adjudication (M8), units (M7) |
| V16 abstention | **Yes** (taxonomy matches) | Kleene short-circuit (M9) |
| V17 UDP multiplicity | **Yes** | flow-level OR aggregation of per-datagram experimental matches in the harness |
| V18 stable evaluation | **Partly** | eager mode (M5) |

## 5. Reconciling the two sets of priors

| Engineer's prior | Mine | Comment |
|---|---|---|
| B-TCP reach 40 → ≥ 46 of 52 (0.7) | V1: Δ_B(E3) ≥ +10 pp of **coverage** (0.6) | Different quantities (reach vs Cov). Report both; the 6-protocol reach gain is +11.5 pp of reach, but coverage needs ≥ 7-literal/typed expressibility and held-out recall |
| C raises expressible 17/40 → ≥ 28/40 (0.5) | V3: Δ_C ≥ +10 pp (0.6) | Compatible (+27.5 pp of the reaching set); neither is measurable until M3 |
| D covers ≥ 30/52 (0.45) | V4/V6 | Compatible: Δ_D ≥ +25 pp from A's 17/52. **My prior that Cov_A ≥ 30 % was 0.2 and the Stage 0 point estimate is 32.7 % (interval 20.3-47.1 %), so G0 passes and I was too pessimistic.** Stage 0 coverage is an upper bound (same-data 80 % rule, no specificity test, one capture per protocol for 41 of 52) |
| No variant covers encrypted protocols (0.9) | F3 | Agree |
| Collisions ≥ 100 messages (0.9) | V15 | See M8: most are authoritative errors, not experimental FPs |
| C worst-case cost ≥ 100× lower than A's (0.8) | **New V19** | Added; A's 1.2 s amplification is measured, the ratio is measurable |

## 6. Stage 0 and Stage 1 against the pre-registered theory
- **Stage 0:** G0 passes (32.7 %, 20.3-47.1 %); TCP 6/21, UDP 13/31 (units = protocol × transport). The one thing the theory
  said and the data back: text routing is the largest TCP loss (214 of 407 TCP first messages, 53 %) and flow-weighted coverage
  (4.1 %) is far below protocol-count coverage. Caveats stand (upper bound, nDPI labels, one capture per protocol).
- **Stage 1:** H-T-10′(i) as restated (outer phase only, no shift/decrypt) **held**: 0 differences on 4 218 dispatched and 934
  hinted streams and 1 122 datagrams (Bonferroni bound ≤ 0.16 % per case for these mutation-seeded cases). The decrypted-
  plaintext case where a *never-matching* set changes the outer verdict (`unknown` → `identified/server_hello`) is exactly the
  inner-phase effect of (ii)(d), now demonstrated, not a refutation of the restated (i). My (ii)(a) prediction "differences in
  intermediate events/`BytesInspected`" held for `BytesInspected` and counters, **not** for events (0 event differences; the
  engineer notes this). A new effect class appeared: the `signature_candidates` metric changes on dispatched streams under
  family-context sets (168 of 4 218), not in my list.
- Amendment to (ii): add "(f) the `signature_candidates` metric and the `signature_set` record field".

## 7. Requests to the engineer (all before any variant code runs)
1. Separate experimental meter; cap-edge isolation test (M1).
2. I_robust with a null family; θ derived as log₂(R·N_states/ε), +log₂|W| for windows; both gates; units (M2, M7).
3. Rule source: wait for spec descriptions + compilers; interim dev miner labelled dev (M3).
4. K = 2 000 for B; K sweep separate; P-based retention for C/D (M4).
5. `decision_offset` and an eager mode (M5).
6. Index or drop the indexed arm (M6).
7. Conflict adjudication with independent labels (M8); Kleene short-circuit; bounded `SET`/`CLS` primitives (M9).
