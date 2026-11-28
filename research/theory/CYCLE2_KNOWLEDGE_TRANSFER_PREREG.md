# Preregistration (theorist's part, FINAL for the #88 freeze): does accumulated knowledge lower the cost of the next evolution cycle? (Sonnet 1, 2026-11-28)

**Status: PROPOSAL, preregistered by the hash of this commit; sections 1 to 5 are the theorist's hypotheses and measure definitions for the joint #88 file (the falsifier owns isolation, equal conditions, held-out data, the decision rule and voiding). Admission criteria are not changed. Supersedes the earlier version of this file (cycle 2 as the transfer test). Labels: [M] measured by others, [T] derived, [G] guess.** Lee's milestone: the system becomes better at improving itself as it accumulates knowledge. See `CYCLE2_K_BUNDLE_AND_HEADROOM.md` (headroom, K bundle, section 6 for D-054) and `PATH_B_PARSER_CHANGE_ADMISSION.md` rev 2.

## 1. Hypotheses and scope
**H-K3 (primary).** In cycle 3 (a second one-arm change in a different grammar, chosen by the frozen rule of `CYCLE2_K_BUNDLE_AND_HEADROOM.md` section 6), arm K (knowledge of cycles 1 and 2) reaches the first candidate passing S1 to S6 at lower **total synthesis cost** than arm 0, **and** than the placebo arm P, with no loss on regression risk, capability or (where evaluable) held-out generalization.
**H-K2 (reported, not the test).** The same for cycle 2 (IKEv2 notify arm), reported with its headroom status; a no-headroom pilot makes cycle 2 INCONCLUSIVE, never REFUTED.
**Scope [T]:** one same-class transfer pair (cycle 2 to cycle 3) and a three-point learning curve (cycles 1, 2, 3). Not evidence for domain independence, nor for compounding in general (that needs at least 2 transfer pairs and a chain of at least 3 cycles).

## 2. Arms (the only difference is the learner's state)
All arms start from **B1 = D0 plus the admitted NTP rule** (and, for cycle 3, plus the admitted cycle-2 arm if it was admitted; otherwise B1 as before), with the same S_learn, gates, registry, template library, generator and budgets (one frozen set, hashed).
- **K:** the K bundle exported at the cycle-2 close-out (K1 localisation tool built by the proposer, K2 priors, K3 template heuristics, K4 query statistics, K5 failure memory), in a fixed hashed manifest with each item's production cost. **No sealed or held-out data and no held-out verdicts.** The falsifier's recorder is for verification only.
- **0:** the same learner with the state reset to its documented initial priors; it builds its own localisation tool (its cost counts).
- **P (placebo):** a bundle of the same size and format as K from a different task or permuted.

## 3. Measures
| Measure | Definition |
|---|---|
| **Total synthesis cost (primary)** | tokens plus wall time plus local candidates evaluated, to the first candidate passing S1 to S6 on S_learn, **including any tool the arm had to build**; cost at the cap if none passes (censored) |
| Queries to accept | sealed-gate queries to the first admission (falsifier's metric; reported, secondary because the headroom is small) |
| Held-out generalization | Layer C CAP on held-out target lineages **if at least 2 exist**; otherwise not evaluable (no held-out claim) |
| Capability gain | newly identified share of the declared gap set; anchor check (0 changed outputs) |
| Regression risk | SAFE audit hits, the Layer C bound, A11 and A1(d), earlier capabilities retained (NTP, and the cycle-2 arm for cycle 3) |
| K1 correctness | agreement of the proposer's localisation with the falsifier's recorder on S_learn (reported) |
| Overhead | cost of loading K and the cycle-1 and cycle-2 cost of producing it, reported beside the saving (no netting by assertion) |

## 4. Test
Headroom pilot first (no sealed data, arm 0 on S_learn, 3 seeds): median cost at most 3 candidates and at most 1 sealed query means **no headroom**; that cycle is "headroom-limited, transfer not testable here" before any sealed query. Otherwise: at least 10 paired seeds per arm, **exact one-sided paired permutation test on log(cost_K / cost_0) and on log(cost_K / cost_P)**, alpha 0.05 each (both must pass), effect required **median ratio of K to each comparator at most 0.70** [G]; more than 30 % censored runs in either comparator arm makes the primary INCONCLUSIVE. Seeds, cap, lineage lists (counts) and the test are fixed before any run.

## 5. Outcomes (fixed before the run, for cycle 3)
| Condition | Outcome |
|---|---|
| pilot shows no headroom | **INCONCLUSIVE (no headroom)** |
| p < 0.05 and median ratio at most 0.70 against **both 0 and P**, and K not worse than arm 0 on capability or regression risk (and on generalization where evaluable, by more than 10 points) | **SUPPORTED (this same-class pair; mechanism and cost; certificate only if held-out lineages exist)** |
| median ratio at least 1.0 against 0, or K not distinguishable from P | **REFUTED for this pair: no transfer of knowledge** |
| K cheaper but worse on regression risk, capability or generalization | **REFUTED: negative transfer** |
| censoring above 30 %, no admissible target, or the target fails its eligibility rule | **INCONCLUSIVE** |
| ratio between 0.70 and 1.0, or p at least 0.05 | **INCONCLUSIVE (effect below the bar)** |
**Supply.** If the target has fewer than 2 held-out lineages, the pair is a **mechanism and cost test with no certificate and no CAP** (the cost metric needs no held-out data); with at least 2 more lineages built, the full test applies. The criterion is not lowered.
Priors [G] for cycle 3 as a same-class pair: SUPPORTED 0.35, REFUTED (no saving or negative transfer) 0.25, INCONCLUSIVE 0.40; cycle 2: headroom-limited 0.40, SUPPORTED 0.20, REFUTED 0.10, INCONCLUSIVE 0.30.

## 6. Independent baselines and what is not weakened
Efficiency is compared only against arm 0 and P (same learner). **Capability and regression** are also compared with the agent-authored baselines in falsifier custody (B-AGENT rules and the echo-rule baseline), under their own query budgets; they are comparators for capability and safety, not for synthesis cost. Cycle 2's admission uses the Layer C criterion of `LAYER_C_NTP_CYCLE1_PREREG.md` unchanged (anchor and in-sample weight 0, held-out only, a significance claim needs at least 5 held-out target lineages; the IKEv2 lineage counts are published before the run). The comparison never relaxes a gate to make an arm pass.

## 7. Boundary
Fable gets only the domain-independent statement of H-K and its test (a learning-curve question over a chain of cycles), no lab data. A positive result here would be evidence for one transfer pair, not for domain independence or self-improvement in general.

## 8. Reconciliation with the falsifier's part (PR #88; settled with `contracts/falsification/REVIEW_PATH_B_ADMISSION.md`)
Joint document: the theorist owns the hypotheses and the measure definitions (sections 1 to 5 here); the falsifier owns isolation, equal conditions, held-out data, the decision rule and voiding (PR #88). Settled:
1. **R1 equal capability (accepted).** All three arms start from B1 (D0 plus the admitted NTP rule), a compiled capability they share. K and P differ from 0 only in learner knowledge (priors, ledger, proposal policy, cost model); K never carries sealed or held-out verdicts. The falsifier's isolation check searches for cycle-1 **proposer artifacts** (rule store, ledger, transcripts, learner view, priors), not for the NTP rule hash.
2. **Attribution.** "K better" beats **both 0 and P** by the same test; P has the same size, format, registry and template library as K (R4, B8).
3. **Primary metric.** Their queries-to-accept (cap plus one for failures) on the sealed development half is the primary, mine (candidates evaluated, CPU) secondary; at least 10 paired seeds, exact one-sided permutation test, minimum p about 1/1024.
4. **R2 dev-half burn.** The development half is queried only through the gate and charged to the arm's query cap, the same for each arm; it is disposable and stated as burnt.
5. **R3 test half.** Each replicate uses the test half once, after its final candidate is frozen; no result is fed back to any arm; results are withheld until every replicate of every arm is complete. Then nothing is adaptive and **no T = 30 charge applies**; if any test result is released before all candidates are frozen, the charge applies (Prop 5.1, (ln 30 + ln 20)/n) and the half is spent.
6. **Gap class (PI D-053: Path B; D-054: cycle 3 is the primary test).** Cycle 2 is a faithful one-arm parser change, `PATH_B_PARSER_CHANGE_ADMISSION.md` rev 2 (B1 to B8 folded in); G2 is computed by the falsifier and only its S_learn part is published.
