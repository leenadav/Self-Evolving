# REDIRECT PROPOSAL: evidence beyond the first message, and a variant E (Sonnet 1, 2026-11-28)

**Status: proposal only, preregistered by the commit that adds it.** No gate, threshold, tier or hash changes; Stage 2 stays blocked. Evidence labels: **[V-code]** read in `protocol-detector` @ `352b00c`; **[M]** measured by another lane; **[T]** derived here; **[G]** guess (priors, not evidence).
Trigger: E0 (PR #17, `e0_census`): 0 of 40 protocols are C-only and `verified`-capable at any N up to 909; the result holds under lenient settings. Protocols with 4 or more rare blocks have a long constant that A already writes as a 7-byte literal; the rest have 1-2 rare blocks. [M]

## 1. What E0 means, and the law that decides everything
Each independent evidence **component** (a rare constant block, a typed field, a relation) contributes at most b(N) = log₂(N / 1.609) verified bits, where N is the number of independent negative units (cgate-v2, v2-F). A rule is `verified` iff **m_eff · b(N) ≥ θ**, with θ = log₂(2R·N_states / ε). [T]

So only four things can change the outcome:
1. **m_eff**, the number of independent rare components per protocol. First-message constants cap it at 1-2 for most protocols (E0). New evidence sources add components.
2. **N**, which more negatives raise but only logarithmically.
3. **θ**, which is policy (R, ε, N_states). It cannot create C-only coverage by itself: at ε = 10⁻³, R = 1 (θ = 11.0) a 1-block protocol still needs N = 3 219, and a 2-block one N = 72, but E0 has no C-only protocol with 2 blocks. At ε = 10⁻² (θ = 7.6) a 1-block protocol needs N = 322. [T]
4. **κ**, the discount for dependence between components of one flow. It is the unknown that decides whether multi-message evidence adds anything. m_eff = m₁ + κ · m_other, and κ is measured, not assumed (§4.4).

Table, smallest N for m_eff components at three policies [T]:

| m_eff | θ = 27.4 (R = 90, ε = 10⁻⁶) | θ = 17.6 (R = 10, ε = 10⁻⁴) | θ = 11.0 (R = 1, ε = 10⁻³) |
|---|---|---|---|
| 2 | 21 593 | 720 | 72 |
| 3 | 909 | 95 | 21 |
| 3.5 | 368 | — | — |
| 4 | 187 | 35 | 11 |
| 5 | 73 | 19 | 8 |

## 2. What the engine sees per flow today [V-code @ 352b00c]
- **One direction, one ordered stream.** `Inspector` is documented as one direction of one ordered stream (`engine/inspector.go:253`). Its fields hold that direction's parser, buffer, observation and budget; nothing in it refers to the opposite direction. `Inspector.Feed` sees only that direction's new bytes (`inspector.go:638`).
- **Both directions meet in one place, and only there.** `session.Manager` keeps a bounded table of `Connection`s; each holds two `Direction`s, and each has its own `reassembly.Stream` and its own `Sink` made by `m.factory()` (`session/manager.go:54-66`, `Open`). `Manager.Feed(source, destination, sequence, payload, now)` (`manager.go:136`) is the single call through which every segment of either direction passes, with a timestamp. A flow-level tap fits there without touching either `Inspector`.
- **The retained windows are already there.** Each direction's `Stream` keeps a bounded initial window (1..65 536 bytes, allocated at most twice the limit, `reassembly/stream.go:27-50, 81`), released on `Close`, expiry or limit. The table is bounded by `maxConnections`, `idleTimeout` and `expiryInterval` (`manager.go:66-100`). A session-level tap can read these windows without new byte memory for the first window.
- **Cross-direction coupling today is minimal and host-driven:** `OpenShift` (an HTTP 2xx answering CONNECT, an LDAP StartTLS success: the peer direction established the boundary) and `LDAPMessageID` (host correlation metadata, never emitted) (`inspector.go:300-330`). No evidence from one direction feeds the other's identification.
- **Unknown path per direction:** after dispatch fails the buffer is `unknownLimit` bytes (`HeuristicBytes` 512, `SignatureBytes` 2 000 per direction; `contracts.go:219-220`); signatures run per direction over that buffer. The `MaxUpdates` 4 096 and `MaxBytes` 65 536 caps bound each direction.
- **UDP is per datagram.** `Datagram.InspectFlow(data, hint, scope, now)` classifies one datagram (`engine/datagram.go:276`); the only cross-datagram state is the optional host-owned QUIC CRYPTO store, keyed by the host's flow identity with idle expiry (`datagram.go:21-28`). Any per-flow combination of UDP is the host's, not the engine's.
- **Existing multi-message parsers:** HTTP/1 continuation and the MQTT parser count transactions per direction (`MaxTransactions` 16); they run only on identified flows.
- **No message boundaries on unknown TCP.** The stream is bytes; "message 2" exists only if a framing is known. A framing-free definition of a **turn**: a maximal run of bytes in one direction between direction changes, in the order `Manager.Feed` receives them.

Consequence: combining the first k turns of both directions is an **additive tap at the Manager**, bounded by existing per-connection windows, not an engine rewrite. What is new is the evidence model, not the plumbing.

## 3. Candidates, ranked by breakthrough potential against cost
Potential = chance of adding `verified` protocols beyond A's reach. Priors are [G].

| # | Candidate | m_eff source | Headroom oracle on existing data (no new traffic) | N needed | Kill criterion | Potential / cost | Rank |
|---|---|---|---|---|---|---|---|
| **1** | **E-a: direction pair** (turn 1 of both directions: server banner or reply constants, echo relations such as ids and sequence numbers) | + s2c first-turn constants, + echo atoms | **E0b census** (§6): spec-only count of components in the first server turn and of echo relations for the 40 protocols; and a flow inventory of existing corpora (which have both directions) | 187 flows at m_eff = 4; 73 at 5 (family-level units) | < 3 of 40 become C-only `verified`-capable at N ≤ 190 with κ = 0.5, **or** the dependence test (§4.4) puts κ ≈ 0 | **High / medium** (new primitives, tap at the Manager, cross-direction null) | **1** |
| **2** | **C+: relation atoms inside one message** (length, count, offset, checksum, arithmetic) | + 1-3 components per protocol for those with relations | E0b census counts relations; the existing `lenrel` in C is a partial instance | same formula; relation events count as blocks, not more | < 3 C-only gained, or a relation's event rate in negatives is common (≥ 5 %) so it carries < 4 bits | **Medium-high / low** (inside C; no architecture change) | **2** (run in E0b with 1) |
| **3** | **E-b: dialogue** (first k ≤ 4 turns, sequence and session invariants) | + later-turn constants, + counters, + turn-length structure | E0b counts turn-2+ components; session fixtures (about 4 sessions per family, 1 055 total, transfer Phase F review) give a first look at dependence | 187 flows at m_eff = 4 | E-a passes census **and** κ ≥ 0.5 required; kill if E-b adds < 1 component per protocol over E-a on average | **Medium / high** (turn construction, interleave sensitivity, N_states) | **4** (after E-a) |
| **4** | **T: triage and discovery objective** (transfer D2): cluster and rank unknown flows for analyst review, no ε budget | none needed | clustering quality of scratch features vs family-informed features on the H4 and loopback mixture | not a verified-bit question | oracle − scratch < 0.10 in ≥ 3 of 4 clusters (transfer review §7) | **High product value / low cost**, changes the claim, not the evidence | **3** (parallel insurance) |
| **5** | **Policy tier** (ε by assumed prevalence; advisory tier) | none; changes θ | table in §1; Q-15 | see §1 | none (a decision for Lee, not an experiment) | **Medium (unlocks labelling only; does not create C-only coverage)** / zero | decision, not ranked |
| 6 | S: size and timing signature | + length and inter-arrival structure | empirical entropy of the first-k length tuple in negatives | N as above | tuple rate in negatives > 1 % → ≤ 7 bits | Low for specificity, relevant to F3 | 5 |
| 7 | H: accumulate evidence over many flows of one source | none | — | — | **Rejected**: repetition by one source is not independent evidence (A-03); the null's unit is the service | — | rejected |
| 8 | X: active probing | membership queries | — | — | **Out of scope** (passive classifier; the passive identifiability limits F7-F8 are by design) | — | excluded |

Ordering reason: 1 and 2 need no traffic to rank (spec census) and reuse C; 3 hedges the programme against the structural limit; 4 is built only if 1 earns it.

## 4. Variant E: session-level evidence in the detector (isolated clone, experimental channel)
E = D plus a **flow-level evidence tap** on `session.Manager` and UDP flow keys. It reads, per flow, the first k turns of both directions and evaluates rules that span turns.

### 4.1 What E sees and keeps (explicit memory and time limits) [G for the values, to be fixed by the census before any run]
- **Turns:** at most `k_turns = 4` (E-a: 2, one per direction), each clipped to `P_t` bytes (≤ 128), total retained ≤ **512 B per flow** plus ≤ 64 B of state (turn counters, lengths, direction flags), freed on `Close`, expiry or the flow's evidence deadline.
- **Evidence deadline:** the tap closes after `k_turns` or after `T_E` seconds of **capture time** (not wall clock), whichever is first; flows that end early are evaluated on what they have (Kleene unknown → `abstain:"too_short"`). `T_E = 10 s` [G].
- **Caps:** per flow on `expmeter` (bytes and work units, `X_flow = 2^16`), engine-wide `E_total`; a refused charge disables the tap for that flow (`abstain:"memory"`) and never touches authoritative credit. State exhaustion is bounded by the existing `maxConnections` × the per-flow cap, because E's state lives inside `Connection`.
- **UDP:** the unit is the 5-tuple pair; turns are datagram runs by direction, same caps, same deadline.
- **Evaluation points:** at the end of turn 1, 2, … k and at close (N_states = k + 1 unless the rule set is evaluated only at the deadline; the choice changes θ by log₂(N_states) and is fixed before any run).

### 4.2 New primitives (cross-turn, typed, no backtracking; still the C language plus a turn index)
`turn(t, dir)`-scoped atoms (const, set, mask, range, lenrel) with fixed turn index; `echo(t₁, off₁, t₂, off₂, w)` (equal fields across turns, field must vary across the positives so it carries entropy); `seq(t₁, off₁, t₂, off₂, w, δ)` (monotone counter); `turn_len(t, lo, hi)` (0 bits under the length-conditioned null, as before). Disjunction stays "several rules, each counted in R". At most 64 primitives per rule, as in design §3.3.

### 4.3 Which safety restrictions of A-D it replaces, and how
| Restriction in A-D | Why it existed | What E does instead |
|---|---|---|
| One message per direction, evaluated independently; flow-level FP = 1 − (1 − p_c)(1 − p_s) ≈ 2p (design §2.5) | independence between directions is unproven | **Conjunction across directions and turns, with the dependence measured:** the flow-level null is `min` of (product of component nulls, the empirical joint rate on negative flows); both reported |
| Cross-direction conjunction "not in this round" | no joint null | joint null by permutation (§4.4); θ recomputed with N_states and the rule's turn count |
| Single evaluation (N_states = 1) | multiplicity | evaluation points counted in θ; either one final evaluation or k + 1 with the term added |
| Window W = 2 000 (B) or P ≤ 320 (C, D) per direction | bounded memory | total ≤ 512 B per flow over turns, charged to `expmeter`; the window sweep stays a separate result |
| Evaluate at the terminal state of a direction | segmentation invariance | evaluate at fixed turn boundaries; tri-state (Kleene) so partial evidence is unknown, never a match |
| Memory per flow = one direction's buffer | `maxConnections` bound | bound kept: E state ≤ per-flow cap × `maxConnections`, with LRU eviction on the engine cap and an `abstain:"memory"` count |
| First-match terminal, authoritative | determinism | unchanged: E is experimental and non-terminal; ambiguity abstains |

**Not replaced, kept as is:** authoritative isolation (byte-identical results and emission index with the flag on and off, G-V1), separate `expmeter`, work-unit-only budgets, the bits gate and the empirical gate on disjoint corpora, `cgate-v2` tiers and θ derivation, ambiguity abstention, labelled-count reporting (VARIANT_DESIGN §11.11), no external or user traffic.

### 4.4 Dependence, the new certificate (replaces the independence assumption)
Within one negative flow the turns share a protocol, so component events are positively correlated in general. E measures it:
- **Cross-flow shuffle test:** pair turn i of negative flow a with turn j of flow b (N(N − 1) shuffles) to get the product baseline; compare with the real joint count on the same flows. Per component pair, the ratio joint / baseline.
- **κ rule:** a pair with ratio ≤ 2 counts as independent; a pair with ratio > 2 is merged into one component (counts once). m_eff is computed on the merged structure.
- The verified label then claims "independence of merged components", the same level of assumption as v2-F, stated.
- Echo and seq relations have a second null: the accidental-equality rate under the shuffle, which is exactly measurable at N(N − 1); the **structural** rate (protocols that echo at the same offsets) still needs the real N flows.

### 4.5 Kill criteria for E (each is checked before the next stage is built)
- **K-E1 headroom:** E0b census gives fewer than 3 of 40 C-only `verified`-capable protocols at N ≤ 190 with κ = 0.5 (or fewer than 6 at κ = 1). Then E is structure-limited too; report it and stop E.
- **K-E2 dependence:** on the shuffle test, more than 30 % of component pairs have ratio > 2 on the existing negative flows and the loopback corpus. Then merged m_eff falls below the census and K-E1 is recomputed with it.
- **K-E3 safety (hard):** any authoritative difference with the flag on (G-V1), any memory or work cap breached, any `abstain` converted to a match, state not freed after the deadline.
- **K-E4 cost:** per-flow retained bytes above 512 + 64, work above `X_flow`, or flag-off overhead outside the run-to-run spread.
- **K-E5 value:** after the E1 corpus (NEXT_STEP_PLAN_NEGATIVES), E adds fewer than 3 `verified` protocols that D lacks; then E is complexity without gain and is dropped.
- **K-E6 sensitivity to interleaving:** the verdict or evaluation changes when concurrent bytes of the two directions are re-ordered within one round trip. Then E-b (turns) is replaced by E-a (first bytes per direction), which has no turn boundary.

### 4.6 Data and N
Units are **negative flows at the protocol-family level** (the same rule as before), with both directions captured; loopback produces them naturally (real client and server software, both sides local). Existing corpora need an inventory first: which H4, H-2 and fixture sets contain both directions of the same flow and how many turns. m_eff = 4 needs 187 flows, m_eff = 5 needs 73 (§1 table); with N_states = 5 evaluation points θ rises by 2.3 bits and the m_eff = 5 figure becomes about 100.

## 5. The other candidates in one line each
- **C+ (relations inside one message):** extends `lenrel`; no architecture change; every relation counts as a block, not extra bits; the risk is that popular framing relations are common in negatives, which the empirical event rate already penalises (v2-B).
- **T (triage):** a different claim; cheap; keeps the programme productive if E0b is negative; it never produces a certified rule and must not be reported as one.
- **S (size and timing):** the first-k length tuple can add a block for protocols with fixed sizes (NTP, 48 bytes) but its null rate in negatives is typically percent-level, so about 5-7 bits at best.

## 6. Preregistered checks (all offline except where marked)
| ID | Check | Owner | Pass condition (written now) | Prior [G] |
|---|---|---|---|---|
| **E0b** | Extension of the E0 census: for each of the 40 protocols a spec reader (fresh agent, public specs only, labelled agent-authored) lists rare components by type: first-message constants (done), relations in message 1, server first-turn constants, echo/seq relations, turn-2+ components. m_eff at κ ∈ {1, 0.5, 0}; N needed; A-expressible flag | spec reader + `specc` | ≥ 3 of 40 C-only `verified`-capable at N ≤ 190 at κ = 0.5 | 0.4 |
| **E0c** | Corpus inventory: which existing corpora hold both directions per flow; count flows, turns, protocol families | engineer | numbers reported; no threshold | — |
| **H-R1** | The census passes (above) | — | as above | 0.4 |
| **H-R2** | Dependence on existing negative flows: ≥ 70 % of component pairs have joint / shuffle ratio ≤ 2 | theory + engineer | as above, needs ≥ 24 flows with both directions (report if fewer: inconclusive) | 0.5 |
| **H-R3** | E-a in the clone passes K-E3 and K-E4 on the 7 474 frozen cases and the Stage 1 scenarios | engineer | zero authoritative difference | 0.9 |
| **H-R4** | After E1: E-a `verified` count exceeds D's by ≥ 3 protocols | falsifier runs, theory reads | ≥ 3, new commitment, one look | 0.25 |

Sequence: E0b and E0c now (no traffic; they decide ranks 1-3 and K-E1); the policy decision on the advisory tier (Q-15) in parallel with them; the E1 corpus only if H-R1 and H-R2 survive; the E-a build in the clone only then; any held-out look needs the falsifier's new commitment.

## 7. What this proposal does not claim
That E will produce a protocol beyond A's reach: E0 says the constants cannot, E0b is what asks whether anything else can. That κ is large: it is the number most likely to kill E. That the values in §4.1 are right: they are sizing guesses the census fixes. That T or the policy tier substitutes for evidence: they change the claim or the label, not the bits.
