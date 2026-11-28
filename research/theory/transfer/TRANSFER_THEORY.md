# TRANSFER THEORY (Sonnet 1, track X)

Notation follows `../MATHEMATICAL_FORMULATION.md` (MF): observation space O, model class M of first-message
templates, base code L_0 for models (MF section 3), data cost L(D|M), gain G, uniform-null certificate (MF section 5).

## 1. Reusable structural primitives  [Definition]

MF's segments (CONST, SET, INT, LEN, TEXT, RAW) are the **base vocabulary B**. A **primitive** is a parametrised,
reusable template fragment

  rho = (Theta_rho, f_rho, c_rho, S_rho)

- Theta_rho: parameter space (e.g. widths, endianness, delimiter byte, enumerated tag set);
- f_rho: Theta_rho x (slot fillers) -> template fragment. Slots S_rho take other fragments, so primitives compose
  (a tree-substitution / adaptor-grammar view: Johnson et al. 2007; Dechter et al. 2013 for library learning);
- c_rho: a prefix code for theta.

Examples (all candidate, none assumed to exist in real protocols until measured): `LENPREFIX(w, endian, delta; body)`
length-prefixed body; `TLV(tagw, lenw, endian; value-schemas)`, a repeated (tag,length,value) list; `HDR(magic_len, ver_w,
type_enum, lenfield)` fixed header; `DELIM(d, class)` delimiter-terminated field; `VARINT(base128)`; `TYPEDISPATCH(byte;
case-templates)` one-byte type then per-type body; `BER(...)` ASN.1 tag-length-value.

**Macro vs expressive primitives.** A primitive is a *macro* if f_rho(theta) is already expressible in M (it only
shortens the code); it is *expressive* if it enlarges M (MF's `LEN(delta)` means remaining-length, so per-element
lengths in a TLV list are not in M). The distinction matters: macros can change only L(M) and search; expressive
primitives change what is representable, are harder to attribute, and need engine representability (A-11: the
approved POC lands as signature JSON, which cannot express lengths or offsets). Every result must be reported
separately for macro-only and expressive knowledge bases.

**Codebook.** C = {(rho_i, lambda_i)}, lambda_i = -log2 w_i a prefix code over C plus B (so the base vocabulary stays
available: a mixture, never a restriction). A model with codebook is a derivation tree over C union B;
L(M | C) = sum over nodes of (lambda + L(theta | rho)).

**Reusability.** For a set of protocols P and a primitive rho, the *net description gain* is

  Delta(rho; P) = sum_{p in P} sum_{u in uses_p(rho)} [ c_inline(u) - c_ref(u) ] - L(rho)   (bits),

where c_inline is the cost of the same fragment written in B, c_ref = lambda_rho + L(theta|rho), and L(rho) is the
one-off cost of describing rho itself. rho is **(m, s)-reusable** on P if it is used in >= m families and
Delta >= s. It is **cross-family reusable** only if those families are *lineage-distinct*: no shared specification
ancestry, authors or deliberate backward compatibility (SMB1/SMB2 share constants by ancestry; LDAP and PostgreSQL
do not). Reuse by ancestry is retrieval of content, not evidence of abstraction (L-X-02).

## 2. The knowledge base as a prior

### 2.1 MDL with a learned codebook  [Definition; the objective is two-stage MDL, Rissanen 1983 style]

For sources S = {p_1..p_m} with data D_p and the codebook C:

  J(C; S) = L(C) + sum_{p in S} [ L(M_p | C) + L(D_p | M_p) ] ,   C* = argmin_C J(C; S).

Greedy library learning (accept rho iff Delta(rho; S) > 0, re-encode, repeat) is the practical optimiser
(Dechter et al. 2013; Ellis et al. 2021 for the same idea in program synthesis). It carries no optimality claim: the
underlying problem contains grammar induction (NP-hard in general, L-02). **For a target t:**

  L_t(C) = min_M [ L(M | C) + L(D_t | M) ],   L_t(empty) = the scratch cost (PR #3 objective).

**Transfer gain** Gamma(t | C) = L_t(empty) - L_t(C), bits, *excluding* L(C), which is sunk and amortised. For
deployment accounting, Gamma_net = Gamma - L(C)/N_future; breakeven N_future = L(C)/Gamma. Experiments report
Gamma and the breakeven.

### 2.2 Hierarchical Bayes view  [Definition + Established]

Protocol design is a hyperparameter eta; each protocol model is drawn M_p ~ P(. | eta); data D_p ~ P(. | M_p). The
knowledge base is the posterior P(eta | M_1..M_m) (Kemp, Perfors and Tenenbaum 2007 on overhypotheses; Baxter 1998
/ 2000 on learning an inductive bias). The target prior is the posterior predictive
Q_C(M) = integral P(M | eta) P(eta | S) d eta, and L(M | C) = -log2 Q_C(M). The MDL codebook is the point-estimate
version of the same object; the two coincide when C is the maximum-a-posteriori grammar. I use the MDL form for
construction (it is what a synthesiser needs) and the Bayes form for the theory below.

### 2.3 What can transfer (three channels)  [Definition]

1. **Structure (code-length) channel**: L(M | C) < L(M | empty) for the true model. Lowers the Occam term.
2. **Parameter channel**: informative priors on theta inside primitives or on field kinds (endianness, width 1/2/4,
   whether a field is an enumeration), which act through P(M | eta). Includes ambiguity resolution (4.3).
3. **Search channel**: C orders candidate generation, reducing evaluations to a feasible module (H-X-04). Search can
   speed up with zero change in the argmin.

4. **Content-prior channel** (added after FX-16): a learned prior over literal bytes and small integers (zero padding, 0x00/0x01 versions, printable ASCII, CRLF) lowers
   literal cost without ancestry. It is not covered by the structure-only bound below, and it is also a source of negative transfer on random-looking constants.

A *specific* magic value or value set transfers only by ancestry; the macro-only bound below concerns channels 1-2 without a content prior.

## 3. Upper bound on structure transfer  [Derived, elementary]

Split the scratch model cost of the true model M_t as L_0(M_t) = L_struct + L_content, where L_struct = type tags,
widths, length and size codes, class choices; L_content = literal constants, value sets, ranges. Primitives that are
macros leave content unchanged, so

  Gamma_macro(t) <= L_struct(t) ,    and hence    r_L := L_t(C) / L_t(empty) >= 1 - L_struct(t) / L_0(M_t) .

*Illustration, not a measurement:* MF's code charges 2.58 bits per segment tag. A 12-segment template costs ~31 bits
of tags plus ~40 bits of width/size codes plus literals (a 4-byte magic alone is 32 bits, a 4-value set ~ 40 bits):
perhaps 200 bits total, so L_struct/L ~ 0.3-0.4 and a macro codebook halving structure cost would give r_L ~ 0.8-0.85.
A HDR primitive replacing CONST+INT+SET+LEN (~10.3 bits of tags) with one reference of ~4.6 bits (24 uniform
primitives) saves ~5.7 bits per instance. **So macro-only transfer is predicted to be modest (r_L between 0.75 and
0.95).** This is the most falsifiable structural claim of the track; the decomposition L_struct vs L_content is
cheap to measure on the existing fixtures before any learner exists (see EXPERIMENT_DESIGN, step 0). Large effects
require the parameter or search channels, or expressive primitives.

### 3.1 Correction and measurement (revision 2)
The illustration above is arithmetically inconsistent: the items it lists sum to about 143 bits (71 structure + 72 named literal), a structure share of 0.50, not 0.35 (FX-15). Both
numbers are illustrations. **Measured** (pre-registered method, unchanged after seeing data; `research/experiments/transfer/RESULT_STRUCTURE_SHARE.md`): median structure
share over 11 binary engine families **0.222**, two-stage 95% CI [0.189, 0.278], stable across window, SET cap and LEN detection; **0.326** under an alternative code (3-bit tags, fixed 8-bit integers). The registered prediction (0.30-0.40) was not met under
the primary code, and the share depends on the model code by about 0.1. Implied bounds: r_L >= 0.67-0.79 if all structure vanished (a ceiling) and about 0.84-0.89 if a codebook halves it, so
macro-only transfer is expected to be small (headline: **structure share about 0.2-0.3 depending on the integer code**; the registered code gives 0.222): **r_L of about 0.84-0.93, i.e. at most about 11-16% of model cost**. The earlier range 0.75-0.95 is withdrawn. These are measured on a proxy template of
the first <= 24 bytes of the authors' fixtures, not on a learned model of whole messages (limits in the result file).

## 4. Sample-complexity predictions

### 4.1 Occam translation  [Established, realizable case; MF section 8]
With M consistent on n iid samples and |M_L| <= 2^L, miss rate <= (L ln2 + ln(1/delta))/n. A codebook changes
the description length from L_0 to L_C = L_t(C)-attributable model cost, so the **sample requirement to reach a
target miss rate eps** scales as

  n*(C) / n*(empty) ≈ ( L_C ln2 + ln(1/delta) ) / ( L_0 ln2 + ln(1/delta) ).

Example (arithmetic only): L_0 = 200 bits, L_C = 120, delta = 0.05: (83.2+3.0)/(138.6+3.0) = 0.61. **Revision 2: this is not a prediction.** At miss rate 0.10 the bound needs about 1416 flows (L_0) and 862 (L_C), above any n measurable with 5-64 distinct messages per family, so it is vacuous there and learners sit far inside it (FX-17). Only the ordering (smaller L, faster learning) is kept; the metric is the area under the recall-vs-n curve (EXPERIMENT_DESIGN 4). Caveats: the Occam bound is an
*upper* bound and a learner may be far inside it in both arms; the prediction is about the **ratio**, and holds only
if the learner is Occam-limited. Diagnostic prediction (P-X-01c): across targets, log n*_scratch correlates
positively with L_0 (Spearman >= 0.5). If it does not, the sample-complexity mechanism is wrong regardless of the
headline result.

### 4.2 Information floor  [Established, MF Lemma 5]
Is a field constant? n >= ln(1/delta)/eps independent samples are needed to avoid a false "constant" at
confidence 1-delta (eps = 0.01, delta = 0.05: 300). Transfer cannot lower this *unless* the prior asserts "field
at offset 0 is constant" with enough weight, which converts the data requirement into prior mass and moves risk into
negative transfer (section 6). Real fixtures have 5-64 distinct valid messages per family (BASELINE_REPORT), so the
floor is already exceeded for constancy claims there: the experiment is in the regime where **priors, not data,**
decide structure.

### 4.3 Ambiguity resolution at small n  [Derived]
Let A_n(D) be the models consistent with the n samples. With a hard-consistency likelihood, MDL returns
argmin over A_n of L(M | C). Transfer helps selection iff the KB ranks the true model above its consistent rivals more
often than the base code does. As n grows, A_n shrinks to the observational-equivalence class of M_t (L-X-03), so
**the benefit is a small-n effect: learning curves converge, they do not stay apart.** A persistent deficit at large n
means the KB excluded or mis-ranked the true structure (misspecification), i.e. negative transfer. Prediction
P-X-01d: the relative gap between arms at n >= 4 n*_scratch is < 5%.

## 5. Accumulation curve  [Derived under A-X-01]

If protocol models are exchangeable draws from P(. | eta*) with a d_eta-dimensional regular hyperparameter, the
expected excess code length of the Bayes predictive on the (m+1)-th protocol relative to the oracle P(. | eta*) is

  E[ excess ] ≈ d_eta / (2 m ln 2)  bits  (Clarke-Barron; sequential Bayes redundancy, per added item).

The oracle gain itself is an exact KL:

  Gamma_inf = E_{M ~ P(.|eta*)} [ log2 P(M|eta*) / P_0(M) ] = KL( P(. | eta*) || P_0 )   [Established].

So **Gamma(m) ≈ Gamma_inf - d_eta/(2 m ln 2)**: concave, saturating, with 1/m approach. "Progressive
improvement" is exactly the claim that Gamma_inf is meaningfully above 0 *relative to the existing base code*
and that the curve is still rising in the range an engine will see (m ~ 10-90 families). Alternatives that the
data must discriminate: flat after m = 2 (a handful of universal idioms explain everything, H-X-08 null); linear
(no saturation, would indicate content/ancestry leakage); non-monotone (library bloat: C grows, the cost
log2|C| of choosing a primitive grows, search slows; DreamCoder-style libraries are known to need pruning).
The 1/m form needs exchangeability across protocols, which fails for curricula ordered by cluster (A-X-01, L-X-05).

## 6. Negative transfer

### 6.1 Definitions  [Definition]
NT_bits(t, C) = L_t(C) - L_t(empty); NT_n(t, C) = n*_C(t) - n*_empty(t); NT_time analogously on candidate
evaluations. Negative transfer is any of these > 0 (with a margin set by noise).

### 6.2 A one-bit bound in code length  [Derived, trivial]
Encode a model by a flag bit (1 bit) selecting "via C" or "scratch (base B only)", then its cost under the selected
code. Then L_t^{flag}(C) <= 1 + min(L_t(C), L_t(empty)) <= L_t(empty) + 1. (Same for a Bayes mixture with scratch
weight w_0: excess <= log2(1/w_0).) **This bounds NT_bits only.** It does not bound NT_n or NT_time, because
(a) a lower code length on a few samples can be a *wrong* model the KB made cheap (4.3 run in reverse), and (b)
a larger library lengthens search. These are the substantive risks.

### 6.3 Conditions under which transfer hurts  [Derived / Conjecture as marked]
1. **Misspecified prior**: Q_C(M_t) < w_0 Q_0(M_t), i.e. the target structure is rare under the design distribution
   learned from sources. Large KL(target design || source design). [Derived]
2. **Convention clash**: the primitive exists with different conventions (BER multi-byte tags vs 1-byte tags;
   little- vs big-endian lengths; bit-packed fields). The prior favours the wrong member of an ambiguity set. [Derived]
3. **Homogeneous sources**: all sources from one cluster (all length-prefixed binary), target from another
   (text-delimited): the prior is peaked on the wrong structure. [Conjecture, dose-response test in design]
4. **Spurious or poisoned primitive** from a contaminated source (PR #3 H-T-09 for a single protocol) *propagates* to
   every later target; the damage scales with the primitive's weight w. A KB turns one poisoned input into a systematic
   bias. Needs provenance per primitive (which sources, which samples) and rollback. [Derived mechanism; magnitude is empirical]
5. **Library bloat**: |C| large raises lambda and candidate counts; search time can increase after a critical m*. [Conjecture]
6. **Order effects**: greedy library learning is order-dependent; a poor curriculum fixes poor early primitives. [Conjecture]

Under transfer the quantity to watch is not mean gain but the **lower tail** across targets (worst-case target),
because a deployed engine meets targets of unknown relatedness.

## 7. Transfer cannot weaken certification  [Derived]

The false-positive certificate (MF Lemma 2 plus an untouched empirical negative set, Lemma 4) depends only on the
finished model's accept set, not on its provenance. So with the same constraint C1, a KB-proposed module has the
same certified bound or is rejected. Two consequences. (i) "Without increasing false positives" holds *by
construction* for **certified** modules; empirical FP on a held-out negative set is a check on the certificate's
assumptions, not on transfer. (ii) The cost shows up as **abstention**: a KB biased to generic structure ("4-byte
magic, length, type") proposes broader templates with higher uniform-null acceptance p, which fail I(M) >= log2(k/eps)
and yield no proposal. H-X-06 therefore measures abstention and recall *at fixed certified FP*, not FP alone.

## 8. Identifiability and no free lunch  [Established framing]

No-free-lunch (Wolpert 1996): averaged over all distributions on protocol structure, no prior beats another. Any
transfer result is a statement about the *actual distribution of designed protocols* (conventions, RFC culture,
legacy), not a mathematical inevitability. Passive observation limits remain (MF L-01..L-07): encrypted payloads give
no structure to transfer onto; observational equivalence cannot be resolved by any prior that stays consistent with
the data; transfer reorders the ambiguity set but cannot shrink it.

## 9. Pointers to related work (from memory, unverified; the falsifier verifies prior art)

Multi-task and learning-to-learn theory: Baxter 1998 and 2000 (inductive-bias learning; per-task sample cost falls
as ~ a + b/m), Caruana 1997, Thrun and Pratt 1998, Ben-David and Schuller 2003, Maurer, Pontil and
Romera-Paredes 2016. Library learning and compositional program induction: Lake, Salakhutdinov and Tenenbaum
2015 (BPL), Dechter et al. 2013, Ellis et al. 2021 (DreamCoder), Johnson et al. 2007 (adaptor grammars).
Hierarchical Bayes overhypotheses: Kemp et al. 2007. Negative transfer: Rosenstein et al. 2005, Pan and Yang
2010, Wang et al. 2019. MDL: Rissanen, Grunwald 2007. Protocol reverse engineering (single-protocol, no
accumulation): AutoFormat, Discoverer, Prospex, Polyglot, Netzob (2007-2012 era). Whether any of this already
combines library learning with protocol signature synthesis is **unknown to me**; H-X-11 treats it as unestablished.

## 10. What is not claimed

No guarantee that real protocols are reusable-structure-rich; no guarantee for cross-cluster transfer; no
optimality of greedy library learning; no claim that the Occam ratio predicts a given learner; no claim for
encrypted traffic or multi-message state machines; no claim of novelty.
