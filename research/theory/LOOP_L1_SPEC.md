# LOOP L1: shadow-tier rule learning with anytime-valid empirical certification (Sonnet 1, 2026-11-28)

**Status: preregistered proposal (D-030).** No change to cgate-v1/v2, θ, hashes, the Stage 2 block or any authoritative output. Labels: **[T]** derived here, **[M]** measured by someone else, **[G]** guess.
Origin: PI decision on D-029: path (b)+(a) as one loop, (d) as service scope. Inputs: LIMITS_AND_CERTIFICATION_PATHS.md (§3 direct-certification N; §8 S6/H6 addendum), track 3 contract criteria v1.1.

## 1. The loop in one paragraph
A **learner** proposes rules (any variant: A, C, D, or oracle/spec rules as controls). Every rule that passes the hygiene screen (cgate-v2 hygiene: no frequent-value cells, length atoms empirical-only) enters **P0 shadow**. P0-P3 rules run on a shadow channel (`ExpVerdict` / expmeter isolation) and can **never** change authoritative output; contract retention (track 3, v1.1) is the enforcement, and any violation is a stop (K-L3). Each rule accrues evidence **sequentially** as it sees independent labelled non-target units, through an anytime-valid e-process. A rule is promoted one advisory tier when its empirical false-positive (FP) bound meets that tier's ε. Demotion and rollback are defined (§4). L1 has **no authoritative tier**: authoritative status stays with the frozen cgate-v2 `verified` route and Lee's policy.

## 2. The certificate [T]
**Unit.** One independent **non-target unit** reaching the rule's offset and stratum (transport, direction): an independent source or family cluster, not a flow or message (A-03). A unit contributes at most one observation per rule. Own-family units are excluded.
**Hit.** The rule fires on a unit that is labelled non-target. Fires on labelled-target units are true positives and are excluded from the FP count. **Unlabelled fires count as hits** unless audited as target (conservative, §6 risk 1).
**Null.** H0(ε): the conditional FP probability per unit is p ≥ ε at every step. We want to reject it and so certify p < ε for the monitored period.
**E-process** (alternative p₁ = ε/10):
E_t = ∏ s (p₁/ε)^{X_s} · ((1−p₁)/(1−ε))^{1−X_s}.
Under H0 each factor has conditional mean ≤ 1 (the mean is decreasing in p and equals 1 at p = ε), so E_t is a nonnegative supermartingale and Ville's inequality gives P(sup_t E_t ≥ 1/δ') ≤ δ' under H0. **Peeking is safe**: a rule may be tested after every unit with no correction for looking.
**Promotion rule.** Promote when E_t ≥ 1/δ'. Multiple rules: e-BH over the rules of a tier at FDR level 0.1 (valid under arbitrary dependence between rules), which for one promotion out of M candidates needs E ≥ M/0.1. Working value for M ≈ 100: ln(1/δ') ≈ 6.9.
**Cost in units [T].** With no hits, t₀ = ln(1/δ') / (0.9 ε) ≈ 7.7/ε (3.3/ε for a single rule at δ = 0.05). Each hit multiplies E by 0.1, adding about 2.56/ε units.

## 3. Tiers, per-tier ε and time to promotion [T]
| Tier | Meaning | ε (per independent non-target unit) | Units, zero hits (M ≈ 100) | Single rule, δ = 0.05 |
|---|---|---|---|---|
| P0 | shadow, collect only; no claim | none | 0 | 0 |
| P1 | advisory-low (triage hint) | 5·10⁻² | 154 | 67 |
| P2 | advisory | 10⁻² | 767 | 333 |
| P3 | advisory-high | 10⁻³ | 7 670 | 3 330 |
| (P4) | authoritative | 10⁻⁶ | 7.7·10⁶ | **not reachable by L1; excluded** |

**Time to promotion** T = t / r, where r is the rate of new independent labelled non-target units per day that reach the rule's offset (r includes the share of traffic long enough to reach the atoms, per stratum). Zero hits, M ≈ 100:
| r (units/day) | P1 | P2 | P3 |
|---|---|---|---|
| 1 | 154 d | 2.1 y | 21 y |
| 10 | 15 d | 77 d | 2.1 y |
| 100 | 1.5 d | 7.7 d | 77 d |
| 1 000 | 3.7 h | 18 h | 7.7 d |
Each hit adds 2.56/(ε r) days (at ε = 10⁻², r = 100: 0.26 d). **At S6 size (91 TCP, 88 UDP units) even P1 is not reached with M = 100 (needs 154); P1 is reachable only for a single pre-chosen rule (67 units) or M ≲ 10 (about 106).** [T] This is the honest limit of the S6 experiment (§7).

## 4. Demotion and rollback
- **Monitor.** For each promoted rule keep a second e-process against H0'(ε_d): p ≤ ε_d with ε_d = 2ε and alternative 3ε_d (hit ×3, non-hit ×(1−3ε_d)/(1−ε_d)). **Demote one tier** at E' ≥ 20 (about three hits within ≈ 1/ε_d units). Demote to P0 at E' ≥ 400. The monitor is evidence about drift; it does not validate the tier.
- **Immediate rollback** (to the previous rule-set version, atomic by content-hash chain, no human needed) on: any contract-check violation, any authoritative-output difference, a rule-set hash mismatch, or the budget guard (memory, time). The rule returns to P0.
- **Re-entry.** Evidence for a demoted rule restarts from E = 1 with the old hits kept as a permanent count; a re-promotion needs fresh units of at least twice the original t₀. A rule demoted twice is retired.
- **Versioning.** Every promotion, demotion and rollback is a logged event with the rule hash, the E value, the unit counts and the traffic window. The log is append-only and can be replayed offline to recompute every decision.

## 5. What "self-evolving" is claimed, and what is not
**Claimed (if L1's kill criteria survive):** the rule set grows and shrinks without human authoring of individual rules; each advisory promotion carries an anytime-valid empirical FP bound **on the stated labelled-negative population and period**, recomputable from the log; failures demote automatically; and the authoritative output is provably unchanged by the loop (contract retention). Service scope (d): one rule set per service or family scope, with R counted per scope.
**Not claimed:**
- No improvement of authoritative output, no recall or coverage guarantee (recall needs independent sources of the target, §2 of the plan).
- No FP bound for unlabelled, shifted or adversarial traffic; the bound is for labelled negatives and the monitored window. Stationarity is not assumed for validity but is needed for the bound to mean anything later.
- No ε = 10⁻⁶ certificate and no authoritative promotion.
- No new protocol discovery from nothing and no improvement of the learner itself; the learner is fixed per run.
- Not a claim that the loop beats A. That is H-P-L1b below.

## 6. Risks
1. **Labels.** Labelled negatives are the traffic that the authoritative engine or a labelled source recognises. A rule can fire on unrecognised traffic without ever incurring a hit, so the bound holds for the labelled stratum only. Mitigation: unlabelled fires count as hits unless audited; audit sampling rate a is reported; the tier text states "empirical-ε on stratum L". Prevalence π of the target enters the usefulness of ε (Q-15), not its validity.
2. **Independence.** The supermartingale needs units to be independent (cluster level). Same-implementation sessions are one unit.
3. **Selection of the rule after the fact.** The e-process starts when a rule enters P0, with its alternative fixed in advance; a rule chosen because of earlier hits on the same data invalidates it. The learner may not use the evidence units it is certified on (separation of S_learn and S_cert).
4. **Alternative choice.** p₁ = ε/10 is a power choice, not a validity one; the guarantee holds for any fixed p₁ < ε.

## 7. First experiment on S6 plus loopback (E-L1; falsifier controls the data and the acceptance)
1. **Validity check on the instrument (falsifier-private synthetic generator, controls only).** Planted rules with true FP probability p ∈ {0.5ε, ε, 1.5ε, 3ε} at ε ∈ {5·10⁻², 10⁻²}, streams of 20 000 units, 2 000 replications, peeking after every unit. Prediction: false-promotion rate at p ≥ ε is ≤ δ' (0.001 at the working level, 0.05 at the single-rule level); power at p = 0.5ε is above 0.9 by t = 2 t₀. Fails only on a code defect (**K-L2**).
2. **S6 replay (91 TCP, 88 UDP independent cluster units, labelled by the falsifier's cluster labels).** Stream the units in B = 1 000 random orders per stratum. Candidates: the 90 H-2 oracle rules, the learner rules of variants A, C, D, and the four random-constant controls. Report for each rule the units to P1 (ε = 5·10⁻²), and the fraction of orders reaching P1 within N units. Own-family units excluded.
3. **Loopback.** Loopback supplies labelled **target** sessions (true positives, excluded from hits) and controls (planted rules, planted common-framing rules, which must never promote). It does not supply N for negatives (the falsifier's finding: loopback serves sessions, not N).
4. **Held-out check (H-N3 analogue, falsifier's F_V).** For every rule promoted to P1 in step 2, measure its FP rate on the held-out family set. Prediction: at most 25 % of promoted rules exceed ε (nominal δ plus slack). Prior 0.6 [G].

**Preregistered predictions [G]:** at M ≤ 10 candidates per stratum and N ≈ 90, about the 11 verified A-expressible rules reach P1 (prior 0.6 for at least 8); with M = 100 none reach P1 by e-BH within 91 units (prior 0.8, follows from §3); at most 1 C-only rule reaches P1 (prior 0.7 for ≤ 1).

## 8. Kill criteria
- **K-L1.** On the S6 replay, fewer than 3 of the 90 oracle rules reach P1 at M ≤ 10 in at least half the orders: the loop cannot certify anything at the data we have. Report; the next step is more N (public captures) before L1 is built.
- **K-L2.** The planted-rule validity check shows a false-promotion rate above δ' with peeking: an implementation defect; no S6 number is shown.
- **K-L3.** Any shadow rule changes authoritative output, a hash, or a contract check: stop, rollback, root-cause before anything else.
- **K-L4.** Held-out calibration fails: more than 35 % of P1-promoted rules exceed ε on F_V. Then the empirical certificate does not mean what we say it means; the cause (unlabelled strata, dependence) is the finding.
- **K-L5.** The planted common-framing rule or a random-constant control with p > ε promotes: the loop promotes rules it should reject.
- **K-L6.** Only A-expressible rules ever promote and no learner variant adds a rule beyond A at P1 on S6: the loop is real but adds nothing over A at this N. Report; this is not a kill of the loop, it moves the claim to "safe automation of A-class rules".
- **K-L7.** At deployment-relevant r (taken from falsifier's traffic estimates, not assumed), time to P2 for the median rule is above 1 year: the advisory path reaches only P1.

## 9. Hypotheses (proposed)
- **H-L1a (validity).** The e-process holds its level under peeking (E-L1 step 1). Prior 0.95.
- **H-L1b (utility).** At N ≈ 90, at least 1 learner rule beyond A-expressible rules reaches P1. Prior 0.2 [G].
- **H-L1c (calibration).** ≤ 25 % of P1-promoted rules exceed ε on held-out families. Prior 0.6.
- **H-L1d (containment).** 0 authoritative differences across all runs. Prior 0.95 if track 3's criteria hold.
- **H-L1e (scope).** R counted per service scope lowers θ-equivalent tier thresholds, which does not apply here because L1's ε is per unit and independent of R; the scope matters for M (e-BH denominator) only. Descriptive.

## 10. Roles and next steps
Falsifier: planted-rule generator, S6 labels, F_V, acceptance, step 1 and 4. Engineer: e-process and tier logic as experimental code behind the shadow channel (no authoritative path), log format, rollback test; Track 3: contract-retention check. Theory: predictions frozen above, analysis plan, review. PI: decision-log, merge of document PRs. Lee's decision still open: Q-15 (which ε counts as acceptable for each tier, and whether a prevalence-based reading is acceptable).
