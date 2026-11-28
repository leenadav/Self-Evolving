# Limitation classification and variant evaluation plan

Triggered by Lee's scope change (2026-11-28): the research may modify an isolated clone of the engine, and the 10% stop applies to variant A only. This file (1) sorts every limitation found so far into **fundamental**, **artificial**, or **window-relative**, (2) states how each variant will be attacked, before any variant design is read.

Evidence labels: **[V]** verified in a source this session; **[B]** background knowledge; **[U]** not checked.

## 1. Definitions

- **Fundamental (F):** holds for any detector working from the stated information, whatever the architecture. Statistical, information-theoretic or computational.
- **Artificial (A):** exists because of how the current engine is built; a different architecture removes it.
- **Window-relative (W):** fundamental *given* an observation window, artificial *given the engine's choice* of window. The window is a design decision with a cost (memory, latency, state).
- **Requirement (R):** a constraint we choose to keep (bounded CPU and memory, abstention). The *form* the engine uses to meet it may be artificial; the requirement is not.

A limit can have two parts. The sorting below splits those where I could.

## 2. Classification

| ID | Limitation | Class | Reasoning | What changes in variants |
|---|---|---|---|---|
| L1 | Passive traces cannot reveal behaviour never observed (F-01, CE-01) | **F** | Two models equal on D differ off D; no estimator separates them | Nothing; must stay as an abstention or coverage statement |
| L2 | Observational equivalence of first messages (CE-08) | **W** | Identical within the window; separable with a longer window or flow context | D may extend the window; measure |
| L3 | Ciphertext is not learnable past the cleartext envelope (A-07) | **F** under PRF/AEAD security [B] | Pseudorandom bytes carry no structure | None. Weak or custom ciphers are the empirical exception |
| L4 | Missing mass and constant-claim sample cost: recall bounded by Good-Turing, a `CONST` claim needs about ln(1/delta)/eps sources (H-T-04) | **F** | Statistical | None |
| L5 | A false-positive bound needs about ln(1/delta)/n independent negatives (rule of three) | **F** | Statistical; at 95%, 3/n | None. The *supply* of negatives is separate (L18) |
| L6 | MDL conclusions depend on the code at small n (A-05) | **F** (modelling) | Invariance theorem leaves constants that exceed the information in small samples | None; report code sensitivity |
| L7 | Consistent adversarial injection is indistinguishable from real structure (H-T-09b) | **F** passively; **A** in part | Without provenance, repeated structure is structure. Source-diversity thresholds and human gating are architectural mitigations, not removals | Variants may add source-diversity gating; test it with mimicry |
| L8 | Novel versus corrupted-known versus encrypted unknown at the first message (CE-04) | **W** | Window-relative | D, if the window grows |
| L9 | State machines need multi-message dialogue (F-06) | **W** | The engine keeps only the first message per direction [V] | Outside this lane unless a variant widens the window |
| L10 | No null model covers structured benign unknown traffic (the uniform null is optimistic; C-11) | **F** | Unknown unknowns have no distribution; only an empirical negative set bounds it | None; the empirical set binds |
| L11 | Verifier shares assumptions with the generator; evaluation without independent ground truth (F-08, F-13) | **F** (methodological) | Needs an independently produced test set | None; the held-out protocol is the remedy |
| L12 | DFA identification is NP-hard in the worst case (F-09) | **F** worst case; practical cost **A** | Heuristics and a restricted rule class avoid it | Rule class choice in C and D |
| L13 | Signatures are consulted only when prefix dispatch returns `Unknown` (or never resolves before `End`) [V] | **A** | A routing decision | B changes this; the *collision risk* it creates is the real constraint |
| L14 | Printable first bytes go to the text route and never reach signatures [V] | **A** | A consequence of L13 | B |
| L15 | Raw-payload patterns need a literal run of at least 7 bytes [V, per theorist] | **A (form) + F (budget)** | The 7-byte form is a guard. The underlying need, enough specificity to meet a false-positive target on the unknown path, is statistical. A 3-byte literal in a 2000-byte buffer matches a uniform random buffer with probability about 2000 * 2^-24, roughly 1.2e-4, before any structure | C must replace the guard with a certified specificity budget, not delete it |
| L16 | Inner phases (CONNECT, STARTTLS, decrypted) apply signatures to inner bytes and merge into the outer verdict [V] | **A** | An implementation choice | Part of variant interaction tests |
| L17 | Rule re-evaluation on the growing buffer; non-monotone rules multiply the false-positive chance (Lemma 3') | **A** | Evaluation schedule | C and D can change when and how often rules run |
| L18 | No labelled real corpus; no external capture allowed; few independent sources (C-14, 300-unit analysis) | **A (environment) / policy** | Procedural: it follows from repository rules and available test beds, not from the maths | Cannot be fixed by architecture; stated as a limit on claims |
| L19 | Signature DSL lacks length-relative and field-relative constraints (Q-05, L-14) | **A** | Language choice; the cost is a richer matcher with a bounded cost model | C |
| L20 | Work and buffer budgets (`signature_bytes`, work limit, `budget_exhausted`) | **R** (requirement) with **A** values | Bounded cost is a requirement; the numbers and the failure mode are choices | Replace with alternatives of bounded cost, not removal |
| L21 | First-message-only observation (A-01) | **W** | Design choice trading memory and latency for information | D |
| L22 | Prior art already contains the components (PRIOR_ART_ANALYSIS) | not a limit | Novelty, not feasibility | |

First reading: of the limits that **bind the first experiment**, reachability (L13, L14), the literal form (L15 in part), inner-phase interaction (L16), re-evaluation multiplicity (L17), DSL expressiveness (L19) and the observation window (L21) are artificial or window-relative. The limits that **no variant can remove** are L1, L3, L4, L5, L6, L7 (passively), L10 and L11; together with L18 they set what any claim can say. In particular the specificity budget inside L15 and the negative-supply problem (L5 with L18) are what will bind variants B to D hardest. That is a prediction, not a result.

## 3. How each variant will be attacked

The 10% stopping threshold applies to A only (Lee). Everything below is a plan; nothing has been run, and I have not read any variant design (the engineer's `VARIANT_DESIGN.md` has not landed).

**Independence rule.** Before reading `VARIANT_DESIGN.md`, I publish a **second held-out commitment** (new categories listed below), so the held-out set cannot be tailored to the design. Commitment 1 (`HELDOUT_COMMITMENT.md`) is never edited. Each variant gets thresholds pre-registered before its first result, and held-out sources are used once.

**Common.** Held-out sources only; leave-one-source-out; n_eff reported; unknown-path negatives counted in independent units with the unit definition from `MVE_REVIEW.md` section 8; decisions by confidence limits, `inconclusive` is a result; experimental detector outputs must be shown never to change the authoritative verdict (see V-X).

**Variant B (expanded eligibility), TCP and UDP separately.**
- *Reach:* fraction of held-out protocols that become reachable per stratum (text-route, ambiguous, direct-Unknown, UDP). Expect text-route and short-magic strata to move; UDP measured on its own.
- *Collision (the main risk):* known-family traffic that the parser *rejects* (malformed, profile-unsupported) now reaches rules. A rule built from a novel protocol's constant can match malformed traffic of a known family, which turns a safe `malformed` into a confident wrong application. Test with a **malformed-known negative class** (new) and with real known-family traffic whose constants overlap the held-out rules.
- *Non-regression:* every flow a parser accepts must keep its verdict, per event and final; flows a parser rejects are the new surface and are counted, not hidden.
- *Abstention:* when two eligible interpretations compete, the output must be `ambiguous`, as the engine already does for DNS/CoAP [V, ARCHITECTURE.md]. Measure abstention precision and recall on the equivalence pair.

**Variant C (matching and prefilter without a 7-byte literal).**
- *Specificity:* compute the uniform-null match probability exactly for each new form, and the empirical false-positive upper limit on structured negatives (new class: benign structured traffic that contains short common strings and constants).
- *Cost:* worst-case, not mean: adversarial inputs that maximize prefilter and automaton work (CE-10); report CPU, allocations, and retained bytes against the engine's own bounds.
- *Reach:* the short-magic stratum becomes expressible; the session-constant trap must still be rejected on held-out sessions.
- *Replacement, not removal:* any restriction removed must be replaced by a stated bound; a variant that simply drops the guard is recorded as unbounded and fails the cost criterion.

**Variant D (combined).** Interaction tests: B's wider eligibility with C's shorter forms is the case where false positives multiply, because the shortest literal meets the widest traffic. Run the full set and report the interaction term, not only the sum.

**V-X (output separation).** Experimental detector outputs must be unable to alter the authoritative verdict. Test: replay with the experimental channel on, off and corrupt; the authoritative stream must be byte-identical in all three.

**Metrics per variant:** reachable protocol space by stratum (with intervals), false positives on unknown-path negatives (independent units), recall on held-out sources, CPU/memory/latency versus the baseline bench (local CPU only), regression delta, abstention behaviour.

## 4. New held-out categories (for commitment 2)

No specs here. Categories to be added, all synthetic and IPv4, committed by hash before the variant design is read:
1. Malformed-known negatives (known-family traffic that a parser rejects, sharing constants with held-out rules).
2. Structured benign negatives containing short common strings and constants.
3. A UDP positive with a long constant run, and a UDP positive with only a short run.
4. A protocol whose distinguishing structure is positional (fixed offset) rather than a literal.
5. A pair of protocols whose first messages collide under an expanded eligibility rule (abstention test).
6. An adversarial-cost input family (maximizes prefilter or automaton work).

## 5. What I will not claim

That a variant is safe because it passes my set: the set is synthetic and from one author; passing it does not establish deployment safety. Real loopback implementations (separate commitment) remain the counterweight, and L18 limits what can be said about deployment traffic regardless of architecture.
