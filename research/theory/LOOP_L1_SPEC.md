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
- **K-L1 (restated per A5, see §11).** For the pre-chosen candidate list of A2 (M = 2 per stratum in E-L1), none reaches P1 on the eligible units of its stratum although it has zero hits on them: impossible by arithmetic, so it only fires on a defect. The real data-size test is H-L1f (§11).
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


## 11. Revision 2 (D-031): falsifier's amendments A1–A5, the supply of independent units, and the learner question
Inputs: falsifier's H7_RESULT.md and L1_REVIEW_AND_EL1.md (e098425). H-7 at ε = 3·10⁻² on S6: not certified, 11 of 100 confirmation clusters hit by the surviving C-only set (exact 95 % upper limit ≈ 0.18).

### 11.1 Amendments folded in (replace the earlier text where they differ)
- **Unit (A1-lineage, §1 of the review).** A unit is an independent source cluster: implementations sharing code, library or vendor are one unit; sessions of one implementation are never extra units; for a given rule, units whose first message is identical over the rule's extent collapse into one; one observation per unit and rule, in the rule's stratum and only if the message reaches the rule's extent (**N is the eligible count per rule**, not the corpus total); a global cluster map across corpora; a non-target label must come from a source independent of the rule's output, and General/Unsorted units are unlabelled (a fire is a hit). This replaces §2's "Unit".
- **A1 (replay is not i.i.d.).** The supermartingale argument holds only when the conditional hit probability under H0 is at least ε given the past. A random order of a fixed set of units is sampling without replacement; any statement about the corpus uses the finite-population (hypergeometric) version, and the 1 000 orders are a property of one corpus, not replications. Validity of the e-process is shown by the synthetic i.i.d. generator (§7 step 1) only.
- **A2.** The candidate list is fixed by a mechanical rule written before streaming and without hit data; its size M enters e-BH.
- **A3.** S_learn and S_cert are separate: bits, nulls and candidate selection use S_learn only.
- **A4.** The tier label prints eligible N, k, the unit definition, the mixture hash and the date, and can never be converted into `verified`.
- **A5.** K-L1 is restated for the pre-chosen M (above).

### 11.2 A correction to the throughput arithmetic (theory's, [T], for the falsifier to check)
The review's numbers (P1 for M ≤ 3 TCP and M ≤ 2 UDP) use the e-BH level for **one** promotion, E ≥ M/0.1. e-BH promotes the largest k such that the k-th largest e-value is ≥ M/(0.1·k). With zero hits every rule has the same E = ((1−p₁)/(1−ε))^N, so **if all promoted rules are clean the requirement is E ≥ 1/0.1 whatever M is**. In general with a clean share ρ of the M candidates, the units needed are N = ln(1/(0.1·ρ)) / ln((1−ε/10)/(1−ε)) [T, checked numerically]:
| ε | ρ = 1 | ρ = 0.72 (H-7's 38 of 53) | ρ = 0.3 | one promotion, M = 100 |
|---|---|---|---|---|
| 5·10⁻² | 50 | 57 | 76 | 149 |
| 3·10⁻² | 84 | 96 | 128 | 252 |
| 10⁻² | 254 | 291 | 387 | 763 |
| 10⁻³ | 2 557 | 2 922 | 3 894 | 7 671 |
So a many-candidate list does **not** need N ≥ 154 for P1; it needs about 57-76 eligible units, which TCP (57 V + about 21 loopback = 78) and UDP (63 + 9 = 72) have, **provided the guarantee wanted is FDR ≤ 0.1 over the promoted set** (expected share of promoted rules whose true FP rate is ≥ ε is at most 10 %), not a per-rule 95 % bound. The per-rule 95 % statement needs the larger counts of §3. This is a statement about what the tier means, so it is the falsifier's and Lee's to accept (tier text: "empirical FDR-controlled advisory", with the demotion monitor of §4). Proposal: keep E-L1 as preregistered (M = 4, per-rule reading) and add **E-L1b**, preregistered before any new unit is read, with a mechanical candidate list of about 50 rules and the FDR reading; hypothesis H-L1f below.
At 3·10⁻² the clean-case N is 84-96: not reached by V alone (57 TCP, 63 UDP). P2 (10⁻²) needs 254-291 units and P3 about 2 600-2 900: out of reach of any public-capture scale (§11.3).

### 11.3 What structurally widens the supply of independent units
The binding quantity is the number of independent, labelled, lineage-distinct clusters that reach the rule's extent, and volume does not help. Options, with what each does and what it cannot do:
1. **More public-capture lineages** (D-022, licence ruling pending). 258 captures gave about 179 cluster units, about 0.4 per capture and falling with deduplication [M, falsifier]. Roughly 700 captures for 250-290 units (P2 clean case) and 7 000 for P3 if the ratio held, which it will not [G]. Reaches P1 comfortably and P2 at best. Priority: captures from **new lineages** (different vendors and libraries), chosen by the global cluster map to have a low overlap with S6.
2. **Longer reach, not more units.** Rules with extent ≤ 64 bytes reach every cluster that has a message that long, so eligible N for short-extent rules is the whole stratum; rules at deep offsets have N near 5 (MS Browser). The learner should prefer extents that the corpus reaches (a learner-side lever, no new data).
3. **Another population: spec-conforming first messages of other protocols**, generated from public specifications by the falsifier's spec reader (agent-authored, project-owned, licence-clear). This gives labelled negatives from a lineage independent of the learner, in numbers limited only by the number of specifications read. **It certifies a different population** ("spec-conforming first messages of other protocols") and cannot be mixed into the natural-traffic N. It is exactly where the failures sit (Iu-UP, NTP, RTCP, DCE/RPC-udp are low-entropy headers that specifications describe), so it is the cheapest generator of hard, near-neighbour negatives. Labelled as such in the tier text.
4. **Hard-negative mining.** Select the negatives most similar to a rule (by rule extent) to search for hits before spending certification units. It improves the learner and finds weak rules cheaply, but a certificate on hand-picked hard negatives is a bound on that stratum only, not on the population, because the stratum weights are unknown. Use it to prune, never to certify.
5. **Deployed shadow counters (federated).** A shadow channel in deployed engines sees an unbounded number of independent source clusters per day (§3 table, r), and only counters leave the deployment: per rule, eligible N and hits, with a lineage-deduplicating cluster key that does not carry payload. This is the only route to P2/P3 volumes (hundreds to thousands of units). It is a deployment and privacy question: repository policy forbids capture of external or user traffic, so **this is Lee's decision**, and the loop spec needs nothing changed for it except the cluster key. Not proposed for this repository now.
6. **More implementations per family does not help** the FP bound in the way it helps recall: for rule R the units that matter are *other* protocols, and a second implementation of an already-sampled lineage collapses (A1). More implementations help only as new lineages of protocols that structurally resemble R's target (the hard negatives), and they help recall claims (sources of the target), which is a different count.
7. **Pool across strata is not allowed** by the rule's stratum (TCP vs UDP, direction), so a bound for a rule uses its own stratum's units only. The only free widening here is rules whose atoms are valid across two strata (rare); not proposed.
Ranking by value per cost [G]: (2) free, (3) cheap and exactly aimed at the failing region, (1) needed for N and waits on the licence ruling, (4) pruning only, (5) the only P2+ route and Lee's, (6) no.

### 11.4 Does the 11-in-100 hit rate mean the learner's candidates are too weak?
Read from H-7 [M]: of 53 surviving C-only rules, 15 hit at least one V cluster and 38 hit none; the hits are concentrated in about seven rules (Iu-UP 4 clusters, NTP 4, DCE/RPC-udp 3, RTCP 2, SMB1 second type 2, SSRP 1, OpenFlow 1); 7 of 60 were dropped already on S_sel. The mean per-rule per-cluster hit rate is about 17 / (53·100) ≈ 3·10⁻³ [T from the reported counts]. So:
- **Certification is not the main loss here; supply and yield are two separate limits.** The set-level test failed because the union over 53 rules adds their hit rates (about 11 %), a property of testing the set as one object. Per rule, 72 % are clean on 100 clusters, which is compatible with per-rule FP of about 10⁻² or below for the clean ones. That is the L1 design reading and it is consistent with the falsifier's note.
- **Supply sets throughput**: how many promotions fit in the available units (§11.2: about 57-76 units at 5·10⁻² for FDR 0.1; the k = 1 reading is much worse). It does not depend on learner quality.
- **Learner quality sets yield and waste**: 28 % of candidates carry hits, each hit costs about 51 units at ε = 5·10⁻² for that rule and lowers the clean share ρ, which raises N for everyone (table above: ρ = 0.3 needs 76 instead of 57). So learner quality is a real but second-order bottleneck at P1 and becomes first-order when N is scarce and M is large.
- **The weak rules are the ones that the analytic null mis-prices.** The hit-prone rules sit on small-extent low-entropy headers (NTP's mode byte, RTCP's version and type, Iu-UP). The stated bits (assumed tier) are far above what a 4 % hit rate implies (4·10⁻² ≈ 4.6 bits). That is a **calibration failure of the assumed tier on header-like atoms**, the empirical form of F2 (the tail of the null cannot be validated) and the reason empirical certification is needed at all. The hit rate on a few hit-prone protocols, not a general weakness of the candidates, is the finding.
- **A learner-side lever with a testable prediction.** A hit-proneness predictor from rule features known without the confirmation set (extent, m_eff, I_assumed, share of atom cells in frequent-value regions, atom position inside a field, number of distinct bytes), trained leave-protocol-out on S_sel only, used as the mechanical candidate filter (A2) and as a prior for e-BH weights. **H-L2:** its AUC for "hit on a held-out cluster" is ≥ 0.75 on the loopback F_S clusters and the next public captures (blind units); K-L8: AUC ≤ 0.6 means hit-proneness is not predictable from rule features and the filter is dropped. Prior for H-L2 0.5 [G].
Answer: **both, in a different order than before.** The next bottleneck for *throughput* is the supply of independent lineage clusters; the next bottleneck for *yield per cluster spent* is the learner's pricing of header-like atoms. Neither is fixed by the other. The cheapest next steps are free or cheap: prefer reachable extents (§11.3 item 2), build the hit-proneness filter (H-L2), and generate spec-conforming negatives for the failure region (item 3).

### 11.5 New hypotheses and criteria
- **H-L1f (FDR reading at N ≈ 57-78).** For a mechanical candidate list of about 50 rules and the clean share observed on the units, e-BH promotes every clean rule at ε = 5·10⁻² on TCP (57 V + loopback) and on UDP (63 V + loopback) with FDR ≤ 0.1 on held-out clusters; prior 0.5 [G] for TCP, 0.4 for UDP. K-L9: fewer than half of the zero-hit candidates promote although the arithmetic says all should: a defect in the e-process or in the unit count.
- **H-L2** (hit-proneness predictor) with **K-L8** above.
- **H-L3 (spec-conforming negatives).** The hit set of §11.4 (Iu-UP, NTP, RTCP, DCE/RPC-udp, SMB1) is found by spec-generated near-neighbour negatives before the V look; prior 0.6 [G]. Kill: found fewer than half of them (then spec negatives do not substitute for traffic in pruning).

## 12. Revision 3 (D-033): the demotion monitor with a floor, and FDR over the union of promotions across time
From the falsifier's L1 code review, relayed by the coordinator. Both rulings are theory's proposals; the falsifier checks them.

### 12.1 Ruling on "banking debt": adopt MonitorFloor, with an ARL guarantee
**Problem [T].** §4's monitor is a plain e-process against H0'(ε_d): each clean unit multiplies it by (1−3ε_d)/(1−ε_d) < 1, so a long clean run drives it towards 0 and a later drift must first unwind that debt. For ε = 5·10⁻² (ε_d = 0.1, hit factor 3, clean factor 0.778) 100 clean units leave E' ≈ 10⁻¹¹; a rule that then drifts to p = 0.3 grows at 0.154 nats per unit and needs about 28 nats, **about 180 units** to reach 20 (the falsifier's figure is about 250 with their parameters). The longer a rule was clean, the later it is demoted: wrong incentive.
**Ruling.** The **demotion monitor** (and only it) uses a floor: M_t = max(1, M_{t−1}) · LR_t, with the §4 likelihood ratio LR (hit ×3, clean ×(1−3ε_d)/(1−ε_d), at ε_d = 2ε). This is the CUSUM form of the same ratio; the Shiryaev-Roberts form R_t = (1 + R_{t−1}) · LR_t is allowed and alarms no later. Demote one tier when M_t ≥ h₁, to P0 when M_t ≥ h₂, with **h₁ = 10³ and h₂ = 10⁵ (in units)**.
**Guarantee (ARL, one line).** For any true p ≤ ε_d, E[LR_t | past] ≤ 1, so R_t − t is a supermartingale; at the alarm time τ, R_τ ≥ h, so h ≤ E[R_τ] ≤ E[τ], i.e. **the expected number of units until a false demotion is at least h** (and the CUSUM floor alarms no earlier than R, so it has the same bound). In practice far larger below ε_d: at p = ε = 0.05 the expected log-ratio per unit is −0.18, so false alarms need a rare excursion. Cost: a drifted rule (p = 0.3) is demoted after about ln(h₁)/0.154 ≈ 45 units from the moment of drift (75 units for h₂), **independent of how long it was clean**. At r = 100 units/day, h₁ = 10³ means one expected false demotion per 10 days at the worst allowed rate (p exactly 2ε); a rule at its tier rate never meets it.
**What the floor must not touch.** The **promotion** e-process stays unfloored: flooring it would make it a restarted process whose guarantee is an ARL, not P(sup E ≥ 1/δ) ≤ δ, and §12.2 would fail. Two separate statistics per rule: promotion E (no floor, validity), monitor M (floor, ARL).
**Limit stated.** The monitor is tuned to gross drift (alternative 3ε_d); a slow drift to 1.5ε is detected only after many units. L1 claims the ARL and the delay at the stated drift, nothing about tracking the tier ε continuously.

### 12.2 Proof sketch: pool-only sequential e-BH controls FDR over the union of promotions, including collapsing e-values
**Setting.** A fixed pool of M rules (A2). Rule i has the promotion e-process E_i(t) (nonnegative supermartingale for a null rule: its conditional FP probability is ≥ ε at every step in the certification window). At each time t, R_t = e-BH on {E_i(t)}: the largest k such that at least k rules have E_i(t) ≥ M/(δk) at level δ; promoted rules are never withdrawn for the FDR accounting (**R\* = ∪_t R_t**, which only grows). Claim: E[ |R\* ∩ H0| / max(|R\*|, 1) ] ≤ δ·M₀/M.
**Proof (one line).** Let t_i be the first time rule i is in R_t (a stopping time). Then i ∈ R\* iff t_i < ∞, and at t_i, E_i(t_i) ≥ M/(δ|R_{t_i}|) with |R\*| ≥ |R_{t_i}|, hence **1{i∈R\*}/|R\*| ≤ δ · E_i(t_i)·1{t_i<∞} / M**; for a null rule optional stopping for a nonnegative supermartingale gives E[E_i(t_i)1{t_i<∞}] ≤ 1, and summing over the M₀ null rules gives the claim, with arbitrary dependence between rules (no independence assumption). **A later collapse of E_i is irrelevant** because the bound uses the value at the first promotion time and the denominator is the union.
**Conditions this uses (state them in the tier text).** (a) the pool is fixed in advance and the list does not grow after the first look; a rule re-entering after demotion, or a rule added later, is a **new pool member with its own fresh e-process and a fresh FDR budget** (use budgets δ_k = δ·2^−k over pool stages k, so that the total over stages is ≤ δ); (b) the promotion e-process is unfloored; (c) the alternative p₁ is fixed before the first unit; (d) units are independent lineage clusters (A1) and the null is stationary inside the certification window (drift after promotion is the monitor's job, §12.1); (e) the FDR is over the union ever promoted, **not** over the currently promoted set (after demotions the currently promoted set can carry a higher FDP than the union's bound only through nulls that were never in the union, which is impossible, but the statement about the current set is not made).
**What is not proved.** Per-rule 95 % statements (they need the §3 counts); FDR for rules whose p drifts below ε during the window (the null fails for them, so they do not count as false discoveries here but the bound on them is not a claim about future behaviour); finite-population effects of a fixed corpus (A1: use the hypergeometric version for corpus statements).


## 13. Revision 4 (D-034): the blind band and cheap second defences
From the falsifier's review (04d4b19): the floored monitor of §12.1 has non-positive log-drift for any true p below about 3.7ε (break-even 0.186 at P1, 0.0365 at P2), so a rule with true p between ε and about 3.7ε, where a false promotion lives, is not reliably demoted (ARL exponentially large). **Tier text must say this**: the FDR bound of §12.2, not the monitor, is the defence in that band. The false-demotion rate also scales with M (about one per 1 000 units per rule at the worst allowed p, so about 42 per 1 000 units for M = 42). Below: what can narrow the band cheaply, what cannot.

### 13.1 D1: a mixture monitor with reference ε and several alternatives (free; no new data) [T]
The §12.1 monitor tests p ≤ 2ε against 6ε, so its break-even is 3.7ε. Replace its likelihood ratio by a **mixture of floored statistics** with reference null p ≤ ε (the tier claim) and alternatives a·ε, a ∈ {2, 4, 8}, weights 1/3 each (cost ln 3 in threshold). Each component has E[LR] ≤ 1 at p ≤ ε, so the ARL argument of §12.1 holds for the mixture (a mixture of supermartingale-plus-time terms, bound h on the mean). Break-even true p per component [T, computed]: a = 2: 1.45ε, a = 4: 2.2ε, a = 8: 3.6ε. **The mixture narrows the blind band from (2ε… 3.7ε) to about (ε, 1.45ε)** and no further: a rule at p = 1.4ε is indistinguishable from p = ε at any feasible N, which is the nature of a bound at ε, not a defect.
Detection delay after drift (units), h = 10⁴ at the tier boundary reference (false-demotion ARL ≥ 10⁴ units even for a rule exactly at ε; use h₂ = 10⁶ for P0):
| true p | ε = 5·10⁻² | ε = 10⁻² |
|---|---|---|
| 1.5ε | 5 200 | 26 000 |
| 2ε | 500 | 2 600 |
| 3ε | 170 | 880 |
| 5ε | 47 | 260 |
So a falsely promoted rule at p = 2ε survives about 500 units at P1 (about 4 times the 120-unit certification time of §11.2) and 2 600 at P2. That is a long exposure at low traffic rate r (§3 table), which is why D2 and D3 exist. The cost of D1 is that a legitimate rule sitting exactly at ε is demoted every h units in expectation; rules typical of the clean class (true p ≈ 3·10⁻³ at ε = 5·10⁻²) essentially never are. The thresholds and the alternatives are to be frozen with the falsifier and engineer before E-L1b.

### 13.2 D2: risk-weighted e-BH (free; uses only the learner's prior) [T]
Fixed weights w_i ≥ 0 with Σ w_i = M, fixed before the first unit (the learner's risk buckets, LEARNER_L1_SPEC §10): promote i at the largest k with e_i ≥ M/(δ·k·w_i). The one-line proof of §12.2 gives 1{i∈R*}/|R*| ≤ δ w_i E_i(t_i)/M, hence **FDR ≤ δ·Σ_{null} w_i / M ≤ δ** under arbitrary dependence. A hit-prone candidate (w = 0.5) needs twice the e-value (+0.69 nats, about +15 units at ε = 5·10⁻², +75 at 10⁻²); a low-risk one (w = 1.5) needs one third less. The weights spend the FDR budget where the learner believes nulls live, which is the band. Valid only if the weights are chosen without blind data (K-P7). It does not narrow the band for a hit-prone-looking rule that the learner priced as safe; it only moves the budget.

### 13.3 D3: per-rule confirmation on fresh units (costs units; not feasible at today's supply) [T]
After promotion (a stopping time) run a **fresh unfloored e-process** E′ on units that the first stage never used, start E′ = 1, test H0(ε), confirm at E′ ≥ 1/δ₂. For a null rule P(confirm) ≤ δ₂ conditional on promotion, with **no multiplicity** (only the k promoted rules pay): a **per-rule** certificate at δ₂ = 0.05, needing about 3.3/ε fresh units with zero hits (67 at 5·10⁻², 333 at 10⁻²). This turns an FDR-labelled tier into a per-rule one, and kills the winner's curse that selection by e-BH creates in the band. It is not feasible at S6 supply (first stage ≈ 57–76 units plus 67 fresh exceeds the ≈ 72–78 eligible); it becomes feasible with the public-capture lineages of §11.3 or federated counters. Label: "confirmed (per-rule, δ₂ = 0.05)" distinct from "promoted (FDR ≤ 0.1)".

### 13.4 What does not help
Derating the tier (promote at ε/2) halves the band's false-promotion exposure but doubles the units; no supply for it. Hit-triggered probation (any hit in the first n_p units demotes) is a fixed-sample test with a large α and demotes legitimate rules at p near ε; D1 does the same job with a guarantee. Hard-negative strata (spec negatives) give 14 family-level test units: a coarse necessary-condition check, not a defence for p ≈ 2ε.

### 13.5 Order and criteria
Order of adoption (cost, value): D2 now (free, before E-L1b freezes weights), D1 at the next engineer change (replaces the §12.1 monitor; free), D3 when supply allows. Tier text for any readout in this band: "FDR ≤ 0.1 set-level; no per-rule bound; the monitor protects only against p ≳ 1.45ε after a delay of the table above; no contract check applied unless Track 3 states otherwise."
**K-L10.** On the planted-rule generator (§7 step 1), rules with true p ∈ {1.5ε, 2ε, 3ε} promoted by e-BH are demoted by D1 within 3× the table's delay in at least 90 % of replications for p ≥ 2ε; if not, D1's parameters are wrong. **K-L11.** D2 raises the false-promotion rate of planted rules at p ≥ ε above δ·Σ_null w_i/M: defect.
