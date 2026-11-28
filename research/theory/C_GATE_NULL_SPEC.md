# C-GATE ROBUST-NULL SPECIFICATION (Sonnet 1)

Settles conditions C1 (pooled marginal and q-gram null), C2 (length-relation null) and C3 (work units) of
`VARIANT_DESIGN_REVIEW_R2.md` so the engineer can freeze the C gate. Companion to `BOUNDED_MATCHING_THEORY.md` §4.
Status: **specification**, nothing run. Scope: how `I_robust` of a rule is computed from corpus S. It does not change θ,
the two-gate structure, the work caps or the corpus discipline (S fits, V confirms) of design revision 2/3.

## 0. Status of the three conditions in `VARIANT_DESIGN.md` §11 (77721d3)
| Condition | Status | Remaining |
|---|---|---|
| C3 work units only | **Satisfied** (§11 item 2) | Editorial: delete the superseded "rolling 10 % CPU" sentence in §6; state which cap bounds each worst case (`X_max = 2^20` per direction for C, `X_flow = 2^16` per flow for D) when V19 is measured |
| C1 pooled marginal, q-gram null | **Not specified** in §11 (item 6 defers it to me) | Specified in §3-§4 below |
| C2 length-relation null | **Not specified** in §11 | Specified in §5 below |

## 1. Inputs and notation
Corpus S per transport τ and direction d: units u (capture file / source / parent message), messages m ∈ M_u with length
n(m) and bytes. Rule = conjunction of atoms (design §5.1). `α_x = 10⁻³` is the excess-test level per atom or block;
`δ = 0.05` the confidence for upper limits, split as δ/(number of atoms and blocks in the rule) (union over the rule's
components; θ already counts the rules, R).
**Floor principle.** Every conditional or marginal probability used below is `q̃ = max(UCL, 2⁻⁸)` per byte (analogous for
fields), so **no null ever claims more bits than the uniform null**, and each null can only *lower* the bits. This is the
"min over nulls" in code form.

## 2. One estimator for empirical event rates (cluster-robust)
For an event E on a message (atom matches, q-gram present, relation holds) with analytic probability p_a (from the
uniform null or a model below):
1. Unit counts k_u = #units with ≥ 1 event, N_u = #eligible units (messages long enough for the atom). Expected under the
   analytic null: μ = Σ_u min(1, m_u·p_a).
2. **Excess test:** the analytic null is *rejected* iff the Poisson tail P(Pois(μ) ≥ k_u) < α_x.
3. If **not rejected**: p_robust = p_a (the corpus cannot resolve a rate below ≈ 1/N; this is F2 and is deliberate:
   zero or few hits **never** cap the bits at the resolution of S).
4. If **rejected**: p_robust = UCL_cluster(E) = max( Wilson upper on pooled messages at δ_c , 95th percentile of a bootstrap
   over units (B = 1 000, mean of per-unit event fractions) ). Bits fall to −log₂ p_robust.
Rationale: seeing a 4-byte constant in negatives is itself evidence against the uniform null (expected hits ≈ N·2⁻³² ≈ 10⁻⁶),
so rejecting is rational; seeing a 3-byte literal 40 times where 0.05 were expected is the same evidence. A single hit for an
atom whose analytic p is 10⁻⁵ and μ = 0.05 gives Poisson tail ≈ 0.05 > α_x and does **not** reject (no noise-driven
discontinuity).

## 3. Position and pooled nulls (C1)
- **Q_unif:** analytic only; atoms on disjoint byte ranges multiply (BMT B1); windows pay the union |W|·p.
- **Q_pos (marginals):** per-position byte distributions for positions 0..63 as in design §5.2; **for positions ≥ 64 a pooled,
  position-agnostic marginal** over all bytes at positions 64..W of S (per τ, d). Estimates by §2 per byte value with
  floor 2⁻⁸. A field/mask/set atom's probability is the sum over accepted values of q̃ (cap 1).
- **Q_bigram:** order-1 conditionals q̃(b | prev) at positions 0..63 position-specific, ≥ 64 pooled. Adjacent atoms are
  evaluated as one **block** (≤ 4 bytes), so padding and repeated bytes are caught jointly.
- **Q_event (new, the fourth null):** for every atom and every ≤ 4-byte block, the event rate on S by §2. It catches what a
  product of marginals misses: a windowed literal's real occurrence rate, a field that is common as a *value*.
- **Windowed literals (primitive 5).** Null probability = min(1, Σ_{pos∈W} Q_tri(c at pos)) where **Q_tri** is a pooled
  order-2 model, q̃(b_i | b_{i−2}, b_{i−1}) from S with backoff to the pooled order-1 estimate when the context has
  fewer than 30 occurrences, then to 2⁻⁸. The window's **event rate** "c occurs in [a,b]" (among messages with n ≥ b) is
  then tested by §2 against that analytic value, and replaced by its UCL when rejected. (`GET`, `\x00\x00\x00`, `HTTP`
  are rejected as sole evidence this way; a rare 6-byte literal is not.)
- **Composition:** across blocks that read disjoint bytes the probabilities multiply (assumption: independence across
  blocks, explicit, unverifiable beyond S; the rule-level empirical gate on S and V is the backstop). Overlaps counted once.
- **Rule null:** p_cert(rule) = max over {Q_unif, Q_pos, Q_bigram, Q_event/Q_tri} of the rule's acceptance probability;
  `I_robust = −log₂ p_cert`. Report all four.

## 4. Worked checks the implementation must reproduce
(Numbers illustrate; the engineer should confirm with exact arithmetic.)
1. **Seven zero bytes at offset 0.** Q_unif: 56 bits. Q_pos with q̃(0x00 at each of positions 0..6) ≈ 0.9: 7 × 0.15 ≈ 1.1 bits.
   `I_robust` ≈ 1.1 < 33, **rejected**. (Stage 0 follow-up: such 7-grams hit up to 17 % of negatives.)
2. **4-byte magic never seen in 3 000 negatives.** μ ≈ 3000·2⁻³² ≈ 7·10⁻⁷, k_u = 0: not rejected, p = 2⁻³², 32 bits.
3. **Windowed `GET` (3 bytes) in a 256-byte window.** Analytic ≈ 256/2²⁴ = 1.5·10⁻⁵, μ ≈ 0.05 for N = 3 000, observed
   k_u = 40: Poisson tail ≈ 0 → rejected → UCL ≈ 0.013+ → ≈ 6.3 bits; cannot carry a rule.
4. **Windowed rare 6-byte literal, k_u = 0.** Analytic ≈ 256/2⁴⁸ ≈ 10⁻¹² → 39.9 bits, not rejected.
5. **Padding-then-field.** `u16 at 4 == 0x0000` and `u8 at 6 == 0x00`: Q_bigram on the 3-byte block (≈ 0.8) ≈ 0.3 bits, not
   16 + 8 = 24 uniform bits.
6. **Consistency:** for any rule, I_robust ≤ I_unif (by the floor), and adding a rule to a set never *raises* any other
   rule's I_robust.

## 5. Length relations and length conditions (C2)
- **`length_rel(off, w, e, c)`:** event E = {field at off == n − c}. Analytic probability under the *measured* length
  distribution: p_a = Σ_n Q̂_len(n) · Π_{j<w} q̃_{off+j}( byte_j(n − c) ), with Q̂_len the empirical length distribution of S
  (per τ, d; laplace-smoothed; **point estimate**, since it is only a conditioning weight) and q̃ from Q_pos (floors apply).
  This replaces "product of byte marginals at the field position", which ignored that the required value changes with n.
  Test E's event rate on S by §2 (k_u units where a message satisfies the relation). A TLS-like or length-prefixed
  negative class makes k_u large, the analytic value is rejected, and the atom contributes its UCL bits (small) instead of
  8w: this is the intended effect ("almost every length-prefixed message satisfies a length relation").
- **`payload_length ∈ [lo, hi]`:** **0 bits** by default (the null is conditioned on n). Optional tier `length_bits`:
  bits = −log₂ UCL_cluster(Q̂_len(n ∈ [lo, hi])), allowed **only** if the confirmation on V keeps its empirical FP at
  the ladder level; reported as a separate tier, never mixed into the default gate. For fixed-size UDP datagrams the default
  is conservative and its coverage cost is a measured quantity (report coverage with and without `length_bits`).
- **Sets/ranges on multi-byte fields:** use the event-rate test (§2) with the analytic value |S|/2^{8w}; do not sum 2^{8w}
  marginals.

## 6. Admission, reporting, freeze checklist
**Gate (bits side).** admissible iff `I_robust ≥ θ_set` with θ recomputed per loaded set (θ = log₂(2R/ε)) **and** the set-level
budget Σ p_cert ≤ ε/2 per direction. The empirical gate (design §5.4) is separate and unchanged.
**Report per rule:** I_unif, I_pos, I_bigram, I_event, I_robust, the component that bound, number of rejected analytic
nulls, θ_used, N_u and k_u per component.
**Known limits (state them in every result).** (i) Zero hits in S never validate a tail beyond ≈ log₂ N_eff bits (F2); the
analytic value stands, and the empirical gate reports its own, weaker, bound at the achieved units. (ii) Independence across
blocks is assumed. (iii) Estimates use S only; V confirms (C6).
**Freeze checklist (before any C number):** implement §2-§5; reproduce the six checks in §4 as unit tests; show
`I_robust ≤ I_unif` on every loaded rule; freeze and hash S's partition; record θ_used; then the C gate may be frozen.
**Not required for the freeze:** order-3 or higher Markov models, cross-direction nulls, optional `length_bits`.

## Note (D-012): corrections after the engineer's freeze (243a17e)
- Check 3 (windowed `GET`, 6.38 bits) is bound by the order-2 trigram null, which absorbs the frequent `GE`→`T`; the excess test is not what binds it. The attribution above is corrected here.
- §2 prescribed Wilson plus bootstrap for every cell. The frozen gate uses max(message-level Wilson, unit-level Wilson) for marginal and conditional cells and the bootstrap only for atom and block event rates. This can only lower bits, so it is conservative; it is part of gate version `cgate-v1`.
- Remaining limits: per-cell α_x = 10⁻³ is not corrected across cells (false rejections only lower bits); `CheckLoaded` has not run on real mined rules; cross-block independence and Set/Const overlap are treated as independent; `length_bits` is not implemented.

## Amendment 2026-11-28 (D-013): positions at or beyond 64 stay pooled in `cgate-v1`
Question (VARIANT_DESIGN §13.2): does the pooled, position-agnostic model for offsets ≥ 64 under-credit genuine deep fixed-offset constants, and should it become position-specific?

**Decision: keep the pooled model. Acceptable conservatism; no change to the frozen files and no new gate hash.**
1. **Where the under-credit can occur.** Under the §2 rule a cell sits at the 2⁻⁸ floor unless the excess test rejects it. The pooled model therefore costs bits only for byte values that are frequent in the negatives at offsets ≥ 64 (0x00, 0x20, 0xff, common ASCII). A deep constant with an uncommon value keeps its full uniform bits. A deep zero or space byte is legitimately weak evidence against a null in which padding is common. The loss is bounded by 8 − log₂(1/q) bits for that byte, and only for atoms ≥ 64.
2. **Why position-specific is not clearly better.** Effective N at offset o is the number of negative units whose message is longer than o, which falls with o; first messages are often short. A per-offset cell has little power to reject, so its excess test misses frequent values that occur in a minority of units (anti-conservative; F2). Pooling gives the excess test its power. Testing about 256 values × hundreds of offsets also multiplies the per-cell false-rejection chances (conservative) and thins the data per cell.
3. **Practical impact is probably small, not measured.** Magic constants and length relations usually sit in the first 64 bytes; deep atoms are mostly extra fields. I have not checked each protocol's spec; the diagnostic below measures it.

**Diagnostic, pre-registered before any variant run (a report line, not a gate).** For every oracle rule compiled by `specc`, report `I_unif`, `I_robust`, and `I_robust` recomputed with each atom at offset ≥ 64 set to its uniform bits. A protocol counts as a *deep-offset shortfall* if `I_unif ≥ θ`, `I_robust < θ`, and the recomputed value is ≥ θ. Such protocols are reported as "null-conservatism loss", separate from fundamental loss (F1) and mechanism loss, in the §5 attribution. Computing it needs only the S corpus and the falsifier's spec descriptions, not held-out traffic.

**Trigger for change.** If the shortfall count is non-zero on the oracle set, the finding is reported and any position-specific model for offsets 64–319 is a new gate version `cgate-v2` (with a minimum-units-per-offset rule), applied to a later look under its own held-out commitment. `cgate-v1` is not altered after the third held-out commitment is used.

**Other §13 points.** (a) The router-disjointness check (§13.3) is vacuous beyond byte 24; for such rules collision evidence is empirical only (F2), so a promotion claim for them needs the stated labelled-data bound and cannot be certified symbolically. (b) A C sweep over P ∈ {64, 128, 320, 1000} is fine as a separate reported result. It does not touch the gate files. V11 (retained ≈ 320 B) then applies to the primary configuration only, not to the sweep.

## Note (D-016): field atoms in the frozen gate (VARIANT_DESIGN §18)
Field atoms are composed as in §3 (product over disjoint blocks, floored at the uniform probability). A field's probability is `max(analytic, UCL)` when the excess test rejects and the analytic value otherwise, so it is never below the analytic value. The code applies only the analytic and event nulls to field blocks (spec §3 also asks for the Q_pos/Q_bigram sums and the max over the four nulls); this is a property of gate version `cgate-v1` and is checked on the oracle rules by comparing the two values (see POC_PHASE_F_REVIEW §6).

## cgate-v2 (specification, D-017; not frozen; `cgate-v1` results stay as recorded and are relabelled "assumed tier")
**Ruling.** Both issues are `cgate-v1` defects, and both are defects of **this specification**, not of the engineer's implementation, which follows it.
1. **No power requirement (my omission).** §2 was calibrated for about 3 000 units (the 4-byte-magic argument) and never stated the smallest N at which an analytic value may stand. At N = 14-19 the excess test needs 3 hit units (about 16-21 %), not half, by my calculation; the falsifier saw "about half", possibly because the engineer's μ counts messages per unit, so please report k\* per field. For a field with 5-10 % true prevalence at N = 19 the probability of rejection is 7-30 %. The analytic value therefore stands, and the field is effectively not robust.
2. **Length relations (a contradiction I introduced).** Design §5.2 said length primitives earn bits only from the empirical background. My §5 replaced that with an analytic value under the measured length distribution plus an excess test, without saying it overrode §5.2. Framing conventions (a 4-byte length at offset 0, a 2-byte length at offset 3) are shared across protocol families, so the uniform-byte model is known to be misspecified, not merely unverified.
3. **Length alone is not enough.** On P116-tcp#0 the single-byte part is 24.7 bits (assumed). Capping the length field at its zero-hit upper limit (about 2.8 bits at N = 19) still gives about 27.5 ≥ θ 26.3. The power rule is what rejects it: if the 24.7 comes from k byte cells, each is verified at only 2.2 bits at N = 19, so at most 2.2k.

**v2-A: verified probability.** For every atom, cell, block or field that stands on its analytic value, compute from the quantities the test already has (N_eff eligible units, μ = Σ min(1, e_u·p_a), k\* = the smallest k with P(Pois(μ) ≥ k) < α_x):
- λ₈₀ = the λ with P(Pois(λ) ≥ k\*) = 0.8, and p_ver = min(1, λ₈₀ / N_eff). This is the smallest unit-level prevalence the test would have flagged with 80 % power.
- If the test rejected: p = max(p_a, UCL) as in v1. If not rejected: **p_ver-probability = max(p_a, p_ver)**.
- Report `I_assumed` (the v1 value) and `I_verified` (every standing atom replaced by max(p_a, p_ver)), composed by the same product over disjoint blocks, floored at p_unif. Always I_verified ≤ I_assumed ≤ I_unif.
- Labels: **verified** if I_verified ≥ θ; **assumed (advisory only)** if I_assumed ≥ θ > I_verified, flagged "unverified: N_eff < N_min". Authoritative-grade claims need `verified`.
- An atom is adequately powered (analytic value kept) when p_ver / p_a ≤ ρ_max = 16 (4 bits). Required N_eff [T, α_x = 10⁻³, one message per unit]:

| analytic p_a | N for ρ ≤ 16 | N for ρ ≤ 8 | p_ver (bits) at N = 19 / 77 / 300 / 3000 |
|---|---|---|---|
| 2⁻⁸ (a byte cell) | 89 | 253 | 2.2 / 3.8 / 5.0 / 6.7 |
| 0.01 | 35 | 99 | 2.2 / 3.3 / 4.5 / 5.8 |
| 2⁻¹⁰·⁶ (the P116 length field) | 535 | 1 534 | 2.7 / 4.2 / 5.8 / 8.2 |
| 2⁻¹⁶ | not reachable below 3 000 | | 3.6 / 4.7 / 6.6 / 9.5 |

  Consequence, stated plainly (F2): a *verified* certificate needs about log₂(N) bits per atom at most, so θ = 26.3 requires at least 12 independent byte cells at N = 19, 7 at N = 77 and 5 at N = 3 000. The remainder is assumption, not evidence. A bigger negative corpus (H-6) is the only way to raise the verified ceiling.

**v2-B: length atoms.** A `length_rel` atom takes **p = max(p_a, UCL of its event rate)** whether or not the excess test rejected (Wilson at unit level, cluster bootstrap for the rate; α as in §2), i.e. it earns bits only from the empirical background, as design §5.2 says. A `payload_length` range stays at 0 bits. Zero hits therefore give about 14.6 % (2.8 bits) at N = 19 and 0.10 % (10 bits) at N = 3 000.

**v2-C: field blocks use all four nulls.** For multi-byte enum, range, mask and set fields, p is the max over {analytic, Q_pos sum, Q_bigram, Q_event}, as §3 says. This closes the departure noted in D-016.

**v2-D: no silent overrides.** Any later change to these rules is a numbered decision and is stated in the gate's version notes (including the engineer's `from_end` extension).

**Effect on past results [T].** By construction p_v2 ≥ p_v1 for every atom, so the v2 admitted set is a subset of v1's and no coverage claim can rise; recorded false-positive counts can only fall.
- **H4:** the falsifier reports no change, which I confirm by the same argument: rules rejected under v1 stay rejected, and the only recorded matches are ACN (a 16-byte run, about 35 bits at N = 19 under the cell reading only; under the block reading 14 bits, so ACN is `cell-verified`, not `verified`: see v2-F). P116-tcp#0 (PostgreSQL) leaves the admitted set; it is already identified by the authoritative engine and counted no coverage.
- **H3:** unknown until the training-negative count for H3 and each rule's atom list are known. Rules whose bits come from short fields, positional SET/INT atoms or length relations (including the two positional protocols C and D admitted over A) are the ones at risk. The falsifier should re-score the recorded outputs with the v2 admitted set, labelled **post hoc, offline, no new look**, since removing a rule cannot add a match.
- Variants, TCP/UDP splits, V-scores: V7, V11, V18, V19 are unaffected by shrinking the admitted set. V3, V4 and V5 are the ones that could move, in the direction of lower coverage.

**Not claimed.** I have not computed v2 on any rule set; the table above is arithmetic on the test, with the independence assumption between cells still in force (spec limit ii). A v2 run needs its own freeze hash, engineer implementation, and a new held-out commitment from the falsifier.

**v2-E: count each observation once per key (engineer's finding, VARIANT_DESIGN §19, 7170d65; D-025).** In `cgate-v1`, for positions p ≥ PosMax the positional bigram key and the pooled order-1 backoff key are the same key, so every such byte entered `ctxN`, `cnt` and `ctxMu` twice. A larger n tightens the Wilson term and a larger μ weakens the excess test, so the effect is anti-conservative (more bits). The point estimate cnt/n and the unit sets (`ucnt`, `ctxU`) are unaffected. The same key is shared by the trigram backoff. The engineer's candidate patch (`clone_patches/cgate_v2_candidate/`) counts the pooled key only when p < PosMax. The specification, stated as an invariant rather than a patch:
- **Counting invariant:** each (message, position) observation increments a given key at most once. Where two model levels resolve to one key, the key is updated once.
- **Audit and test:** every pooled key (the position-agnostic marginal, the pooled bigram, the trigram backoff) needs a test that the pooled total over a corpus equals the number of observations (for order-1 on L-byte messages, n(L−1), not n(L−1) + n(L−64)). The engineer reports `doublecount_test.go` for the bigram; the marginal is described as unaffected, which I have not verified.
- **Measured effect (engineer, dev oracle rules only):** 2 of 54 rules change, both downward: TINC#0/tcp 31.98 → 29.04 bits and WSD#0/udp 47.73 → 41.64; both stay above θ 26.7, so no dev admission changes. Whether any H3 or H4 verdict moves is not established: the falsifier is re-running `specc` with the candidate on the H4 description and training set. The engineer's reading that a flip is unlikely (smallest H4 margin 6.5 bits above θ against a largest dev change of 6.1 bits) is a reading, not a result; the margin is close enough that the re-run is needed.
- **Monotonicity:** the fix and v2-A to v2-D all only raise null probabilities, so the v2 admitted set remains a subset of the v1 set. The 54-rule comparison is consistent with this; the H3 and H4 rule sets are not yet checked.

**v2-F: cell versus block, ruling (falsifier `CGATE_V2_REVIEW.md` §3, PR #12; D-026).** The falsifier is right that v2-A was ambiguous and that my D-017 example read it one way only.
- **Ruling.** Spec §3 already says the rule null is the max over the four nulls, so the bits are the **minimum** over them. v2 applies that to the verified values: `I_verified = min(I_unif, I_pos,ver, I_bigram,ver, I_event,ver)`. `I_pos,ver` is the **cell reading** (product over byte cells of max(p_a, p_ver)). `I_event,ver` is the **block reading** (product over disjoint blocks of at most 4 bytes, each at max(p_a, p_ver) of its own event, partitioned left to right as in v1). Both are reported, together with `I_bigram,ver`.
- **Why the block reading is the honest one.** The cell product asserts independence across all bytes of a run. The data bound a block event directly (a 4-byte block with no hit in N = 19 units is bounded at about 8.5 %, 3.56 bits), but bound the joint of several blocks only through an independence assumption. The only assumption-free quantity is the rule's own event rate on S, capped at about log₂(N / 1.6) bits (3.6 bits at N = 19). Report it as `I_rule,event` (diagnostic, no gate role). The block reading is then the weakest independence assumption the gate can carry in practice.
- **Adjacency (falsifier's alternative).** Does a verified Q_bigram at cell level cover adjacency? **No.** A bigram cell is conditional on the previous byte, so its context has far fewer units than a marginal cell (contexts under MinCtx fall back to the marginal), its verified bits are about zero, and it still assumes a first-order Markov chain.
- **Labels (three tiers, reported per rule):**
  - **`verified`**: `I_verified ≥ θ` (all readings, block independence at most).
  - **`cell-verified`**: `I_pos,ver ≥ θ > I_verified` (rests on independence across bytes; advisory only; always labelled).
  - **`assumed`**: only `I_assumed ≥ θ` (advisory only; "unverified: N_eff < N_min").
  Authoritative-grade claims need `verified`. ACN at N = 19 is `cell-verified` (34.4 bits by cells, 14.2 by blocks); it is not lost, it is labelled.
- **When `verified` is attainable.** For m disjoint blocks, each at b(N) = −log₂(1.6/N) bits for a rare atom, `verified` needs m·b(N) ≥ θ. With θ = 27.4: at N = 19 a random constant needs at least 8 blocks (32 bytes); at N = 184 four blocks (16 bytes) suffice; at N = 3 000 about 3 blocks. So an empty `verified` tier at N = 14-19 is the expected result of the data, not an instrument failure; the positive control (freeze condition 5) says how to tell them apart.
- **Zero runs and padding:** their cells are rejected by the excess test and carry about 1 bit each (v1 behaviour, unchanged), so a long run of such bytes is not 2.15 bits per byte.

**Freeze conditions (falsifier §5), item by item (D-026).**
1. **Ruling written:** v2-F above; `I_verified` is the min, both readings and `I_bigram,ver` reported. **Accepted.**
2. **Double-count patch:** included as v2-E. Test: the pooled order-1 total over a corpus must equal n(L−1) (the engineer's `doublecount_test` with the expectation inverted). **Accepted.**
3. **Per-component report:** `N_eff`, `μ`, `k*`, `λ₈₀`, `p_ver` and the label for every component, plus the three tier flags per rule. **Accepted.**
4. **Unit tests:** the six checks of §4; `k*` and `p_ver` pinned to two decimals at N = 19 (2.15 bits per byte cell, 3.56 for a rare atom), N = 14 (1.71 bits per byte cell) and N = 10 (1.74); `I_verified ≤ I_assumed ≤ I_unif` on all 90 H-2 and 41 H4 rules; the v2 admitted set a subset of v1 on both. **Accepted.** I add: the tier labels agree with the readings (`cell-verified` ⇒ `I_pos,ver ≥ θ > I_event,ver` or `I_bigram,ver`).
5. **Positive and negative controls:** **accepted, with a correction to what is expected.** A planted constant of independent random bytes must reach the tier its size predicts: at N = 19, 16 bytes is `cell-verified` and **not** `verified` (14.2 bits by blocks against θ), and a 36-byte constant is `verified` (9 blocks × 3.56 = 32 bits); at a corpus with N ≥ 184, 16 bytes is `verified`. A planted common-framing rule (length prefix, a shared 4-byte header) must be rejected at both tiers. If the 36-byte control is not `verified` at N = 19, or the framing rule is admitted, the instrument is insensitive or defective and no v2 number is shown.
6. **Sensitivity statement:** **accepted.** At N = 14-19 the `verified` tier needs at least 8 independent blocks and is expected to be empty on H4 and H-2; the `cell-verified` tier needs at least 13 independent cells (27.4 / 2.15). A v2 re-run on H4 and H-2 messages is offline re-scoring, labelled "H4 v2" and "H-2 v2", with no new-look credit; a G-V2 claim needs a fresh held-out commitment and a larger S (H-6).
7. **Registered predictions:** the falsifier's are accepted as registered by them. Mine, before any v2 number: HiQnet-TCP, TDS, COTP, PostgreSQL leave both tiers (0.85); iSCSI leaves both tiers (0.7); MS Browser election is below θ at the cell tier (0.7) and therefore `assumed` only; ACN is `cell-verified`, not `verified` (0.9); no H4 or H-2 rule is `verified` (0.85).
8. **Freeze hash:** gate files and build hashed and recorded before any v2 number is shown; the label thresholds (tiers, θ source, ρ_max = 16, α_x = 10⁻³, power 0.8) are in the hashed files. **Accepted.**
