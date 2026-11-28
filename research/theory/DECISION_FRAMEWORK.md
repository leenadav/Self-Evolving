# DECISION FRAMEWORK: programme-level GO / PIVOT / NO-GO, preregistered before E-L1 and E-L1b (Sonnet 1, 2026-11-28)

**Status: proposal, preregistered by commit.** The file hash is recorded in DECISION_LOG D-035 before any E-L1 or E-L1b number exists. Amendments before the results are allowed only with the falsifier's agreement and a new hash; after the results, none. **The falsifier scores the outcomes; Lee decides.** Labels: **[M]** measured by others, **[T]** derived, **[G]** guess.
Programme objective (Lee): a domain-agnostic autonomous evolution engine that extracts an existing engine's knowledge and gains capability cumulatively under independent verification; protocol detection is the first domain, and generalisation is not built before protocol experiments justify it.

## 1. The question this framework decides
**Is there a path on which an autonomously proposed rule set gains verified, contract-safe capability beyond the baseline (A), at a tier whose meaning we can state?** The loop under test is L1 (LOOP_L1_SPEC rev 4, LEARNER_L1_SPEC rev 2): learner, shadow tiers, anytime-valid e-process, FDR-labelled promotion, floored monitor, rollback, no authoritative tier. This framework does **not** decide whether the frozen static gate can admit C-only rules (it cannot at present, see §2) and does **not** decide transfer.

## 2. The evidence we already have, kept in three separate classes
| Class | What was measured | What it says | What it does not say | Effect on this decision |
|---|---|---|---|---|
| **Static certification negatives (policy-limited)** | H4 0 of 41 admitted; H-2 11 of 90 `verified` (all A-expressible at N = 91); H3 gain over A = 0 under v2; E0 and E0-E 0 of 40 C-only at N ≤ 190; H-7 set-level at ε = 3·10⁻²: 11 of 100 clusters hit, not certified | Under the frozen certificate (ε = 10⁻⁶, analytic and product null, R = 90) the data in hand cannot admit a C-only rule; the binding quantity is the certification policy plus F-b/F-e (LIMITS_AND_CERTIFICATION_PATHS) | That C-only knowledge is absent, that no rule is safe, or that a different tier cannot carry it | **Motivates L1; is not L1 evidence for or against.** Not cited in GO, PIVOT or NO-GO |
| **Transfer instrument limit** | Transfer harness closed out: every gated route ended at an instrument-insensitive stop or a pre-registered veto; positive controls failed; F8 veto fired | The instrument (first-message constants-only template plus certificate) could not detect transfer; the only observed effect is negative (content prior, 8 of 8 clusters) | Anything about whether knowledge transfers across protocols | **Excluded.** Revival needs its own sensitivity-checked instrument; it neither supports nor blocks L1 |
| **Contracts track** | ContractCheck specified, criteria v1.1; no Culvert code | Retention (shadow cannot change authoritative output) has an enforceable definition | That the check has been applied to L1 code: **every L1 statement so far carries "no contract check applied"** | Required precondition Q2 below |
Not yet tested at all: the validity of the L1 e-process on planted rules, the learner's clean share ρ, held-out calibration of promoted rules, and any supply beyond S6.

## 3. Quantities scored (falsifier computes; each with its exact definition in the cited spec)
- **Q1 validity.** Planted-rule check (LOOP_L1_SPEC §7 step 1): false-promotion rate at p ≥ ε within δ, planted common-framing and p > ε controls never promote (K-L2, K-L5), D1 detection within the K-L10 bound.
- **Q2 retention.** Zero authoritative-output, hash or contract-check differences across all runs, **with the contract check actually applied** (K-L3).
- **Q3 yield P.** Rules promoted to P1 (ε = 5·10⁻², FDR ≤ 0.1) pooled over TCP and UDP strata, counting protocols (L5), on blind natural units, with the pool fixed and hashed beforehand.
- **Q4 added capability C.** Of those P, the number that A cannot express (A-inexpressible by `specc`) **and** have recall ≥ 0.8 at an unseen lineage or, where no second lineage exists, are labelled "same-implementation".
- **Q5 clean share ρ̂.** Natural-capture ρ at a common truncation N ≥ 30 (LEARNER_L1_SPEC §10), exact limits, effective n = protocols.
- **Q6 calibration.** Share of P1-promoted rules whose rate on the held-out F_V exceeds ε (K-L4); pass is ≤ 35 %.
- **Q7 supply sufficiency.** Eligible blind units per rule ≥ N_req = 60 per stratum for the rules scored. If not met, the run is **INCONCLUSIVE**, never a NO-GO (the Track 2 lesson).

## 4. Outcomes (mutually exclusive, evaluated in this order)
**INCONCLUSIVE.** Q7 not met, **or** the instrument fails its positive control (a planted rule at p = 0.3ε does not promote at the available N): report "not run: instrument insensitive" and the units needed. Action: supply step only (public captures after Lee's licence ruling; spec negatives; no new variant, no new learner).
**NO-GO (L1 as a verified-capability loop on protocol detection).** Any of:
- **N1** Q2 fails (a shadow rule changes authoritative output, once): stop L1; redesign of the isolation is a new proposal. Not recoverable by tuning.
- **N2** Q1 fails twice after a root-cause fix (the e-process cannot be made to hold its level).
- **N3** Q7 met and P = 0 in both strata, with K-P2 (ρ̂ upper 95 % limit < 0.80): at adequate supply the loop certifies nothing and the learner does not explain it by header-class structure.
- **N4** Q6 fails in two consecutive cycles (empirical certificates do not mean what they say; the cause, not a retry, is the finding).
**GO.** All of: Q1, Q2, Q7 hold; **Q3 P ≥ 8**; **Q5 ρ̂ ≥ 0.72 and no K-P1**; **Q6 passes**; **Q4 C ≥ 1**. Meaning: an autonomously proposed rule set gained at least one non-baseline capability, FDR-labelled, retention-safe, calibrated on held-out lineages. GO is **conditional on Lee's ruling on Q-15** that an FDR-labelled advisory tier at ε = 5·10⁻² is useful at the target's prevalence; without that ruling the tier is a measurement, not a product, and GO is recorded as "GO pending Q-15".
**PIVOT-A (safe automation, no added capability).** Q1, Q2, Q6, Q7 hold, P ≥ 8, ρ̂ ≥ 0.72, **C = 0**. The loop works and is retention-safe but only automates A-class rules. Pivot: (i) value claim becomes rule upkeep, drift monitoring and abstention, not capability gain; (ii) evidence sources beyond the first message (variant E advisory only, REDIRECT_PROPOSAL) for C-capability; (iii) no generalisation.
**PIVOT-B (yield-limited).** Q1, Q2, Q7 hold, **1 ≤ P < 8 or 0.45 ≤ ρ̂ < 0.72** without N3. One more cycle, time-boxed, aimed at supply (new lineages) and the learner (H-L2, risk weights), with the success bar unchanged.
**PIVOT-C (calibration).** Q1, Q2 hold and **Q6 fails once**: stop promotion claims; diagnose labels, dependence and strata first; one repeat allowed (second failure is N4).
[G] priors for the next result: GO 0.12, PIVOT-A 0.28, PIVOT-B 0.28, PIVOT-C 0.08, NO-GO 0.06, INCONCLUSIVE 0.18. The mass on INCONCLUSIVE is the supply problem (S6 gives 57-78 eligible units per stratum).

## 5. What the two experiments can and cannot decide
- **E-L1** (4 pre-chosen candidates, M = 2 per stratum; falsifier's review): can score Q1, Q2 and a first look at Q3, but **P ≤ 4**, so it **cannot produce GO**. Its maximum is "mechanism confirmed on a toy list".
- **E-L1b** (about 50 mechanical candidates, FDR reading): the first experiment that can reach P ≥ 8, ρ̂ and, with F_V traffic, Q6. Blind natural units are limited to what the falsifier holds (F_V, new captures); F_S is development only.
- A result on S6 alone replayed after theory read the H-7 hit list is **not blind** for the learner's design and cannot score Q5; the framework scores only blind units.

## 6. What would justify generalising beyond protocol detection, and what would not
**Justifies (all required):**
1. **GO** on protocol detection, not PIVOT-A (PIVOT-A may justify the *maintenance* component only).
2. **Interface identified.** The domain-agnostic parts are the e-process, e-BH, floored monitor, retention contract and tier labels *given* four domain-supplied items: a unit definition with independence structure (lineage), a labelled-negative source independent of the rule's output, a hit predicate, and an authoritative-isolation contract. The proposer, atoms, nulls and `specc` are domain-specific. Generalisation means specifying and testing this interface, not porting the learner.
3. **The harness earned its keep:** at least two logged cases where it changed a decision relative to the baseline procedure (a planted or learner rule rejected or demoted that a static gate would have kept, or a calibration failure caught).
4. **A second domain with a reachable supply** of independent labelled negatives at least N_req for its tier, a stated unit-independence rule, and an engine whose retention can be checked. Cost estimate first, no code.
5. Lee's decision.
**Does not justify:** the static negatives either way; the transfer track (instrument limit, no evidence); e-process validity on synthetic data alone (necessary, not sufficient); P ≥ 8 with C = 0 as a capability claim; results on development units, F_S, loopback-only or spec-negatives-only populations; priors, architectural elegance, or the enabling mechanisms (ContractCheck, architecture adaptation) by themselves; any single protocol's success.
**Allowed meanwhile:** a theory-only description of the §6.2 interface (no implementation). Lee's standing rule stays: do not generalise the implementation before the protocol experiments justify it.

## 7. Actions each outcome triggers
GO: write the loop engineering plan, the supply plan (public captures, federated counters is Lee's), and the second-domain feasibility note (§6.4); Lee decides on Q-15. PIVOT-A/B/C: the pivot step above, one cycle, then re-score with this framework unchanged. NO-GO: report the stop reason as a result (the falsifier's wording), keep the instrument and the e-process for reuse, redirect to D1 multi-message evidence and the triage objective (D2). INCONCLUSIVE: supply only.

## 8. Known weaknesses of this framework
Thresholds P ≥ 8, C ≥ 1, ρ̂ ≥ 0.72, Q6 ≤ 35 % are guesses [G] set before data and justified by the loop arithmetic (§11.2 of LOOP_L1_SPEC), not by a cost model. GO needs both blind F_V traffic and new captures, which wait on custody handoff and the licence ruling. The contract check is not yet applied to any L1 code, so Q2 could only be scored after the engineer integrates it. One domain, one corpus lineage mixture. Q4's recall condition may be unmeasurable where a protocol has a single lineage; then C counts as "same-implementation", which is weaker than GO's intent and is stated in the readout.
