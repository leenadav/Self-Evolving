# RESPONSE TO THE THEORY CHALLENGE (Sonnet 1, Phase B)

Responds to `research/falsification/THEORY_CHALLENGE.md` (falsifier, Self-Evolving PR #1, commit `449fa73`), items
Q-04/§1 and C-01..C-14. For each: **Concede**, **Narrow**, **Rebut**, or **Partly** (mixed), with evidence.
Evidence tags: **[V-code]** I read it in `leenadav/protocol-detector` at `352b00c` this session (file:line given);
**[V-doc]** read in a repository document; **[B]** background knowledge, unverified; **[U]** not checked.
I also read the engineer's `research/engineering/FEASIBILITY_ASSESSMENT.md` and `BASELINE_REPORT.md` (coordinator
asked for an experiment proposal; both are cited where used). I did not read the falsifier's held-out specs (none are
in the repo) or the other falsification files beyond THEORY_CHALLENGE.md.

## 0. Summary

| Item | Disposition | Result |
|---|---|---|
| Q-04 / §1 (where signatures run) | **Concede, and extend** | Verified in code. Plus three findings the falsifier did not list (§1.2: 7-byte literal rule, UDP path, config defaults). |
| C-10 H-T-10 | **Concede** | Restated as H-T-10′ (final-verdict equivalence for dispatched traffic + enumerated residual-side effects). |
| C-06 H-T-06 | **Concede + narrow** | Feasibility only claimed per stratum; new binding constraint (expressibility) found on top of reachability. |
| C-05 position/multiplicity | **Partly** | Unanchored search confirmed; Lemma 3 as applied to TCP was wrong (nesting is monotone). Corrected. |
| C-11 H-T-11 | **Concede** | Certificate demoted to a correctness check; "informative?" becomes a new hypothesis predicted to fail. |
| C-13 H-T-13 | **Concede** | Contribution claim withdrawn pending prior-art reading; probability lowered 0.5 → 0.3. |
| C-02 H-T-02 | **Concede** | Re-specified as an equivalence test (TOST) with a pre-stated margin and a power requirement. |
| C-01 H-T-01 | **Concede** | Split into an implementation check and a nuisance-structure test; transfer prior lowered. |
| C-03 H-T-03 | **Concede** | AUROC claim dropped; inconsistency acknowledged. |
| C-04 H-T-04 | **Accept** | n_eff reported with every result. |
| C-07 H-T-07 | **Accept, defer** | Test-bed only; not in the minimum experiment. |
| C-08 H-T-08 | **Concede** | Withdrawn for the signature landing (channel unreachable; no M_f). |
| C-09 H-T-09 | **Concede** | Baseline B2 must be Hamsa-style; poison result is a replication of known threats. |
| C-12 H-T-12 | **Accept** | Conformal dropped from the design. |
| C-14 certification data | **Accept** | Claims limited to the bound the available negatives can support. |

Net effect: the surviving core is smaller than Phase A claimed. The engine's signature landing format reaches only
a thin slice of the protocol space, so the first experiment must **measure that slice** before claiming anything
about learning. I rebut nothing outright; two points are narrowed rather than conceded (§2, C-05 and C-13).

## 1. Q-04 and §1: where signatures run

### 1.1 Falsifier's claims, checked
| Claim | Verdict | Evidence |
|---|---|---|
| Signatures consulted only when `Select` returns `Unknown` (or never resolves before `End`) | **Confirmed** | `inspector.go:677-690` (`candidate == Unknown` → `unknownObservation`), `inspector.go:905-910` (`End`, `candidate == ""` with prefix → `unknownFrom`). |
| A selected parser that fails never reaches signatures | **Confirmed** | `failed()` (`inspector.go:603-624`) maps budget/ambiguous/unsupported/malformed to observations with no signature call. |
| 161 / 57 / 27 / 11 first bytes: Unknown / text / ambiguous / named | **Confirmed (table level)** | I replayed the `firstByte` initialiser (`dispatch.go:19-36`): `{unknown: 161, text: 57, ambiguous: 27, named: 11}`. Caveat: `Select` has earlier probes before the table lookup (e.g. digit-prefix/syslog, lines ~240-250); I did not enumerate them, so the counts are per-first-byte table facts, not per-protocol. |
| Never-matching set still changes unknown-flow buffering | **Confirmed, with a config condition** | `DefaultConfig` (`contracts.go:218-220`) has `HeuristicBytes: 512` and no `Heuristics: true`, so by default `unknownLimit = 0` and an unknown prefix finishes immediately (`inspector.go:456-459`, `677-690`). `SetSignatures` raises `unknownLimit` to `SignatureBytes` (2000) when the set `Wants("unknown-tcp")` (`inspector.go:916-929`): the flow then stays `detecting` until the buffer fills or `End`. With heuristics on the change is 512 → 2000 instead of 0 → 2000. An empty set does not change anything (`Wants` is false). |
| Work budget can turn `unknown` into `budget_exhausted` | **Confirmed** | `unknownFrom`, `inspector.go:1013-1016`. |
| A match is terminal and first match wins | **Confirmed** | `inspector.go:1017-1026`. |

### 1.2 Further findings (mine, not in the challenge)
1. **Raw-payload patterns need a 7-byte literal run.** `compileBudgeted` requires a literal run ≥ 7 bytes for raw
   contexts and ≥ 3 for text (`pattern.go:1153-1158`; `SIGNATURES.md:77`). `unknown-req-*-payload` is raw. A
   protocol whose first message has a 2-4 byte magic followed by typed fields has **no 7-byte constant run** and is
   *inexpressible* as a `pattern-match` rule. The only other conditions on these contexts are the integer
   `…-payload-length` comparisons, which cannot express field-relative constraints. So the landing format has
   **two** gates, not one: *reachable* (dispatch returns `Unknown`) and *expressible* (≥ 7 literal bytes, or length
   only). I had named expressibility as limitation L-14 but not as a binding constraint.
2. **Pattern match is an unanchored search** unless the pattern uses `^` (`signatures.go:203-218`,
   `pattern.go:1122` `re.MatchString`); the literal run is first checked with `bytes.Contains`.
3. **UDP is wider than TCP.** `Datagram.unknown` (`datagram.go:55-70`) runs signatures when no candidate validator was
   selected (`datagram.go:289-291`) **or** when every candidate failed with status `unknown` and no hint was given
   (`datagram.go:430-437`). Candidates failing `malformed`/`budget_exhausted` do not. The head is truncated to
   `SignatureBytes`. The UDP side is not subject to the TCP first-byte table.
4. **The Feed doc-comment is stale** ("signatures are not ported", `inspector.go:637`): the code does port them
   (`SetSignatures`, `unknownSignature`). Harmless but it misled at least one reading; flagged for the engine lane.
5. **Parity does not obviously cover any of this.** The frozen answers were recorded without a signature set;
   whether the Go parity harness compares per-event streams or only final status with a set installed is unknown
   to me (the falsifier's E3 question). Until answered, "parity delta = 0" would be *vacuous* for H-T-10.

### 1.3 Restated property (replaces the wording in A-11, MATH §6 and H-T-10)
> **P-ORD.** Unknown-context rules are consulted only when prefix dispatch returns `Unknown` (or never resolves
> before `End`) on TCP, and only when no candidate validator accepted or malformed-rejected the datagram on UDP.
> They are not consulted after a selected parser rejects.

## 2. Item-by-item

### Q-04 / C-10: H-T-10 no-regression  → **Concede**
- The Phase A sentence "signatures are evaluated only after dispatch rejected every family" was a mis-reading of
  "rejected": dispatch *selects*, it does not try. The claim that survives is narrower.
- **H-T-10′ (replaces H-T-10).**
  (i) *Dispatched traffic (outer phase only after round 2; inner shift/decrypted phases move to (ii), see MVE_PROPOSAL §4).* For every observation where `Select` returns a family (TCP) or a validator accepts or
  malformed-rejects (UDP), the **final verdict and all events** are identical with and without any signature set
  [by P-ORD; to be shown by differential replay, not by the existing parity run].
  (ii) *Residual.* The changes on observations that reach the unknown path are exactly this list:
  buffering to `signature_bytes` instead of finishing at 0/512 bytes; `BytesInspected`/intermediate events;
  `budget_exhausted` from the signature work limit; terminal `signature_match` (first match wins). Any other
  difference is a refutation.
  Test = falsifier's E3: replay with (a) empty set, (b) never-matching set wanting `unknown-tcp`, (c) maximal-cost
  admissible set, (d) the synthesized set; compare per-event streams and metrics; count final-status changes.
- **Predictions (pre-registered, before any run).** (i) holds, 0 differences on dispatched traffic: prior 0.95.
  (ii) For fixtures containing an unknown prefix, set (b) changes at least the intermediate observations or
  `BytesInspected` under default config: prior 0.85 (agrees with the falsifier's committed prediction).
  Final-status-only comparison under (b) yields 0 changes: 0.6. These are *three different numbers on purpose*.
- **Registry:** H-T-10 → *Weakened as worded; restated as H-T-10′ (open)*.

### C-06: H-T-06 feasibility  → **Concede + narrow**
- Accept the first-byte stratification. With §1.2 the usable region is `S_A` = {TCP first byte maps to `Unknown`}
  ∩ {message has a ≥ 7-byte constant run, or is separable by length alone}, plus the UDP unknown path.
- Text-first protocols (57 first bytes) are not reachable at all; binary protocols with short magics are not
  expressible. Both are structural limits of *this landing format*, not of learning.
- **H-T-06′.** Feasibility is claimed **only** for `S_A` and reported as coverage = |S_A ∩ targets| / |targets|
  separately from recall/FP inside `S_A`. Prior for ≥ 70 % of S_A protocols meeting (C1)-(C5): **0.6** (kept; the
  7-byte literal rule makes the uniform-null part easy and the empirical FP part the real test). Prior that S_A
  covers ≥ 30 % of an arbitrary set of public binary protocols not in the engine: **0.3** [B, unmeasured].
- Whether text/malformed routes should reach signatures is an **engine-lane decision** (out of this lane, and not
  proposed here).

### C-05: position and multiplicity  → **Partly**
- *Conceded:* the DSL is an unanchored search; my phrasing "fixed-offset-free regex" in A-11 was right, but Lemma 2
  was stated for messages of fixed length n and Lemma 3 for k independent messages.
- *Corrections.*
  1. **Lemma 2 (unanchored).** The accept set of a search rule over a buffer of length n is Σ\*·L·Σ\*. Exact uniform
     acceptance is still a DFA dynamic programme, O(n·s·256), with n up to `SignatureBytes` (2000) for TCP and the
     datagram length (≤ 2000 used) for UDP. Not a new idea; just the right n.
  2. **Lemma 3 does not apply to TCP as written.** The engine re-evaluates the set on the growing buffer after each
     update (`unknownFrom` per `Feed`). "Contains a match" is monotone in the prefix and a match is terminal, so the
     flow-level false-positive probability equals one evaluation on the final buffer (≤ 2000 bytes), not
     1−(1−p)^k. The 1−(1−p)^k law stands for **UDP** where each datagram is separately inspected (repository doc
     `research/protocol/udp-flow-decision.md`, "first identification" kept).
  3. **Specificity floor from the engine's own rule.** A pattern with a plain 7-byte literal run has ≥ 56 bits;
     searched over ≤ 2000 positions the uniform-null acceptance is ≤ 2000·2^-56 ≈ 2^-45. So for pattern rules the
     uniform-null certificate is slack by ~10^13; it **cannot** be the binding part of (C1). (I do not claim this
     for case-insensitive or class-heavy tails; the bound uses only the mandatory literal run.)
- *Rebut-in-part:* the criticism that the certificate "silently inflates bounds" is correct only if the position
  factor is ignored; it is a ≈ 11-bit correction, not a qualitative failure. But it is moot, see C-11.
- Falsifier's E13 (exact probability on random buffers of length 24..2000 vs certificate) is adopted as a unit test.

- **Erratum (round 2, falsifier MVE_REVIEW T-monotonicity; conceded).** "Match is monotone in the prefix" holds only for the
  MONO class (non-negated pattern conditions without `$`, no negation, length conditions only `greater-than`).
  `$` is allowed by the compiler (`pattern.go:448-449`) and `less-than`/`equal-to` on payload length and negation are
  not monotone. For those, FP ≤ min(1, N_states·p) with N_states ≤ min(updates ≤ 4096, 2000). A rule with a non-negated
  ≥ 7-byte literal keeps a uniform-null floor ≈ 2⁻³⁴ even with `$`. See MVE_PROPOSAL.md §6 (Lemma 3′).

### C-11: H-T-11 certificate informativeness  → **Concede**
- Agreement of exact vs Monte Carlo checks code, not value, as stated. With §2/C-05 the uniform-null bound is
  vacuously small for pattern rules.
- **H-T-11′ (code check):** exact DP vs Monte Carlo agree on ≥ 500 random patterns: prior 0.85, *no claim of value*.
- **H-T-11b (informativeness, new, predicted to fail):** the ratio (certified uniform-null FP) / (empirical FP on a
  structured negative set) is ≥ 10^3 for ≥ 80 % of synthesized rules, i.e. the certificate is uninformative.
  Prior that it is uninformative: **0.85**. If so, the binding constraint is the empirical negative set (C-14) and
  the "certified" language in the theory is limited to that.

### C-13: H-T-13 novelty  → **Concede**
- The Polygraph/Hamsa/Autograph lineage already couples signature synthesis to an FP-controlled acceptance step
  (my LITERATURE_REVIEW §4 cites those and the poisoning attacks; the falsifier's additions ProDecoder, LISABETH,
  Van Gundy 2007, RuleAutoPilot, three patents are **[B]/[U] for me**, I have not read them).
- The remaining candidate, exact RE2-acceptance counting under a uniform byte null, is by C-11 a verification trick
  with little value for this landing format. A regression-gated loop is ordinary CI practice (the repository has one).
- **H-T-13′.** Withdrawn as a *contribution claim*. Kept as a question for the falsifier's prior-art work: "does any
  published system provide certified synthesis in a verdict-preserving engine?" Prior that the answer is *no and
  it matters*: **0.3** (was 0.5).

### C-02: H-T-02 MDL vs simpler  → **Concede**
- Prediction (a) in Phase A could not fail; prediction (c) showed only that codes differ.
- **H-T-02′.** Equivalence of MDL-selected and CV/BIC-selected rules within the **pre-stated margin δ = ±2 pp** held-
  out recall at matched empirical FP, by two one-sided tests (TOST, α = 0.05). Required power ≥ 0.8 at the actual
  paired-difference SD σ_d; the sample size needed is n ≈ (z_{0.95}+z_{0.9})²·σ_d²/δ² (σ_d = 0.1 → ≈ 214 independent
  held-out units). **If the number of independent units (n_eff, by source/implementation) is below that, the
  experiment may report the difference with a CI but must not claim equivalence.** Code sensitivity is reported as
  max over codes of |Δ recall|, not as a sign flip. Prior that equivalence holds *and* is testable at the available
  n_eff: **0.35** (testability is the weak part; the loopback test bed gives few independent implementations, C-04).
- Important structural note: within the signature DSL the rule space is nearly the Autograph/Polygraph space
  (literal ≥ 7 bytes plus regex tail). MDL has little room to differ from B1/B2 *by construction*. I now expect
  H-T-02′ to be uninformative about MDL-in-general and informative only about MDL-in-this-DSL.

### C-01: H-T-01 residual structure detectable  → **Concede**
- (a) used structure from the same class (inverse crime); (b) is a unit test of the implementation.
- **H-T-01a (implementation check).** False alarm ≤ 2^-k on ≥ 10^6 uniform trials. Not a hypothesis; a test.
- **H-T-01b (nuisance discrimination).** On structured nuisance residual (cleartext envelope + ciphertext,
  compressed streams, structured benign text/binary) a gain alarm at 20 bits fires at rate ≤ 1 %; on held-out
  structured protocols from the falsifier's set H4/H5 it fires ≥ 90 %. Prior 0.5 (synthetic) / **0.3 transfer**.
- Observation from the engineer's probe [V-doc, FEASIBILITY §3]: with a family routed to `Unknown`, 906/906
  fixtures were `unknown` and 0 other-family fixtures changed. **Gap detection at step 1 is therefore nearly free
  in this engine**; the gap test's marginal value is ranking/clustering the residual, not detecting it. It leaves
  the minimum experiment (§ MVE).

### C-03: H-T-03 calibrated alarms  → **Concede**
- The AUROC ≥ 0.9 statement contradicted my own prediction (b). **Dropped.** H-T-03 becomes only (a) calibration under
  the uniform null: a unit test (as H-T-01a), not a hypothesis. LOFO on this engine: the engineer's throw-away
  `Select` wrapper in a scratch copy worked for 46 directly dispatched families (not text-routed, not datagram)
  [V-doc], so the falsifier's "no switch exists" holds only for those other strata.

### C-04: sample complexity and n_eff  → **Accept**
- Every result is reported with n_eff = distinct *sources/implementations*, and also n_distinct messages (the engineer
  found e.g. LDAP 219 fixtures / 64 distinct bytes strings, PostgreSQL 50/14 [V-doc]); splits are
  leave-one-source-out (A-03). H-T-04 stays as an analysis, not a headline claim; its check (Good-Turing ceiling) needs
  ≥ 3 independent implementations per protocol to be meaningful.

### C-07: H-T-07 first message carries the information  → **Accept, defer**
- Needs full-session data and bias-corrected MI (Miller-Madow or NSB) with intervals. The engineer reports ~4 session
  cases per family. **Out of the minimum experiment**; stays *proposed*, test-bed only.

### C-08: H-T-08 drift as codelength  → **Concede**
- `profile-unsupported`/`malformed` come from a selected parser rejecting; rules cannot see them (§1.1). And the
  engine has no likelihood M_f per family. **Withdrawn** for the signature landing. Retained as a monitoring idea
  that would need an engine change and a fitted family model; out of scope for any near-term experiment.

### C-09: H-T-09 contamination  → **Concede**
- B2 must be a noise-tolerant Hamsa-style conjunction, not "all samples agree". The poison-acceptance prediction
  replicates published attacks (Perdisci 2006 et al.); it is a **threat finding**, not a result about MDL.
  Poison fractions 0.5 / 2 / 10 % as the falsifier proposes. Optional tier in the minimum experiment.

### C-12: H-T-12 conformal  → **Accept**
- Dropped from the design. No further work unless a later experiment shows a need.

### C-14: certification needs more negatives  → **Accept**
- Claim form for any certificate: "UB = 1-δ^{1/n} ≈ ln(1/δ)/n at n *independent* negatives, δ = 0.05". With n = 3·10^3
  the best statement is ≈ 10^-3; ≈ 3·10^4 needed for 10^-4 (Lemma 4). Anything stronger is untestable and is reported
  as *untested*, not passed. Multiple-comparison control: a held-out confirmation set untouched by selection (A-15).

## 3. Net status of the theory after Phase B

- **Surviving, with evidence:** P-ORD (code-verified), Lemma 1 (conditional), Lemmas 4-6, Occam bound (conditional),
  specificity floor of 2^-45 for pattern rules (derived from verified code rules).
- **Reduced:** H-T-06, H-T-10, H-T-11, H-T-02, H-T-01, H-T-13.
- **Dropped or withdrawn:** H-T-03(b), H-T-08, H-T-12; H-T-07 and H-T-09 deferred.
- **The finding that matters most (new):** the landing format is a *gated slice* of the protocol space (reachable ∩
  expressible), and its size is unmeasured. It is cheaper to measure than anything about learning, and it decides
  whether learning is worth studying at all in this format. That is the first thing the minimum experiment measures.

Next: `MVE_PROPOSAL.md` (minimum viable experiment). Updated statuses: `../HYPOTHESIS_REGISTRY.md`.
