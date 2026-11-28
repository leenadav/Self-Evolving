# BOUNDED MATCHING WITHOUT A 7-LITERAL FLOOR (Sonnet 1)

Theory for variant C (and, with shadow evaluation, B and D): mechanisms that replace "≥ 7 consecutive literal bytes"
by **certified structure bits** and **bounded cost**, keeping bounded CPU, bounded memory, collision handling and
reliable abstention. Status of each result: **[Derived]** from stated assumptions, **[Established]** standard,
**[Conjecture]**, **[To measure]**. Nothing here has been measured; predictions are in MVE_PROPOSAL §10.

## 1. Setting and atoms

An observation is a byte string w of length n (TCP: the retained head of the first message; UDP: the datagram head).
A **rule** is a conjunction of **atoms**, each over a byte range of w and evaluated in three-valued logic
{T, F, U}, with U = "not evaluable yet" (buffer shorter than the atom's range, or budget exhausted).

| Atom | Predicate | Bytes read | Null probability under uniform bytes |
|---|---|---|---|
| `LIT(o, c)` | w[o:o+ℓ] = c (fixed offset) | ℓ | 256^−ℓ |
| `LITW(W, c)` | c occurs with start in window W | \|W\|+ℓ−1 | ≤ \|W\|·256^−ℓ |
| `SET(o, w, V)` | w-byte field at offset o ∈ V | w | \|V\|·256^−w |
| `INT(o, w, e, [lo,hi])` | w-byte integer (endianness e) in [lo,hi] | w | (hi−lo+1)·256^−w |
| `LEN(o, w, e, δ)` | field = n − δ (message-length consistency), or ≤ cap for streams | w | 256^−w |
| `MASK(o, m, v)` | (w[o] & m) = v | 1 | 2^−popcount(m) |
| `CLS(o, Γ)` | w[o] ∈ Γ | 1 | \|Γ\|/256 |

All atoms with a **fixed offset** are *stable*: once the buffer reaches the atom's last byte, its truth value never
changes as bytes arrive (TCP) and equals its value on the datagram (UDP). Windowed atoms are stable once the buffer
reaches the window end. This is the property the unanchored regex search lacks (I4).

## 2. Structure bits and the exact certificate

**Definition.** For a null Q over strings of length n, the structure bits of a rule ρ are I_Q(ρ) = −log₂ Q(ρ accepts).

**Lemma B1 (additivity on disjoint ranges). [Derived]** If atoms a₁…a_k read pairwise **disjoint** byte ranges and Q
has independent positions (uniform, or the product-of-marginals null of §4), then Q(a₁∧…∧a_k) = Π Q(a_j) **exactly**, so
I_Q = Σ I_Q(a_j). Atoms may be tiny: three 2-byte `INT` constraints with 8-bit slack each carry 3·(16−8)=24 bits; a
4-byte `LEN` carries 32; a 3-byte magic + `LEN` + a 2-value `SET` carry 24+32+(8−1)... in general the bit total is
Σ(8·width_j − log₂|domain_j|).

**Lemma B2 (exact acceptance for overlapping ranges). [Derived]** For any rule compiled to a DFA with s states and any
*position-dependent independent* null (per-position byte distributions q_i), the acceptance probability over length n
is computable exactly by dynamic programming in O(n·s·256). Under a first-order Markov null per position (bigram
tables), O(n·s·256·256) — [To measure]: whether this is needed. This generalises Lemma 2 of the formulation from the uniform null.

**Why not "just count literal bytes".** A literal run of ℓ bytes certifies 8ℓ bits *only under the uniform null*.
Real data have padding, zeros, small enumerations: an atom's real null probability can be orders of magnitude larger.
Hence §4.

## 3. Mechanisms

### M-C1 Multi-anchor (spaced) literals
k short literals c₁…c_k (ℓ_i ≥ 2, even 1 with a mask) at fixed offsets or bounded windows W_i, pairwise disjoint ranges.
- Specificity: I = Σ(8ℓ_i − log₂|W_i|) (windowed) or Σ 8ℓ_i (fixed). Seven consecutive literal bytes are replaced by,
  e.g., 3+2+2 bytes at three offsets: 56 bits, no run longer than 3 bytes.
- Cost: fixed offsets O(Σℓ_i) byte compares; windows O(Σ|W_i|) with KMP or an indexed scan, Σ|W_i| ≤ P chosen at compile time.
- Memory: P = max(o_i + ℓ_i, W_i end) bytes per flow.

### M-C2 Typed-field prefilter (fixed layout)
Conjunction of `SET/INT/LEN/MASK/CLS/LIT` atoms at fixed offsets (the structure that real binary headers have: version,
type, flags, length, reserved-zero, counts). Cost O(#atoms), memory P, **no regex, no scan**. LEN-consistency is the
important new source of bits that the literal rule cannot express. [Conjecture] Most fixed-header binary protocols
carry ≥ 40 typed bits in the first 32 bytes; [To measure] against the specs the falsifier holds.
Stream caveat: LEN against the *message* length is evaluable only at message completion; for a stream the atom is
`advertised length ∈ [lo,hi]` while incomplete (fewer bits: log₂(256^w/(hi−lo+1))) and equality at completion.

### M-C3 Bit-budget composite with a robust null (the actual replacement of the 7-literal rule)
A rule is *admissible* iff **I_robust(ρ) ≥ I_min**, where
- I_robust(ρ) = −log₂ max_{Q∈𝒬} Q(ρ accepts) over a null family 𝒬 (§4) and
- I_min = log₂(R · N_states / ε_flow) (derivation §5).
Admissibility is a compile-time check; it replaces the lexical "literal run ≥ 7" test by the quantity the lexical
test was a proxy for. Rules that were admissible before (a clean 7-byte literal) stay admissible whenever their
robust bits clear I_min; rules the old test admitted for the wrong reason (7 zero bytes) can now be **rejected**.

### M-C4 Bounded sequential walker (optional, for TLV and text; not in the minimum variant)
Skip over ≤ J typed records (type, length) or ≤ J delimiter-separated tokens, then apply atoms at the discovered
offsets. Cost ≤ J·c_step; memory P_J = max reachable offset; all reads bounds-checked; budget exhaustion → U. This
handles variable layouts at a bounded price and moves a protocol from "needs regex" to "needs J steps".

### Prefilter indexing for many rules
R rules share evaluation: build a decision structure over the discriminating atoms (first byte, first u16, length class),
or an Aho-Corasick automaton over anchor strings (O(P + matches) per flow independent of R for the anchor part).
[To measure]: naive evaluation costs ≈ R·c_atom; indexed cost sublinear in R. The experiment measures R ∈ {10, 100, 1000}.

## 4. Robust null family and certificate

𝒬 = { Q_unif, Q_marg, Q_markov } and the maximum over them:
- **Q_unif:** i.i.d. uniform bytes (the old certificate).
- **Q_marg:** independent positions with position-specific byte marginals q̂_i estimated from a large corpus of
  *unknown-path and known-family negatives*; each q̂_i(b) is replaced by its one-sided upper confidence limit (Wilson,
  δ_i with Bonferroni over the atoms used) and smoothed so no probability is below a floor. Lemma B1/B2 give exact acceptance.
- **Q_markov:** first-order dependence between adjacent bytes (captures padding/zero runs); estimated the same way.
Certificate: p_cert(ρ) = max_{Q∈𝒬} Q(ρ accepts), I_robust = −log₂ p_cert.

**What this buys.** A rule made of padding (`LIT` of 7 zeros, `SET` on {0,1}, `CLS` on printable) loses most of its bits
under Q_marg/Q_markov; a rule built from a real magic, a length-consistency and an enumerated type keeps them. This is
the specific defect of the uniform-null certificate found in Phase B (C-11, H-T-11b′).
**What it does not buy (F2).** Q_marg is itself a model; its upper-tail accuracy at probability 2^−40 cannot be verified.
The robust certificate lowers risk and is *conservative by construction* (upper limits, maximum over nulls), but it is
not a guarantee. The **empirical gate** stays: UCL = 1−δ^{1/n_units} on independent unknown-path and known-family negatives.
Rules must pass **both**; the reported FP statement is the weaker of the two.

## 5. Choosing the bit floor I_min (derivation)

Let R rules, N_states distinct evaluation states per flow, and per-flow target ε_flow. By the union bound over rules
and states, FP_flow ≤ R·N_states·p_cert. So p_cert ≤ ε_flow/(R·N_states), i.e.

  I_min = log₂(R · N_states / ε_flow).

- Stable atoms evaluated once: N_states = 1. Unanchored search: N_states up to 2000 (+≈11 bits). Non-monotone rules: see
  Lemma 3′ (MVE §6). UDP flows with k datagrams: N_states = k.
- Example: R = 1000, N_states = 1, ε_flow = 10⁻⁹ → I_min ≈ 39.9 bits. R = 100, ε = 10⁻⁶ → 26.6 bits.
- This is the F1 threshold b(S,r) ≥ log₂(M/ε) with M = R·N_states.
- Contrast: the legacy rule enforces ≥ 56 − log₂(2000) ≈ 45 bits *only for contiguous literals under the uniform null*.
  The principled floor can be lower **or higher** depending on R, N_states, ε and the robust null.

## 6. Cost and memory bounds (per flow, worst case)

| Mechanism | CPU per evaluation | Evaluations per flow | Retained bytes | Adversarial worst case |
|---|---|---|---|---|
| Legacy unanchored regex | O(B·insts) after `bytes.Contains` | up to #updates (nested) | B = 2000 | budget exhaustion (`work limit`) |
| M-C1 fixed offsets | O(Σℓ_i) | 1 (stable) | P | constant |
| M-C1 windows | O(Σ\|W_i\|) | 1 | P | constant (Σ\|W_i\| ≤ P) |
| M-C2 typed fixed layout | O(#atoms) | 1 | P | constant |
| M-C3 admissibility | compile time O(n·s·256) per null | 0 at run time | 0 | compile-time cap (instruction/state caps as in `cost.go`) |
| M-C4 walker | O(J·c_step) | 1 | P_J | J·c_step |
| Indexed R rules | O(P + #candidates) | 1 | P | O(R·c_atom) if all candidates pass the index; capped by the work budget |

Segmentation invariance: stable atoms are evaluated once when the buffer reaches P (or the datagram arrives), so
byte-at-a-time feeding costs O(P) total instead of O(updates·B·insts) (the PRO-170 quadratic seen in the legacy code).
[Derived]. **Memory safety:** every read is `min(offset+width, len(buf))`-checked; an atom whose range is not
fully inside the buffer is U; a rule set's size is bounded at compile time (atom count, window sizes, J).

## 7. Collisions, ambiguity and reliable abstention

Three collisions matter.
1. **Hash/prefilter collisions.** If a hashed prefilter (Rabin-Karp, Bloom, q-gram table) is used it has its own FP
   (≈ entries·2^−h). **Rule:** a prefilter hit is never a verdict; it is always followed by *exact verification of the
   atoms*. Collisions then cost only CPU. To prevent algorithmic-complexity attacks use a per-process keyed hash or an
   exact structure (Aho-Corasick), and cap verification work per flow by the work budget. [Established practice]
2. **Rule-rule ambiguity.** Two classes both accept w. Legacy: first match wins (terminal, confident). New: **abstain
   with the candidate list** if matches belong to different classes; the same class matching twice is one match.
   P(two classes ambiguous under the null) ≤ Σ_{r<s} min(p_r, p_s) [Derived], reported empirically as the ambiguity rate.
3. **Experimental vs authoritative.** The experimental channel never edits the authoritative verdict. For every flow
   the pair (authoritative, experimental) is recorded; disagreement classes: *agree*, *experimental-only*,
   *authoritative-only*, *conflict* (both identify, different classes). Conflicts on authoritative-identified flows are the
   cross-class false-positive measure; they never change an authoritative output.

**Abstention semantics.** Tri-state evaluation (T/F/U) with Kleene conjunction; a rule fires only on T. Outcomes:
`match(class)`, `no-match`, `abstain(reason)` with reason ∈ {insufficient-bytes, budget, ambiguity}. U is never promoted
to T. Cost of reliability: recall lost on flows shorter than P and on budget/ambiguity cases (F9 says some loss is
unavoidable); the experiment reports it separately from FP.

## 8. Shadow evaluation (variant B) and a side effect on certification

Evaluating the experimental rules on **all** flows in shadow mode, whatever dispatch decided, does not change reach
claims for authoritative output. It makes the **known-family traffic a negative set**: dispatched flows (HTTP, TLS, SSH,
SMB, …) become units that can reveal experimental false positives. This addresses part of C-14 (negatives scarcity),
because known-family loopback traffic is abundant. Caveats: they are not representative of the *novel-structured
benign* negatives (N1-N4 of MVE §5.2) and a rule for a novel protocol may never collide with them even if unsafe elsewhere.
Both sets are reported separately.
Cost: shadow evaluation adds per-flow work to **dispatched** flows; stable atoms bound it to O(R·c_atom) (or indexed) with
P retained bytes, so the added cost is predicted to be modest but not zero; [To measure] against the baseline 2.6-3.5 µs/flow.

## 9. Expressiveness map (what each mechanism can and cannot reach)

| Layout class | Example structure | Legacy (A) | C1 | C2 | C3 | C4 |
|---|---|---|---|---|---|---|
| Magic ≥ 7 bytes at start | long banners | yes | yes | yes | yes | yes |
| Short magic + typed header | 4-byte magic, version, type, length | **no** | partly | **yes** | yes | yes |
| Fixed header, no magic, typed fields only | counts, flags, lengths | **no** | no | **yes** | yes | yes |
| Variable offsets (TLV chains, text tokens) | | regex only if ≥ 7 literal | windows | no | yes (if bits) | **yes** (bounded J) |
| Structure only after a negotiation / in later messages | | no | no | no | no | no (F4) |
| Ciphertext after envelope | | no | no | no | no | no (F3) |

[Conjecture] The middle rows are where the artificial loss concentrates. [To measure] by the oracle-rule experiment.

## 10. What can still fail even with the best mechanism
- F1: protocols whose robust structure bits < I_min.
- F2: the robust certificate might be wrong in the tail; the empirical gate may lack units.
- F3, F4: encryption, equivalence.
- The oracle compiler may mis-compile a spec description; that is an experimental defect, not a theory result.
- Budget/abstention costs recall on short flows (F9).
