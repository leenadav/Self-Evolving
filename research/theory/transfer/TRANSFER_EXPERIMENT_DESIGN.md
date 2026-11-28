# TRANSFER EXPERIMENT DESIGN: scratch vs accumulated (Sonnet 1, track X) — revision 3 (frozen, `DESIGN_FREEZE.md`)

Revision 3 (2026-11-28) adds the falsifier's fixes R1-R4 (`research/falsification/transfer/RESPONSE_REVIEW.md`) to revision 2, which responded to FX-11..22 (see `RESPONSE_TO_CHALLENGE.md`) and the PI rulings. Design only; no implementation until the PI
approves. The approved POC is untouched. The learner is a black box shared by all arms, differing only in the knowledge base.

## 1. Question
Does accumulated knowledge from sources S reduce the number of observations needed, the synthesis effort and the miss rate on an unseen target t, without raising
false positives and without regressing earlier sources, versus a scratch learner and versus a hand-authored codebook, under identical conditions?

## 2. Arms (identical learner, budget, samples, seeds, compression code, negative set)

| Arm | KB | Purpose | LLM at run time | Authoring |
|---|---|---|---|---|
| A0 scratch | empty (base B only), searched uniformly **and** frequency-ordered (both reported) | Comparator | no | learner code by Claude |
| A1 accumulated | codebook learned from sources S (greedy MDL library learning, THEORY 2.1) | The hypothesis | no | algorithmic |
| A2-agent | hand-built idiom codebook (primitive library) and hand-built detector baselines, authored by a **fresh, independent agent** (see section 2.1); hashed and committed **before any target exists** | **Confirmatory comparator for A1** (FX-11) | no | **Independently agent-authored. Not a human-authored baseline.** A genuine human-authored baseline (A2-human) may be added later and is not substituted by this one |
| A2+ | A2-agent plus learned deltas | Reporting only | no | algorithmic |
| A3 shuffled | A1 with primitive parameter semantics permuted | Generic-prior control | no | algorithmic |
| A4 random | random codebook of matched size, mixed with B | Chance-level KB | no | algorithmic |
| A5 retrieval | **best-of-k** nearest source models with an edit budget equal to A1's search budget | Abstraction vs memorisation (H-X-03) | no | algorithmic |
| A6 pooled data | source samples as extra context, no primitives | Is it just more data | no | algorithmic |
| A7 content prior | byte-value and small-integer priors only, no composite primitives | Separates the content channel (FX-16, H-X-13) | no | algorithmic |

A3, A4 must not beat A1. Wherever "A2" appears below it means A2-agent. All arms are mixtures with B (A-X-02), so a flag bit bounds code-length negative transfer. **No arm calls an LLM at run time.**

### 2.1 Construction of A2-agent (Lee, 2026-11-28)
- Authored by a **fresh agent in a separate session**, with no access to: the learner's implementation or harness, this track's theoretical conclusions, hypotheses, priors, thresholds or results, the falsifier's material, or any held-out data. It receives only the base
  vocabulary and representation interface it must emit (MF section 3 and the signature DSL limits), the arm's output format, and published, protocol-agnostic idiom literature; it does **not** read the engine's parsers (that would be arm S5, not A2).
- Output: a primitive library plus hand-built detector baselines, with a log of sources consulted, hashed and committed before any target exists. Labelled everywhere "independently agent-authored", never "human" or "hand-written by a human".
- Residual correlation with the other LLM-authored components (learner, generators) is not removed by independence of the session; it is reported (L-X-11). A human-authored baseline, when added, is a separate arm (A2-human) and is not retrofitted into the freeze.

## 3. Sources, clusters, curriculum
- **Sources (revision 3, amended 2026-11-28 per Lee, see DESIGN_FREEZE amendments):** (i) the binary engine families with >= 10 distinct messages measured in `RESULT_STRUCTURE_SHARE.md` (giop, kerberos, ldap, modbus, onc-rpc, opcua, postgresql, rdp, smb1, smb2, socks5);
  (ii) **real client and server software in an isolated loopback environment** and (iii) **public sample captures** (Wireshark's library and similar), under the rules and checks of `SOURCE_POOL_PLAN`/`SOURCE_POOL_PROPOSAL.md`. Independently generated real traffic is preferred to synthetic fixtures.
  **No source is ever drawn from a target generator and no synthetic source pool is used** (FX-13). With engine families only, m <= 8 after leaving out the target and its lineage; real sources are expected to lift this and the cluster count, once the falsifier has extended the cluster map.
- **Strict separation** between training and held-out of protocol families and lineage clusters, implementations (product and version), capture sessions and evaluation sources; the falsifier has exclusive control of held-out data; duplicate and leakage checks across all datasets run before KB entry (`SOURCE_POOL_PROPOSAL.md`). Captures are untrusted input.
- **Clusters and lineage** are committed by the Falsifier *before* the KB is built: at least BER/ASN.1 (ldap, kerberos), SMB (smb1, smb2), and RPC/IDL encodings
  (onc-rpc, giop), plus the falsifier's additions. Hold out the target's whole lineage cluster. Expect about 7-8 independent clusters, which caps power (L-X-04).
- Draws: m in {0, 1, 2, 4, 8}, R = 10 draws and R orderings per m; strata: mixed (>= 3 clusters), same-cluster only, other-cluster only.
- The unit of analysis is the lineage cluster (not the message, not the family).

## 4. Metrics

**Primary (FX-17, R1): area under the held-out-recall-vs-n curve on a common subgrid.**
Primary grid n in {2, 3, 4, 6} independent flows (distinct messages, split by seed, A-03) for **every** target, so every arm and cluster is averaged over the same points; recall is measured on the
remaining distinct messages at *uniform-null-certified* FP <= eps (MF Lemmas 2-3), 20 resamples per n. AULC is the mean recall over the grid.
**Grid limit, stated:** fixture diversity is 10-64 distinct messages per family and recall needs held-out messages, so the common grid stops at n = 6; the confirmatory result says nothing about n >= 12.
A secondary extended grid per target, n in {2, 3, 4, 6, 8, 12, 16, 24, 32, 48, 64} truncated at floor(distinct/2), is reported descriptively.
**rho = (AULC_arm - AULC_A0) / max(1 - AULC_A0, 0.10)**: the fraction of the baseline's missing area closed, with a **floor of 0.10 on the denominator** so a near-perfect scratch learner cannot inflate it;
rho is not clipped below. The **raw difference AULC_arm - AULC_A0 is always reported beside rho**, and a target whose A0 AULC exceeds 0.90 is flagged as a ceiling case and excluded from the confirmatory mean (listed).
Abstention: recall is zero where the certificate cannot be met, so AULC mixes slow learning with abstaining; the **rho threshold is evaluated on AULC alone**, the abstention rate is reported with it, and a secondary
recall-given-no-abstention is reported.
**Secondary**: n* by interpolating a monotone fit of recall vs n (right-censored beyond the grid; survival-style estimator); never doubling, never a ratio of grid-quantised values.
The Occam ratio (0.61) is **not** a prediction (vacuous at these n, FX-17).

- Gamma(t | C) in bits (excludes L(C)); breakeven N_future = L(C)/Gamma.
- Search cost: candidate evaluations **and** CPU-seconds, reported together (FX-20).
- Miss rate on held-out implementations (H-X-05); field-role error at n in {2, 3, 5, 10, 100} against generator ground truth (H-X-09).
- Per-primitive Delta, families using it, leave-one-family-out re-discovery (H-X-02).
- **Safety gates**: (a) empirical Clopper-Pearson FP upper bound on the structured-negative set (H-X-06); (b) non-regression on earlier sources (H-X-12); abstention reported.
- Lower tail: worst-decile rho across clusters.
- Two reporting levels: model level (primary) and landed signature JSON (secondary, L-X-06).

## 5. Targets (tiers)
- **Tier 1 mechanism**: falsifier-private synthetic protocols, seed withheld and committed by SHA-256 before the KB is frozen. phi (overlap with the **frozen** KB) and the
  out-of-vocabulary rate are computed per target *before any run*; results are reported as a function of phi (dose-response). The falsifier's current sealed set is the
  high-phi end (disclosed); a second sealed set v2 with a documented OOV rate is recommended (PI/falsifier decision). Includes composition-novel targets (H-X-03), decoys
  and multiple implementations per protocol (H-X-05). Cleartext first message, loopback synthetic only (AGENTS.md).
- **Tier 0 breadth**: held-out engine families (authors' fixtures, L-X-05); sign-test breadth only, not independent evidence.
- **Tier 2 realism**: real protocols not in the engine fixtures and not by the engine's authors, as loopback traffic from independent implementations. **Approved by Lee on the same terms as the
  main track (reported by the coordinator, 2026-11-28); the held-out data belongs to the falsifier** and is never a source or tuning set. Source growth is a separate proposal: `SOURCE_POOL_PROPOSAL.md`.
- **Negative sets (R3).** (i) **Untouched structured set (the one the H-X-06 gate uses):** the falsifier's look-alikes plus loopback traffic from independent real implementations of protocols
  that are **outside the source set and outside the current target's cluster**, plus random bytes; disjoint from every KB source, from tuning data and from anything a learner has seen; held by the falsifier.
  (ii) **Touched set (informational only, labelled as such):** non-target engine-family fixtures and length-prefixed decoys; because those families are KB sources, it is not untouched (A-15) and biases the FP estimate in an unknown direction.
  Certified FP is called *uniform-null certified* everywhere. Tier 2 targets must come from protocols outside the source set and outside its lineage clusters (not LDAP, Kerberos or SMB again), else Tier 2 re-tests lineage.

## 6. Controls for leakage and confounds
Paired comparison (same samples, seeds, tie-breaks, budget, CPU limit); splits by distinct message and seed, never by case; KB frozen and hashed before targets are touched,
no tuning on targets (dev protocols disjoint); alternative model code (A-X-07) for headline numbers, since the structure share moves by about 0.1 with the code (RESULT);
positive control (KB built from the target's own primitives must show a large gain) and negative control (a deliberately wrong KB must hurt); LLM-use declaration in
`RESPONSE_TO_CHALLENGE.md` is part of the registration.

## 7. Confirmatory family, thresholds, statistics
- **Confirmatory contrasts**, each on paired lineage-cluster differences d_c (mean over the cluster's targets and draws, then one value per cluster, C about 8):
  H-X-01a (A1 vs A0, related clusters), H-X-01b (A1 vs A0, unrelated clusters; Tier 1 only unless Tier 2 supports it), **H-X-10 (A1 vs A2)**: non-inferior if the lower bound of the d_c interval for
  rho_A1 - rho_A2 exceeds -0.03, superior if the point estimate is >= +0.03 with lower bound > 0. Results using the A2 stand-in are labelled "A2 (agent stand-in)" until Lee decides the A2 author.
- **Decisive inference (R4): an exact sign-flip randomisation test on the C paired cluster differences** (all 2^C sign patterns, one-sided, statistic = mean difference), with the sign-flip (test-inversion) interval for the effect.
  A percentile bootstrap over about 8 clusters undercovers and is **not** used for decisions. The sign test is descriptive; a hierarchical Bayesian model is a sensitivity analysis only.
  Holm across the 3 contrasts needs the smallest p < 0.0167. With C = 8 the exact minimum p is 1/256 = 0.0039 and the observed pattern must be among the top 4 of 256 sign configurations, in practice all clusters
  positive (or all but one small negative): **an inconclusive result is the expected outcome unless the effect is large and consistent**, and is reported as inconclusive, not as support or refutation.
  Tier 1 targets come from at most two sealed generators (v1, v2); claims from Tier 1 are about the mechanism only and are reported per generator, with no pooled inference.
- **Threshold calibration (R2).** The values rho >= 0.10 (01a) and rho >= 0.05 (01b) are *floors*. Before any target is run, A3 (shuffled) and A4 (random) are run on dev protocols (disjoint from targets) under the same AULC pipeline;
  the operative threshold is theta = max(floor, 95th percentile of rho across the A3 and A4 null draws). If that percentile exceeds 0.10 the contrast is declared **underpowered** and reported as inconclusive. A1 must also exceed
  max(A3, A4) in paired rho (lower bound > 0), the structural-effect requirement already stated in section 2.
- **Safety gates** (each must pass; requirements, not effect tests, no correction): H-X-06 on the untouched structured negative set (R3); H-X-12 non-regression on every earlier source.
- Mixed-effects regression of rho on m, phi and arm with cluster as a random intercept is exploratory. Curve forms (1/m vs linear vs constant) are reported descriptively unless separated by a mean cross-validated log-loss difference >= 0.05 with
  lower bound > 0; only five m values exist, so the 1/m form is exploratory.

## 8. Pre-registration, stopping, hand-offs
- Step 0 (done): `PREREGISTRATION_STRUCTURE_SHARE.md`, `RESULT_STRUCTURE_SHARE.md`: structure share **about 0.2-0.3 depending on the integer code** (0.222 under the registered Elias-gamma code, CI [0.189, 0.278]; 0.326 under fixed 8-bit integers); macro-only transfer is bounded to roughly 11-16% of model cost (half-structure case). The family cut of >= 10 distinct messages was chosen after seeing counts (see RESULT addendum).
- Freeze thresholds, arms, metrics and exclusion rules before A1 is run. Stop if A3/A4 match A1, or the positive control fails.
- Hand-offs: falsifier owns generators, held-out implementations, negative set, lineage map and an independent harness evaluation; engineer owns the learner and arms;
  the PI decides A2's author, v2 and whether macro-only results justify expressive primitives (outside the approved POC).
- Negative results are reported with the same prominence as positive ones.
