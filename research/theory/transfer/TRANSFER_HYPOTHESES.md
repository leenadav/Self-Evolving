# TRANSFER HYPOTHESES (Sonnet 1, track X)

Each hypothesis: statement, assumptions (A-X / PR #3 A-nn), measurable predictions (P-X-nn.x), prior that it is
supported *at the stated threshold*, the null, and what would falsify it. Priors are mine, stated before data, and
are not evidence. Thresholds are **proposals** to be frozen by the PI before any experiment (pre-registration,
EXPERIMENT_DESIGN 8).

> **Revision 2 (2026-11-28, after FX-11..22).** The primary metric is now rho, the fraction of the scratch learner's missing
> recall-vs-n area that an arm closes (EXPERIMENT_DESIGN 4), not r = n*_KB / n*_scratch; the registry below and the
> "Revision 2 cards" section govern. Where an original card text below (r thresholds, 0.61, U-shape, synthetic source pool,
> m up to 16 or 30) conflicts, it is **superseded**. Rationale and prior changes: `RESPONSE_TO_CHALLENGE.md`.

## Registry (revision 2)

| ID | Short statement | Prior | Status |
|---|---|---|---|
| H-X-01a | **Confirmatory.** A1 vs A0 on lineage-related clusters: rho >= 0.10, CI lower bound > 0 (macro-only theory predicts rho in [0.05, 0.20]) | 0.45 | proposed |
| H-X-01b | **Confirmatory.** Same on unrelated clusters: rho >= 0.05 (Tier 1 only unless Tier 2 is approved) | 0.30 | proposed |
| H-X-02 | >= 3 composite primitives net-compressive, used by >= 3 lineage-distinct families, re-found leave-one-out | 0.50 | proposed |
| H-X-03 | On composition-novel targets learned KB beats **best-of-k** retrieval (A5) by 0.15 in rho | 0.40 | proposed |
| H-X-04 | KB-ordered search reaches first feasible module in <= half the candidate evaluations **and** not more CPU-seconds, at m = 8; U-shape withdrawn (m <= 8) | 0.40 | proposed |
| H-X-05 | Lower miss rate on unseen implementations at small n (Tier 1 only) | 0.35 | proposed |
| H-X-06 | **Safety gate.** Empirical FP upper bound on structured negatives under the pre-registered limit; certified (uniform-null) bound unchanged by design; abstention reported | 0.70 | proposed |
| H-X-07 | Negative transfer: 1-bit code bound holds; real harm in OOV/poisoned conditions; rollback repairs | see card | proposed |
| H-X-08 | Gain non-decreasing in m up to 8; the 1/m form is exploratory | 0.40 | proposed |
| H-X-09 | KB cuts field-role inference error at n <= 5 | 0.45 | proposed |
| H-X-10 | **Confirmatory.** A1 vs A2 (authored codebook): non-inferior (CI lower bound of rho diff > -0.03) / superior (>= +0.03) | 0.35 / 0.15 | proposed |
| H-X-11 | Only a certified-integration novelty claim is plausible (cumulative library learning not found; scratch-control transfer is routine; TransRE exists) | 0.15 | proposed |
| H-X-12 | **Safety gate.** Re-running earlier sources after each KB update shows no regression beyond tolerance; guard-free greedy KB monotone with prior 0.60, guarded 0.95 by construction | 0.60 / 0.95 | proposed |
| H-X-14 | **Variability-prior channel (T-3, proposed).** A KB prior P(position varies given structural features) improves small-n recall over a scratch learner with the same likelihood; effect only on constants-dominated families | 0.45 (tuning half) | accepted with conditions (F-11); descriptive only (C4) |
| H-X-13 | A content-prior-only KB (A7) achieves >= half of A1's gain, separating the content channel (exploratory) | 0.40 | proposed |

## Cards

### H-X-01 Sample efficiency
**Statement.** A learner with accumulated knowledge needs fewer independent observations than a scratch learner to reach
the criterion (held-out recall >= 0.90 at certified FP <= eps) on an unseen target.
**Assumptions.** A-X-02, A-X-05..08, PR #3 A-03, A-04, A-05.
**Predictions.** P-X-01a: geomean r <= 0.80 for related-lineage-distinct targets (01a), <= 0.90 for unrelated (01b).
P-X-01b: macro-only KB achieves r_L in [0.75, 0.95] (THEORY 3), so most of any effect beyond that comes from
channels 2-3 or expressive primitives. P-X-01c: Spearman(log n*_scratch, L_0) >= 0.5. P-X-01d: gap closes by
n >= 4 n*_scratch (< 5% relative).
**Null.** geomean r in [0.95, 1.05] (practical equivalence), or r > 1.
**Falsified if** the upper 95% CI of geomean r exceeds 0.95 on 01a with T >= 8 targets, or P-X-01c fails (then the
mechanism, not just the size, is wrong).

### H-X-02 Reusable primitives exist
**Statement.** Learned composite primitives (beyond B) yield positive net description gain Delta on sources and are
used across lineage-distinct families.
**Predictions.** >= 3 primitives with Delta >= 20 bits used in >= 3 lineage-distinct families, found by leave-one-family-out
discovery (the primitive must also be re-found when any single family is dropped).
**Null.** All net gain comes from B-level segments or from ancestry-shared content. Expected strongest candidates:
length prefix, fixed header, TLV; expected failure: bit-packed and text families.
**Falsified if** fewer than 3 survive the lineage-distinct and leave-one-out filters.

### H-X-03 Compositional vs retrieval
**Statement.** For a target built from primitives each seen in sources but never together, the compositional
learner (A1) beats nearest-model retrieval (A5).
**Predictions.** r_A1 <= r_A5 - 0.15 on composition-novel targets; on composition-familiar targets the two are
within 0.05.
**Null.** Retrieval equals compositional.
**Falsified if** r_A1 >= r_A5 - 0.05 with CI excluding the margin; then "compositional" adds nothing over copying.

### H-X-04 Synthesis cost
**Statement.** KB-ordered search reaches the first feasible (certified) module in fewer candidate evaluations.
**Predictions.** Median evaluations ratio <= 0.5 at m = 8 sources; ratio rises again beyond a critical m* within
m <= 30 on the synthetic pool (U-shape, library bloat). Wall-clock is secondary (machine noise: BASELINE_REPORT).
**Null.** Ratio ~ 1, or monotone increase (bloat dominates from the start).
**Falsified if** the median ratio >= 0.9 at every tested m.

### H-X-05 Unseen implementations
**Statement.** With the same n, the KB arm has a lower miss rate on held-out *implementations* (same protocol, differing
optional fields, versions, field-value distributions).
**Predictions.** >= 25% relative miss-rate reduction at n = n_small (5-10 flows), shrinking with n (P-X-01d).
**Null.** No difference, or reduction only on the training implementation.
**Caveat.** Occam recall bounds assume iid *within an implementation* (A-04); cross-implementation recall depends on
the variant generator, which the falsifier controls.

### H-X-06 No false-positive inflation
**Statement.** For emitted modules, certified FP upper bound is unchanged (design property, section 7); the empirical FP
on an untouched negative set is not higher; abstention rate may be higher and is reported.
**Predictions.** Paired difference in empirical FP <= 0 within CI; abstention difference reported with CI; recall *at
fixed certified FP* reported.
**Null/falsified if** any emitted KB-arm module exceeds its certified bound on the untouched negative set (that
indicts the certificate or leakage, not just transfer) or abstention rises > 20 points without recall gain.

### H-X-07 Negative transfer
(a) *Code-length bound (theorem, not a hypothesis):* NT_bits <= 1 bit with the flag construction; the experiment must
confirm the implementation respects it. (b) **OOV targets (phi = 0):** NT_n in [0, +30%] (prior 0.6 that harm is
non-zero but at most 30%; prior 0.25 that it exceeds 30%; prior 0.15 that there is no measurable harm, which would
make me suspect the OOV target is not out of vocabulary). (c) **Poisoned KB:** one source contaminated at eta = 0.1
(PR #3 H-T-09 style) degrades subsequent r by >= 0.10 (prior 0.7), and the effect grows with the primitive's weight.
(d) **Provenance rollback** restores r within noise (prior 0.7). (e) **Homogeneous sources:** r on cross-cluster
targets is worse when all sources come from one cluster than from a mixed set (prior 0.6).
**Null.** No harm in any adversarial condition: treat as a power failure until the conditions are verified harmful
to a deliberately misspecified KB (positive control: a KB built to be wrong must hurt).

### H-X-08 Accumulation curve
**Statement.** Gamma(m) (bits) and 1/r rise with the number of accumulated families m, concave and saturating.
**Predictions.** Fit Gamma(m) = Gamma_inf - c/m beats linear and constant models by cross-validation across target folds;
marginal gain of the 8th source <= 25% of the first; Gamma_inf > 0 *relative to the base code* with CI excluding 0.
**Null.** Flat after m = 2 (a few universal idioms), or linear (leakage by ancestry), or non-monotone (bloat).
**Falsified if** Gamma(8) - Gamma(2) is within noise; then "progressively more capable" is unsupported at this scale.

### H-X-09 Field-role identifiability
**Statement.** At n <= 5 samples, KB cuts the error rate of inferring field roles (constant, enumeration, length,
opaque) against the generator's ground truth.
**Predictions.** >= 30% relative reduction at n = 5; none at n >= 100.
**Null.** No change; or reduction only for roles with a base-class prior already (constants).

### H-X-10 Learned vs authored
**Statement.** A learned codebook is non-inferior to a hand-authored RFC-idiom codebook; it is superior only if the
learned one discovers idioms the author omitted. This matters commercially: if an authored codebook is as good,
the engine does not need accumulation machinery, only a better prior.
**Predictions.** r_learned <= r_authored + 0.05 (non-inferior); superior r_learned <= r_authored - 0.05.
**Null.** Authored better: then the track reduces to "write better priors".

### H-X-11 Novelty and commercial value
**Statement.** Library learning is known in program synthesis; protocol reverse engineering is known without
accumulation. A defensible novelty claim, if any, is the *certified* integration (hard FP and resource constraints,
non-regression, provenance, rollback) of library learning into protocol detector synthesis, evaluated against a
scratch learner.
**Prediction.** The falsifier's prior-art search finds neither (i) cumulative cross-protocol primitive learning in
protocol inference nor (ii) transfer evaluated with a paired scratch control. Prior 0.30 that both are absent.
**Null.** Prior art covers it; the track is then an engineering application, which is still a valid outcome.

## Revision 2 cards (govern over conflicting text above)

### H-X-01 (revision 2)
Metric rho (EXPERIMENT_DESIGN 4). Thresholds are derived from the Step 0 measurement: structure share 0.222 (CI [0.189, 0.278]), implying macro-only r_L of
about 0.84-0.93 and rho of about 0.05-0.20. P-X-01c becomes: Spearman(AULC-based difficulty, L_0) >= 0.5 as an ordering diagnostic only; the Occam ratio 0.61 is dropped as a
quantitative prediction (the bound is vacuous at n <= 64, FX-17). P-X-01d (curves converge as n grows) retained. Falsified if the CI upper bound of rho is below 0.05 on 01a with
>= 8 clusters. "Related" = same or adjacent cluster in the committed cluster map, not defined through phi.

### H-X-04 (revision 2)
No synthetic source pool; m <= 8. The U-shape (library bloat at m <= 30) is withdrawn as untestable; it needs an independent source generator.

### H-X-06 (revision 2)
Gate. The pre-registered limit applies to the Clopper-Pearson upper bound on a negative set that includes structured and look-alike traffic (all non-target engine-family
fixtures, length-prefixed decoys, the falsifier's look-alikes). The uniform-null certificate is not evidence about structured benign traffic.

### H-X-10 (revision 2): confirmatory
See registry margins. If A2 ties A1, the track's conclusion is that better priors suffice and accumulation machinery adds nothing at this scale. A2 is A2-agent, authored by a fresh independent agent and labelled independently agent-authored, not human-authored (DESIGN 2.1); a later A2-human is a separate arm. A2+ is reporting only.

### H-X-12 Non-regression on earlier sources (new, FX-22)
After each source is added, rerun frozen recall and uniform-null-certified FP on every earlier source; reject (roll back) a KB update that regresses any of them beyond its tolerance;
randomise R source orderings to expose order dependence of greedy library learning. Prediction: a guard-free greedy KB is monotone with probability 0.60. Falsified (as a design claim) if the
guarded KB still regresses an earlier source.

### H-X-13 Content-prior channel (new, FX-16), exploratory
A7 (byte-value and small-integer priors only). Prediction: A7 captures >= half of A1's rho. If so, much of the gain is content-prior, not structural reuse, and
H-X-02 must be interpreted accordingly; A7 is also a source of negative transfer on random-looking constants.

## Pre-registered predictions outside the H-X set

| ID | Prediction | Registered | Outcome |
|---|---|---|---|
| P-S0-01 | Median structure share of first-message model cost over engine binary families in [0.30, 0.40] (`research/experiments/transfer/PREREGISTRATION_STRUCTURE_SHARE.md`, commit 37b25e6) | 2026-11-28, before computing | **FALSIFIED.** Median 0.222, 95% CI [0.189, 0.278] (0 of 11 families in the band). Alternative code 0.326 (CI [0.284, 0.437]) is a sensitivity result, not a rescue: the registered primary code governs. |
