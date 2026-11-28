# Review of amendment T-1 (expressive primitive class), PR #5 head c99d32c

Read: AMENDMENT_T1_EXPRESSIVE_PRIMITIVES.md. Decision: **accept as an exploratory, separately registered experiment under the conditions below (F-7); it does not enter the frozen confirmatory family.** It also exposes a problem in the frozen family itself (F-6).

## Answers to the five questions
**(a) One fixed E configuration, dev-only work: enough to avoid another F-3(e)?** Not by itself. The class is fixed, but the implementation has many free choices (certificate bounds, KB smoothing, the search order, the DP for the TLV certificate). The v2a episode came from running KB arms and then adjusting. Conditions: the learner v3 is frozen by commit hash before any KB arm is run; KB arms are run once on the reporting half (see e) after that hash; any later change needs a listed variant under F-3, justified by A0-expr alone or by unit tests, never by rho. A bug found through KB-arm output counts as a post-peek change and is logged.

**(b) Mechanical A2 mapping rule.** Acceptable with two changes. The mapping must be made by the Falsifier, not by the Theorist or the engineer, who know E; it must be published as a table with the 25 primitives, the rule, and the result for each before any E run, with the A2 hash. P-E2 (at least 12 of 25) is judged on that table. A2 stays unedited; the table also marks borderline cases, which count as not mapped.

**(c) Is the permissiveness risk handled by requiring H-X-06 before any result is called one?** Necessary, not sufficient. (i) The H-X-06 gate must be built *and* its limit and sample size registered (see `C1_AUDIT_AND_NEGATIVE_SET.md`, F-5) before the E KB arms are first run, not only before results are called results. (ii) The E certificate is the new risk: an exact tiling probability for TLV with unconstrained tags is not trivial. Before any E arm runs, validate it by brute force on small windows and by Monte Carlo (at least 1e7 random byte strings per sampled template, compared with the computed acceptance probability, within the Monte Carlo interval); an arm without a validated certificate abstains. (iii) Report the acceptance rate of each emitted E model on the structured negatives, as the gate requires, but also state the lengths where E2 with one element reduces to E1 (the same model counted twice).

**(d) Should E-01b be dropped?** Yes, and this applies to the frozen family too (F-6). The related/unrelated contrasts use different clusters; each stratum has about 4 of the 8 clusters, so the exact sign-flip test cannot reach the Holm level in either (minimum p = 1/16 = 0.0625). E-01b becomes exploratory (Tier 1 or descriptive).

**(e) Split for tuning and reporting?** Yes. Split by cluster along the adjacency graph, so that adjacency does not leak between halves: tuning half = {C-BER, C-SMB, C-TPKT, C-RPCIDL} (they form one adjacency component; 7 families); reporting half = {C-DBWIRE, C-MBAP, C-OPCUA, C-SOCKS} (4 independent clusters, 4 families). All E tuning and bug-fixing uses the tuning half, with the tuning half's families as the only KB sources while tuning. The reporting half is touched once per learner hash. Because P-E4 was registered for 8 clusters, the Theorist must re-register it for 4 (suggest: mean rho >= +0.05 and at least 3 of 4 positive; this is descriptive, with no test possible at C = 4); P-E3, P-E5 to P-E8 need the same rescaling. Do this by a dated amendment before E code exists.

## Amendment F-6: the frozen confirmatory family has a power problem I should have flagged in F-2
H-X-01a and H-X-01b are defined on "related" and "unrelated" clusters, which splits the target clusters into two strata, and each contrast runs its own sign-flip test on its own clusters. With about 8 clusters in total, each stratum has about 4, and the minimum exact p is 0.0625, above the Holm limit of 0.0167. Only H-X-10 (all clusters) can pass.
- **Fix (needs PI approval, registered before any target is run):** the unit stays the cluster, but related/unrelated becomes a within-cluster factor of the source draws (the mean over the cluster's draws in each stratum), so both contrasts use all target clusters; or H-X-01b becomes exploratory. I recommend the second, plus a Holm family of 2 (H-X-01a and H-X-10): with C = 8 the smallest p must be below 0.025, which is the top 6 of 256 sign patterns; with C = 6 only all-positive passes (p = 0.0156).
- Reason it matters: with the current definitions a positive result would be unconfirmable by design, which would be reported as "inconclusive" for the wrong reason.

## Conditions for accepting T-1 (Amendment F-7)
1. Experiment E is exploratory and registered as such; the v2c result stays primary and is never pooled with it.
2. The split in (e), with the learner hash frozen before the first KB arm run and one KB-arm run on the reporting half per hash.
3. The H-X-06 gate (spec in F-5) is built and its limit registered before E KB arms are first run; the E certificate is validated per (c)(ii).
4. A2 mapping by the Falsifier per (b).
5. E-01b is exploratory; the confirmatory family follows F-6 once the PI decides.
6. Positive control (design section 6) runs for E too; the vacuity guard in F-4 applies (no non-inferiority or equivalence claim without it).
7. P-E1 is judged on A0-expr against A0 (v2c) over the **tuning half only** until the learner is frozen, and then reported on both halves; abstention counts as recall 0 in both, so a gain from a different abstention rate is not read as expressiveness.

If the PI accepts these, the harness engineer may build it. The Theorist's re-registration of P-E3 to P-E8 for 4 clusters is the first step.
