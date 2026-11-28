# Theory challenge (Phase B)

Target: `research/theory/` on branch `claude/project-thread-mz875z` (Self-Evolving PR #3), read in part: RESEARCH_HYPOTHESES.md, ASSUMPTIONS.md, OPEN_QUESTIONS.md. THEORY.md, MATHEMATICAL_FORMULATION.md and THEORETICAL_LIMITATIONS.md were **not** read this round, so every challenge to a lemma or bound below is about how it is used, not about its proof.

Evidence labels: **[V]** read this session in a source file or fetched text; **[B]** background knowledge, unverified; **[U]** not found / not read. Code facts cite `leenadav/protocol-detector` at commit `352b00c` (files `go/internal/engine/inspector.go`, `dispatch.go`, `signatures_test.go`).

## 1. Q-04 answered: where signatures actually run (TCP)

The theory's ordering property is "unknown-context signatures are evaluated only after dispatch rejected every family" (A-11, H-T-10). The code says something different and narrower.

**What the code does [V].** Dispatch is *selection by prefix*, not trial by parser. `Select(prefix)` (dispatch.go) returns one family, `Wait`, or `Unknown` from a first-byte table plus fixed-position probes. Only the `Unknown` result reaches the signature path (`Inspector.Feed`: `candidate == Unknown` and `unknownLimit > 0` leads to `unknownObservation` -> `unknownFrom` -> `unknownSignature`). `End()` also consults signatures when dispatch never resolved (`candidate == ""`, prefix kept). Every other outcome, including a selected family whose parser then fails, goes through `failed()` (budget, ambiguous, unsupported -> unknown, other -> malformed) which never calls a signature. The repository's own test says so: *"A prefix that dispatch routes to a text family is never offered to unknown-payload signatures"* (`TestUnknownPayloadSignatureIsTerminalAndScoped`).

**Consequences.**

1. *Supports H-T-10 for identified traffic.* A flow that dispatch routes to any family is never touched by an `unknown-req-*` rule. No-regression for known families holds for TCP by construction (UDP not read, see section 5).
2. *Kills the "extension-of-known-family" channel.* A-02 and H-T-08 treat `profile-unsupported` and `malformed` as a residual the learner can act on. In the engine those outcomes come from a selected parser failing, which signatures cannot see. A rule in the DSL can never fire on them. That channel is unreachable by the landing format.
3. *Addressable residual is a function of the first byte.* Replaying the `firstByte` table in dispatch.go: of 256 first bytes, **161 map directly to `Unknown`**, 57 to the `text` route, 27 to `ambiguous` (several of which resolve to `text`), 11 to a named family. A novel protocol whose first message begins with a printable ASCII byte (letters, digits, `! # $ % & ' * + . ^ _ ` | ~ -`) is routed to the text parser, fails there, and ends `malformed` or `unknown` **without ever reaching a signature**. That is the commonest shape for novel *text* protocols. (This count is a table lookup I ran, not a measurement of traffic.)
4. *Interactions inside the residual.* H-T-10 predicts the only changed verdicts are "unknown -> identification". The code shows more:
   - `SetSignatures` raises `unknownLimit` to `signature_bytes` (default 2000) whenever the set wants `unknown-tcp`. For **every** unknown flow, even when no rule matches, the stream now buffers up to that limit and stays `detecting` until the buffer fills or `End`, instead of finishing `unknown` immediately. Intermediate observations, `BytesInspected`, and the heuristic evidence window change.
   - `unknownFrom` can finish a flow as `budget_exhausted` ("Signature work budget exhausted") when rule cost is high. A rule set can therefore turn `unknown` into `budget_exhausted` without matching anything.
   - First matching signature wins, and a match is **terminal** (`identified`, scope `signature_match`). A rule that fires on benign structured unknown traffic yields a confident wrong application name, which is a new error, not a regression of an old verdict.
   
   Prediction I commit to before it is tested: if the parity harness compares per-event or intermediate observations, or `BytesInspected`, H-T-10 will show a **non-zero delta** for fixtures that contain an unknown prefix, with a signature set installed that wants `unknown-tcp`, even with a rule set that never matches. If it compares only final status after `End`, the delta may be zero. Which one it compares is itself an open item (E3).

**Verdict on Q-04.** Partly true and mis-stated. Reword the property as: *"unknown-context rules are consulted only when prefix dispatch returns Unknown (or never resolves before End)"*, and add: *"they are not consulted when a selected parser rejects."* H-T-10 survives for identified traffic; it fails as written for the residual.

## 2. Challenge register (H-T-01..13)

Format as in FALSIFICATION_REPORT. Status values: **Open** (needs an experiment), **Weakened** (the claim as worded does not survive the evidence read so far), **Accepted** (I could not break it in this round). Severity is for the *research question*.

### C-13 (targets H-T-13, the claimed novelty) — priority 1
- **Claim:** the contribution is the integration of certified uniform-null specificity bounds with a regression-gated loop; prior art will not contain (c) a published system doing that.
- **Evidence:** Signature generation from unknown traffic with an FP measurement is old: Autograph (Kim & Karp, USENIX Sec 2004), Polygraph (Newsome, Karp, Song, S&P 2005), Hamsa (Li et al., S&P 2006, claims better efficiency, accuracy and attack resilience than Polygraph) [V-snippet: [UCL copy](https://discovery-pp.ucl.ac.uk/id/eprint/13363/1/13363.pdf), [Hamsa](https://users.cs.northwestern.edu/~ychen/Papers/mainHamsa.pdf)]. Their failure modes are published: noise injection defeats Polygraph at far lower noise than claimed (about 50% deliberate noise; Perdisci et al., S&P 2006) [V-snippet, [paper](https://personal.utdallas.edu/~muratk/courses/dmsec_files/ieee-sp-06.pdf)], poisoning of Hamsa's suspicious pool (Cavallaro et al., LISABETH) and "feature omission" vulnerabilities (Van Gundy et al., ACSAC 2007) [V-snippet, [UC Davis](https://www.cs.ucdavis.edu/~hchen/paper/acsac2007.pdf)]. ProDecoder (Wang et al., ICNP 2012) infers formats from n-gram statistics [V-snippet]. Hamsa-style bounded-FP statements exist in some form [B]. A regression-gated deployment loop is ordinary CI practice and this repository already has it (parity gates, `make check`) [V, AGENTS.md]. RuleAutoPilot (arXiv 2609.16231, "deployable Suricata rules from network traffic") **could not be read**: the fetch failed because arxiv.org is outside this session's allowed network domains [V, fetch error]. Patents 11777832, 12166656 and 11265372 are still unread [U].
- **Counterexample/failure scenario:** the Polygraph/Hamsa lineage already pairs signature synthesis with an FP-controlled acceptance step; the delta is the *form* of the guarantee (exact RE2 acceptance probability under a uniform null), which is a verification trick, not a learning result.
- **Severity:** Medium for truth/usefulness, High for any publication claim.
- **Falsification experiment:** read RuleAutoPilot, ProDecoder's FP treatment, Hamsa's FP bound, and the three patents; search for exact-acceptance-probability computation for regex/DFA under a uniform byte model. If any of these provides (c) in substance, H-T-13 is refuted.
- **Survives if:** the exact-DP certificate for RE2 programs plus the engine-specific ordering gate is unprecedented *and* the certificate is shown to be informative (section C-11).
- **Status:** Open. I rate the probability that (c) stands as published-novel at roughly the theory's own 0.5 or lower, and I rate the probability that it matters commercially lower still, because the certificate is on the wrong null (C-06/C-11).

### C-10 (H-T-10, no-regression) — priority 2
- **Claim:** adding any rule set using only `unknown-req-*` contexts changes zero frozen-fixture verdicts; changes limited to residual.
- **Evidence:** section 1 [V].
- **Counterexamples:** (i) rule set that never matches still changes buffering/`detecting` timing and heuristic evidence for all unknown flows; (ii) cost-heavy set turns `unknown` into `budget_exhausted`; (iii) a rule that matches a benign structured unknown flow produces a terminal wrong identification.
- **Severity:** High (it is the single most important safety property by the theory's own account).
- **Experiment E3:** replay frozen parity and fuzz corpora with (a) an empty set, (b) a never-matching set, (c) a maximal-cost admissible set; compare per-event streams and metrics, not only final status. Separately count flows whose *final* status changes.
- **Survives if:** the claim is restated as final-verdict equivalence for identified traffic plus a documented list of residual-side changes, and the parity harness is shown to compare what the claim says.
- **Status:** Weakened as worded; Open as restated.

### C-06 (H-T-06 feasibility) — new finding
- **Claim:** at least 70% of protocols with at least 24 bits of cleartext structure can be covered with certified FP <= 1e-4 and 90% recall.
- **Evidence:** section 1 item 3. Reachability depends on the first byte, independent of structure bits.
- **Counterexample (constructible today):** a synthetic protocol with 64 bits of invariant cleartext structure whose first byte is `G`, `H`, `S`, `C` or any printable byte routed to `text`. Predicted result: 0% recall in the engine, regardless of rule quality, because the rule is never consulted.
- **Severity:** High. It bounds the headline feasibility number by the byte distribution of the target set.
- **Experiment E12:** build test protocols stratified by first byte class (direct-Unknown, text-route, ambiguous, named-family) with matched structure bits; report recall by stratum.
- **Survives if:** the claim is restated per stratum, or the engine gains a route from text/malformed outcomes into the signature path (an engine change, out of this lane).
- **Status:** Open (prediction recorded).

### C-02 (H-T-02, MDL vs simpler, expected null)
- **Claim:** MDL and CV/BIC do not differ at n_eff >= 100; MDL beats B1/B2 only for multi-type/variable-length protocols.
- **Objection:** prediction (a) "paired-bootstrap CI contains 0" is satisfied by any underpowered experiment, so it cannot fail. A null needs an equivalence test with a pre-stated margin (e.g. TOST at +/-2 pp) and a power calculation. Prediction (c) "sign flips in >=20% of replicates under some alternative code" is easy to meet and shows only that codes differ.
- **Severity:** Medium (the hypothesis is honest about expecting no effect; the test must be able to show one).
- **Experiment:** E2 with TOST margins fixed in advance; report power at the actual n_eff.
- **Survives if:** equivalence is shown inside the margin with adequate power.
- **Status:** Open.

### C-01 (H-T-01, residual structure is detectable)
- **Objection:** prediction (a) tests a detector against structure *generated from the same template class* (A-12's "inverse crime" is named in the theory but not designed out of this hypothesis). Prediction (b) checks the false-alarm rate on uniform noise, which holds by the no-hypercompression argument and so tests implementation correctness only. The informative case is **nuisance structure**: real encrypted payloads behind a cleartext envelope, compressed data, and structured benign traffic.
- **Severity:** Medium.
- **Experiment:** E4 with the held-out sets H4/H5 (mutated-known, encrypted/compressed).
- **Survives if:** G stays below the threshold on structured benign nuisance at the stated rate.
- **Status:** Open. Prior 0.85 is for the weak test; I would put the transfer prior below the theory's 0.5.

### C-03 (H-T-03, calibrated gap alarms)
- **Objection:** the hypothesis is internally inconsistent: the statement promises AUROC >= 0.9 separating new from known traffic, while prediction (b) says the test cannot separate them (mismatch >= 50%) unless known-family models join the null. Also, "leave-one-family-out" cannot be run on this engine: families are compiled parsers and dispatch is package-level tables (`firstByte`, `factories`); I found no switch to remove one in `inspector.go` or `dispatch.go` [V, not exhaustive]. The experiment needs a stub engine.
- **Severity:** Medium.
- **Survives if:** the AUROC claim is dropped or restricted to the case where known-family models are in the null.
- **Status:** Weakened.

### C-04 (H-T-04, sample complexity)
- **Objection:** Good-Turing and coupon-collector predictions hold under per-source exchangeability (A-03). On the loopback test bed every source is `127.0.0.1` with a new ephemeral port; per-implementation diversity is tiny, and the engine's baseline fixtures are one short first message per flow with low diversity (coordinator note from the engineering baseline). n_eff will be close to the number of implementations, not flows.
- **Severity:** Medium.
- **Experiment:** report n_eff alongside every result; run E7 with several independent implementations.
- **Status:** Open.

### C-05 (H-T-05, specificity budget)
- **Objection:** the flow-level formula 1-(1-2^-I)^k assumes k independent inspected messages. The engine evaluates signatures over a **growing prefix buffer** after each update, so evaluations are nested, not independent. More important: if a pattern is unanchored (the DSL is described as "fixed-offset-free regex", A-11), it can match at any of up to 2000 positions, which multiplies the uniform-null FP by about B and costs roughly log2(B) = 11 bits. Whether the DSL allows an anchor, and whether the certificate accounts for positions, is not stated in what I read. `pattern.go` was not read [U].
- **Severity:** High if unanchored matching is the norm, because it silently inflates every certified bound.
- **Experiment:** E13: compute the exact acceptance probability on random buffers of lengths 24..2000 for a battery of patterns and compare with the certificate.
- **Status:** Open.

### C-07 (H-T-07, first message carries the information)
- **Objection:** the information ratio needs full-session data the engine never keeps, so it is measured on the test bed only; mutual-information estimates from small samples are biased upward and the ratio is sensitive to it. Use a bias-corrected estimator and report intervals.
- **Severity:** Medium. **Status:** Open.

### C-08 (H-T-08, drift as codelength change)
- **Objection:** CUSUM on L(x | M_f) needs a likelihood model M_f **for each known family**. The engine's known families are hand-written parsers with no likelihood; the learner would have to fit its own M_f from labelled traffic, which is a second modelling problem outside the stated scope. And by section 1 item 2, the channel the hypothesis monitors (`profile-unsupported`, `malformed`) is the one a rule cannot act on.
- **Severity:** Medium (it is a monitoring idea, not a safety claim). **Status:** Weakened.

### C-09 (H-T-09, contaminated data)
- **Objection:** the baseline contrast is a strawman if B1/B2 are "all samples must agree" signatures. Polygraph and Hamsa tolerate noise by design (Polygraph reported tolerating high noise; Perdisci et al. then showed deliberate noise defeats it at lower levels) [V-snippet]. A fair B2 is a noise-tolerant token-subsequence generator. Prediction (b) (consistent poison is accepted) agrees with the literature and is a threat finding, not a result about MDL.
- **Severity:** Medium.
- **Experiment:** E6 with Hamsa-style baselines and poison fractions 0.5/2/10%.
- **Status:** Open.

### C-11 (H-T-11, exact certificate equals Monte Carlo)
- **Objection:** agreement between two computations of the same uniform-null quantity checks the code, not the usefulness. The uniform null is the wrong model for structured benign traffic, so a certified 1e-4 says nothing about the false-positive rate on real unknown traffic. Also the exactness depends on matching Go's RE2 semantics for unanchored leftmost-first search.
- **Severity:** Medium-High for the commercial claim.
- **Experiment:** E13 plus E14: compare certificate vs the empirical FP on a large *structured* negative set.
- **Survives if:** certificate vs empirical FP on structured negatives stays within a stated factor.
- **Status:** Open.

### C-12 (H-T-12, conformal add-on)
- **Objection:** mild. Same power issue as C-02 for "gain <= 0.02". I would drop conformal from the design now; the theory already expects that. **Status:** Accepted (as an expected null).

### Cross-cutting: C-14 certification needs more negatives than any planned source provides
The theory's own number: certifying FP <= 1e-4 needs about 3e4 independent negatives (Q-01). The loopback test bed yields few independent sources, and the repository fixtures are low-diversity. Until a large independent negative set exists, any "certified" claim is certified against a small or non-independent set. **Status:** Open (blocks H-T-06's certificate on real data).

## 3. Scoreboard against the theory's own priors

| Hypothesis | Theory prior | My view |
|---|---|---|
| H-T-01 | 0.85 / 0.5 transfer | weak test; transfer lower |
| H-T-02 | 0.7 (null) | test as worded cannot fail; needs TOST |
| H-T-03 | 0.9 / 0.75 | inconsistent as worded |
| H-T-06 | 0.6 | lower overall; zero in text-route stratum |
| H-T-10 | 0.9 | holds for identified traffic; fails as worded for residual |
| H-T-13 | 0.5 | about 0.5 or lower; unread prior art |

These are my forecasts, recorded so later results can be scored against them.

## 4. Prior-art reading status (what was and was not done)

| Item | Status |
|---|---|
| ProDecoder (Wang et al., ICNP 2012) | Found by search [V-snippet]; PDF not read. It infers formats from n-gram frequency, evaluated on SMB and SMTP; accuracy figures not confirmed. |
| Autograph / Polygraph / Hamsa | Citations and abstracts [V-snippet]; full texts not read. |
| Perdisci 2006, Cavallaro (LISABETH), Van Gundy 2007 | Found [V-snippet]; relevant to threats T-01 and T-02. |
| RuleAutoPilot (arXiv 2609.16231) | **Not read.** arxiv.org is blocked in this environment. Needs the domain allowed, or another route. I did not try mirrors. |
| Patents US 11777832, 12166656, 11265372 | **Not read.** |

I will not state a novelty verdict beyond "unresolved" until RuleAutoPilot and Hamsa's FP treatment are read.

## 5. Held-out corpus: design (specs are private)

The protocol specifications, generators and trace files are **not** in this repository. This section describes the design only, and the commitments.

**Two layers.**
1. *Real loopback test bed.* Real client/server software for protocols the engine does **not** implement, run on IPv4 loopback only (AGENTS.md allows synthetic loopback only and no external capture). To avoid needing capture privileges, record at the socket level with a recording proxy that writes first-message-per-direction records in the engine's fixture format. Several independent implementations per protocol where they exist, so splits can be by implementation and session. I am deliberately not naming the protocols here.
2. *Private synthetic protocols.* Written by this track with idioms deliberately different from the theory's template class, covering the strata in C-06 (first-byte class) and the sets H1..H8 in INDEPENDENT_EVALUATION.md, including an equivalence pair, a stateful protocol, an encrypted/compressed variant, and a mimicry-poisoned training set.

**Negatives.** A large and structurally diverse negative set built from many *known-family* services and structured benign unknown traffic, kept separate from selection data (the multiple-comparisons condition in A-15).

**What this design cannot do, stated up front.** It cannot supply 3e4 independent negatives from loopback (C-14); it cannot test IPv6, timing, or anything past the engine's first-message window; and its n_eff is bounded by implementation count. Claims needing those are not testable here and will be reported as untested rather than passed.

**Integrity commitments.** The held-out manifest is committed as a hash before any engineer result is frozen and disclosed afterwards. I do not modify the engineer's code or criteria; disagreements are filed as findings. Where the private material will physically live is an open item (below).

## 6. Open items

- A private location for the held-out spec and data that the engineer cannot read (this session's scratch space does not persist). **Needed from the coordinator/PI.**
- Allow arxiv.org (and patent sites) in the session network settings, or supply the PDFs, so RuleAutoPilot and the patents can be read.
- Read `pattern.go` (anchoring, positions) for C-05, and `datagram.go` for the UDP version of section 1.
- Read THEORY.md, MATHEMATICAL_FORMULATION.md and THEORETICAL_LIMITATIONS.md and revise C-01..C-14 accordingly.
- Ask the engineer (Sonnet 3) what the parity harness compares for H-T-10 (per-event or final).
