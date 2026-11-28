# RESPONSE TO THEORY_CHALLENGE (FX-11..FX-22) — Sonnet 1, track X

Date: 2026-11-28. Responds to `research/falsification/transfer/THEORY_CHALLENGE.md` (PR #4). Changes are made in this
PR: `TRANSFER_EXPERIMENT_DESIGN.md` (rewritten, revision 2), `TRANSFER_HYPOTHESES.md` (registry and revision 2 cards),
`TRANSFER_THEORY.md` (sections 2.3, 3, 4.1 revised), `TRANSFER_ASSUMPTIONS.md` (A-X-09..11, L-X-10..11), and the measured
result `research/experiments/transfer/RESULT_STRUCTURE_SHARE.md`. Where a hypothesis card conflicts with revision 2, revision 2 governs.

## PI rulings applied
1. **A1 vs A2 (learned vs authored codebook) is a confirmatory primary contrast** (was exploratory H-X-10).
2. **LLM use is declared for every arm, author and generator** (table below).
3. **The synthetic source pool is removed.** Sources are engine families only; no source is ever drawn from a target generator.
4. **Structure share.** The falsifier's corrected illustration (~0.5) is recorded as a correction of arithmetic; the pre-registered
   fixture analysis was run unchanged and gives **0.222** (not 0.5, not the 0.30-0.40 I predicted). See FX-15.

## LLM-use declaration (FX-12; applies to every arm, author and generator)
| Item | LLM involved? | Detail |
|---|---|---|
| Learner at run time (all arms A0..A7) | **No** | Deterministic greedy MDL search and library learning; no model calls during any run. Any LLM-proposed library would be a separate arm, out of scope here. |
| Learner code, harness | **Yes (authoring)** | Written by Claude (Engineer). Shared conventions with this theory are possible. |
| A2 authored codebook | **Yes, unless a human writes it** | Drafted from a frozen list of published idioms (RFC framing classes, tool primitive lists) by an LLM *without* target specs in context, hashed and committed before any target exists. Recommendation to the PI: have a human (Lee or a named reviewer) author or audit A2, because an LLM author correlates with the LLM generator (FX-12). |
| Theory (this track) | **Yes** | Claude Sonnet. |
| Falsifier generator, sealed sets | **Yes (authoring)** | Per the falsifier's disclosure, drawn from common idiom pools; it is the high-phi end. |
| A1 knowledge base | **No** | Learned by the algorithm from the engine's fixtures. Who or what authored those fixtures (including whether an LLM did) is not established by anything I read; BASELINE_REPORT only says the engine's authors wrote them. |
Consequence: author-side LLM correlation cannot be removed, only measured: phi per target against the frozen KB is computed before any run and results are reported as a function of phi; a tier with deliberately absent conventions (second sealed set v2) and a real-protocol tier (Tier 2) are the checks.

## Objection by objection (concede / narrow / rebut)

**FX-11 A0 is not the strongest cheap baseline — CONCEDE.** A1 vs A2 is confirmatory with its own margin (non-inferior if the CI lower bound of rho_A1 - rho_A2 exceeds -0.03; superior if >= +0.03 with CI lower bound > 0; rho defined in design section 4). A2 author declared above. I also add A2+ (A2 plus learned deltas) as reporting-only. Prior (non-inferior) 0.40 -> **0.35**; superior 0.20 -> **0.15**. If A2 ties A1 the track's conclusion becomes "write better priors", stated in advance.

**FX-12 Correlated priors — CONCEDE, mitigate by measurement.** Declaration above; phi computed and frozen per target before runs; second sealed set v2 with documented OOV rate recommended (the falsifier's and PI's call); claims limited to what phi supports. H-X-05 prior 0.40 -> **0.35**, H-X-09 0.50 -> **0.45**.

**FX-13 Sources and targets must not share a generator — CONCEDE.** The synthetic source pool is removed. Sources: the 11 engine binary families with >= 10 distinct messages (RESULT_STRUCTURE_SHARE) and no others. Consequences, stated rather than hidden: m is capped at 8 (leave-target-and-lineage-out from 11), so the accumulation curve and the H-X-04 U-shape within m <= 30 are **no longer testable**; the U-shape claim is dropped to future work needing an independent source generator. Clusters and lineage are committed by the falsifier first (design section 3): at least BER/ASN.1 (ldap, kerberos), SMB (smb1, smb2), RPC/IDL encodings (onc-rpc XDR, giop CDR; dcerpc NDR is below the 10-distinct cut), plus the falsifier's additions. Effective independent clusters are about 7-8, which caps statistical power (FX-21).

**FX-14 Synthetic targets test mechanism, not real-world value — CONCEDE as scope.** Claims are tiered: Tier 1 mechanism (falsifier synthetic, dose-response over phi), Tier 0 engine-held-out families (authors' fixtures, breadth only), Tier 2 realism (independent real implementations on loopback). Tier 2 (loopback traffic from independent implementations) has since been **approved by Lee on the same terms as the main track, with held-out data owned by the falsifier** (relayed by the coordinator); it is not a source pool. Growing the sources is proposed in `SOURCE_POOL_PROPOSAL.md`. H-X-01b, H-X-05 and H-X-11 claims beyond mechanism are withdrawn unless Tier 2 is approved and run.

**FX-15 Structure share is a convention-dependent illustration — CONCEDE the arithmetic, and the measurement now settles the number.** The falsifier's recomputation is right: 71 structure bits plus 72 named literal bits is 143 bits, a structure share of 0.497. The measured value on the engine fixtures under the registered method (not changed after seeing data): **median 0.222 (two-stage 95% CI [0.189, 0.278])**; under an alternative code 0.326 (CI [0.284, 0.437]); about 0.21-0.23 across window, SET cap and LEN detection. My registered prediction of 0.30-0.40 was **not met** under the primary code. The share depends on the code by about 0.1, as FX-15 predicted. Macro-only transfer is therefore bounded by roughly r_L >= 0.67-0.79, and about 0.84-0.89 if structure cost is halved; THEORY section 3 now states this and the 0.75-0.95 range is withdrawn. Step 0 was run under two codes as requested (request 6).

**FX-16 Content is partly transferable via priors — CONCEDE.** A learned byte-value and small-integer prior lowers literal cost without ancestry; that channel was wrongly excluded. THEORY 2.3 adds channel 4 (content prior) and design adds arm A7 (content-prior-only KB, no composite primitives). The same prior is a risk source for random-looking magic values and for false positives (FX-19). New hypothesis H-X-13 (prior 0.40 that A7 achieves >= half of A1's gain), exploratory.

**FX-17 The Occam sample-complexity ratio cannot be resolved at these n — CONCEDE.** Checked: at miss rate 0.10 the Occam requirement is (200 ln2 + ln 20)/0.1 = 1416 flows (L0 = 200) and 862 (LC = 120), above the 256 ceiling and the 5-64 distinct messages per family; the bound is vacuous and learners sit far inside it. The 0.61 is dropped as a quantitative prediction; only the ordering (smaller L, faster learning) is kept, as the diagnostic P-X-01c on the new metric. The primary metric is replaced: **area under the held-out-recall-vs-n curve on a fixed grid** (design section 4), reported as rho = fraction of the baseline's missing area closed; n* is a secondary, by interpolation of a monotone fit with right-censoring handled by a survival-style estimator, never by doubling.

**FX-18 Thresholds disagree with the theory — CONCEDE.** Thresholds rescaled in rho from Step 0: macro-only prediction rho in [0.05, 0.20] (approximately 1 - r_L, using r_L of 0.80-0.95 from the measured share); H-X-01a supported if rho >= 0.10 with CI lower bound > 0 (prior 0.55 -> **0.45**), H-X-01b if rho >= 0.05 (prior 0.35 -> **0.30**). "Related" is defined by the committed cluster map, not by phi. Macro-only and expressive KBs get separate thresholds; the expressive-KB threshold is exploratory because no theory predicts it.

**FX-19 Certified FP holds only against the uniform null — CONCEDE.** The certificate is renamed "uniform-null certified" everywhere. The untouched negative set must include structured and look-alike traffic: all non-target engine-family fixtures, length-prefixed decoys and the falsifier's look-alikes. The empirical Clopper-Pearson FP upper bound on structured negatives is a **safety gate**, separate from the certified bound. H-X-06 prior 0.90 -> **0.70**.

**FX-20 Arms can be set up to lose — CONCEDE.** A5 is best-of-k retrieval with an edit budget equal to A1's; A0 gets both a uniform and a frequency-ordered search; search cost is reported as CPU-seconds and candidate counts together. H-X-03 prior 0.50 -> **0.40**, H-X-04 0.50 -> **0.40**.

**FX-21 Statistics weaker than stated — CONCEDE.** Bootstrap clustered by lineage cluster and by generator (not only by target); curves reported descriptively unless the model comparison is separated by a pre-registered margin (mean cross-validated log-loss difference >= 0.05 and CI lower bound > 0); with m <= 8 only five points {0,1,2,4,8} so the 1/m form is not testable against alternatives. H-X-08 prior 0.60 -> **0.40**, restated as "gain is non-decreasing in m up to 8", the 1/m form is exploratory.

**FX-22 Forgetting and non-regression — CONCEDE.** New confirmatory safety gate H-X-12: after each source addition, frozen recall and certified FP are re-run on every earlier source and the KB update is rejected (rolled back) if any earlier source regresses beyond its pre-registered tolerance; also R random orderings to expose order dependence. Prior that a guard-free greedy KB is monotone: 0.60; with the guard: 0.95 by construction, measured as rejection rate.

**H-X-11 novelty prior — CONCEDE.** Joint prior 0.30 -> **0.15**; TransRE (cross-protocol transfer for reverse engineering) and routine scratch baselines in transfer papers make part (ii) non-novel. Only a certified-integration framing remains plausible, and no absence claim is made without the patent search and full reads.

## Requests 1-8
1 n* metric fixed and 0.61 dropped (FX-17). 2 A1 vs A2 confirmatory, A2 author declared (FX-11). 3 Separate generators: sources never from the target generator, lineage map committed by the falsifier first (FX-13). 4 LLM declaration (above). 5 Structured negatives (FX-19). 6 Step 0 under two codes, done (FX-15). 7 Tier 2 and v2: **PI/Lee decisions, not assumed**; I support v2. 8 Non-regression gate (FX-22).

## Updated priors (summary)
| Hypothesis | Before | After |
|---|---|---|
| H-X-01a | 0.55 | 0.45 (new threshold rho >= 0.10) |
| H-X-01b | 0.35 | 0.30 (rho >= 0.05; Tier 1 only unless Tier 2) |
| H-X-03 | 0.50 | 0.40 |
| H-X-04 | 0.50 / 0.40 U-shape | 0.40 / U-shape withdrawn |
| H-X-05 | 0.40 | 0.35 |
| H-X-06 | 0.90 | 0.70 |
| H-X-08 | 0.60 | 0.40 |
| H-X-09 | 0.50 | 0.45 |
| H-X-10 (confirmatory) | 0.40 non-inf / 0.20 sup | 0.35 / 0.15 |
| H-X-11 | 0.30 | 0.15 |
| H-X-12, H-X-13 | new | 0.60 guard-free / 0.40 |

Priors are mine, stated before any transfer data, and are not evidence.

## Round 2: falsifier's review (RESPONSE_REVIEW.md) — R1-R4 adopted in design revision 3
- **R1 (metric):** common subgrid {2, 3, 4, 6}; denominator floor 0.10 in rho; raw AULC difference always reported; ceiling cases (A0 AULC > 0.90) excluded and listed; abstention reported and the threshold evaluated on AULC alone; grid limit stated (nothing about n >= 12).
- **R2 (thresholds):** 0.10 and 0.05 are floors; operative theta = max(floor, 95th percentile of rho over A3 and A4 on dev protocols); if above 0.10 the contrast is underpowered and reported inconclusive.
- **R3 (negatives):** the untouched structured set excludes source families and anything the KB or tuning saw (falsifier look-alikes, independent real implementations outside the sources and the target's cluster, random bytes); engine-fixture negatives are kept as a labelled touched set, informational only. I was wrong to call them untouched.
- **R4 (statistics):** decisive inference is an exact sign-flip randomisation test on paired cluster differences with the sign-flip interval; sign test descriptive; bootstrap not used for decisions. I stated the consequence: with about 8 clusters and Holm over 3 contrasts, only near-unanimous positive results pass, so "inconclusive" is the expected outcome unless the effect is large.
- **Also adopted:** headline "about 0.2-0.3 depending on the integer code"; disclosure that the >= 10 cut was chosen after seeing counts (RESULT addendum); `__pycache__` removed; Tier 2 targets must lie outside the source set and its clusters; A2 results labelled "A2 (agent stand-in)" until Lee decides; loopback daemons as sources remain pending Lee's confirmation.

## Round 3 (Lee's approvals, 2026-11-28)
A2 will be authored by a fresh independent agent and labelled independently agent-authored (not human-authored); the earlier "agent stand-in" label is replaced. Loopback client/server software and public sample captures are approved as training sources with strict separation of families, implementations, capture sessions and evaluation sources, the falsifier's exclusive control of held-out data, cross-dataset duplicate and leakage checks, and captures treated as untrusted input. Recorded as amendment 1 in `DESIGN_FREEZE.md`.
