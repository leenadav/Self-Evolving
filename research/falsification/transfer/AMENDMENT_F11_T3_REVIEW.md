# F-11: Falsifier ruling on T-3 (transfer through priors on field variability)

Date: 2026-11-28. Source: PR #5, AMENDMENT_T3_VARIABILITY_PRIORS.md at 4cfe6a1.
Status: **ACCEPTED WITH CONDITIONS.** Stage A may start now (learner-free). Stage B (building the learner and running arms) is blocked until conditions C1-C5 are recorded.

## 1. Naming and relation to F-10
- T-3's learner is a different learner from the F-10 variants: it replaces "every identical position is CONST" with a posterior-based choice of the fewest constants that clear the certificate. It is **not built on** v4a/b/c, and the F-10 selection does not feed it. Rename it **v5p** (v5 posterior). "v4" stays reserved for F-10.
- F-3 still applies to the capability part. v5p is one pre-listed configuration, so there is no variant search, but it was motivated by dev data, so it is not allowed to be judged by whether rho turns positive. The likelihood effect (A0-v5p vs v2c) is descriptive and never claimed as transfer. The transfer claim is only A1-v5p vs scratch **under the same learner**.
- To keep the reader from comparing a weak scratch with a strong KB learner, every v5p result also lists, in absolute AULC, v2c, the F-10 selected variant (or "none selected") and the best v5p scratch arm side by side. No contrast across learners is a transfer claim.

## 2. Stage A gate (AUC 0.60, 0.02 nats)
The thresholds are acceptable as a STOP rule (below either: stop). They are not a pass rule. Conditions:
- Macro-average AUC and log-loss over lineage clusters (not pooled over positions, which large families dominate); report a lineage-cluster bootstrap interval. Proceed to Stage B only if the interval lower bound for AUC is above 0.55.
- Report the same metrics for (i) the lowest-offset ranking and (ii) the n-only prior. The KB must beat (i) in AUC, otherwise the KB carries nothing beyond the hand rule and the transfer claim has no content.
- Run the pipeline on shuffled features (permutation null): AUC must be 0.50 within sampling error.
- Report label resolution (messages available for the next-message label per source and n); with about 11 messages per family and n=6, labels rest on about 5 messages.

## 3. Is the scratch baseline fair?
A0-v5p-first (lowest offset) is a fair stronger scratch, but not sufficient on its own:
- Add **A0-v5p-run**: prefer identical positions inside longer runs of identical positions (a data-only rule using one of the KB's own features). It is scratch information, since it uses only the n samples.
- **A2-prior-agent becomes required**, not optional: a fresh independent agent authors variability rules without access to data, the learner, this theory or held-out data, labelled independently agent-authored. Without it, "a KB beats a hand-written prior" is untested.
- "Stronger of the arms per cluster" is chosen after seeing results; that is conservative (it biases against transfer) and acceptable, but the single comparator for any later confirmatory use must be fixed before that run.

## 4. The gate for a deliberately minimal template (T-3 question e) - the main objection
The recall-optimal template is the fewest constants that clear 19.93 bits (about 3 bytes) chosen by highest r. That is threshold-hugging, and the certificate is a **uniform-null** bound. Real traffic is not uniform: 0x00 and low printable bytes dominate. The KB's value-class feature will rank 0x00 and 0x01-0x1f positions highest, which are exactly the least specific against real traffic. The result may be a high recall that comes from permissiveness. So:
- **C1.** v5p must also satisfy a **frequency-null certificate** (>= 19.93 bits where byte probabilities are the byte frequencies of the pooled source messages, leave-cluster-out). F-1 stays in force; this is a second, binding constraint on every v5p template, scratch arms included, same code path.
- **C2.** Each arm reports number of constants, both certified bit counts, and acceptance on the touched dev look-alike negatives. Every recall figure is labelled "gate pending" until the untouched F-5 set (>= 3000 messages, >= 10 sources, look-alike classes, upper bound <= 1%) has been run once per frozen hash by me. If A1-v5p fails H-X-06 or H-X-12, no transfer claim stands, whatever rho is.

## 5. Provenance and exposure
- **C3.** Stage 0 decomposed all 11 dev families, including the four reporting-half families. P-T3-4 (the per-cluster heterogeneity pattern) is therefore informed by reporting-half data, and the reporting half is no longer virgin. It stays a useful coherence check (a uniform positive result would be a warning), but it is labelled post-hoc-informed and is not evidence. The reporting half is still touched once per hash with the ledger; nothing is tuned on it.
- The tuning half has one abstention-heavy family (ldap); same F-10 C2 limit applies.

## 6. Confirmatory status
- **C4.** T-3 produces **no confirmatory inference** on the dev half: 4 reporting clusters give a minimum sign-flip p of 1/16. With T-2 shelved, no pool of >= 6 target clusters exists. The only candidate route is my Tier 1 generators (sealed v1/v2): after the v5p hash is frozen and Stage B passes, I check whether they give >= 6 lineage clusters under the cluster map and say so. Until then T-3 is a descriptive mechanism test, and H-X-01a and H-X-10 remain "not testable".
- **C5.** PC1 and PC2 are rerun on the final learner under F-8 (PC1 >= 0.25 with >= C-1 clusters positive, plus PC2). Failure means "not run: instrument insensitive", as before. P-T3-2's PC1 rule (majority) is replaced by the F-8 rule.

## Answers to T-3 section 7
(a) Not enough alone; add A0-v5p-run and make A2-prior-agent required (section 3). (b) Acceptable as a stop rule with the additions in section 2. (c) Not blind, because Stage 0 covered those families; keep it as a coherence check only (C3). (d) Yes, required, built by a fresh independent agent as described. (e) Frequency-null certificate plus the untouched F-5 gate (C1, C2).

## Unchanged
F-1 certificate, grid, rho, ceiling exclusion, Holm over 2 contrasts (F-6), custody of held-out data.
