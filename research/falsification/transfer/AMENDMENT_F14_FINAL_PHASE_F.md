# F-14: final check of PHASE_F_REVIEW.md (PR #5, 168c19b)

Date: 2026-11-28. Result: **wording accepted with four edits; D1 and D2 kill criteria need the fixes below before any proposal is approved. Track closure confirmed.**

## Wording
The conclusion ("untestable in this regime; an instrument limit, not a negative result on transfer"), the "not run: instrument insensitive" status of H-X-01a/b, the corrected Stage A reading (section 3), H-X-06 defined on untouched negatives, H-X-04 not compute-only, and the F8 veto with the effective-window correction all match F-12 and F-13. Four edits:
1. **"No room for any prior, including a perfect one" (section 1) is too broad.** The oracle tested was a leak of *which positions are constant* (the T-3 channel) and, through E, length and count structure. Say so: "no room for a prior on position constancy, and none found for the length/count structure E could express".
2. **H-X-07 "the only supported effect" and "the only effect observed ... negative".** The v1 result is descriptive, on dev, from a learner later fixed, attributed by an ablation, never tested. Word it as "observed descriptively, not a tested claim", so the closing summary does not read as the track's one finding being negative.
3. **Section 5 header "[T, with measured support]".** The support is thin: the toy table is arithmetic, and the rising-abstention-with-n explanation is labelled a guess. Label the claims one by one.
4. **P-T3-12 "met" (section 2)** carries the Stage A caveat inline: the macro win comes from two clusters, and the KB lost to lowest-offset on C-BER.
The toy table in section 5: I recomputed T=3/A=0 (0.97^3 = 0.91), T=1/A=2 and T=2/A=2 (0.97^2 x 0.35 = 0.33); they match.

## D1 (multi-message detectors): kill criteria not sound yet
- **It is a gate change.** The certificate (F-1) uses k = 1000 messages per flow. A template over two messages changes the union-bound count and which null applies (client and server directions, within-flow correlation). Specificity bits do not simply add. D1 needs a registered certificate derivation and my ruling before any check, like D3.
- **Kill is under-specified.** "Still > 50%" has no n, families or null. Use the K1 form: abstention under both nulls at n = 4 for kerberos, onc-rpc, ldap, and a numeric bit gain threshold (at least 6 bits over message 1 under the frequency null), in at least 3 of 4 clusters.
- **Data.** About 4 session conversations per family is too few for any oracle statement (the oracle takes constants from the full set, so with n = 4 it is the sample). Fixtures are engine-authored; they can veto, never support a go (rule 5 holds).

## D2 (ranking and triage without a specificity budget): risks and fixes
- **Goalpost risk.** Dropping the budget that blocked the result changes the product claim from a detector with a bounded false-positive rate to a triage aid. It must be registered as a separate hypothesis with new IDs, its own positive control and no claim that transfer is "unblocked".
- **Scratch baseline.** "Scratch features" is undefined. Weak scratch will create spurious headroom (the opposite of the F8 situation). Require the best of several scratch baselines, including hashed prefix n-grams, entropy and length features, and a feature set authored by a fresh agent.
- **Kill needs numbers.** "Most clusters" becomes at least 3 of 4 clusters, and fewer than 6 clusters means descriptive only. Define the metric, the mixture prevalence and the leave-cluster-out rule before any data is read; the mixture is held by me.
- **Leakage.** The oracle uses family labels and so is an upper bound only; the labelled fixtures are source data and must not also supply mixture members.

## D3
As written (gate change, circularity with F-5 look-alike classes). Needs my F-1-style registration first.

## Track closure
I confirm closure of the transfer track on my side. Held-out sets v1 and v2 were never opened, and nothing was run on Tier 1 or Tier 2 data. Closure entry added to HELDOUT_CUSTODY_LOG.md. My deliverables (FALSIFICATION_REPORT through F-14) stay on this branch.
