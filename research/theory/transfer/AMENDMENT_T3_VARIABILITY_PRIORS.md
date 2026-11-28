# AMENDMENT T-3 (PROPOSED): transfer through priors on field variability (Sonnet 1, 2026-11-28)

**Status: proposal for falsifier review; no code, no data touched.** Predictions are registered by the commit that adds this file. T-2 capture stays shelved. Frozen v2c ("not run: instrument insensitive") and E ("stopped: instrument limit") are not replaced or pooled.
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

## 3. Learner v4 and arms (capability is separated from transfer)
- **v4 learner** (one configuration, no variants): the v2c segments (CONST, VAR, one LEN, window 24, no SET, no E class) with the posterior-based constant selection above: choose the constant set S that maximises Pi r_j subject to certified bits >= 19.93, ties broken as stated per arm. Same code for every arm; the arms differ only in the source of r_j.
- **A0-v4-rand**: r_j from a uniform prior that depends on n only (no offset, no value class); ties broken uniformly at random (averaged over resamples).
- **A0-v4-first**: same but ties broken by lowest offset (a hand-written "magic comes first" prior, shipped as the stronger scratch comparator, FX-04/FX-20).
- **A1-v4**: r_j from the learned KB (leave-cluster-out sources, m = 4 mixed as in C1; no source from the target's cluster).
- **A3-v4** (KB with the (phi, n) cells permuted across cells, same marginals) and **A4-v4** (random calibrated-looking r with the KB's marginal): null controls.
- **A2-prior-agent** (optional, descriptive): variability rules authored by a fresh independent agent without access to data, the learner, this theory or held-out, labelled independently agent-authored, not human-authored.
- **A-offset-only** (ablation): the KB restricted to offset bucket and n.
- **Capability vs transfer:** *likelihood effect* = A0-v4 (both tie-breaks) vs v2c A0, descriptive, **expected to be positive for a reason unrelated to transfer** (it fits fewer constants), and not claimed; *transfer effect* = A1-v4 vs the **stronger** of A0-v4-rand and A0-v4-first, per cluster.
- **Positive control PC1:** r_j built from the target's own full message set (deliberate leak). **PC2:** the same r values shuffled across positions within the target (information destroyed, marginal kept). Engineer's registered rule: PC1 passes iff mean cluster rho >= 0.25 and a majority of clusters positive; PC2 should be near 0. Failure means "not run: instrument insensitive"; the vacuity guard (F-4) applies.
- LLM use: drivers and code LLM-authored; no LLM at run time; A2-prior-agent is LLM-authored by a fresh session.

## 4. Stages (each stops or releases the next; F-7-style conditions)
- **Stage A (learner-free mechanism check, tuning half sources only, leave-cluster-out):** over positions identical in n = 2..6 samples, measure the KB's AUC at separating positions that stay constant (next-message match probability >= 0.9) from those that do not, and the log-loss improvement over the uninformative n-only prior. **Stop rule: AUC < 0.60 or log-loss gain < 0.02 nats per position -> T-3 stops** (the features carry no information; report).
- **Stage B:** build v4, run PC1/PC2 and the arms on the **tuning half**; freeze the learner hash only if PC1 passes.
- **Stage C:** one KB-arm run on the reporting half per hash (ledger); descriptive (4 clusters cannot support a test, min sign-flip p = 1/16); gate pending.
Sensitivity: certificate 14 and 28 bits (F-1), which change the number of constants needed (2 and 4).

## 5. Registered predictions (priors mine)
| ID | Prediction | Prior |
|---|---|---|
| P-T3-1 | **Stage A:** KB AUC >= 0.65 and log-loss gain >= 0.05 nats per position (leave-cluster-out) | 0.60 |
| P-T3-2 | **PC1** passes on the tuning half (rule above) and PC2 is within +-0.05 of 0 | 0.70 |
| P-T3-3 | **Transfer, tuning half (post-hoc-motivated):** mean cluster rho(A1-v4 vs the stronger A0-v4) >= +0.05 and >= 3 of 4 clusters positive (rho >= +0.02) | 0.45 |
| P-T3-4 | **Pattern on the reporting half, fixed before the run, from Stage 0's miss composition:** rho >= +0.05 on C-OPCUA (constants 100% of misses); |rho| <= 0.05 on C-DBWIRE and C-SOCKS (abstention-dominated, 69% and 77%); C-MBAP uncertain (constants 48%), no prediction | 0.45 for the full pattern |
| P-T3-5 | **Null arms:** the 95th percentile of cluster rho over A3-v4 and A4-v4 draws <= 0.02, and rho(A1-v4) exceeds max(A3, A4) in the mean and in >= 3 of 4 tuning clusters | 0.55 |
| P-T3-6 | **No harm:** no cluster has rho(A1-v4) < -0.05 against the stronger A0-v4 | 0.70 |
| P-T3-7 | **Small-n effect:** rho at n = 2 exceeds rho at n = 6 in >= 3 of 4 tuning clusters (benefit vanishes as data accumulates, P-X-01d) | 0.60 |
| P-T3-8 | **Which feature:** the offset-only KB reaches >= 50% of the full-feature KB's gain | 0.50 |
| P-T3-9 | **Robustness:** the sign of the mean tuning-half rho in P-T3-3 is unchanged at 14 and 28 bits | 0.65 |
| P-T3-10 | **Authored comparator (descriptive):** rho(A1-v4) - rho(A2-prior-agent) >= -0.03 | 0.40 |
| P-T3-11 | **Fixture-habit leakage:** the Tier 1 (falsifier generator) effect, when run, is smaller than the dev-fixture effect | 0.70 |
All are reported, met or not. P-T3-4 predicts heterogeneity, not just a mean: a uniform positive result across all four reporting clusters would contradict the mechanism (abstention-dominated families should not respond) and would be read as a warning sign.

## 6. Limits and risks
- **Fixture-habit leakage (L-X-05):** the fixtures are mutations of few seeds written by the engine's authors, so "which positions vary" partly reflects the authors' mutation habits, not protocol design; a KB can learn the habit. Dev results are likely inflated; claims about real protocols need Tier 1 ground-truth variability from the falsifier's generators and Tier 2 real implementations, and T-2 complete-message capture (shelved) would be the independent data.
- **Metric exploitation:** the minimal-template optimum is permissive (section 2); H-X-06 is the check and is pending.
- **Abstention-dominated families** (ldap, postgresql, socks5) are not addressed: the learned template has too few identical positions to certify; a prior cannot create constants (SET and E-class structure are out of scope).
- Independence across positions is approximate; co-varying fields (version and type) break it. First-message only, window 24, four clusters on the reporting half.
- A positive result would support "a learned prior on field variability helps a template learner at small n on these fixtures", not "protocol knowledge accumulates and transfers" in general.

## 7. Questions for the falsifier
(a) Is the A0-v4-first comparator enough of a strong scratch baseline, or should it also have a frequency-style prior on offsets? (b) Are the Stage A stop thresholds (AUC 0.60, 0.02 nats) acceptable? (c) Is P-T3-4's pre-run heterogeneity prediction a fair test, given that Stage 0 shaped it? (d) Should the authored comparator A2-prior-agent be built, and by whom? (e) How should the gate be evidenced for a template that is deliberately minimal?
