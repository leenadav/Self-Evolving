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
