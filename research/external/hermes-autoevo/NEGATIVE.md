# Negative results and failed approaches

- **N1 (E2, 2026-11-29). Independent per-offset constraint grammars cap recall at about 0.38**, even with the
  family's own probe oracle. Conditioning on message kind is required. Don't spend effort on smarter per-offset
  priors before conditioning is solved.
- **N2 (E2).** At k = 1 every principled arm has recall under 0.15. One example is not enough for any positional
  method. Any claim of "learns from a single sample" should be treated as suspect.
- **N3 (E2).** The transferred knowledge was about 1 bit ("header bytes stay constrained when the values vary"). A
  hand rule reproduces it. Benefit over a hand heuristic is not established until the ROC comparison is done.
- **N4 (E3).** Single-byte-then-probe dependency discovery cannot see message-kind discriminators whose
  alternatives need coordinated multi-byte edits (IKEv2, Kerberos, SNMP, DTLS: 0 edges). It finds only flag and
  count conditioning. Kind structure must come from contrasts across samples, or from multi-byte edits guided by
  other fixtures.
- **N5 (E4, 2026-11-30). N1's diagnosis was wrong.** Message-kind conditioning explains about 1% of the oracle
  false negatives (pre-registered threshold: ≥ 50%). Kind dispatch from profile clusters does no better than random
  clusters (0.43 vs 0.48). The E3 prediction ("recall ≥ 0.6 via kinds") was incoherent anyway: a union grammar over
  the same samples is a superset of any kind disjunction. The cap comes from relational consistency bytes (70% of
  failing offsets accept a single value per sample), mostly nested lengths.
- **N6 (E4c).** Total-length relations fitted on k = 3 samples recover only +0.025 recall at equal FPR. Dropping the
  unexplained consistency bytes buys recall at 3× the FPR. Don't drop constraints you can't explain.
- **N1 is revised by N5:** "conditioning" in N1 should read "relational (nested-length) constraints".
- **N7 (E6, P1).** Within 320 queries, no strategy reaches 0.99 on the calendar engines. Plain QBC is worse than
  random on V1 (0.933 against 0.969): uncertainty sampling is biased, as T3 predicts.
- **N8 (E6, P3).** Process experience stored as operator weights plus level order does not transfer. It is mildly
  negative on V1 and V4, and shuffled experience is about the same as fresh. Don't pursue operator-weight transfer
  further.
- **N9 (E6, F5).** MDL admission of a representation family is not evidence of semantic structure. Mod atoms were
  admitted on ip_address as compression tricks.
- **N10 (E6, F6).** For engines with cheap, data-rich queries, active design costs 5× the compute for no gain.
- **N11 (E6, P4).** The insufficiency signal detects that a concept is missing, but it is not specific to it (it also
  fires on larger trees), and nothing in the system invents the concept.
- **N12 (E7 dev).** Query design limits identifiability. With length-8 sequences, LRU-7 is unlearnable by any arm
  (stuck at 0.8485): no experiment the system can express reveals reuse distances ≥ 7.
- **N13 (E7 PA3).** MDL with the full search-size charge accepted an exactly-correct-in-range but false concept (digit
  sum mod 7 as a residue identity on 3-digit numbers; 0.72 to 0.81 beyond the range). Compression cannot certify
  the mechanism or the validity range.
- **N14 (E7 PA4).** A correct concept atom fixed the conceptual gap in only 3/5 seeds. The remaining failures are
  sampling (other boundaries not found).
- **N15 (E7 PB3).** Learned landmark priors beat shuffled priors, but lose to a hand edge heuristic on 3/3 engines.
- **N16 (E7 PC1).** A surprise-per-cost bandit misallocates (73 % random where active is 10× cheaper). Surprise is
  not task-relevant information.
- **N17 (E7 PD1).** Operator-success memory had within-engine reliability of −0.05 to 0.42. It stored noise.
- **N18 (E8, 2026-12-03). Exhaustive small-set length repair fails on deep nesting.** Subsets ≤ 4 of the nearest 12
  singletons recover 3 % of kerberos BER lengths: the needed repair sets are larger and reach far back. Use the
  reason label to guide the search (88 % precision, 54 % recall) instead.
- **N19 (E8 P2/P3). Actively discovered lengths, used as positional relations, do not lift recall** (−0.02 vs the
  passive total-length arm; transfer no better). Shuffled length labels cost only 0.007, so the labels carry almost
  no value in a positional grammar.
- **N20 (E8 diag). N5/N6 over-stated the role of nested lengths.** 65 % of oracle false negatives involve no length
  byte of x at all; even perfect per-x length relaxation gives only +0.065. The cap is positional representation
  (shifting fields, enumerated profile values, XOR chains). N1's "relational" revision is itself revised to this.
- **N21 (E9, 2026-12-04). Structure-relative grammars lift the k = 3 recall cap only +0.038 on length families
  (target +0.08)** and harm DNS-like families (mdns 0.27 → 0). Perfect BER lengths give the same as discovered ones
  (kerberos 0.253 vs 0.247), and 31 to 35 % of kerberos sample pairs have incompatible trees. The residual cap is
  sample coverage of message variants and value constraints. Stop investing in length/alignment representations for
  this recall metric.
- **N22 (E9 P6). Passive k = 1 feature transfer of "which bytes are lengths" is degenerate** (10 lengths found in 460
  draws, zero gain). Transfer of length knowledge needs a richer per-message signal than (in-range, small).
- **N23 (E9, metric).** Family-negative FPR (1 %) hides grammar looseness: the positional union accepts 12.8 % of
  host-verified single-byte rejects. Report near-miss FPR in every future recall claim.
- **N24 (E10, 2026-12-05). Reason-guided beam search does not broaden cross-validator collision discovery.** At
  equal calls it finds 23 pairs vs 27 for random multi-byte mutants (target ≥ 1.5×); it only deepens known pairs
  (5× witnesses). Use random mutants for breadth, guidance for depth.
- **N25 (E10).** Active shadow sampling adds nothing over the fixtures: one unhinted call per fixture recovers the
  same 5 shadowed families and 4 of 5 false-attribution classes. Don't spend queries on shadow detection when
  fixtures exist.
- **N26 (E10, method).** The H_A ∧ H_B collision definition misses validator-vs-traffic collisions (48-byte QUIC v1
  Handshake: accepted by ntp, rejected by quic). Collision audits must also test real-traffic shapes of the
  rejecting family. Also v0 was invalid: identity must use encryption when application_protocol is nil.
- **N27 (E11, 2026-12-06). Motif lexicons and DreamCoder-style abstractions do not transfer better than runs.** On
  held-out cold compression of acceptance profiles, U1 + RUN (1.29 bits/offset) beats motifs + holes + RUN (1.44)
  on 26/32 families, and a lexicon learned from order-shuffled data is as good as the real one (1.447 vs 1.437).
  An adaptive per-byte-type prior plus the data-free "same as previous" heuristic is best (1.23). Don't build
  multi-byte motif libraries for this representation.
- **N28 (E11). The type token is the wrong compression target.** Parameters are 87 % of the description, almost all
  in S value sets; lzma beats every model on total bits (8.87 vs 10.81). Unit comparisons must include value sets.
- **N29 (E11, method).** Static-prior knowledge arms vs adaptive controls is a confound (static U1 loses to
  adaptive no-knowledge A0). Compare knowledge as a prior inside the same adaptive coder.
- **N30 (E12, 2026-12-07). A cross-family value-set vocabulary barely beats generic within-fixture reuse.** Learned
  sets give 37.9 vs 41.0 bits per S set (target ≤ 0.85×), hand classes 39.0; the data-free cache captures 85 % of
  the best gain over explicit coding, and on net MDL the learned vocabulary costs more than it saves (76.4 k vs
  47.7 k). Gains are confined to substrate-sharing families (DNS labels, ASCII text).
- **N31 (E12, correction of N28).** "lzma beats every model" was a missing reuse mode, not missing knowledge: adding
  a within-fixture set cache drops totals from 10.60 to 5.44 bits/offset (lzma 8.87). Always include a data-free
  reuse/copy mode before attributing a compression gap to knowledge.
- **N32 (E12, method).** "Knowledge arm beats wrong arm on ≥ X % of families" is ill-posed when most families never
  use the knowledge (ties); count only families where any vocabulary entry is selected.
- **N33 (E13, 2026-12-08). E11/E12 knowledge does not become few-shot acceptance prediction.** At matched near-miss
  FPR 0.05, learned per-offset priors (types + E12 vocabulary + reuse) give recall 0.083 vs 0.220 for plain seen
  values and 0.237 for data-free hand classes; normalised scoring only brings them back to parity (0.219). Learned
  tables are not better calibrated than "seen ⇒ 1, else ½" (log-loss 266 vs 260 bits/offset), and a permuted table
  is about as close. Don't build more cross-family per-offset priors for this host.
- **N34 (E13, metric).** Exact per-sample single-byte acceptance sets (the oracle union, ~49 k calls at k = 3) are
  worse than seen values at matched near-miss FPR (0.166 vs 0.220). Per-offset independent membership is too loose
  for near-miss discrimination; recall-only or family-FPR claims about such grammars overstate them.
- **N35 (E13, method).** Summed −log q scores give learned arms a length-dependent baseline cost when q(seen) < 1;
  compare such arms also with per-offset max-normalised q and within-draw AUC before blaming the knowledge.
- **N36 (E14, 2026-12-09). Active local augmentation of k = 3 samples does not improve near-miss-matched prediction.**
  Up to 4096 host-verified crossover/mutation queries per draw: NN recall 0.166 → 0.173 (random-byte control 0.166,
  unverified queries 0.177, wrong labels 0.173). Held-out positives are ~7 bytes from the nearest sample; 1-3 byte
  variants do not reach them.
- **N37 (E14, method) [M].** Unit-Hamming nearest-neighbour scores cannot separate single-byte near-misses beyond
  exact matches (1-Lipschitz). Check scorer Lipschitz bounds against the negative set before pre-registering.
- **N38 (E14).** Per-offset value sets grown by host-verified single-byte mutants give +0.021 at 4096 calls per draw
  (0.241 vs 0.220; unverified 0.193): labels matter, but the gain only equals the data-free hand classes (0.236).
- **N39 (E15, 2026-12-10). Data-free offset weights do not help.** Down-weighting offsets where the 3 samples disagree
  gives +0.003 (0.223 vs B0 0.220); shuffled query weights +0.001. Only host-derived rejection rates help (0.267).
- **N40 (E15).** Rejection-weighted seen-value scoring still loses to hand classes at near-miss FPR 0.10 (0.294 vs
  0.354); the win is only at the strict operating point.
- **N41 (E16, 2026-12-11). Hand classes × 256-call rejection weights are not confirmed on a fresh split.** +0.006
  over H at nm05 (seed noise ≈ 0.004), +0.008 over shuffled weights, +0.006 over data-free weights (P3, P4 fail);
  data-free weights already give most of the AUC gain (0.616 vs 0.623).
- **N42 (E17, 2026-12-12). The H × Wrej@4096 gain does not generalise across families with confidence.** Draw-level
  CI excludes 0 (+0.020..+0.039), but a family-level bootstrap gives −0.011..+0.056; 8 families gain, 4 lose (snmp
  −0.079), 11 tie; lifx-lan, dns and rtp carry most of it.
- **N43 (E18, 2026-12-13). The family split of H × Wrej@4096 is not predicted by rejection-rate contrast or by H
  confidence.** varW ρ = +0.39 (prereg needed ≥ 0.40), sign accuracy 0.64 (needed 0.75); H-confidence has the wrong
  sign. Per-family gains move a lot with the near-miss seed (dns, llmnr), ρ(seed17, seed18) = 0.68.
- **N44 (E19, 2026-12-16). Near-miss decision profiles do not beat committed fixtures as a revision change
  detector.** On 19 live eval mutants, P recall 0.895 vs fixtures 0.947 (needed +0.2); full-key near-misses tie
  fixtures. Attribution is trivial (hint dispatch, 0 false flags), and no arm detected 11/42 mutants.
- **N44 clarification (2026-12-17, planning only).** An undetected edit does not establish missing coverage:
  a test can execute the comparison without changing the reported outcome. Q9 will distinguish these cases.
- **N45 (E20, 2026-12-18). Undetected edits are not a reliable proxy for unexecuted comparisons here.**
  Only 2/4 eval edits went unexecuted (target ≥3); 2/7 dev, or 2/6 distinct dev sites. E19 overstated
  the execution gap: fixtures evaluated one comparison thought to be unexecuted twice.
