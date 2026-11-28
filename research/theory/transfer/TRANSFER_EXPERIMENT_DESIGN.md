# TRANSFER EXPERIMENT DESIGN: scratch vs accumulated (Sonnet 1, track X)

Design only. No implementation until the PI approves. The approved POC is untouched; this track reuses its learner as a
black box (or its successor), differing only in the knowledge base.

## 1. Question
Does accumulated knowledge from sources S reduce observations, synthesis effort, and miss rate on an unseen target t,
without raising certified false positives, versus a scratch learner under identical conditions?

## 2. Arms (identical learner, budget, samples, seeds, compression code, negative set)

| Arm | KB | Purpose |
|---|---|---|
| A0 scratch | empty (base B only) | The comparator for every claim |
| A1 accumulated | codebook learned from sources S (greedy MDL library learning, THEORY 2.1) | The hypothesis |
| A2 authored | hand-written RFC-idiom codebook (length prefix, TLV, header, delimiter, varint), written *before* seeing targets | Value of learning vs writing (H-X-10) |
| A3 shuffled | A1 with primitive parameter semantics permuted (same size and weights) | Capacity/bias control: gain from having a prior at all? |
| A4 random | random codebook of matched size, mixed with B | Chance-level KB |
| A5 retrieval | store source models verbatim; target proposals = nearest source model, then edit | Abstraction vs memorisation (H-X-03) |
| A6 pooled data | source *samples* added as extra context, no primitives | Whether any benefit is just more data |

A3, A4 must not beat A1 (else the benefit is a generic prior effect or noise). All arms are mixtures with B (A-X-02),
so a flag bit bounds code-length negative transfer.

## 3. Curriculum: leave-k-families-out

- **Pool.** Sources: engine families usable as KB inputs. FEASIBILITY_ASSESSMENT section 4 lists about 13 plausible
  binary families (ldap, smb2, postgresql, kerberos, tacacs-plus, giop, cql, dcerpc, socks5, modbus, opcua, tns, kafka).
  Plus a synthetic source pool from the generator (section 5) for scale.
- **Clusters.** Fix *before* any run, by an a-priori framing class and lineage graph (fixed-header, BER/ASN.1,
  type-length-prefixed, text-delimited), independent of learned similarity.
- **Folds.** For each target t: hold out t and its lineage relatives (SMB1 with SMB2). Draw source sets of size
  m in {0, 1, 2, 4, 8, 16} (16 only on the synthetic pool), R = 10 random draws per m, R orderings each.
  Stratify draws: **mixed** (>= 3 clusters), **same-cluster only**, **other-cluster only**. k (families left out) is
  the held-out fraction; k in {1, 2, 4} on the engine pool, larger on the synthetic pool.
- **Unit of analysis is the target**, T targets (L-X-04). Recommended T >= 12: a sign test with 10 of 12 positive
  has one-sided p = 0.019, with 9 of 12 p = 0.073. T = 8 needs 7 of 8 (p = 0.035).

## 4. Metrics (primary pre-registered; others secondary)

- **n\*(t, arm)**: smallest number of independent flows (distinct messages, split by seed, A-03) at which held-out recall
  >= 0.90 at certified FP <= eps (eps = 1e-3 at k = 1000 messages/flow, which requires >= 20 bits, MF Lemma 3).
  Bracketed by doubling n = 2, 4, 8, ..., 256 with 20 resamples each.
  **Primary: r_t = n\*_arm / n\*_A0; summary: geometric mean over targets, clustered bootstrap CI (target as unit).**
- Gamma(t | C) in bits (excludes L(C)); breakeven N_future = L(C)/Gamma.
- Candidate evaluations to first feasible certified module (primary for search, H-X-04); wall-clock secondary.
- Held-out recall vs n curves; miss rate on held-out *implementations* (H-X-05).
- Abstention rate; empirical FP on the untouched negative set; certified FP bound (H-X-06).
- Field-role error vs ground truth at n in {2, 3, 5, 10, 100} (H-X-09).
- Per-primitive Delta, number of families using it, leave-one-family-out re-discovery (H-X-02).
- **Lower tail**: worst-decile r_t across targets (negative transfer is a tail phenomenon).
- Reported at two levels: **model level** (primary) and **landed signature JSON level** (L-X-06).

## 5. Unseen target: private synthetic protocol generator

Requirements, owned by the **falsifier**, not by the learner or by me:
1. Authored independently, without reading the KB vocabulary or the engine parsers; seed withheld from the Theorist and
   Engineer. Commitment: the falsifier publishes SHA-256 of (generator source, seed) before the KB is frozen; reveal
   after results are recorded.
2. Two knobs reported for every target: **structural overlap phi** (fraction of the target's structural cost expressible by
   primitives in the KB) and **out-of-vocabulary rate** (bit-packed fields, non-1-byte BER-like tags, checksums,
   non-linear dependencies). Dose-response over phi in {0, 0.25, 0.5, 0.75, 1}: gain must be monotone in phi (a check
   that the effect is structural and not an artefact of the generator).
3. **Composition-novel** targets for H-X-03: each primitive seen in sources, the combination never seen.
4. **Decoys**: protocols with surface similarity (same magic or length field position) but different structure, to
   exercise negative transfer (convention clash, 6.3 item 2).
5. **Multiple implementations** per protocol (optional fields, versions, value distributions) for H-X-05, with
   implementations unseen at training.
6. Labelled flows, cleartext first-message, loopback synthetic only (AGENTS.md); no capture of real traffic.
7. An untouched negative set (random bytes, known-family flows, other synthetic protocols) disjoint from anything the
   learner or KB has touched (A-15).

A second, weaker target family: held-out **engine families** (the real parsers' structure), clearly flagged as
authors' fixtures (L-X-05), useful for sign-test breadth but not as independent evidence.

## 6. Controls for leakage and confounds
- Paired comparison: same samples, same seeds, same proposal tie-breaks, same budget B_eval and CPU limit in every arm.
- Splits by distinct message and by seed, never by case (BASELINE_REPORT: mutations of few seeds).
- KB frozen and hashed before targets are touched; targets never used for library learning; no hyperparameter tuning on
  targets (tune on a disjoint dev protocol set).
- Alternative model code (A-X-07) replicated for the headline numbers.
- Positive control: a KB deliberately built from the target's own primitives must show large gain (power check);
  negative control: a deliberately wrong KB must hurt (H-X-07 null interpretation).
- Researcher degrees of freedom: thresholds, metrics and exclusion rules fixed in section 8; any deviation recorded.

## 7. Statistics
- Primary: geometric mean of r_t over T targets, clustered bootstrap (resample targets, then draws), 95% CI; practical
  equivalence region [0.95, 1.05].
- Direction: one-sided sign test on r_t < 1 (T >= 12).
- Dose-response and accumulation: mixed-effects regression of log n* on m, phi, arm, with target as random intercept;
  model comparison for Gamma(m) = Gamma_inf - c/m vs linear vs constant by leave-one-target-out cross-validation.
- Multiplicity: H-X-01a/b are the confirmatory family; others exploratory and labelled so. Holm correction across the
  confirmatory family.

## 8. Pre-registration, stopping, hand-offs
- Step 0 (cheap, analysis only): decompose L_struct vs L_content on engine fixtures to test the structure-only bound
  (THEORY 3) before building anything. If L_struct/L_0 < 0.15 macro transfer cannot exceed ~15% and the track should
  say so early.
- Freeze thresholds in TRANSFER_HYPOTHESES.md, the arms, the metrics and the exclusion rules *before* arm A1 is run.
- Stop if A3/A4 match A1 (no structure-specific effect), or if the positive control fails (harness broken).
- Hand-offs: falsifier owns generator, held-out implementations, negative set, and an independent evaluation of the
  harness; engineer owns the learner and arms; PI decides whether macro-only results justify expressive primitives (which
  need engine representability and are outside the approved POC).
- Report negative results with the same prominence as positive ones.
