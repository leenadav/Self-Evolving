# AMENDMENT T-3 (PROPOSED): transfer through priors on field variability (Sonnet 1, 2026-11-28)

**Status: ACCEPTED WITH CONDITIONS by the falsifier (F-11, `research/falsification/transfer/AMENDMENT_F11_T3_REVIEW.md`); conditions C1-C5 and the other F-11 requirements are recorded in section 8, which governs where it differs from sections 1-7. Learner renamed v5p ('v4' stays reserved for the falsifier's F-10 variants). Stage A may start; Stage B (building the learner, running arms) is unlocked by this record. No code, no data touched at the time of writing.** Predictions are registered by the commit that adds this file. T-2 capture stays shelved. Frozen v2c ("not run: instrument insensitive") and E ("stopped: instrument limit") are not replaced or pooled.
Priors are mine and not evidence.

## 1. Motivation and an honest provenance note
Stage 0 (`research/experiments/transfer_harness/STAGE0_RESULT.md`, PR #7) decomposes A0's missed recall on the dev families: **constants that happened to be constant in the few training messages** (100% of misses in kerberos, onc-rpc, opcua, smb1, smb2; 49-72% in giop, modbus, rdp) and
**certificate abstention** (57-77% in ldap, postgresql, socks5), with length/E fields 0-26%. So the failing decision is "is this position constant or variable?" at n = 2-6, which is exactly where a prior can matter (THEORY 4.2-4.3: at small n priors, not data, decide structure).
**Provenance:** T-3 is motivated by dev data I have now read. Any T-3 result on the tuning half is therefore post-hoc-motivated; that is why predictions precede code, the learner is frozen on the tuning half, and the reporting half is touched once per hash.

## 2. Theory: the decision that fails, and what a KB can say about it
Per position j in the window, latent Z_j in {C (constant value c_j), V (variable)}. After n messages in which the position holds the same byte, with Lemma 5 (MF): a position that actually varies with a dominant value of probability p looks constant with probability about p^n, so for n = 3 and p = 0.8 it still looks constant with probability 0.51.
Posterior with prior pi = P(C | features): P(C | identical) = pi / (pi + (1 - pi) kappa_n), kappa_n = P(n identical | V). **When kappa_n is large (small n, low-entropy variable fields) the posterior is essentially the prior**; hence the prior is where transfer can act.
**Features phi_j are observable at small n and are not content:** offset bucket (0, 1, 2, 3, 4-7, 8-15, 16-23), value class of the repeated byte (0x00; 0x01-0x1f; printable; >= 0x80), whether the position lies in a detected length field, adjacent positions' identity pattern, message-length bucket, n. The byte value itself as content (v1's byte prior, which caused negative transfer) is **not** used; only its class.
**Prior = learned calibration.** For each source (certified model of all its messages) and many resamples of n messages, for every position identical in the sample, label = the empirical probability that the *next* message matches that byte (from the remaining messages). The KB is the map (phi, n) -> r, fitted by Laplace-smoothed counts with back-off to coarser cells (cell -> offset bucket -> global), pseudo-count s = 4: a hierarchical-Bayes shrinkage (THEORY 2.2), not a classifier library.

**Why this matters for recall (decision theory, derived).** Under the harness metric (recall of exact CONST matches; abstain below the certificate bits) a template with constant set S has expected recall about Pi_{j in S} r_j (positions assumed independent: a stated approximation, false for co-varying fields),
and must have certified specificity >= 19.93 bits, about 3 constant bytes. The recall-optimal template uses the **fewest constants that clear the certificate, chosen by highest r_j**. A learner that turns *every* identical position into CONST (v2c) is not optimal under this metric. Illustration (arithmetic only): 10 identical positions, 4 truly constant (r = 0.97) and 6 accidental (r = 0.35); an uninformed choice of 3 gives expected recall 0.196, perfect ranking gives 0.913.
**The gain from a KB is therefore a function of its ranking quality (AUC) among identical positions**, and is zero when the features carry no information. This is a mechanism claim T-3 tests in a learner-free stage first (section 4, Stage A).
**Gate caveat (important):** the optimiser pushes toward the *minimal* specific template, i.e. the permissive direction. The uniform-null certificate does not police that; only the structured-negative gate H-X-06 (F-5) can. Every T-3 recall figure is labelled "gate pending" until a usable negative set exists, and number of constant bytes, certified bits and acceptance on the touched engine-fixture negatives are reported with each result.

## 3. Learner v5p and arms (capability is separated from transfer)
- **v5p learner** (one configuration, no variants): the v2c segments (CONST, VAR, one LEN, window 24, no SET, no E class) with the posterior-based constant selection above: choose the constant set S that maximises Pi r_j subject to certified bits >= 19.93, ties broken as stated per arm. Same code for every arm; the arms differ only in the source of r_j.
- **A0-v5p-rand**: r_j from a uniform prior that depends on n only (no offset, no value class); ties broken uniformly at random (averaged over resamples).
- **A0-v5p-first**: same but ties broken by lowest offset (a hand-written "magic comes first" prior, shipped as the stronger scratch comparator, FX-04/FX-20).
- **A1-v5p**: r_j from the learned KB (leave-cluster-out sources, m = 4 mixed as in C1; no source from the target's cluster).
- **A3-v5p** (KB with the (phi, n) cells permuted across cells, same marginals) and **A4-v5p** (random calibrated-looking r with the KB's marginal): null controls.
- **A2-prior-agent** (**required** by F-11 section 3): variability rules authored by a fresh independent agent without access to data, the learner, this theory or held-out, labelled independently agent-authored, not human-authored.
- **A-offset-only** (ablation): the KB restricted to offset bucket and n.
- **Capability vs transfer:** *likelihood effect* = A0-v5p (both tie-breaks) vs v2c A0, descriptive, **expected to be positive for a reason unrelated to transfer** (it fits fewer constants), and not claimed; *transfer effect* = A1-v5p vs the **stronger** of A0-v5p-rand and A0-v5p-first, per cluster.
- **Positive control PC1:** r_j built from the target's own full message set (deliberate leak). **PC2:** the same r values shuffled across positions within the target (information destroyed, marginal kept). Engineer's registered rule: PC1 passes iff mean cluster rho >= 0.25 and a majority of clusters positive; PC2 should be near 0. Failure means "not run: instrument insensitive"; the vacuity guard (F-4) applies.
- LLM use: drivers and code LLM-authored; no LLM at run time; A2-prior-agent is LLM-authored by a fresh session.

## 4. Stages (each stops or releases the next; F-7-style conditions)
- **Stage A (learner-free mechanism check, tuning half sources only, leave-cluster-out):** over positions identical in n = 2..6 samples, measure the KB's AUC at separating positions that stay constant (next-message match probability >= 0.9) from those that do not, and the log-loss improvement over the uninformative n-only prior. **Stop rule: AUC < 0.60 or log-loss gain < 0.02 nats per position -> T-3 stops** (the features carry no information; report).
- **Stage B:** build v5p, run PC1/PC2 and the arms on the **tuning half**; freeze the learner hash only if PC1 passes.
- **Stage C:** one KB-arm run on the reporting half per hash (ledger); descriptive (4 clusters cannot support a test, min sign-flip p = 1/16); gate pending.
Sensitivity: certificate 14 and 28 bits (F-1), which change the number of constants needed (2 and 4).

## 5. Registered predictions (priors mine)
| ID | Prediction | Prior |
|---|---|---|
| P-T3-1 | **Stage A:** KB AUC >= 0.65 and log-loss gain >= 0.05 nats per position (leave-cluster-out) | 0.60 |
| P-T3-2 | **PC1** passes on the tuning half (rule above) and PC2 is within +-0.05 of 0 | 0.70 |
| P-T3-3 | **Transfer, tuning half (post-hoc-motivated):** mean cluster rho(A1-v5p vs the stronger A0-v5p) >= +0.05 and >= 3 of 4 clusters positive (rho >= +0.02) | 0.45 |
| P-T3-4 | **Pattern on the reporting half, fixed before the run, from Stage 0's miss composition:** rho >= +0.05 on C-OPCUA (constants 100% of misses); |rho| <= 0.05 on C-DBWIRE and C-SOCKS (abstention-dominated, 69% and 77%); C-MBAP uncertain (constants 48%), no prediction | 0.45 for the full pattern |
| P-T3-5 | **Null arms:** the 95th percentile of cluster rho over A3-v5p and A4-v5p draws <= 0.02, and rho(A1-v5p) exceeds max(A3, A4) in the mean and in >= 3 of 4 tuning clusters | 0.55 |
| P-T3-6 | **No harm:** no cluster has rho(A1-v5p) < -0.05 against the stronger A0-v5p | 0.70 |
| P-T3-7 | **Small-n effect:** rho at n = 2 exceeds rho at n = 6 in >= 3 of 4 tuning clusters (benefit vanishes as data accumulates, P-X-01d) | 0.60 |
| P-T3-8 | **Which feature:** the offset-only KB reaches >= 50% of the full-feature KB's gain | 0.50 |
| P-T3-9 | **Robustness:** the sign of the mean tuning-half rho in P-T3-3 is unchanged at 14 and 28 bits | 0.65 |
| P-T3-10 | **Authored comparator (descriptive):** rho(A1-v5p) - rho(A2-prior-agent) >= -0.03 | 0.40 |
| P-T3-11 | **Fixture-habit leakage:** the Tier 1 (falsifier generator) effect, when run, is smaller than the dev-fixture effect | 0.70 |
All are reported, met or not. P-T3-4 predicts heterogeneity, not just a mean: a uniform positive result across all four reporting clusters would contradict the mechanism (abstention-dominated families should not respond) and would be read as a warning sign.

## 6. Limits and risks
- **Fixture-habit leakage (L-X-05):** the fixtures are mutations of few seeds written by the engine's authors, so "which positions vary" partly reflects the authors' mutation habits, not protocol design; a KB can learn the habit. Dev results are likely inflated; claims about real protocols need Tier 1 ground-truth variability from the falsifier's generators and Tier 2 real implementations, and T-2 complete-message capture (shelved) would be the independent data.
- **Metric exploitation:** the minimal-template optimum is permissive (section 2); H-X-06 is the check and is pending.
- **Abstention-dominated families** (ldap, postgresql, socks5) are not addressed: the learned template has too few identical positions to certify; a prior cannot create constants (SET and E-class structure are out of scope).
- Independence across positions is approximate; co-varying fields (version and type) break it. First-message only, window 24, four clusters on the reporting half.
- A positive result would support "a learned prior on field variability helps a template learner at small n on these fixtures", not "protocol knowledge accumulates and transfers" in general.

## 7. Questions for the falsifier
(a) Is the A0-v5p-first comparator enough of a strong scratch baseline, or should it also have a frequency-style prior on offsets? (b) Are the Stage A stop thresholds (AUC 0.60, 0.02 nats) acceptable? (c) Is P-T3-4's pre-run heterogeneity prediction a fair test, given that Stage 0 shaped it? (d) Should the authored comparator A2-prior-agent be built, and by whom? (e) How should the gate be evidenced for a template that is deliberately minimal?

## 8. Conditions recorded after the falsifier's ruling F-11 (2026-11-28)
**Naming.** The learner is **v5p** everywhere. It is not built on the F-10 variants and the F-10 selection does not feed it. It is one pre-listed configuration (no variant search), and it was motivated by dev data, so it is **not judged by whether rho turns positive**. The likelihood effect (A0-v5p vs v2c) is descriptive and never claimed as transfer; the transfer claim is only A1-v5p vs scratch under the same learner. Every v5p result lists, in absolute AULC and side by side, v2c, the F-10 selected variant (or "none selected") and the best v5p scratch arm; no cross-learner contrast is a transfer claim.

**Stage A additions (stop rule unchanged, not a pass rule).** Macro-average AUC and log-loss over lineage clusters, not pooled over positions, with a lineage-cluster bootstrap interval; proceed to Stage B only if the AUC lower bound exceeds 0.55. Report the same metrics for (i) the lowest-offset ranking and (ii) the n-only prior; the KB must beat (i) in AUC or the transfer claim has no content. Run the pipeline on shuffled features (permutation null): AUC must be 0.50 within sampling error. Report label resolution (messages available for the next-message label per source and n; with about 11 messages per family and n = 6, labels rest on about 5 messages).

**Scratch baselines.** Add **A0-v5p-run**: prefer identical positions inside longer runs of identical positions (a data-only rule using one of the KB's own features; scratch information). **A2-prior-agent is required**: a fresh independent agent authors variability rules without access to data, the learner, this theory or held-out data, labelled independently agent-authored, not human-authored. The per-cluster "stronger scratch" is chosen after seeing results; this biases against transfer and is accepted, but any later confirmatory use must fix a single comparator before that run.

| Condition | Content |
|---|---|
| **C1** | Every v5p template, **scratch arms included, same code path**, must satisfy a **frequency-null certificate**: >= 19.93 bits where byte probabilities are the byte frequencies of the pooled source messages (leave-cluster-out), **in addition to** the F-1 uniform-null certificate. Reason: the KB's value-class feature will rank 0x00 and 0x01-0x1f positions highest, which are the least specific against real, non-uniform traffic; a high recall could come from permissiveness. |
| **C2** | Each arm reports the number of constants, **both** certified bit counts, and acceptance on the touched dev look-alike negatives. **Every v5p recall figure is labelled "gate pending"** until the untouched F-5 set (>= 3000 messages, >= 10 sources, look-alike classes, upper bound <= 1%) has been run once per frozen hash by the falsifier. If A1-v5p fails H-X-06 or H-X-12, **no transfer claim stands, whatever rho is.** |
| **C3** | Stage 0 decomposed all 11 dev families, including the four reporting-half families, so **P-T3-4 is post-hoc-informed** and the reporting half is no longer virgin. It remains a coherence check (a uniform positive result is a warning), not evidence. The reporting half is still touched once per hash with the ledger, and nothing is tuned on it. |
| **C4** | T-3 yields **no confirmatory inference** on the dev half (4 reporting clusters: minimum sign-flip p = 1/16; T-2 is shelved, so no pool of >= 6 target clusters exists). The only candidate route is the falsifier's Tier 1 generators (sealed v1/v2): after the v5p hash is frozen and Stage B passes, the falsifier checks whether they give >= 6 lineage clusters. Until then T-3 is a **descriptive mechanism test**, and H-X-01a and H-X-10 remain "not testable". |
| **C5** | PC1 and PC2 are rerun on the final learner under F-8 (PC1 >= 0.25 with >= C-1 clusters positive, plus PC2). The PC1 majority rule in section 3 and P-T3-2 is **replaced** by the F-8 rule. Failure means "not run: instrument insensitive". |

**Additional registered predictions (before any code).**
| ID | Prediction | Prior |
|---|---|---|
| P-T3-12 | Stage A: the KB's macro-average AUC beats the lowest-offset ranking's, with the AUC lower bound above 0.55, and the shuffled-feature run gives AUC 0.50 +- 0.02 | 0.55 |
| P-T3-13 | C1 binds: under the frequency-null certificate v5p templates use at least as many constants as under the uniform-null alone for every family, and mean A0-v5p recall under C1 is lower than under the uniform-null alone | 0.70 |
Reading rule: P-T3-3 and P-T3-4 are reported as written but, per C3 and C4, are descriptive and post-hoc-informed; no result on them licenses a transfer claim unless H-X-06 and H-X-12 pass (C2).
