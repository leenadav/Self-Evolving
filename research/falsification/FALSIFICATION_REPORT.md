# Falsification report (initial)

Format per the brief: claim, evidence, counterexample, severity, falsification experiment, survival conditions, status. Severity: Critical (kills the central claim), High, Medium. Status values: Open, Awaiting evidence. All objections are **Open**: nothing has been tested yet, and none is refuted or confirmed. Claims come from the brief's section 3/4 wording, since I deliberately have not read the theory track. Revisit when it lands.

---

### F-01 Passive traces identify a protocol model
- **Claim:** a model M can be inferred from limited passive observations.
- **Evidence:** passive learning only covers observed behaviour [V-snippet, Aichernig]. ScriptGen works only on unencrypted payload [V].
- **Counterexample:** two protocols that differ only in server-side branches the capture never triggers; any M fitting D fits both. See COUNTEREXAMPLES CE-01.
- **Severity:** Critical
- **Experiment:** E1: generate protocols that share all observed traces but differ off-trace; measure whether the system flags uncertainty rather than committing to one.
- **Survives if:** the claim is restated as "identifies a model *class* with a stated coverage bound and reports its own uncertainty".
- **Status:** Open

### F-02 MDL gives better generalization than simple baselines
- **Claim:** minimizing L(M)+L(D|M) beats signature generation or statistics.
- **Evidence:** no protocol-RE paper found that ablates MDL [U]. MDL is only as good as the code chosen for L(M); different encodings reverse rankings (invariance theorem hides constants that dominate at these sample sizes) [B].
- **Counterexample:** CE-02, two reasonable encodings of the same model class select different models on 50 samples.
- **Severity:** High
- **Experiment:** E2: ablate against (a) longest-common-prefix signature, (b) n-gram/keyword (ProParser-style), (c) a plain Markov model with BIC, (d) EDSM state merging with no MDL. Same data, same detector budget.
- **Survives if:** MDL beats all four on held-out F1 and false-positive rate by a margin exceeding seed variance, at equal compute.
- **Status:** Open

### F-03 A learned detector can be added without degrading existing detection
- **Claim:** non-regression of the existing engine.
- **Evidence:** the engine's contracts depend on disjointness of prefix discriminators (e.g. FastCGI 8-byte discriminator disjoint from DNS; fixed-position IKE probe; DNS/CoAP ambiguity returns unknown) [V, ARCHITECTURE.md]. A new family's prefix can collide with these.
- **Counterexample:** CE-03, a synthesized first-byte rule that steals traffic from an existing family or turns an `unknown`-on-ambiguity into a confident wrong label.
- **Severity:** Critical
- **Experiment:** E3: replay the frozen parity corpus and fuzz corpus with every candidate module installed; require byte-identical results for existing families and the documented ambiguity rule for overlaps.
- **Survives if:** the synthesis space is restricted so collisions are decidable (e.g. discriminator sets checked for disjointness) and the check is exhaustive, not sampled.
- **Status:** Open

### F-04 Gap detection ("knows what it does not know")
- **Claim:** the system recognizes the boundary of its knowledge.
- **Evidence:** the engine already returns `unknown` for unmatched prefixes, but that is a *miss*, not a calibrated novelty signal; most unknown traffic is encrypted/compressed or malformed known protocol [B].
- **Counterexample:** CE-04: unknown-because-novel versus unknown-because-corrupted-known versus unknown-because-encrypted are indistinguishable at the first message.
- **Severity:** High
- **Experiment:** E4: mixed stream of novel, mutated-known and encrypted flows; report precision of "novel protocol" alerts at fixed recall, with conformal-style coverage checked empirically.
- **Survives if:** novelty precision is high on a labelled mix and the task is scoped to unencrypted initial messages.
- **Status:** Open

### F-05 Simpler approaches perform equally well
- **Claim under review:** the three-part machinery is needed.
- **Evidence:** the existing engine already uses fixed-position probes and bounded parsers [V]; for many text and framed binary protocols, a magic/length-field check is sufficient and is exactly what hand-written profiles do.
- **Counterexample:** CE-05, protocols where an LCP/regex signature reaches the same F1 as the learned automaton.
- **Severity:** High
- **Experiment:** E2 above, stratified by protocol class; report where each method wins.
- **Survives if:** there is a protocol class (e.g. multi-message state-dependent) where baselines measurably fail and the full method succeeds.
- **Status:** Open

### F-06 Initial-message inspection is enough for state-machine learning
- **Claim:** state transitions can be inferred.
- **Evidence:** the engine is explicitly initial-message inspection, not session validation, with no flow cache for UDP and bounded prefix windows (64 KiB) [V, ARCHITECTURE.md]. Learning a state machine needs multi-message dialogues the engine does not retain.
- **Counterexample:** a protocol whose distinguishing structure appears only in message 3.
- **Severity:** High (scope)
- **Experiment:** E5: compare learner given first message only versus whole dialogue; if the first message suffices, the state-machine component is unnecessary.
- **Survives if:** the contribution is restricted to initial-message *detectors*, and automata learning is shown to add measurable value or dropped.
- **Status:** Open

### F-07 Contaminated training observations
- **Claim:** robustness to misleading observations.
- **Evidence:** passive trace collection can be poisoned [B]; MDL with a flexible model class can absorb injected noise as structure.
- **Counterexample:** CE-06, attacker injects 2% crafted flows that carry a legitimate protocol's prefix so the synthesized rule fires on it.
- **Severity:** High
- **Experiment:** E6: poison 0.5/2/10% with (a) random noise, (b) adversarial prefix mimicry; measure rule collateral on held-out known traffic.
- **Survives if:** gating by minimum support plus the F-03 regression check keeps collateral at zero at 2% poisoning.
- **Status:** Open

### F-08 Evaluation leakage
- **Claim:** validated against independent evidence.
- **Evidence:** the engine has no labelled real corpus ("no ... labeled traffic corpus has been supplied") [V, ARCHITECTURE.md]. Synthetic traces generated by the same author who writes the learner share generator idioms with it.
- **Counterexample:** learner recovers the generator's templating, not the protocol.
- **Severity:** Critical for any positive claim
- **Experiment:** E7: held-out protocols and trace generators written by this track and withheld from the engineer; plus any real public captures that can be obtained legally.
- **Survives if:** results hold on held-out generators with different idioms.
- **Status:** Open (see BENCHMARK_CRITIQUE.md)

### F-09 Computational feasibility
- **Claim:** efficient enough for commercial use.
- **Evidence:** minimal DFA identification is NP-hard in general (Gold 1978; Pitt-Warmuth) [B]; EDSM is heuristic; the engine's budgets are per-flow bytes and the SWG-owned memory [V].
- **Counterexample:** synthesis time grows with trace count beyond an offline job's budget.
- **Severity:** Medium (learning is offline; the *runtime* detector must still fit the engine's bounds)
- **Experiment:** E8: time/memory of learning vs N; runtime cost per flow of synthesized detector against budgets in ARCHITECTURE.md.
- **Survives if:** learning is offline and the emitted detector is in the engine's bounded-parser form.
- **Status:** Open

### F-10 Encryption and compression
- **Claim:** applicability scope.
- **Evidence:** ScriptGen limited to unencrypted [V]; modern traffic mostly TLS/QUIC [V-snippet]; the engine already stops at ClientHello metadata [V].
- **Counterexample:** CE-07.
- **Severity:** High (commercial market size)
- **Experiment:** E9: measure what fraction of a realistic protocol mix is plaintext-initial; report the addressable share.
- **Survives if:** the addressable market (private industrial, legacy, IoT plaintext protocols) is non-trivial and stated honestly.
- **Status:** Open

### F-11 Observational equivalence
- **Claim:** distinct protocols are separable.
- **Counterexample:** CE-08, two protocols with identical first-message structure.
- **Severity:** High
- **Experiment:** include equivalent pairs in held-out set; the system must emit `ambiguous`, as the engine already does for DNS/CoAP [V].
- **Survives if:** ambiguity is a first-class output.
- **Status:** Open

### F-12 Maintenance cost
- **Claim:** commercial advantage.
- **Evidence:** each accepted module adds review burden; the repo's process requires parity gates, security requirements, Codex mailbox rounds [V, AGENTS.md].
- **Counterexample:** time to verify a machine-proposed module exceeds time for a human to write it.
- **Severity:** Medium
- **Experiment:** E10: measure human review minutes per module versus manual authoring.
- **Survives if:** review time is a small fraction of authoring time.
- **Status:** Open

### F-13 Verifier circularity
- **Claim:** synthesized modules are independently validated.
- **Evidence:** if the same data and same model class produce both the module and its test, validation is vacuous.
- **Severity:** Critical
- **Experiment:** E11: validation data split by *source* (different capture sessions, implementations), not random rows.
- **Survives if:** split is by implementation/session.
- **Status:** Open

### F-14 Prior art kills novelty
- **Claim:** potentially novel.
- **Evidence:** PRIOR_ART_ANALYSIS section 4. Components pre-date by 15 to 20 years; RuleAutoPilot (unread) may overlap on synthesis.
- **Severity:** Medium (the question asks for truth/usefulness, not publishability)
- **Experiment:** read RuleAutoPilot, ProDecoder, patents 11777832, 12166656, 11265372 in full.
- **Survives if:** the closed, regression-gated loop remains unprecedented.
- **Status:** Open (search incomplete)

## Summary

Critical: F-01, F-03, F-08, F-13. If any of those is shown, the central research question is answered negatively as stated. The likeliest surviving form is narrow: plaintext initial-message detectors, with abstention and exhaustive regression checks.
