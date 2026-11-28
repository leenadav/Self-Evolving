# Variant design: A (baseline), B (eligibility), C (matching), D (B + C)

Sonnet 3, 2026-11-28. **Design only. Nothing in B, C or D is implemented until the theorist and falsifier review this.**
Authorisation: Lee, 2026-11-28 (local research clone, pinned SHA, never push to the original). Evidence base:
`research/results/STAGE0_RESULTS.md`, `STAGE1_RESULTS.md`.

## 0. Ground rules

- **Clone:** `/home/user/research-clone-352b00c`, a copy of `protocol-detector` pinned to `352b00cce317ec513494ce4ce0e93fc25643ba63`, branch
  `research/variants`, **remote removed** (it cannot push). Only patches (`git format-patch`) and results enter this repository,
  under `research/engineering/variants/`. The original repository is never modified.
- **Two output channels.** The authoritative verdict path (`Observation`, events, session records, parity) is unchanged
  in every variant. Experimental detectors write only to a separate `Experimental` result (`ExpVerdict`: rule ids, bits,
  stratum, abstain reason, work used, collisions). It is never merged into an `Observation`, an event, a record or a metric of
  the authoritative path, and cannot change `Terminal()`, budgets or status. A flag (`Config.Experimental`, default off,
  absent from the frozen cases' config) enables it.
- **Hard regression gate for every variant:** with the flag off, the frozen cases (7474) and the Go parity gates are
  byte-identical to A. With the flag on, the **authoritative** channel is byte-identical to A on the same inputs, including
  inner phases (Stage 1 showed the existing signature path breaks this for decrypted plaintext; the experimental path must not).
  Any difference is a defect in the variant, not a result.
- **Dev versus held-out data.** My Stage 0 frame (52 protocols from the public nDPI captures) and the fixtures are **development
  data**. Thresholds are fixed a priori from null-model arithmetic (section 5), **not tuned on the frame**. Every reported
  variant number is flagged "dev"; the falsifier's held-out set produces the claims. I do not see it.

## 1. What each restriction is, and whether it is artificial

| # | Restriction (verified) | Where | Kind | Replacement |
|---|---|---|---|---|
| R1 | Signatures run only when `Select` returns `Unknown` (TCP), or no candidate validated or all returned `unknown` (UDP) | `inspector.go` `unknownObservation`, `datagram.go` | **Artificial** (implementation choice to keep verdicts stable) | Variant B: shadow evaluation at more points |
| R2 | 53 % of unimplemented TCP first messages are routed to the `text` parser; 8 % to a named parser that then rejects | Stage 0 strata | Artificial | B-T1..B-T3 |
| R3 | UDP candidates that fail as `malformed` or `budget_exhausted` never reach rules | `datagram.go` | Artificial | B-U1 |
| R4 | A raw-payload pattern needs a literal run of at least 7 bytes (about 56 bits) | `signatures/pattern.go` | Artificial as a gate; the **underlying need for bits is fundamental** (section 6) | Variant C: information-bits gate |
| R5 | Only first-message bytes, buffer capped at `signature_bytes` (2000) | config | Design scope, not fundamental | unchanged in all variants (state machines are out of scope) |
| R6 | First match wins, terminal | `unknownFrom` | Artificial, hazardous for learning | Variants B, C: all matches collected, abstain on conflict |
| R7 | Matching rule changes the outer flow in inner phases; never-matching set changes decrypted-unknown verdict (Stage 1) | `shift`, `mergeInner` | Artificial defect | experimental path has no merge into the authoritative observation |

## 2. Variant A: unmodified baseline
The engine as built, with the existing signature mechanism (custom signatures, literal run >= 7, unknown-path only). Stage 0
and Stage 1 results are variant A. A is the control for every comparison; the PI's 10 % threshold applies to A only.

## 3. Variant B: expanded eligibility (TCP and UDP evaluated separately)

Mechanism: a **shadow tap** that gives the experimental rule engine a bounded copy of the first bytes at the moment a direction
reaches a terminal state, for the following eligibility modes. The existing signature set (R4 intact) is the matching
engine in B, so B isolates eligibility from matching.

| Mode | Fires when (TCP) | Why |
|---|---|---|
| B-T0 | Select returned `Unknown` (existing eligibility, through the shadow channel; checks that shadow = A) | control |
| B-T1 | Select returned `ambiguous` and the parsers all rejected | 27 of 256 first bytes |
| B-T2 | Select returned `text` and the text route ended `malformed`, `unsupported` or `incomplete` (not `identified`) | 53 % of Stage 0 TCP messages |
| B-T3 | A named parser selected by Select ended `malformed`, `unsupported`, `budget` | 8 % |
| B-T4 | Parser **identified** the flow (authoritative verdict stands) | measures **collisions** only; experimental result recorded as `collision`, never reported as a detection |

| Mode | Fires when (UDP) |
|---|---|
| B-U0 | existing path (control) |
| B-U1 | every candidate ended `malformed` or `budget_exhausted` (Teredo, UFTP, WSD in Stage 0) |
| B-U2 | a validator **identified** the datagram: collision measurement only (DNScrypt vs DNS) |

TCP and UDP are run as separate variants (B-TCP, B-UDP) and reported separately. A, B-TCP, B-UDP, and B-both are four columns.

- **Bounded cost:** the shadow runs only at terminal states (one evaluation per direction per flow), never per update; work is
  charged to the existing `signatures.Work` meter with a per-direction ceiling `MaxSignatureWorkCeiling` (2^28 units) and a
  flow ceiling of its own that is not shared with the authoritative path. Exhaustion produces `ExpVerdict{abstain:"work"}`
  only. No effect on `Terminal()`.
- **Memory safety:** a fixed per-direction capture of at most `K = 256` first bytes (configurable up to 2000), allocated
  once at admission, **charged to `parsing.Credit` / `MaxRetainedPerFlow`**; a refused charge disables the tap for that
  flow (`abstain:"memory"`) and never ends authoritative inspection. Without the flag no byte is copied.
- **Collision handling:** (i) experimental vs authoritative: authoritative wins, collision counted per (rule, family);
  (ii) experimental vs experimental: all matching rules reported (no first-match); two or more distinct protocol ids =
  `abstain:"ambiguous"`.
- **Abstention:** `ExpVerdict` always has one of `match`, or `abstain` with reason in {`not_eligible`, `too_short`,
  `work`, `memory`, `ambiguous`, `authoritative`}. "No rule matched" is distinct from abstention and is reported as `no_match`.

## 4. Variant C: matching without a 7-byte literal run

The seven-byte rule is a proxy for "the match carries enough bits that a random buffer will not match." C replaces the proxy
with the quantity itself, and adds field-aware primitives so that short magics plus typed fields can be expressed.

Primitives (all deterministic, no backtracking, O(conditions) per message, bounded number of conditions):
1. **Fixed-offset constants** `bytes[off:off+len] == value` (len 1..8, `off` 0..63 or from the end).
2. **Masked fields** `(u8|u16|u32 at off) & mask == value`, big or little endian; **range** `lo <= u16 at off <= hi`.
3. **Length relations** `u16|u32 at off + c == payload_length` (framing fields), and `payload_length in [lo,hi]`.
4. **Bounded short literals** (3 to 6 bytes) searched in a window `[a,b]` with `b - a <= 256`, via a hashed multi-pattern
   prefilter (Aho-Corasick over all rules, built once, immutable); each hit must be confirmed by 2. or 3.
5. **Conjunction only** (no regex alternation or repeats): a rule is a list of primitives, all of which must hold.

Gate (replaces R4): a rule is **admissible only if its information content `I(rule) >= theta_bits`**, where
`I = -log2 P_null(match)` computed exactly by composing the independent per-primitive probabilities under a uniform byte null
at the message length (no hidden independence between overlapping primitives: overlapping bytes counted once), **and**
the rule's match count on a supplied negative corpus is at most `ceil(f * n_neg)` (the empirical bound, with Clopper-Pearson
upper bound recorded). `theta_bits = 32` (a priori: P_null <= 2.3e-10 per message; one fewer byte of constant than the
current 56 bits, so any C rule matching more often than an A rule must carry field structure, not luck). Rules between 32
and 56 bits are marked `tier:"experimental_c"` in the result.
The current regex mechanism stays available (so C is a superset of A) with its instruction caps.

- **Bounded cost:** at most 64 primitives per rule, 4096 rules (the existing cap), prefilter built once; per message the work is
  `bytes_scanned` (one pass of the Aho-Corasick automaton over at most `K` bytes) plus `sum(conditions evaluated)`; both
  are charged to the same meter. There are no unbounded constructs, so the worst case is a **static** function of rule-set
  size and K (no 1.2 s amplification as in Stage 1's S2); this is measurable and will be reported (benign and adversarial).
- **Memory safety:** automaton and rule tables immutable and bounded at load (`maxSetBytes` 4 MiB like the signature
  file); per-flow state is only the K-byte capture.
- **Collision handling:** two rules with the same fingerprint (same primitives) are rejected at load as duplicates; two
  rules whose match sets cannot be separated by their primitives (one subsumes the other) produce a load-time warning and
  both-match reporting at run time; a protocol id appears at most once per verdict.
- **Abstention:** below `theta_bits`, shorter than the longest `off+len` in the rule, or work exhausted, the rule is not
  evaluated and the verdict reports `abstain`, never `no_match` (a distinction the current mechanism does not make).

## 5. Variant D: B + C
B's eligibility modes (TCP and UDP separately, plus B-both) using C's matching. Reported as D-TCP, D-UDP, D-both. D must beat
both B and C on a pre-registered measure to be called better than either; otherwise the simpler variant is preferred.

## 6. Fundamental versus artificial limits (to be tested, not assumed)

| Limit | Claim | Test |
|---|---|---|
| Information needed for a bounded FP | a rule that must have P(FP per message) <= p needs about `log2(1/p)` bits of evidence in that message; the 7-byte rule (56 bits) is conservative by about 30 to 40 bits for p = 1e-6 | compute `I(rule)` for the best rule per protocol; fraction of protocols with `I >= 20, 32, 56` |
| Short messages carry few bits | a message of n bytes cannot carry more than 8n bits | share of Stage 0 protocols whose first messages have fewer than 32 bits of constant structure under C's primitives |
| Encrypted or high-entropy first messages | no constant structure beyond framing; no passive rule can separate them from random with the bits available | entropy per byte of unreachable protocols; coverage of encrypted protocols stays at ~0 under B, C, D (prediction) |
| Observational equivalence | two protocols with identical first-message bytes cannot be separated without state | measure how many frame protocols share their best rule with another (collisions) |
| Text routing, malformed rejection, first-match semantics, never-matching-set side effects | artificial | removed by B and C (prediction: reach rises from 40/52 mostly through the 53 % text TCP share) |

Predictions (priors written now, before any variant runs): B-TCP raises T_strict **reach** from 40 of 52 to at least 46 (0.7);
C raises **expressible** share among reaching protocols from 17/40 to at least 28/40 (0.5); D covers at least 30 of 52 (0.45);
no variant covers any of the high-entropy/encrypted protocols (0.9); collisions with authoritative verdicts in B-T4/B-U2 are at
least 100 messages (the DNScrypt-as-DNS case alone is 337) (0.9); and C's per-message cost for the maximal admissible set
is at least 100 times lower than A's worst case at equal rule count (0.8).

## 7. Measurements per variant (all with TCP and UDP split)

1. **Reachable space:** Stage 0 frame protocol coverage (reach, expressible, covered), by transport, per variant, with exact
   intervals. Rerun on the falsifier's held-out set for the claims.
2. **False positives:** on (a) frozen-case negatives (all fixtures of implemented families), (b) implemented-class public
   flows (4769 identified messages), (c) the falsifier's negatives; counts, Clopper-Pearson bounds, per-rule collision table.
3. **Detection coverage:** as in 1, plus per-rule recall by source capture (leave-one-capture-out where a protocol has
   at least 2 captures; otherwise reported "not assessable").
4. **CPU and latency:** the Stage 1 workloads plus the 7474-case replay: p50/p99 per flow, adversarial anchor flows, whole
   replay wall time, versus A and versus the baseline bench numbers; local CPU only.
5. **Memory:** `RetainedBytes` with and without the flag, peak RSS on the replay, rule-set bytes.
6. **Regression:** the hard gate in section 0, on the 7474 frozen cases, the decrypted goldens (**not replayed in Stage 1**; added),
   the inner-phase scenarios of Stage 1 (authoritative channel must be identical in all of them), the Go tests, and the
   parity gates; any difference blocks the variant.

## 8. Order of work after review
1. Apply review comments to this document (no code).
2. Variant B (smallest): tap, modes, collision log; Stage 0 and 1 reruns.
3. Variant C primitives and gate in the clone; unit tests for exact `I(rule)`, no-backtracking property, cost bounds.
4. D = B + C. Reports per variant with TCP and UDP columns.
5. Hand the rule interface and measurement scripts to the falsifier; I do not see the held-out data.
**Synthesis stays gated.** None of the above learns rules; it provides a safe place for rules to land and measures how much
protocol space each landing format can reach.

## 9. Open questions for the reviewers
1. Is `theta_bits = 32` acceptable as an a priori admissibility gate, or should it be the empirical-FP bound alone?
2. Should B's shadow tap also receive the server direction when only the client direction is eligible (current design: each direction independent)?
3. Is a conjunction-only rule language enough for the theory's synthesis step, or does the theorist need disjunctions?
4. Which negative corpus does the falsifier want the C gate to use at load time?
