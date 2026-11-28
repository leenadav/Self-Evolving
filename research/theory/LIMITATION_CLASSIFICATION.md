# LIMITATION CLASSIFICATION: fundamental versus implementation (Sonnet 1)

Scope change (Lee, 2026-11-28): the two engine constraints found in `inspector.go` and `signatures/pattern.go` are
**artificial** engineering limits, not limits of protocol discovery. This file classifies every limit met so far,
states which limits survive removing the implementation, and says how the experiment attributes measured loss to
each class. Evidence tags: **[V-code]** read in `protocol-detector` @ `352b00c`; **[V-doc]** read in a document;
**[T]** theorem/lemma with its conditions; **[A]** rests on an assumption (A-nn).

## 1. Classes

| Class | Meaning | Removable by redesign? |
|---|---|---|
| **F** fundamental | Holds for *any* detector or learner with the stated observation model. Information-theoretic, statistical, cryptographic or computational. | No. Can only be approached. |
| **S** statistical/data | Quantitative floor on how much independent data a *claim* needs. Architecture-independent, but data-dependent. | Not by design; only by more independent data or stronger (validated) assumptions. |
| **I** implementation | A property of the current engine. | Yes. Each protects an invariant that the replacement must keep (§3). |
| **M** mixed | The *parameter* is a design choice, but *some* finite value always yields a limit of type F. | The value, yes; the existence of a limit, no. |

## 2. Fundamental limits that survive any redesign

**F1. Specificity is an information budget, not a literal-byte count.** [T] Let P₀ be the null over observations,
S the target's distribution and r the target recall. The best possible false-positive probability of *any* detector
is FP\*(r) = min{P₀(A) : S(A) ≥ r} (Neyman-Pearson; attained by likelihood-ratio sets). Define the **structure bits**
b(S,r) = −log₂ FP\*(r). Any detector has FP ≥ 2^−b. For P₀ uniform over length-n strings and S uniform on N_S strings
(r = 1): b = 8n − log₂ N_S. Consequence: a protocol is *safely detectable at flow-level FP ε* only if
b(S,r) ≥ log₂(M/ε), M = the multiplicity of evaluations/rules (§F-bound in BOUNDED_MATCHING_THEORY §5). The engine's
"7 literal bytes" rule is the special case where all of the b ≥ 56 bits sit in one contiguous literal. Bits can equally
come from typed fields (a 4-byte length that must equal message length − 8 carries 32 bits with **zero** literal
bytes). So "needs seven consecutive literal bytes" is artificial; "needs about log₂(M/ε) bits of structure under a
realistic null" is fundamental.

**F2. The tail of a null cannot be validated.** [T][S] No procedure can certify FP ≤ ε against an *unknown* negative
distribution from i.i.d. samples with fewer than Ω(1/ε) independent negatives (zero-failure bound 1−δ^{1/n} ≈
ln(1/δ)/n; this is minimax for binomial evidence). Analytic certificates (uniform or fitted nulls) replace data by a
model assumption, and the assumption itself is a claim about a tail of probability ≈ 2^−b that no feasible sample can
check. **Irreducible risk: null misspecification in the tail.** Mitigation (not removal): a family of nulls and the
maximum over them (BOUNDED_MATCHING_THEORY §4), plus an empirical gate that is honest about its n.

**F3. Encryption and compression erase content.** [A-07] Beyond the cleartext envelope, no mechanism extracts
structure from pseudorandom bytes. Structure bits are capped by the envelope bits.

**F4. Observational equivalence under any finite window.** [T] Protocols whose observation distributions coincide on
the window are unidentifiable on that window. Widening the window or adding messages is a design choice (I/M), but any
finite window has indistinguishable pairs; tunnelling/multiplexing (L-05) makes some inner protocols invisible to a
first-message detector at every window size.

**F5. Sample complexity of passive learning.** [T][S] Constant-field claims need n ≥ ln(1/δ)/ε independent sources
(Lemma 5); enumerated fields have a recall ceiling 1 − E[N₁]/(n+1) (Lemma 6); n counts independent *sources* (A-03).

**F6. Poisoning is indistinguishable from structure.** [A-14] Consistent crafted structure from many apparent sources
is compressible exactly like real protocol structure; without out-of-band information no learner separates them.

**F7. Learning-class limits.** [T] Gold (positives only), NP-hardness of minimal consistent automata and
inapproximability (L-01, L-02). They bound *search*, not detection: restricted classes and heuristics, no optimality
claim, whatever the matching engine.

**F8. Passive state-machine identifiability.** [T] Needs a characteristic sample; no membership queries (A-08).

**F9. The precision/recall frontier.** [T] At fixed FP, recall ≤ S(A\*(ε)) (Neyman-Pearson). *Reliable abstention costs
recall by theorem*; the cost is not an implementation defect.

**F10. Structure is not a name.** [A-13] A learned class needs an external label.

## 3. Implementation limits found, and the invariant each one protects

The replacement must keep the invariant, not copy the mechanism. Lee's instruction ("replace, do not simply remove")
reduces to this table.

| ID | Limit | Class | Evidence | Invariant it protects | Replacement principle |
|---|---|---|---|---|---|
| I1 | Signatures run only if TCP `Select` returns `Unknown` (161/256 first bytes) or never resolves before `End`; UDP: no candidate or all candidates failed `unknown`, no hint | I | [V-code] `inspector.go:677-690, 905-910`; `datagram.go:289-291, 430-437`; table replay | Authoritative verdicts of dispatched flows stay unchanged; one claimant per flow | **Shadow evaluation** on all flows in a separate experimental channel; authoritative output untouched; disagreements counted (variant B) |
| I2 | Text-route traffic (57 first bytes) and failed parsers never reach signatures | I | [V-code] `failed()`, `inspector.go:603-624` | same as I1 | same; also *Type-I gaps* (selected parser rejected) become observable |
| I3 | Raw patterns need a ≥ 7-byte literal run (3 for text) | I | [V-code] `pattern.go:1153-1158`; `SIGNATURES.md:77` | (a) specificity floor ≥ 2⁻⁴⁵ under uniform; (b) O(len) prefilter `bytes.Contains` before regex; (c) no pathological patterns | Bit-budget under a *robust null* + bounded-cost prefilter (variant C) |
| I4 | Pattern is an unanchored search over the buffer, re-run after every update | I | [V-code] `signatures.go:203-218`; `pattern.go:1122`; `inspector.go:990-1030` | Position/segmentation independence | Fixed-offset/windowed atoms are *stable*: evaluated once, segmentation-invariant |
| I5 | Unknown flows buffer up to `signature_bytes` = 2000 per direction when a set wants `unknown-tcp` | I (M for the existence of some buffer) | [V-code] `inspector.go:916-929` | Memory bound per flow | Retain only P = max offset + width bytes (typically ≤ 64) |
| I6 | First matching signature wins and is terminal | I | [V-code] `inspector.go:1017-1026` | Determinism | Tri-state output with **ambiguity abstention**; experimental, non-terminal |
| I7 | No field-relative constraints; only literal/regex and payload-length comparisons | I | [V-doc] `SIGNATURES.md` contexts; `pattern.go` | Closed, auditable DSL | Typed fixed-offset atoms (INT range, SET, LEN-consistency) with exact certificates |
| I8 | Signature work limit turns `unknown` into `budget_exhausted` | I | [V-code] `inspector.go:1013-1016`, `signatureWorkLimit` | Bounded CPU per flow | Keep a work budget; exhaustion → **abstain**, never match |
| I9 | Inner shift/decrypted phases inherit the set | I | [V-code] `inspector.go:344, 788, 1080` | Uniform semantics | Explicit per-phase scope in the experimental channel |
| I10 | `Feed` doc-comment says signatures are not ported | I (cosmetic) | [V-code] `inspector.go:637` | none | engine-lane cleanup |
| M1 | Window B = `signature_bytes` (2000) / datagram head | M | [V-doc] | Bounded memory/CPU | Choose B and P deliberately; any finite window carries F4 |
| M2 | `MaxUpdates` = 4096, `MaxBytes` = 65 536 | M | [V-code] `contracts.go:218-220` | Resource bounds | Keep; they bound multiplicity N_states |

## 4. Earlier limits (L-nn) reclassified

| L | Class | Note |
|---|---|---|
| L-01 passive identification | F7 | |
| L-02 optimality | F7 | |
| L-03 encryption | F3 | |
| L-04 observational equivalence | F4 | window size is M |
| L-05 multiplexing | F4 / I (window) | |
| L-06 state machines | F8 | |
| L-07 one-sided gap test | F (statistical) | |
| L-08 dependence breaks counting | S | n_eff |
| L-09 code dependence | F (MDL) | |
| L-10 uniform null optimistic | S + F2 | |
| L-11 empirical certificates expensive | S (F2) | |
| L-12 poisoning | F6 | |
| L-13 synthetic circularity | methodological | |
| L-14 representability loss | **I7/I3** (was mis-filed as theory limit) | Now implementation |
| L-15 non-regression ≠ performance | I | measured |
| L-16 gap channel blind to false identifications | I/F | |
| Phase B: reachability (161/57/27/11) | **I1/I2** | |
| Phase B: 7-literal floor | **I3** | |
| T-monotonicity (Lemma 3′) | I4 (the multiplicity arises from the re-evaluation design) | fixed-offset atoms remove it |

## 5. Attribution protocol (how the experiment separates the classes)

Per target protocol p (specs held by the falsifier): the **spec bits** b_spec(p) is computed from a public-spec
structural description (constants, ranges, length-consistency, enumerations) *independently of any mechanism*.
Fundamental detectability: `fund(p) = [b_spec(p) ≥ b_min]` with b_min = log₂(M/ε) (F1), under the robust null.
Measured coverage `Cov_X(p)` for variants X ∈ {A,B,C,D} is whether an *oracle rule* (compiled from the spec
description by each mechanism's compiler, §10 of MVE_PROPOSAL) meets recall and FP gates in variant X.

- **Fundamental loss** = 1 − mean fund(p).
- **Implementation loss of X** = mean fund(p) − Cov_X (expected ≥ 0).
- **Attribution by ablation:** A→B isolates eligibility (I1/I2/I6); A→C isolates matching (I3/I4/I5/I7); D − (B+C−A)
  is the interaction term.
- A protocol with fund = 0 and Cov_D = 0 confirms F1; a protocol with fund = 1 and Cov_D = 0 is an implementation (or
  oracle-compiler) failure to be explained, not a theory result.

Efficiency: η_X(p) = I_rule,X(p) / b_spec(p) ≤ 1, the fraction of the protocol's structure bits the mechanism's rule
actually uses (the same quantity the MDL gain per sample estimates from data). η measures architectural waste directly.

## 6. What this does and does not claim
- It does not claim variants B-D will work; it says their targets are not forbidden by theory (F1) and names what *is*.
- F1 and F2 mean that "removing the safety restriction" is not the goal: the restriction protected a bit floor and a
  cost bound; both are re-imposed in a form that does not depend on literal contiguity.
- The Phase B result "H-COV may stop the original architecture" remains true for variant A only (Lee: not automatically
  the wider programme).
