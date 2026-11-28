# Variant design, revision 2: A (baseline), B (eligibility), C (matching), D (B + C)

Sonnet 3, 2026-11-28. Revision 1 was `8fc43e6`. Revision 2 answers the falsifier's `VARIANT_REVIEW.md` (V-1..V-16, section 3.4, 3.5) and the
theorist's `VARIANT_DESIGN_REVIEW.md` (M1..M9), and the coordinator's list. **Design only; no B, C or D code exists.**
Authorisation: Lee, 2026-11-28 (local clone pinned to `352b00cce317ec513494ce4ce0e93fc25643ba63`, `/home/user/research-clone-352b00c`,
remote removed, never pushed to the original). Evidence: `research/results/STAGE0_RESULTS.md`, `STAGE0_FOLLOWUP.md`, `STAGE1_RESULTS.md`.

## 0. What changed, and where each review item is handled

| Item | Handled in |
|---|---|
| V-1, M1: shadow has its own meter and credit; cap-edge test | 2.2 |
| V-2, M4: same capture window as A (2000); K sweep separate | 2.3, 4 |
| V-3: B-T4 / B-U2 are measurement modes with a low ceiling | 4 |
| V-4: direction-specific rules, flow-level FP for both directions; server direction yes | 2.5 |
| V-5, M8: refinement / conflict / duplicate taxonomy; adjudication against labels | 2.7 |
| V-6: per-mode negative classes | 2.8 |
| V-7, M2: robust null (min of uniform, marginal, bigram), window positions, set-level budget, derived theta | 5.2, 5.3 |
| V-8, M2.3, M7: gates in independent units; selection and confirmation corpora disjoint | 2.9, 5.4 |
| V-9: hit and confirmation caps and the resulting worst case | 5.5 |
| V-10, M9: `SET` and `CLS` primitives; disjunction only as several rules | 5.1 |
| V-11: exhaustive disjointness against the router's probes | 5.6 |
| V-12: abstention tests; M9 Kleene short-circuit | 2.6 |
| V-13: held-out coverage at a fixed empirical FP limit, per protocol | 7 |
| V-14: D's measure and interaction term; M6 index; shadow-cost budget | 6 |
| V-15, M5: flag-off overhead; byte-identical including emission index; `decision_offset`, eager mode | 2.1, 2.4 |
| V-16: Stage 1 reruns (truncation, non-monotone, STARTTLS engagement, emission index, decrypted goldens) | 8 |
| M3: deterministic rule source (spec-derived compiler) | 3 |
| Falsifier 3.8: any Stage 2 rule restricted to forms with a small static cost bound | 3.3 |
| Coordinator Stage 0 follow-ups 1 to 3 | `STAGE0_FOLLOWUP.md`; numbers used in 7 |

## 1. Ground rules (unchanged in substance)
- **Two channels.** Authoritative path (`Observation`, events, records, parity, metrics) is untouched. Experimental detectors write only
  to `ExpVerdict` (section 2.4). It is never merged into an `Observation`, event, record or authoritative metric, cannot change `Terminal()`,
  authoritative budgets or status, and exists only when `Config.Experimental` is on (default off, absent from the frozen cases' config).
- **Hard regression gate for every variant.** Flag off: the 7474 frozen cases, the Go tests and the parity gates are byte-identical to A and
  the benchmarks show no measurable overhead (V-15: p50 and p99 within the run-to-run spread of three repeats). Flag on: the **authoritative
  channel is byte-identical to A, including the emission index** (which `Feed` call produced each event), the decrypted goldens, the Stage 1
  inner-phase scenarios (`stage1_inner_phases.json`, where the existing signature path is known to diverge) and flows at the credit cap edge.
  A difference is a defect of the variant.
- **Dev versus held-out.** My Stage 0 frame, the fixtures and the public captures are **development data**. Thresholds are derived (5.3), not
  tuned. Claims come from the falsifier's held-out sets, which I do not see.

## 2. Shared shadow infrastructure (B, C, D all use it)

### 2.1 Tap
At the moment a direction reaches a terminal state (or, in eager test mode, on every update), the engine hands the shadow a read-only view of
the captured bytes. Flag off: no byte is copied and no code runs.

### 2.2 Independent meters (V-1, M1)
- A separate `expmeter` with its own per-flow cap `E_flow` (bytes captured and work units) and an engine-level cap `E_total`. It is **not**
  `parsing.Credit`, `MaxRetainedPerFlow` or `signatures.Work`. A refused charge on `expmeter` disables the tap for that flow
  (`abstain:"memory"`); it can never end authoritative inspection and never changes the authoritative credit.
- **Cap-edge test (must pass before B is accepted):** construct flows whose authoritative credit leaves 0, 1, K-1, K, K+1 and 2K bytes of headroom
  (parser buffers filled by the dispatch prefix and by HTTP, DNS-over-TCP and LDAP framing), run with the flag off and on, and require byte-identical
  authoritative results and emission indices. A second test exhausts `expmeter` and requires the same.
- Memory of the experimental path is reported on its own line (`ExpRetainedBytes`) beside the authoritative `RetainedBytes`.

### 2.3 Capture window (V-2, M4)
B uses `W = 2000` (the same as A's `signature_bytes`) so that B-T0 equals A. A sweep over `W in {64, 256, 512, 1000, 2000}` is a separate result.
C and D use `W = P`, the longest offset-plus-length of the loaded rule set (at most 320 without windows), reported against A's 2000.

### 2.4 `ExpVerdict` (separate output channel)
`{ direction, mode, matches:[{rule_id, protocol_id, tier, bits_robust}], result: match | no_match | abstain, abstain_reason, work_used,
decision_offset, eager_decision_offset, conflicts:[...] }`.
- `decision_offset` (M5): the smallest number of bytes after which the rule set's verdict is **determinable** under three-valued (Kleene)
  evaluation of the rules on the prefix (true, false or unknown). In production mode evaluation happens at the terminal state but still records it.
- **Eager mode** (tests only): evaluate after every update; used for the segmentation-invariance test (1-byte feeding versus whole feeding must
  give the same `result` and the same `decision_offset`) and for time-to-decision.
- `abstain_reason` in {`not_eligible`, `too_short`, `work`, `memory`, `ambiguous`, `authoritative`, `below_bits`}.

### 2.5 Direction (V-4, M9)
Each direction is an independent tap with direction-specific rules (a rule names `c2s` or `s2c`). Flow-level false-positive probability is
reported as `1 - (1-p_c)(1-p_s)` (about `2p`). UDP: each datagram is a unit; flow-level is the OR over datagrams (harness aggregation).
Cross-direction conjunction is not in this round.

### 2.6 Abstention and short-circuit (V-12, M9)
`no_match` (the rule set is determinably false on the evaluated bytes) is distinct from `abstain`. A rule whose evaluable primitive already
fails returns `no_match`, not `too_short`. **Pre-registered abstention tests:** (a) a pair of protocols with identical first-message bytes,
(b) encrypted-like (uniform random) input of 50 lengths, (c) inputs shorter than every rule's `P`: each must **abstain or no_match**, never
`match`; report abstention precision and recall on the falsifier's labelled sets and on the equivalent pairs in the fixtures.

### 2.7 Conflicts versus refinements (V-5, M8)
Taxonomy fixed before any result: **refinement** (the authoritative family is a carrier the catalog places the experimental protocol inside:
`dns` ⊃ DNSCrypt certificate exchange, `iso-tsap` ⊃ MMS and S7CommPlus, `tls`/`http` ⊃ applications; table in `research/engineering/variants/relations.json`
and frozen), **conflict** (different families, no carrier relation), **duplicate** (same rule fingerprint). Each conflict is adjudicated against
the independent labels into exp-correct/auth-wrong, exp-wrong/auth-right, both-wrong, unlabelled; **a false positive of the experimental channel is
only exp-wrong/auth-right.** Stage 0 shows what to expect: 223 of 227 authoritative identifications on unimplemented-protocol flows were carrier naming, 4 were errors.

### 2.8 Negatives per mode (V-6)
Eligibility modes get matched negative classes: for B-T1..B-T3 and B-U1 the negatives are messages the parser **rejected** (the 673 unidentified
implemented-class messages, the malformed fixtures of implemented families, and the falsifier's malformed-known class); for the unknown path, unknown-path
negatives (known-family fixtures cut or mutated so they route to Unknown); for B-T4 and B-U2, identified messages (measurement mode).

### 2.9 Units, corpora, bounds (V-8, M7)
Counts are in **independent units**: capture file or source implementation for public traffic, parent message for mutated fixtures. Two bounds are
reported (real units, synthetic clusters), exact one-sided Clopper-Pearson at the set level with Bonferroni over the set's rules and variants.
**Selection and confirmation corpora are disjoint:** load-time gates and rule selection use corpus S (fixtures by parent message and public captures
split by capture hash); the quoted bound uses corpus V that was not used for selection; the falsifier's negatives are used once, after freeze.
With `n` independent units the best statement is about `ln(1/delta)/n`; with fewer than 3000 units 1e-3 is **untestable and reported as such**.

## 3. Rule source (M3)
### 3.1 Spec-derived compiler
Rules come from a deterministic compiler `specc` (frozen and hashed) over **structured protocol descriptions** written by the falsifier, never from
captures I hold: `{protocol, direction, transport, fields:[{offset|window, length, kind: const|enum|mask|range|length_of, value(s)}], message_length}`.
The compiler emits, per mechanism: A: a signature JSON (a literal run of at least 7 bytes if one exists in the description, else `inexpressible`),
C and D: a primitive rule with its robust bits under each null (5.2). This yields `b_spec` (bits the spec itself carries) so loss can be attributed to
the mechanism, the router, or the language (theorist V5, V6, V9).
### 3.2 Interim dev miner
Offset-wise constancy and range miner over my dev messages, labelled **dev**, never used for a claim (the Stage 0 follow-up shows why: it finds header
constants of one capture).
### 3.3 Static cost bound for any later synthesised rule (falsifier 3.8)
Any rule a learner proposes in a later stage must be expressible in the C primitive language (no unbounded repeats, at most 64 primitives, no regex
alternation). The 1.2 s amplification found in Stage 1 is a property of the `.{0,4096}` regex form, and is excluded by construction.

## 4. Variant B: eligibility (matching engine = A's regex signatures, R4 intact)
Modes (TCP and UDP separately: B-TCP, B-UDP, B-both):
| Mode | Fires when | Status |
|---|---|---|
| B-T0 | Select returned `Unknown` | control; must equal A through the shadow (same window) |
| B-T1 | Select returned `ambiguous` and all parsers rejected | production candidate |
| B-T2 | `text` route ended `malformed`, `unsupported`, `incomplete` | production candidate |
| B-T3 | named parser ended `malformed`, `unsupported`, `budget` | production candidate |
| B-T4 | parser identified (collision measurement) | **measurement only**, ceiling `2^20` units per direction, never a production configuration (V-3) |
| B-U0 | existing UDP unknown path | control |
| B-U1 | all candidates `malformed` or `budget_exhausted` | production candidate |
| B-U2 | a validator identified (collision measurement) | **measurement only** |
Cost: one evaluation per direction per flow at the terminal state; work on `expmeter`; ceiling `E_work = 2^24` units per direction for production modes
(the engine's old ceiling of `2^28` is far too large for a path that runs on many flows). Because B uses A's regex engine, the **anchor amplification
(Stage 1: 1.2 s) applies to B** and is reported as B's worst case; B does not claim a cost bound better than A's, only an isolation guarantee.
Memory: `W = 2000` bytes per tapped direction on `expmeter`, allocated at the terminal state, freed on flow close.

## 5. Variant C: matching without a 7-byte literal run

### 5.1 Primitives (deterministic, no backtracking)
1. `const`: `bytes[off:off+len] == value`, len 1..8, `off` 0..63 or from the end.
2. `mask`: `(u8|u16|u32 at off) & mask == value`, either endianness. `range`: `lo <= field <= hi` (over-approximation: the certificate uses the **actual accepted set size**, not the range).
3. **`SET`** (V-10): `u8|u16 at off` in a set of at most 16 values. **`CLS`**: byte class at off. Bits `log2(2^w / |S|)`.
4. `length_rel`: `u16|u32 at off + c == payload_length`. `payload_length in [lo, hi]` carries **0 bits** under the length-conditioned null.
5. Windowed literal (3 to 6 bytes) in `[a, b]`, `b - a <= 256`, found by a hashed multi-pattern prefilter built once (immutable), each hit confirmed by 1 to 4.
A rule is a **conjunction** of primitives; disjunction is expressed as several rules, each counted in `R`.

### 5.2 Robust null (V-7, M2)
`I_unif`, `I_marg`, `I_bigram` are computed separately and reported; the gate uses `I_robust = min(I_unif, I_marg, I_bigram)`, each `-log2` of an **upper
confidence limit** of the match probability under that null:
- `I_unif`: uniform bytes at the message length `n` (the length primitive contributes 0).
- `I_marg`: per-position byte marginals for positions 0..63 estimated on corpus S, per transport and direction, with Laplace smoothing and the upper Wilson limit.
- `I_bigram`: first-order transitions at consecutive positions, same estimation. Overlapping bytes are counted once. A windowed literal pays the union bound over `|W|` positions.
- `length_rel` and enumerated primitives get their bits only from `I_marg`/`I_bigram` (the empirical background), since almost every length-prefixed message satisfies a length relation.
Expected consequence (**not yet computed**; the Stage 0 follow-up only shows that single 7-grams from zero runs hit up to 17 % of negatives): a rule built from seven zero bytes has 56 uniform bits and about 0 robust bits, and is rejected.

### 5.3 Threshold derived, not assumed (V-7, M2.2)
`theta(R, ε) = log2( 2 · R / ε )`: `R` rules in the set (each rule can fire), factor 2 for two directions, `ε` the flow-level false-positive target,
single message (`N_states = 1`). For `R = 4096` and `ε = 1e-6` this is **32.9 bits (gate 33)**; for `R = 100`, 27.6. Windows are already in the bits
(union over positions). The set-level budget is the sum of the rules' robust null probabilities, required `<= ε/2` per direction (V-7). Revision 1's text
"one fewer byte than 56" was wrong (32 bits is three bytes fewer than seven); it is removed.

### 5.4 Two gates, independent
(a) **Bits gate:** `I_robust >= theta` (and the set-level budget). (b) **Empirical gate:** zero hits (or at most `ceil(f · n_units)` with `f` fixed per variant)
on corpus S in independent units, then a Clopper-Pearson confirmation on the **disjoint** corpus V. Neither substitutes for the other (theorist answer to the
open question: use both). Rules between the bits gate and 56 uniform bits are tagged `tier:"experimental_c"`.

### 5.5 Bounded cost (V-9)
Per direction caps: `H_max = 64` prefilter hits, `C_max = 256` confirmations, `X_max = 2^20` primitive evaluations; reaching any cap returns
`abstain:"work"`. Static worst case is the product of those caps (about `2^20` primitive evaluations, expected below one millisecond; **measured, not assumed**)
independent of rule count beyond the prefilter pass over `W` bytes. Tests: inputs built to maximise prefilter hits (many rules sharing one 3-byte literal,
a window full of that literal), the zero-run input, and 4096 rules with 64 primitives each.

### 5.6 Disjointness from the router (V-11)
Promotion condition: an exhaustive symbolic check of every fixed-offset rule against the router's first-24-byte probes (`Select`) lists every byte
pattern routed to a named family that the rule also accepts; a non-empty list is reported as potential refinement or conflict, and rules with a
non-empty conflict list cannot be promoted. This replaces counting collisions empirically only.

## 6. Variant D: B + C
D-TCP, D-UDP, D-both: B's eligibility with C's matcher.
- **Index (M6):** fixed-offset-only rules are grouped by their most selective constant atom `(off, value)` in a trie/hash; rules without any constant
  atom go to a scan list capped at 64 (more are rejected at load). Cost is reported at `R in {10, 100, 1000, 4096}` for both naive and indexed arms.
- **Shadow-cost budget:** work units only, no CPU fraction and no wall clock in the verdict path. Per flow `X_flow = 2^16` primitive evaluations; beyond it new
  flows are tapped with `abstain:"work"` and the event is counted. C's per-direction worst case is bounded by `X_max = 2^20`; D's per-flow worst case by `X_flow = 2^16`. V19 states which cap bounds each measured worst case.
- **D's measure (V-14), fixed now:** primary `M_D` = held-out protocol coverage (rule mined or compiled from training sources, tested on held-out sources)
  at a pre-registered empirical false-positive upper limit (CP 95 % <= 1e-3 where >= 3000 independent units exist, otherwise reported as untestable and the
  limit 1 % of units is used) **and** the cost ceiling (shadow p99 <= 20 us per flow, adversarial worst case <= 1 ms). Reported with the interaction
  `Cov_D - Cov_B - Cov_C + Cov_A`. D is better than B or C only if `M_D` exceeds both by the margin set in section 7.

## 7. Limits (fundamental versus artificial), measurements and revised priors

| Limit | Kind | What Stage 0 follow-up adds |
|---|---|---|
| Text routing, malformed rejection, first-match terminal semantics, never-matching-set side effects (including the decrypted inner-phase verdict change) | artificial | B removes the first three; the experimental channel never produces the last |
| 7-byte run as the only specificity proxy | artificial gate; **the need for bits is fundamental** | on a single-7-gram miner, held-out coverage with 0 negative hits is **6 of 52 (11.5 %)** (aware miner, disjoint negatives) and **2 of 52 (3.8 %)** (naive miner), against 17 of 52 on the same-data check: much of the "reachable" space is header constants that do not generalise or are not specific |
| Information needed for a bounded FP | fundamental | `I >= log2(2R/ε)`; 33 bits at `R = 4096`, `ε = 1e-6` |
| Short or high-entropy first messages; observational equivalence (e.g. NNTP vs FTP, MELSEC vs CoAP: the 4 real errors) | fundamental | to be measured per protocol, not assumed |

**Measurement, per variant, TCP and UDP split:** (1) coverage per protocol: reach, expressible (training sources) and held-out recall at the FP limit; (2) FP per
mode with the matched negatives; (3) cost, memory and latency (flag off, flag on, adversarial); (4) regression gate; (5) abstention tests; (6) collisions by taxonomy.
Rule source: the compiler (3.1) for claims; the dev miner only for development.

**Revised pre-registered priors** (written before any variant runs; they replace revision 1's):
- B-TCP reach rises from 40 to at least 46 of 52: 0.6; **B-TCP held-out coverage at the FP limit rises by at least 5 percentage points** over A's 3.8 to 11.5 %: 0.5.
- C raises held-out coverage at the FP limit by at least 10 percentage points over the aware single-7-gram baseline: 0.4 (Stage 0 follow-up lowers my earlier 0.5).
- D exceeds both B and C by at least 3 percentage points of `M_D`: 0.3.
- Any variant exceeds 50 % held-out coverage at the FP limit on the 52-protocol frame: 0.05 (falsifier: 0.1).
- No variant covers the encrypted or high-entropy protocols: 0.9.
- Experimental-channel conflicts (exp-wrong, auth-right) on the frame: at most 10 messages of the 4769 identified implemented-class messages: 0.6.
- C's measured worst-case cost is at least 100 times below A's measured anchor amplification (1.2 s) at equal rule count: 0.8.
- The cap-edge test finds an authoritative difference in the **revision 1** shared-credit design (not in this revision): 0.8 (this is why the meter is separate).

## 8. Stage 1 reruns required (V-16)
Added to the harness and run before B is accepted: (i) **truncation corpus**: every `Wait`-capable family cut at 1 to 23 bytes; (ii) **non-monotone sets**:
`$`-anchored, `less-than`/`equal-to` on length, negated conditions; (iii) **STARTTLS/STLS engagement check** (assert the inner phase actually ran: look for the
`shift` evidence and inner events), plus the 3 wire scenarios redone; (iv) **emission index**: record which `Feed` call produced each event and compare,
with a chunked-delivery streaming test and no `End`; (v) replay the **decrypted goldens** (`migration/fixtures/golden/decrypt.json.gz`, live-decrypt).
Failure to engage in (iii) is reported as "not exercised", never as zero difference.

## 9. Order of work
1. Review of revision 2 (theorist, falsifier); falsifier supplies structured spec descriptions and the relation table sign-off.
2. Implement `expmeter`, the tap, `ExpVerdict`, cap-edge test and the Stage 1 reruns in the clone (no matcher yet; B-T0 equals A).
3. B modes, then `specc` and C primitives with unit tests (exact `I_robust`, no-backtracking, cap behaviour), then D.
4. Per-variant reports with TCP and UDP columns; hand the interface and scripts to the falsifier.
Synthesis stays gated.

## 10. Open questions
1. Falsifier: format and delivery of the structured protocol descriptions for `specc`; who signs off `relations.json`?
2. Both: `ε = 1e-6` and `f` for the empirical gate; the cost ceilings in section 6 (10 % of baseline CPU, 20 us p99): acceptable or too loose?
3. Theorist: is the length-conditioned null (length primitive = 0 bits) the right convention for UDP datagrams of fixed size?

## 11. Revision 3 addendum (PI conditions, theorist C1–C6, falsifier K-1..K-6 / C-1..C-4)

This addendum supersedes any conflicting text above.

1. **Tap timing (resolved).** The tap copies the first W bytes of each message *live during `Feed`* into a buffer owned by a
   separate `expmeter` (its own per-flow and per-engine caps, independent of `parsing.Credit` and `signatures.Work`).
   Evaluation runs at the terminal event (eager mode in tests, for segmentation invariance); the buffer is freed
   immediately after. `ExpRetainedBytes` is reported as a distribution (p50/p99/max), not a single number.
   Flag off means a nil tap and no allocation. A global factory switched by an environment variable lets the whole existing
   test suite run with the tap on.
2. **Work units only.** No wall-clock CPU budget anywhere in the verdict path. Wall-clock appears only in measurements.
3. **False-positive bound.** The exact one-sided Clopper–Pearson upper bound is reported at the *achieved* number of
   independent units. No relaxation to a 1% target; a bound that misses the target is reported as not met.
4. **`match` verdicts** carry `bits_robust` and `theta`; θ is recomputed for the loaded set.
5. **Relations.** `variants/relations.json` is now generated by `variants/gen_relations.py` from the pinned content pack with
   every wildcard enumerated (http 451 inner applications, tls 442, dns 1, iso-tsap 3, sun-rpc 2, portmapper 1, stun 1).
   sha256 `8cf03b4b6ce63fd0a09bc61ac68faa4d299b4d208b0aae9108d72ee94200daf0` is submitted for falsifier sign-off.
   Caveat: pack application names and nDPI labels differ; unmapped labels are counted as `unlabelled`, never as conflicts.
6. **C gate freeze.** Frozen only after theorist C1–C3 (pooled marginal and q-gram null, empirical length-relation null,
   work units) are settled. Until then no C number is shown.
7. **Pre-number tests** that must pass before any B or C number: cap-edge (credit headroom 0, 1, K−1, K, K+1, 2K and expmeter
   exhaustion), truncation corpus (1–23 bytes), non-monotone sets, STARTTLS-engaged assertion, emission-index comparison
   (chunked, no End), decrypted-golden replay, flag-off overhead (three-repeat spread).
8. **Reporting.** Coverage per protocol with the number of independent captures; a single capture is labelled
   same-capture generalisation and multi-capture results are a separate line.
9. **Evaluation data.** Variants run only on the falsifier's third held-out commitment after it is published.
10. **Separability.** Acceptance logic lives in `exp/accept` with no dependency on variant code, so a contract-track verifier
    can reuse it.
11. **Reporting requirement (PI, falsifier).** Every report states the unlabelled count next to the headline figure, and a
    worst-case FP figure that treats every unlabelled flow as a conflict (exact bound at the achieved unit count).
    A report without both is incomplete.

## 12. C-gate freeze (implements `research/theory/C_GATE_NULL_SPEC.md`, PR #3)

Code: `variants/clone_patches/internal_exp_cnull/*.txt` (package `exp/cnull`). Hash manifest `variants/clone_patches/C_GATE_FREEZE.sha256`
(sha256 of the manifest: `4bc879b2bb640e3a2f3dc876c0c5f11d41d8c0d74e5aa76391f1bd6e3aac9988`).

Worked checks (spec section 4), as unit tests, all passing under `-race`:
1 seven zero bytes: I_unif 56, I_robust under 5 (rejected at theta 32.9); 2 never-seen 4-byte magic: exactly 32 bits, no rejection;
3 windowed `GET`: 6.38 bits, bound by the event/trigram null (the order-2 model already absorbs the frequent `GE`→`T`, so the excess
test itself does not fire; the spec's "about 6.3" holds); 4 rare 6-byte window: not rejected, at least 35 bits; 5 padding-then-field:
under 2 bits against 24 uniform; 6 consistency: 300 random rules (const, set, window, length relation, two-atom), none with any null above I_unif, results deterministic.

Implementation findings to carry into the review:
- **Marginals use the section-2 excess test, not a bare upper limit.** A bare Wilson UCL on a never-rejected position marginal
  costs about 3.6 bits on a 4-byte magic at N=3000 (28.4 instead of 32) purely from sampling noise, which would reject a legitimate rule. The spec's
  "estimates by section 2" is implemented as written: 2^-8 stands unless the cluster Poisson tail over units is below 1e-3.
- **Simplification.** For marginal/conditional cells a rejection takes the larger of the pooled-message Wilson limit and the unit-level
  Wilson limit; the unit bootstrap (B=1000) is used for atom and block event rates only. This is the one departure from section 2 and is open to the theorist.
- Independent-block multiplication is assumed (spec section 6, limit ii). Set atoms overlapping Const bytes are treated as independent.
- `length_bits` (optional tier) is not implemented; `payload_length` ranges carry 0 bits.

Freeze checklist: implemented 2-5 (done); six checks as tests (done); `I_robust <= I_unif` on every loaded rule: tested on 300 random rules,
and enforced at run time by `CheckLoaded` (no mined rule set exists yet, so this check has not run on real rules); partition frozen as the
function `InS` with salt `cgate-v1` (the corpus listing and the resulting S/V split are hashed when the first run is recorded, theta_used
is recorded per loaded set); then the gate is frozen at the manifest hash above. Any later change to these files is a new gate version.

## 13. Window-size interaction note (transfer-track finding: 24-byte template window binds; analysis only, nothing changed)

Checked against the design and the frozen C gate; no code or gate file was touched.

1. **No 24-byte limit in B, C or the null spec.** B captures `W = 2000` (equal to A's `signature_bytes`); C and D use `W = P`, the longest
   offset-plus-length of the loaded rules, at most 320 without windows; windowed literals span at most 256 positions. The Stage 0 7-gram measurement
   searched the whole payload. The 24 bytes are the router's `Select` probe window, which B's eligibility modes bypass.
2. **Null spec and position 64.** Position-specific marginals and bigrams cover positions 0 to 63; positions at or beyond 64 use a pooled,
   position-agnostic model. That is conservative (it can only lower bits, never above the uniform null), but it can under-credit a genuine fixed-offset
   constant at offset 64 or beyond (a kerberos or smb field deep in the message), which would then fail the 33-bit gate although it is specific. This is
   a limit of the null, not of the matcher, and it is open: a per-offset model beyond 63 needs more units per offset than a pooled one. Not changed.
3. **Router-disjointness check is a 24-byte check.** The promotion condition (section 5) enumerates byte patterns over the router's first-24-byte probes. For
   a rule whose atoms lie beyond byte 24, that symbolic check is vacuous, because the router does not read those bytes, so a collision with a named
   family is detectable only through the empirical conflict taxonomy (section 2.7) on labelled data. Datagram probes read further than 24 bytes for some
   families (for example SIP and QUIC), and those are not covered by the symbolic check either. Any C or D result for rules with atoms beyond byte 24
   must say that its collision evidence is empirical only.
4. **C's own ceiling.** `P <= 320` is a design cap of C, not a mathematical limit, and C has no window sweep; B has one (`W` in 64 to 2000). Protocols whose
   distinguishing structure lies beyond 320 bytes are unreachable for C and D by construction. Proposed (not done): add a C sweep over `P` in {64, 128, 320, 1000},
   at a cost of more atoms per rule and more work units, reported as a separate result.
5. **Theta and the bits side** do not depend on the window except through the union bound for windowed literals, which already charges for `|W|` positions.

## 14. Collision marking beyond the probe window, and the null-conservatism diagnostic (rulings: falsifier on item 2, theorist D-013 on item 1)

**Probe reads.** `variants/probe_reads.json` (sha256 `f31189fe1e723c265050121e5cd756c923b2821ebcdba8fd2f51a02a4513ba49`) lists the maximum read offset of every router
probe, extracted by hand from the pinned source: the TCP router reads at most byte 23 (`Lookahead = 24`); the datagram probes range from byte 0 to byte 239
(dhcp), with `sip` scanning up to 8192 bytes, `tuya-lan` also reading the last 4 bytes, and several probes also comparing the message length. The fixed-class entries are pinned
by `TestProbeReadsFixed` (flipping a byte after the stated offset must not change the probe; flipping the byte at it must). That test already corrected one entry: `quic` reads up to byte 4 with a
minimum length of 7, not byte 6.
**Marking rule.** A rule is marked `collision: symbolic` only if, for every probe, either the rule's fixed bytes contradict the probe's guard (the probe cannot fire on any
message the rule accepts) or the probe is fixed-class and the symbolic check ran up to the larger of the probe's and the rule's maximum offset. Every other rule is marked
`collision: empirical-only`, and a rule with an atom past the probe window of any probe it is not excluded from cannot be promoted. Length-class probes are checked with the message length free,
which over-reports potential collisions and never hides one; end-anchored and scan probes are never discharged symbolically.
**Diagnostic.** For each oracle rule the harness reports I_unif, I_robust, and I_robust with atoms starting at offset 64 or beyond reset to uniform (`cnull.Diagnose`, additive file,
frozen gate files unchanged: all five manifest hashes verified). `null-conservatism loss = I_reset64 − I_robust` is reported separately from fundamental loss (what the data lacks) and mechanism loss (what the matcher cannot express).
No oracle rule set is loaded yet, so the diagnostic has been tested only on synthetic corpora.

## 15. Findings from building the B evaluator (supersedes section 11 item 1 where they differ)

1. **The tap evaluates when the window is full or the stream ends, after the authoritative outcome is armed, not at the authoritative terminal.** With no
   signatures loaded the engine reaches Unknown at byte 24 and stops reading, whereas A's unknown buffer keeps filling to `signature_bytes` (2000). Evaluating at the
   authoritative terminal gave B-T0 only 24 bytes and made it disagree with A on 7-byte segments. The tap now keeps capturing after the authoritative terminal. Consequence for
   cost: a tapped flow holds up to W bytes of shadow memory until the window fills or the flow ends, and `ExpRetainedBytes` must be reported as a distribution over flow lifetimes.
2. **B-T0 equals A** (400 of 400 messages, 73 to 118 matches depending on the set, whole-message, 7-byte and 1-byte segments) for monotone sets; the shadow never changed an authoritative
   result. The first version of the T0 rule missed A's short-prefix-at-End path (dispatch never resolved); fixed and covered by the test.
3. **A is segmentation-dependent for a non-monotone set.** With an exact-length rule A matched on an intermediate buffer length: A and B-T0 differ on 191 of 400 messages under 1-byte segments,
   0 of 400 under whole-message and 7-byte segments. This is a property of A's evaluate-after-every-update, first-match-terminal semantics, not a shadow defect; B's single evaluation removes it
   and C and D (decision offset by Kleene evaluation) are segmentation-invariant by construction. Any B-versus-A comparison on a non-monotone set must say which segmentation it used.
4. Eligibility for B reads an `Auth` record (status, route, unknown-path flag, parser failure kind, datagram length) filled by the engine at the terminal event; nothing in it changes an authoritative result
   (the whole engine suite passes with the tap off and with `PD_EXP_TAP=1`).

## 16. Frozen build (`variants/FREEZE_MANIFEST.json`, sha256 `62280918cd6d09c4a5409c0989caf78f4996cdceb44c166090aadb042fd7fd61`)

One binary, `variants/build/expvariant-linux-amd64` (sha256 `5e390c5ab2d982ba07cd7e80bacaae3868a747e67473f5e1e2c3109114201c07`), two reproducible builds with the same hash. Each variant's identity is
`sha256(binary hash, newline, variant name)`. Source: the clone commit in the manifest plus `clone_patches/full_clone.patch.txt` against the pinned base. Usage: `RUNNER_README.md`.
Variants: A; B-T0..T4, B-U0..U2; C at W = 64, 128, 320, 1000; D; NEG (negative control).

Choices made while building that the reviewers should check (nothing run on held-out data):
- **C and D eligibility.** C fires where A's unknown path fires (T0, U0); D fires on B's production modes (T0 to T3, U0, U1) with the indexed matcher; the index groups rules by their first constant atom and refuses a scan list over 64.
- **Window literals** are found by a direct scan, charged in work units (window width per literal), not by the multi-pattern prefilter of section 5.1. The hit cap (64), confirmation cap (256) and work cap (2^20) are enforced as designed; the prefilter is an optimisation, not a semantic difference, but it is a departure from the design text.
- **Gate at load.** theta is recomputed from the number of candidate rules after the window cap; a rule is admitted only if I_robust is at least theta, it has no match among V negatives, and the sum of p_cert stays within eps/2. Rules beyond the window cap are reported `outside window`, rules the description cannot express are `unsupported`, and A and B report rules without a 7-byte run as `inexpressible`.
- **NEG** is my reading of "negative-control variant": variant C with all three gates off. If the falsifier means a different control, it needs a different build before any run.
- **Multi-byte fields and from-end atoms** are costed by the section-5 event-rate test in an additive file (`cnull/field.go`); the frozen C-gate files are unchanged (manifest hashes verified). Independence across blocks is assumed, as in the spec.
- **A** is the authoritative engine with the compiled signatures; its experimental result is its own signature match. All variants run with `retain_contexts` on so authoritative results are comparable.
- **Multiple protocols matching** abstain (`multi-protocol-match`) and list every matching rule.

Tests that pass before any number is shown: cap-edge and meter exhaustion; truncation of 1 to 23 bytes through the engine for B, C, D and NEG (a rule matches exactly when the prefix holds what it needs); non-monotone sets (A is segmentation-dependent, B and C are not); STARTTLS engaged (the shift is asserted, the window holds bytes after it, the flow is ineligible for D);
emission index (chunked, with and without End, tap on versus off: identical events and revisions on 153 flows); decrypted-golden replay (identical); cmatch truncation, from-end, endian, caps and index-equals-naive on 200 random sets;
specc refusals; segmentation invariance of every experimental verdict (whole, 1, 7, random split). Whole Go suite: 47 packages pass with the tap off; the 44 packages under `internal/` pass with `PD_EXP_TAP=1` (the switch only affects the engine package's tests).
Flag-off overhead: identical allocations per operation (4945) against the pinned base; time per operation is inside the machine noise (six interleaved runs each, medians 1.35 ms pinned and 1.26 ms clone, spread about 20%), so no overhead is resolvable here and none is claimed.

## 17. v2 build: status fix, A-ANCH, ALL variants, dev evidence

Build `variants/build/expvariant-linux-amd64-v2` (manifest `FREEZE_MANIFEST_v2.json`, clone commit 53cd65e). It
fixes the stale TCP `Auth.Status` and the unarmed end paths found while reading the oracle run (v1 B-T2/B-T4/D
TCP eligibility affected; H3 not re-run, falsifier to decide), and adds A-ANCH, C-ALL/D-ALL/NEG-ALL, `bench` and
`diag`. Dev results, G4 tests and the deep-offset table: `research/results/dev_oracle_v2/RESULTS.md`.

## 18. IRobust and the displayed terms (H4 per-rule table anomaly)

`IRobust = -log2 max(p_pos, p_bigram, p_event)` over the single-byte atoms (rule.go `Evaluate`; `IUnif` enters only as
a floor). For a rule that also has field atoms (multi-byte enum/range/mask, length_of, from_end), `EvaluateWithFields`
multiplies in each field's robust probability and floors at the rule's uniform probability. It updated `IUnif` and
`IRobust` but left `IPos/IBigram/IEvent` as the single-byte parts and forced `Binding="event"`. So IRobust exceeded
the minimum of the displayed terms by exactly the fields' bits: a reporting artefact, not a gate defect (spec
section 3 composes disjoint blocks by product). `EvaluateWithFieldsReport` (additive) adds the fields to each
displayed term; on the 54 oracle rules IRobust, PCert and IUnif are identical, and min(terms) = IRobust for all 54.

## 19. cgate-v1 known departure: double count at offsets >= 64 (PI review of e198534, item 2)

Confirmed. For p >= PosMax, `kBiCtx(p, prev)` and the pooled backoff `kBiCtx(PosMax, prev)` are one key, so each such byte is
counted twice in `ctxN`, `cnt` and `ctxMu` (`doublecount_test.go`: pooled order-1 total = n(L-1) + n(L-64) on a 100-byte
corpus, not n(L-1)). `ucnt`/`ctxU` are sets and unaffected. A larger n tightens the Wilson term and a larger mu weakens the
excess test, so the direction is anti-conservative (more bits), as the review says. Reach: bigram nulls at p >= 64 and the
trigram backoff (the pooled order-1 key is shared). The point estimate cnt/n is unchanged.

Effect measured on the 54 dev oracle rules with a candidate `cgate-v2` (patch in `clone_patches/cgate_v2_candidate/`, not
frozen, not in any frozen identity): **2 of 54 rules change**, both downward: TINC#0/tcp 31.98 -> 29.04 bits and WSD#0/udp
47.73 -> 41.64; both stay above theta 26.7, so no dev admission changes. The two deep-offset rules (DHCP, SMB2) are
unchanged. Whether any H3 or H4 verdict moves is **not established here**: I do not hold those compiled sets or training
corpora. In the falsifier's H4 table the 26 rules at theta have IRobust 32.8 or more (smallest margin 6.5 bits to theta
26.3), the largest dev change is 6.1 bits, and most H4 binding terms are `pos`, which this does not touch; this makes a flip
unlikely but it is a reading, not a result. To settle it the falsifier re-runs specc with the candidate on the H4
description and training set. No in-place change to `cgate-v1`; adopting the fix is a `cgate-v2` decision (D-013 route).

## 20. cgate-v2 freeze (D-025, D-026; falsifier's eight conditions, PR #12)

Implemented in the isolated clone on branch `cgate-v2` (commit cd59946), as **additive files**: the v1 gate files are
byte-identical to `C_GATE_FREEZE.sha256`. `specc -gate v1` (the default) is byte-identical to the pre-v2 compiler on
50 of 50 dev descriptions; `specc -gate v2` selects cgate-v2. Hashes: `variants/cgate_v2/CGATE_V2_MANIFEST.json`
(binary 0bfb334a…917c, gate-file list 6536e6dc…3d6d, patch f4531262…817c). The freeze record is published before any
v2 score on H3, H4 or H-2 exists; I have scored nothing on those sets.

**What the gate does.** Counts once per key (v2-E). Each rule is evaluated twice: assumed (v1 values with v2-B, v2-C)
and verified (every standing component at max(p_a, p_ver), p_ver = min(1, lambda80 / N_eff), N_eff = 0 gives p = 1).
`I_verified = min(I_unif, I_pos,ver (cell reading), I_bigram,ver, I_event,ver (block reading))`; all are reported with
per-component N_eff, mu, k*, lambda80, p_ver and the label. Tiers: `verified` (I_verified >= theta), `cell-verified`
(I_pos,ver >= theta > I_verified), `assumed` (only I_assumed >= theta). Admission by the variants uses I_verified only.

**Conditions.**
1. Ruling: v2-F (spec, D-026); implemented as above, readings and I_bigram,ver reported.
2. Double count: v2-E; `TestV2CountingInvariant` pins pooled marginal = nL, order-1 = n(L-1), order-2 = n(L-2) and that
   v1 differs by exactly n(L-64) at order 1.
3. Per component report: `Comps2` (components) and `Cells` (byte cells) in every v2 rule; tier per rule.
4. Unit tests: the six checks (`TestV2SixChecks`, both modes); k* and p_ver pinned: N=19 k*=3 2.15 bits, N=14 k*=3
   1.71, N=10 k*=2 1.74, rare 2^-32 atom at N=19 k*=1 3.56 (`TestV2PVerPinned`; these equal the falsifier's own
   reproduction); `TestV2OrderingOfBits` (I_verified <= I_assumed <= I_unif, I_verified = min of readings).
   **For the 90 H-2 and 41 H4 rules** the same invariants plus v2 <= v1 are checked by `expvariant gatecheck -v1
   <compiled v1> -v2 <compiled v2>` (exit 1 on a violation). I hold neither set, so the falsifier runs it; on the 54
   dev oracle rules it reports 0 violations (counts only, no bit values published here).
5. Controls (`TestV2Controls`, with the theorist's correction): at N = 19 a 16-byte planted constant is `cell-verified`
   and not `verified`; a 36-byte constant is `verified`; the common-framing rule (shared 4-byte header plus a length
   prefix) is rejected at both tiers; a 16-byte constant at N = 200 is `verified`. **Borderline, not as D-026 says:** at
   N = 184 four blocks give I_verified 27.35 against theta 27.42 (R = 90), so a 16-byte constant is `cell-verified`
   there, not `verified`; N = 190 or more is needed. The arithmetic is 4 x -log2(1.609/184).
6. Sensitivity statement: as D-026 item 6; unchanged by the implementation.
7. Predictions: registered by the falsifier and the theorist before this freeze; none altered.
8. Hash: this section and the manifest.

**Version notes (v2-D, each numbered; also embedded in every v2 compiled set as `gate_notes`).**
N1 count once per key. N2 a standing component is verified at max(p_a, p_ver); N_eff = 0 verifies nothing (a rule whose
atoms lie where S has no data gets 0 verified bits there, which is the formula, not an addition). N3 length_rel is
max(p_a, UCL) in both modes, UCL = max(unit-level Wilson, message-level Wilson, bootstrap); the spec's "about 14.6 %"
at N = 19 is the exact zero-hit bound, Wilson at the rule's delta share gives a somewhat larger p (fewer bits).
N4 multi-byte fields take the max over analytic, Q_pos sum, Q_bigram sum and Q_event; ranges wider than 4096 values and
from_end fields have only the analytic and event nulls. N5 the I_verified and tier rules. N6 `I_rule,event` (the
rule's own event rate on S, diagnostic, no gate role) is **not implemented**.

**Disclosure.** Before the hashes were taken I ran the invariant check on the 54 dev oracle rules (to find defects, not
to score). The gate code did not change after that run. The only edit before the freeze was making the notes list
unexported (a repository test forbids exported slices). No v2 number on H3, H4 or H-2 exists.
