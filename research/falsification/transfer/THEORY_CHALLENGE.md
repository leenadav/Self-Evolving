# Theory Challenge (Phase B): H-X-01..H-X-11, the 7-arm design, the structure-vs-content bound

Target: `research/theory/transfer/` at PR #5 head 43d78e2 (TRANSFER_THEORY, TRANSFER_HYPOTHESES, TRANSFER_EXPERIMENT_DESIGN, TRANSFER_ASSUMPTIONS). Phase A (FX-01..FX-10) was written before reading it. Arithmetic in the theory was rechecked and holds: Occam ratio 0.61 (L0=200, LC=120, delta=0.05), sign tests 10/12 p=0.019, 9/12 p=0.073, 7/8 p=0.035. Problems are in what the numbers are applied to. Evidence for prior-art points is abstract-level only.

New objections continue the numbering (FX-11..FX-22) and name the hypothesis they hit. Format: Claim, Evidence, Counterexample, Severity, Experiment, Survives if, Status.

## Verdict on the three artifact risks

| Risk (FX) | Handled by the 7-arm design? | Why |
|---|---|---|
| Hand-written primitive library in the scratch arm (FX-04) | Partly | A2 exists, but every headline hypothesis (H-X-01a/b) is measured against A0, A2 is only in the exploratory H-X-10 (prior 0.4), and the base vocabulary B is itself a hand-written library. See FX-11. |
| LLM prior knowledge (FX-06) | No | The design never states whether the learner, the A2 author, or the generator author uses an LLM. The generator and the authored codebook are written by the same model family as the theory, so vocabulary is correlated by construction. See FX-12. |
| Shared curriculum / held-out lineage (FX-07) | Partly, and one direct new leak | Lineage exclusion only names SMB1/SMB2, and design section 3 draws the "synthetic source pool" from the same generator that makes the targets. See FX-13. |

## FX-11 The headline comparator is A0, not the strongest cheap baseline (H-X-01, H-X-10; builds on FX-04)
- Claim: accumulated knowledge reduces observations (r = n*_A1 / n*_A0).
- Evidence: B (CONST, SET, INT, LEN, TEXT, RAW) is a hand-written vocabulary, and A2 (authored RFC-idiom codebook: length prefix, TLV, header, delimiter, varint) is exactly what BinaryInferno/NEMESYS-type tools ship as detectors. Design section 2 calls A0 "the comparator for every claim"; H-X-10 admits that if authored matches learned "the engine does not need accumulation machinery" yet leaves it out of the confirmatory family (section 7).
- Counterexample: r(A1/A0)=0.75 passes H-X-01a, and r(A1/A2)=1.00; the engineering conclusion is "write a one-day codebook", not "the engine accumulates knowledge".
- Severity: High (decides the commercial claim).
- Experiment: make A1 vs A2 a confirmatory contrast with its own pre-registered margin; A2 written by a party that has not seen targets and is not an LLM with the target specs in context; also report A2 + learned deltas.
- Survives if: A1 beats A2 by the pre-registered margin, or A1 matches A2 at a clearly lower authoring and maintenance cost.
- Status: OPEN.

## FX-12 Correlated priors between author, generator and KB (H-X-05, H-X-09, H-X-10; builds on FX-06)
- Claim: the target generator is "independent of the KB vocabulary" (A-X-05).
- Evidence: independence is defined by who holds the seed, not by whose conventions the generator encodes. If the target author and the A2/KB author are the same model family, their notion of what a protocol looks like (length-prefixed header, TLV, CRLF text) is the shared vocabulary.
- Counterexample: both write HDR+TLV variants; A1 gains because the target was drawn from the same convention distribution (the "design distribution" of A-X-01 is the authors' habits, not the world's).
- Severity: High.
- Experiment: declare in the pre-registration whether any arm or author uses an LLM; compute phi against the frozen KB before the run and report results as a function of phi; add a target tier built from conventions deliberately absent from common idiom lists.
- Survives if: gain persists at low phi, or is reported honestly as a mechanism test only. Real-world claims need real protocols (see FX-14).
- Status: OPEN.
- Disclosure on my own set: my sealed held-out primitives (magic, u8/u16 length prefix, tlv, enum_opcode, ascii_kv_crlf, varint, crc16, nonce_echo, fixed_hdr) overlap strongly with your named primitives (LENPREFIX, TLV, HDR, VARINT, DELIM). I drew them from the same common idiom pool, so that set is the high-phi end of the dose-response and cannot support claims at low phi. Per instruction I have not changed it. I recommend adding a second sealed set (v2) with a documented out-of-vocabulary rate, under its own commitment, before the freeze.

## FX-13 Source and target generators must not be the same object (H-X-04, H-X-08; builds on FX-07)
- Claim: design section 3 extends sources with "a synthetic source pool from the generator (section 5)" for m=16 and for the U-shape in H-X-04.
- Evidence: section 5 says the falsifier owns the generator with the seed withheld; using it for sources gives the Engineer the generator (breaking A-X-05), or the Theorist/Engineer write a second one (then sources and targets share conventions by author).
- Counterexample: sources and targets are draws from the same generator, so exchangeability (A-X-01) holds by construction; the 1/m accumulation curve and the U-shape then reflect the generator, not protocols.
- Severity: High.
- Experiment: separate generators with separate vocabularies, sources never drawn from the target generator; lineage graph and clusters fixed and committed by the Falsifier before the KB is built. Lineage must cover more than SMB1/SMB2 (BER/ASN.1 users such as LDAP and Kerberos, DCE/NDR-style families such as DCERPC and GIOP).
- Survives if: H-X-08's curve is reproduced with sources from a generator the targets did not touch.
- Status: OPEN.

## FX-14 Synthetic targets test the mechanism; they cannot test the real-world claim (H-X-01b, H-X-05, H-X-11)
- Claim: unseen-protocol gains generalise to commercial value.
- Evidence: the transferable structure comes from human design habits. A generator that imitates those habits is vocabulary-leaky (FX-12); one that does not has phi=0 by design. Engine fixtures are authors' parsers (L-X-05), short single-message flows from few seeds.
- Counterexample: strong dose-response on the generator, zero gain on real protocols with independent lineage.
- Severity: High for claims beyond the mechanism.
- Experiment: two-tier claims. Tier 1 mechanism (synthetic, dose-response over phi). Tier 2 realism: real protocols not in the engine fixtures and not by the engine's authors, as loopback traffic from independent real implementations; whether running third-party daemons on loopback is allowed under AGENTS.md is Lee's call, so I flag it and do not assume it.
- Survives if: Tier 2 shows a positive sign on at least the pre-registered fraction of targets.
- Status: OPEN; needs a PI decision.

## FX-15 The 30-40% structure share is an illustration, and the bound is narrower than the sentence around it (H-X-01, section 3 of THEORY)
- Claim: macro-only transfer is bounded, r_L between 0.75 and 0.95, from L_struct/L_0 ~ 0.3-0.4.
- Evidence: the algebra (Gamma_macro <= L_struct, hence r_L >= 1 - L_struct/L_0) is sound for macros that only shorten the code. The 0.3-0.4 comes from a hypothetical 12-segment template: ~31 bits of tags + ~40 bits of width/size codes + literals, "perhaps 200 bits total". The listed items sum to 71 structure bits plus about 72 bits for the two literals named (4-byte magic 32, 4-value set 40) = 143 bits; the other ~57 bits are unspecified. With 143 bits the structure share is ~0.5, not 0.35. The share is also a function of the model code (2.58 bits per segment tag is a convention, A-X-07), so it measures the code, not protocols.
- Counterexample: assume 143 bits and halve the structure cost: r_L = 1 - 0.5*0.5 = 0.75, the bottom of the claimed range; with a code that charges more per tag it is lower still. Conversely a code with cheaper tags pushes toward 0.95. The predicted range is a statement about the convention.
- Severity: Medium (the bound is correct, its numeric range is unsupported).
- Experiment: the Step 0 decomposition on engine fixtures is the right first move; run it under at least two model codes before the range is frozen as a prediction, and report the sensitivity.
- Survives if: the measured L_struct/L_0 is stable across codes. Until then state the bound as formula only.
- Status: OPEN.

## FX-16 "Content is not transferable" is overstated (section 2.3, H-X-01, H-X-09)
- Claim: content (specific constants, value sets) transfers only by ancestry, so the structure-only bound holds.
- Evidence: the bound covers macro primitives; it does not cover priors over content. Real constants are not uniform: zero padding, 0x00/0x01 versions, small enum values, printable ASCII, CRLF, powers-of-two widths. A learned byte-value prior lowers L_content below 8 bits per literal byte without any ancestry.
- Counterexample: a 4-byte literal costing 32 bits under the base code costs ~20 bits under a learned prior, which is a gain the "structure-only" ceiling does not contain.
- Severity: Medium. This cuts both ways: the bound may understate transfer, but the same prior is a ready source of negative transfer for random-looking magic values and of the FP risk in FX-19.
- Experiment: add an arm with a content-prior-only KB (byte-value and small-integer priors, no composite primitives) to separate the channel.
- Survives if: the effect is measured per channel instead of assumed away.
- Status: OPEN.

## FX-17 The Occam sample-complexity ratio cannot be tested in the stated regime (H-X-01, P-X-01c)
- Claim: n*(C)/n*(empty) ~ 0.61 under the Occam bound, with n* found by doubling over 2..256.
- Evidence: with the criterion recall >= 0.90 (miss rate eps=0.10), the Occam sample need is (L ln2 + ln(1/delta))/eps: about 1416 flows at L0=200 and about 862 at LC=120. Both exceed the 256 ceiling and the 5-64 distinct valid messages per engine family. The bound is vacuous at these n, so the learner lies far inside it in both arms, and the information floor (300 samples to avoid a false "constant" at eps=0.01) already dominates (their own 4.2).
- Counterexample: n* is right-censored at 256 for hard targets and n* is quantised to powers of two, so a true ratio of 0.8 is reported as 1.0 or 0.5 depending on where the bracket falls; the geometric mean of such ratios is not a measurement of 0.80.
- Severity: High for pre-registration (the primary metric as written cannot resolve the threshold it tests).
- Experiment: interpolate learning curves (fit recall vs n and invert) or use a finer grid; treat censored n* with survival-style estimators; report the area under the learning curve alongside n*; drop the 0.61 as a quantitative prediction and keep only the ordering prediction.
- Survives if: the metric resolves a ratio of 0.8 vs 0.95 at the target count.
- Status: OPEN; fix before freeze.

## FX-18 H-X-01 thresholds disagree with the theory's own prediction (H-X-01a/b, L-X-07)
- Claim: geomean r <= 0.80 on related targets (prior 0.55), <= 0.90 on unrelated (prior 0.35).
- Evidence: THEORY section 3 and L-X-07 predict macro-only r_L in [0.75, 0.95] and say a null on macro-only is "the expected result". A threshold of 0.80 sits at the optimistic edge of that range while the prior is 0.55. Also "related" is defined through phi (overlap with the KB), which is the independent variable, so selecting targets by phi biases the 01a/01b split.
- Counterexample: the macro-only KB gives r=0.88, the track reports 01a falsified although the theory predicted this outcome.
- Severity: Medium.
- Experiment: define related/unrelated by the a-priori cluster map (FX-13), not by phi; set thresholds from the Step 0 measurement; pre-register separate thresholds for macro-only and expressive KBs.
- Status: OPEN.

## FX-19 "No false positives by construction" holds only for the uniform null (H-X-06, section 7)
- Claim: certified FP is unchanged and H-X-06 has prior 0.9.
- Evidence: the certificate uses the uniform-null acceptance probability (MF Lemma 2). Real benign traffic is structured. A KB biased to generic structure ("magic, length, type") can propose templates that pass I(M) >= log2(k/eps) under uniform bytes and still match structured benign traffic (leading zero bytes in lengths, small type bytes, common magic).
- Counterexample: a template of "00 00 00 LL 01" has enough bits against random bytes yet fires on a large share of length-prefixed benign messages (builds on FX-08, CX-3).
- Severity: High (a hard constraint in the brief).
- Experiment: the untouched negative set must contain structured and look-alike traffic, not only random bytes and known families; report the empirical FP upper bound separately from the certified bound; lower the prior on H-X-06 until it is run.
- Survives if: the Clopper-Pearson bound on the structured negatives stays under the pre-registered limit.
- Status: OPEN.

## FX-20 Retrieval and composition arms can be set up to lose (H-X-03, H-X-04)
- Claim: A1 beats nearest-model retrieval (A5) by 0.15 on composition-novel targets; KB-ordered search halves candidate evaluations.
- Evidence: the strength of A5 (one nearest source plus edits vs best-of-k with edit search) and the evaluation order of A0 are free parameters; candidate-evaluation counts ignore cost per evaluation and library-matching overhead.
- Counterexample: a weak A5 gives the margin; a stronger one erases it. Counting evaluations while each costs more with a 24-primitive library hides slower wall-clock.
- Severity: Medium.
- Experiment: pre-register A5 as best-of-k retrieval with an edit budget equal to A1's; report CPU-seconds and candidate counts together; give A0 a frequency-ordered search as well as a uniform one.
- Status: OPEN.

## FX-21 Sign test and curve fitting are weaker than they look (H-X-08, A-X-08, L-X-04)
- Claim: T >= 12 targets, a sign test, and a model comparison of Gamma(m) = Gamma_inf - c/m vs linear vs constant.
- Evidence: targets from one generator are not independent draws (clustering by generator), engine families fall into about 4 clusters, and Gamma(m) is evaluated at 6 values of m on overlapping source draws. The accumulation form also relies on A-X-01 (exchangeable), which the theory itself says fails for clustered curricula.
- Counterexample: three model forms fitted to six correlated points; any of them can be preferred by cross-validation noise.
- Severity: Medium.
- Experiment: cluster the bootstrap on generator and cluster, not only on target; report the curves descriptively unless the model comparison is separated by a pre-registered margin.
- Status: OPEN.

## FX-22 Forgetting and non-regression on earlier protocols is not measured (H-X-07, H-X-08; FX-10)
- Claim: provenance and rollback repair poisoning (H-X-07d).
- Evidence: no metric reruns the earlier m sources after the KB is refactored by a later source. Greedy library learning is order-dependent (L-X-09).
- Counterexample: adding the 9th source changes a primitive and the recall on source 2 drops.
- Severity: Medium-High.
- Experiment: after each addition, re-run frozen recall and certified FP on every earlier source; require monotone non-regression or a documented reversal; add it to the confirmatory set, since non-regression of the production engine is the commercial constraint.
- Status: OPEN.

## H-X-11 novelty prior
The theory puts 0.30 on both (i) cumulative cross-protocol primitive learning and (ii) transfer evaluated with a paired scratch control being absent from prior art. My Phase A search (PRIOR_ART_ANALYSIS.md) lowers it: part (ii) is routine, since transfer and few-shot encrypted-traffic papers compare against from-scratch baselines (Guarino et al.), and TransRE (FSE 2026) does cross-protocol transfer for reverse engineering. Part (i), cumulative library learning, was not found, but my search was shallow. I would set the joint prior at 0.15, with only the certified-integration framing plausible, and I will not claim absence without the patent search and full reads.

## Requests before thresholds and curriculum are frozen
1. Fix the n* metric (FX-17); drop the 0.61 as a quantitative prediction.
2. Make A1 vs A2 confirmatory (FX-11) and state who authors A2.
3. Separate source and target generators; Falsifier commits the lineage and cluster map first (FX-13).
4. State whether any arm, author or generator uses an LLM (FX-12).
5. Put structured, look-alike negatives into the untouched negative set (FX-19).
6. Rerun Step 0 under two model codes before fixing r_L predictions (FX-15).
7. Decide on the Tier 2 realism question and the second sealed set v2 (FX-12, FX-14); both are PI/Lee decisions.
8. Add non-regression on earlier sources (FX-22).

## What the theory gets right
A flag-bit bound that is explicitly limited to code length (6.2), the shuffled/random/pooled-data controls (A3, A4, A6), a positive and a negative control, target as the unit of analysis, a lower-tail metric, pre-registration, and a stated prediction that the benefit vanishes as n grows (P-X-01d).
