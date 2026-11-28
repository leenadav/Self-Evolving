# Review of Stage 0, Stage 1 and VARIANT_DESIGN (PR #2, head blob `8fc43e6`)

Read in full: `research/results/STAGE0_RESULTS.md`, `STAGE1_RESULTS.md`, `research/engineering/VARIANT_DESIGN.md`. The raw data files (`stage0_results.json`, the per-flow `.jsonl.gz`, Stage 1 JSON) were **not** opened, and I did not run anything. Labels: **[V]** read in those files; **[B]** background knowledge, unverified; **[U]** not checked.

## 1. Verdict

- **Stage 0:** a useful measurement, but its headline number is conditional on a frame whose labels and whose expressibility test share a method. I accept "G0 passes on this frame"; I do not accept 32.7% as an estimate of how much *novel* protocol space the landing format reaches. It is an upper bound on a population that excludes novelty by construction.
- **Stage 1:** sound where it ran, and its main finding (a never-matching set changes a decrypted TLS flow's verdict) confirms my T1 forecast. It ran against revision 1 of the proposal, so two required corpus items are missing and one blind spot (timing) is not covered.
- **Variant design:** the structure is right (separate channel, shadow evaluation at terminal states, an information-bits gate instead of a byte count), but as written the shadow channel is **coupled to the authoritative budgets** in two places, the bits gate uses a null that real traffic breaks, and several "bounded" claims need numbers. I do not approve implementation of B, C or D until the items in section 6 are in the design.

## 2. Stage 0: methodology

**2.1 Label independence.** The frame is 52 protocols labelled by nDPI on nDPI's own sample captures [V]. nDPI is itself a signature-based engine, so three problems follow.
1. *Shared method.* A flow is labelled P because nDPI found P's early-packet signature, usually a constant string, port or length rule [B]. The expressibility test then asks whether a 7-byte constant run exists. Flows nDPI could label are, more often than novel traffic, flows that *have* such a run. Coverage is biased upward by construction.
2. *Label provenance.* nDPI can label from deep inspection or from a port guess [B]. The per-protocol label method is not recorded. Restrict the frame to deep-inspection labels, or report both.
3. *Frame excludes novelty.* Protocols nDPI cannot label are, by definition, not in the frame. The research question is about protocols nobody labelled. The result transfers to them only under the assumption that they resemble nDPI-labelled ones.

Required: a **second, independent labeller** on a random subsample (at least 20 of the 52), for example a Wireshark dissector run by `tshark` [B], with agreement reported and disagreements marked `label-uncertain`; coverage reported with and without them.

**2.2 The 227 of 1,822 "misidentified" flows is mostly an ontology mismatch, not an engine error (my reading; needs a check).** The 337 DNScrypt datagrams identified as DNS: a DNScrypt client's first exchange is a plain DNS TXT query for the provider's certificate [B], which *is* DNS at the first message. The TCP cases (MMS, S7CommPlus) are carried over TPKT/COTP [B], which the engine labels as the carrier family. nDPI names the application; the engine names the carrier. Before calling any of these an open-set failure, apply a **carrier/refinement table fixed in advance** (the engine's catalog already has a `parent` relation for signatures [V, test set]) and recount. Check by looking at the query names in the 337 datagrams. It does not contradict the earlier 0 of 906: that measured removing *engine-known* families from the router on the engine's own fixtures, a different quantity.

**2.3 Expressibility is computed on the same messages.** "A 7-byte string common to at least 80% of reaching first messages" is evaluated on the very messages the frame holds, and for many protocols they come from one capture with 3 to 12 distinct messages [V]. That is the selection leak and session-constant trap of my T4: the run may be a header, an address or a session value. The report says so and calls 32.7% an upper bound, which is correct. It is not what revision 2 required (a run read from the public specification, or measured on training sources and tested on held-out ones). Of the 11 protocols with two or more captures only 3 are covered (27%), too few to read.

**2.4 Post-hoc direction choice.** Expressibility uses "the best direction of the protocol" [V], a maximum over two options chosen after seeing the data. The any-direction figure (36.5%) is reported, but the pre-registered text does not say which to use, so the primary figure is partly the analyst's choice.

**2.5 What the interval means.** The 20.3% to 47.1% interval treats the 52 as a random draw from a population. They are close to a census of nDPI's test library, so the interval describes sampling noise inside that library, not uncertainty about protocols in general. The frame has no sampling seed (T5 asked for one). Report the number as exact for the frame.

**2.6 Weighting and transport.** Flow-weighted coverage is 4.1% against 32.7% by protocol [V]; both are right for different questions and both should stay in the headline. TCP alone is 28.6% with a lower limit of 11.3%, close to the 10% stop; a variant evaluation by transport (as Lee asked) will meet that edge.

**2.7 Stratum shares are message-weighted.** "53% of unimplemented TCP first messages go to the text route" counts messages, dominated by a few chatty protocols (Gnutella 631 flows) [V]. The gain B-T2 can offer is a per-protocol quantity, which this does not give. Recompute per protocol.

**2.8 Forecast check.** I forecast coverage of at least 30% at 0.2 and a G0 stop at 0.3. The point estimate is 32.7% and G0 did not stop. I do not update much, because of 2.1 and 2.3.

**2.9 Not verified.** That the pre-registration was committed before any reach measurement (the document says commit `e2996fc`); I did not inspect the history.

## 3. Stage 1: methodology

**3.1 What holds.** Dispatched and hinted streams (4,218 and 934) and datagrams (1,122): zero differences in events, final observation and final status under every never-matching or heavy set; `retain_contexts` alone and the empty set change nothing [V]. The Bonferroni bound (0.16% for 4,218) is computed correctly as an exchangeable-case bound and is honestly caveated (cases are mutations of seeds).

**3.2 The decrypted TLS inner-phase result confirms T1.** With a never-matching `unknown-tcp` set, a TLS flow whose decrypted plaintext matches no profile ends `identified / server_hello` instead of `unknown` [V]. The mechanism is the buffering I predicted: the set raises the unknown buffer to 2000 bytes, so the inner phase publishes nothing and the outer verdict stands. Two readings, both worth recording: it is a verdict change on a flow the router had dispatched, and the "after" status is arguably the more accurate one for the TLS envelope. Either way it must be an enumerated effect ((ii)(d) in revision 2), and the experimental channel must not produce it.

**3.4 Timing is invisible to this harness.** The replay feeds a whole stream and then calls `End`. Under a set that wants `unknown-tcp`, an unknown flow stays `detecting` until 2000 bytes or `End`, instead of finishing at the first chunk. In replay the final event is identical; live, the verdict arrives later and a flow that never ends is reported only at expiry. Record **which `Feed` call emitted each event** and compare that, and add a streaming test with chunked delivery and no `End`. "Zero event differences" is not evidence about latency until then.

**3.5 Missing pieces (the engineer could not read my review or revision 2).**
- No **truncation corpus** (every `Wait`-capable family cut at 1 to 23 bytes) [T2].
- No **non-monotone rule sets** (`$`-anchored, `less-than` or `equal-to` on length, negated conditions) [S4]; the heavy sets are regex-only.
- STARTTLS and STLS scenarios "showed no difference" but it is not verified that the inner phase engaged [V]. A zero from a phase that never ran is not a zero.
- Decrypted goldens were not replayed.

**3.6 Differences outside the enumerated list.** `signature_candidates` (168 of 4,218 under family sets) and the new `signature_set` field in session records [V] are real changes not in the (ii) list. Under revision 2's rule ("any other difference is a refutation") that is a refutation of the list, not of the safety claim: the list was incomplete. Add them as (f) and (g).

**3.7 G1.** The engineer reports G1 "not passed as stated" against revision 1. Under revision 2 (outer-phase equivalence only; inner-phase effects enumerated) the outer-phase gate **passes** and the inner-phase effects are documented. I accept the engineer's report of the facts and the revision-2 reading of the gate, subject to 3.4 and 3.5.

**3.8 Cost finding matters beyond Stage 1.** A maximal admissible set (12 patterns of the form `anchor.{0,4096}tail`) makes one attacker flow cost about 1.2 CPU seconds before the engine abstains, roughly a million times a benign unknown flow [V]. Bounded, but any learner-synthesized rule set must be restricted to forms with a small static cost bound, whichever variant is used. That is a hard constraint for Stage 2 independent of this review.

## 4. Were my review items applied?

| Item | Applied? |
|---|---|
| T1 inner phases | Yes, and found the effect |
| T2 truncation corpus | **No** |
| T3 unknown-path negatives (Stage 2) | Not yet due |
| T4 expressibility from spec or training sources | **Partly**: capture counts reported; empirical run on the same messages |
| T5 pre-registered real frame, intervals | **Yes**: 52 protocols, exact intervals, per-stratum counts. No sampling seed; census |
| T10 what the harness compares | **Yes**: per-event, final, status and metrics compared separately. Not timing |
| S4 non-monotone sets | **No** |
| N-A to N-F (Stage 2) | Not yet due |

The gaps trace to the engineer not being able to read the review; the coordinator should relay section 3.5 and 6 below.

## 5. VARIANT_DESIGN.md: does each replacement preserve the four properties?

### Variant B (shadow tap at terminal states)

| Property | Assessment |
|---|---|
| Bounded cost | **Not yet.** One evaluation per direction per flow is bounded, but the matching engine in B is the existing regex path, so the 1.2 s anchor amplification applies. B-T4 runs the rules on **every identified flow**, which widens the attack surface from the unknown path to all traffic. A ceiling of 2^28 units per direction is the engine's old ceiling, far too high for a path that runs everywhere. |
| Memory safety | **Partly.** A fixed 256-byte capture, charged to the flow credit, is sound in intent. But the credit is the flow allowance the dispatch prefix and parsers also draw from [V, `inspector.go`]; an up-front 512-byte charge can make an authoritative buffer growth refuse and end the *authoritative* inspection as `budget_exhausted`. The gate "authoritative byte-identical with the flag on" will only notice if the corpus has flows near the credit limit. |
| Collision handling | **Partly.** Authoritative-wins and all-matches-reported are right. The classifier of a collision is not: a rule for an application carried by an identified family (DNScrypt over DNS) is a *refinement*, not a conflict, and the design counts it as a collision (B-U2 predicts at least 100, with DNScrypt's 337 as the example). |
| Abstention | **Good in structure** (`no_match` distinct from `abstain`, with reasons). Calibration is not measured: nothing says what the correct abstain rate is on equivalent, encrypted-like or too-short inputs. |

### Variant C (primitives and an information-bits gate)

| Property | Assessment |
|---|---|
| Bounded cost | **Static, but not small.** Worst case per message is hits x rules sharing the literal x 64 conditions. With a 256-byte window, up to 4,096 rules sharing a 3-byte literal and 64 primitives, that is about 256 x 4,096 x 64, roughly 6.7 x 10^7 operations, on the order of a tenth of a second. "No amplification" is true only after capping hits and confirmations per message and abstaining with `work` beyond the cap. The cap and the resulting maximum must be stated and tested on adversarial inputs. |
| Memory safety | Sound: immutable automaton and tables with a byte cap, per-flow state only the capture. |
| Collision handling | **Runtime only.** Duplicate fingerprints are rejected and subsumption is warned. For promotion, the fixed-offset primitives can be checked **exhaustively** against the router's fixed-position probes (24-byte lookahead [V]) instead of only counting collisions empirically; that is what F-03 asked for. |
| Abstention | Good (`abstain` below the bits threshold, too short, work exhausted). |

**The bits gate is the weakest point.** Three issues.
1. *Null.* `I = -log2 P_null` under a uniform byte model. Real structured traffic is full of constants that are cheap under uniform and common in practice (zero runs, `0x00000001`, `\r\n\r\n`, small length fields). The theorist predicted exactly this (H-T-11b). Compute the bits under the **worse of the uniform and an empirical background** model, with smoothing.
2. *Positions and sets.* A literal searched in a 256-byte window matches at any of about 256 positions, so a 3-byte literal is about 16 bits, not 24; the stated gate must include window positions. And the threshold applies **per rule** while the false-positive budget applies to the **set**: with N rules the union bound is the sum of their null probabilities, so the per-rule threshold should be about log2(N / target), not a constant. 32 bits happens to fit N = 4,096 and 10^-6, but it should be derived, not assumed. The text also says 32 bits is "one fewer byte of constant than the current 56 bits"; 32 bits is 4 bytes, three fewer than 7.
3. *The load-time negative corpus is selection data.* Filtering rules by their match count on a corpus, then quoting a Clopper-Pearson bound on that same corpus, breaks the confirmation requirement of A-15. The bound must come from a **disjoint** confirmation set.

Also: a length-relation primitive (`u16 at off + c == payload_length`) is cheap under the null (2^-16) but **true of almost every length-prefixed message** in benign traffic; its bits must come from the empirical background, not the uniform null.

### Variant D
The criterion "must beat both B and C on a pre-registered measure" is the right form but the measure is not defined. Define it now (section 6, V-14).

## 6. Required changes before implementation

| ID | Change |
|---|---|
| V-1 | Give the shadow its **own** meter and its **own** credit. Do not share `signatures.Work` or `parsing.Credit` with the authoritative path (B says "own ceiling", C says "same meter"; make them consistent: separate). Add a test with flows at the credit limit. |
| V-2 | Use the same capture window as A when comparing B with A (A matches over up to 2,000 bytes; B captures 256), or B is confounded. |
| V-3 | B-T4 and B-U2 (evaluation on identified flows) are **measurement modes only**, never a production configuration, with a ceiling far below 2^28. |
| V-4 | Rules carry a direction; report flow-level false positives for both directions (about 2p). Server-direction eligibility answers open question 2: yes, each direction independently, with direction-specific rules. |
| V-5 | Replace "collision" by a **taxonomy**: refinement (carrier identified, rule names an application the catalog places inside it), conflict (different families), and duplicate. Fix the relation table before looking at results. |
| V-6 | Measure false positives **per eligibility mode** with a negative class for each: known-family traffic that the parser rejects (use the 673 unidentified implemented-class messages and the malformed fixtures, plus the falsifier's malformed-known class) for B-T2, B-T3 and B-U1. |
| V-7 | C gate: bits under the worse of uniform and empirical background; window positions included; a **set-level** budget (sum of null probabilities at most the target); fix the "one fewer byte" text. |
| V-8 | C gate: the load-time corpus is selection data; the confirmation bound uses a disjoint set. |
| V-9 | C cost: state the hit and confirmation caps and the resulting worst case; test it with inputs built to maximize prefilter hits. |
| V-10 | Add an **enumerated-set primitive** (`u8 at off` in a set of at most 16 values) so enumerated fields do not need one rule per value (Good-Turing missing mass makes this the common case), with bits `log2(256/|S|)`. Conjunction-only is otherwise enough if rule sets express per-type alternatives (open question 3). |
| V-11 | Add an exhaustive disjointness check of C's fixed-offset rules against the router's probes as a promotion condition. |
| V-12 | Pre-register **abstention tests**: the equivalence pair, encrypted-like input and too-short input must abstain; report abstention precision and recall. |
| V-13 | "Expressible" and "coverage" under C must be measured on training sources and tested on held-out ones, and reported **at a fixed empirical false-positive limit**, not alone. Coverage that rises while false positives are unmeasured is not a result. Per-protocol, not per-message. |
| V-14 | Define D's measure now: coverage at a pre-registered empirical false-positive upper limit and a cost ceiling, with the interaction term (D minus B minus C) reported. |
| V-15 | Flag-off must show **no measurable overhead** on the existing benchmarks; flag-on authoritative output must be byte-identical **including timing (the `Feed` call that emitted each event)**, the decrypted goldens, inner-phase scenarios and credit-limit flows. |
| V-16 | Stage 1 reruns: truncation corpus, non-monotone sets, STARTTLS engagement check, emission-index comparison (sections 3.4 and 3.5). |

## 7. Answers to the four open questions

1. **theta_bits = 32?** Not as a fixed number alone. Use `theta_rule >= log2(N_rules / epsilon)` under the worse of the two nulls, with a set-level budget and a disjoint confirmation bound. 32 happens to match N = 4,096 and epsilon = 10^-6.
2. **Server direction?** Yes, independently, with direction-specific rules (V-4).
3. **Conjunction-only enough?** Yes if rule sets carry per-type alternatives and an enumerated-set primitive exists (V-10); no disjunction inside a rule is needed.
4. **Which negative corpus for the C gate?** A development corpus of unknown-path negatives you hold; **not** mine, and not for the confirmation bound. My negatives are used once, after the design is frozen, for the confirmation.

## 8. Predictions in the design

| Prediction | Comment |
|---|---|
| B-TCP reach from 40 to at least 46 of 52 (0.7) | Plausible but this counts reach on a frame biased toward literal-detectable protocols; and reach alone is not the aim |
| C raises expressible from 17/40 to at least 28/40 (0.5) | Meaningless unless FP is held fixed and the run is from training sources (V-13); expect inflation |
| Collisions at least 100 messages, DNScrypt 337 (0.9) | Mostly refinements under V-5; the metric should be conflicts |
| C cost at least 100 times lower than A's worst case (0.8) | Likely true for A's anchor pattern; compare with C's own capped worst case (V-9) |
| No variant covers encrypted or high-entropy protocols (0.9) | I agree (0.9) |

My own forecasts, before any variant runs: B-TCP raises reach by at least 6 protocols: 0.6. C raises *held-out* coverage at a fixed empirical false-positive limit: 0.4. Any variant reaching more than 50% coverage at that limit: 0.1.

## 9. How I will evaluate the variants independently

- I can fetch the pinned engine and the engineer's patches with git, and Go 1.24.7 is installed here; whether it matches the module's pinned toolchain and the vendored build is **unchecked**. I will build offline in my workspace.
- Held-out material comes from the commitments: commitment 1 and 2 cover synthetic protocols. The variant-specific classes listed in `LIMITATION_CLASSIFICATION.md` section 4 (malformed-known negatives, structured benign negatives with short common strings, UDP positives, positional-structure protocol, a collision pair, an adversarial-cost family) are **not yet committed**; I will publish commitment 3 before any variant is run.
- The frozen B-AGENT baseline (`BAGENT_FREEZE.md`) joins every comparison.
- Thresholds are pre-registered per variant before its first result; held-out sources are used once.

## 10. What this review did not do

I did not open the raw data, verify the pre-registration commit order, run any code, or check the design's claims about `datagram.go`. Findings about the engine come from reading `inspector.go` earlier in the session and from the engineer's report, not from this round.
