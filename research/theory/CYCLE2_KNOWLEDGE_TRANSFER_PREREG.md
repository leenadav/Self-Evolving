# Preregistration: does accumulated knowledge make cycle 2 (IKEv2 INIT) cheaper? (Sonnet 1, 2026-11-28)

**Status: PROPOSAL, preregistered by the hash of this commit before any cycle-2 run and before the arms are built. Nothing here is signed; admission criteria are not changed by it (Layer C, A6′, A11, A1(d) apply to cycle 2 as written). Labels: [M] measured by others, [T] derived, [G] guess.** Lee's milestone: the system becomes better at improving itself as it accumulates knowledge. This document turns that into one refutable hypothesis for one transfer pair.

## 1. Hypothesis and scope
**H-K.** A learner that starts cycle 2 with the knowledge accumulated in cycle 1 (NTP) reaches an admitted IKEv2-INIT rule at lower synthesis cost than the same system without it, with no loss of held-out generalization or capability and no added regression risk.
**Scope [T]:** this tests **one transfer pair** (NTP to IKEv2). It cannot show that the system "gets better at improving itself" in general, because the accumulated knowledge is one fixed object. A general claim needs a chain of at least 3 cycles with falling cost (a learning curve) and at least 2 distinct transfer pairs; that is registered as **not tested here**.

## 2. Arms (the only difference is the learner's state)
Both arms start from the **same binary B1 = D0 plus the cycle-1 rule as admitted** (capability is identical, so any difference is knowledge, not capability), the same S_learn, tuning data, budgets and verifiers.
- **Arm K:** learner state carried over from cycle 1: atom and rarity priors, the rejected-candidate memory, the proposal-order policy and the cost model. **K contains nothing from sealed or held-out data and no held-out verdicts of cycle 1** (a cycle-1 accept or reject bit would break cycle-1 independence). K is frozen and hashed before the first cycle-2 run.
- **Arm 0:** the same learner with the state reset to its documented initial priors.
- **Arm P (placebo control):** K with its labels permuted (same size and compute overhead, wrong content). It separates "knowledge content" from "any extra state".
The relevance of K is limited: IKEv2 INIT is a parser limitation, NTP a dispatch problem. If the IKEv2 rule class differs from the cycle-1 class (echo, constants, check, derive), only meta-knowledge (proposal policy, cost model, failure memory) can transfer; the document lists per component what was carried and the falsifier checks it.

## 3. Metrics (all named before the run)
| Metric | Definition | Where measured |
|---|---|---|
| **Synthesis cost (primary)** | candidates evaluated plus learner CPU-seconds until the first rule passing the **shadow gate** (same gate as Layer C on open IKEv2 lineages not in S_learn); cost at the budget cap B = 2,000 candidates [G] if none passes (censored) | shadow, 10 seeds per arm |
| Queries to accept | verifier queries to the first sealed-path admission; leaks about 1.6 bits per query (Prop 5.1), so **one sealed run per arm, descriptive only** | sealed, 1 run per arm |
| Held-out generalization | share of newly identified client first datagrams on held-out IKEv2 lineages, as Layer C CAP | sealed, 1 run |
| Capability gain | newly identified share of the declared gap set (unknown/no-dispatch or parser-limited IKEv2 INIT cases), plus the anchor check (0 changed outputs) | falsifier |
| Regression risk | SAFE audit hits and the Layer C FP bound; demotion-monitor state; A11 and A1(d) changes on the 495 anchor cases | falsifier |
| Overhead | cost of loading and curating K, and the cycle-1 cost that created it, reported beside the saving (no netting by assertion) | engineer |

## 4. Test
Primary: a **paired exact one-sided Wilcoxon signed-rank test on log(cost_K / cost_0)**, 10 paired seeds (shared random streams), α = 0.05; smallest attainable p = 1/1024 [T]. Effect size required: **median ratio cost_K / cost_0 <= 0.70** [G]. Censored runs count at B and are reported with the censoring share; if more than 30 % of runs censor in either arm the primary is INCONCLUSIVE. The same test is run for K against P. All seeds, B, the shadow lineage list (counts) and the test are fixed before any run. The sealed arms report numbers without a significance claim.

## 5. Outcomes (fixed before the run)
| Condition | Outcome |
|---|---|
| p < 0.05 and median ratio <= 0.70 for K against 0, **and** K against P also p < 0.05, **and** K not worse than arm 0 on generalization (by more than 10 points), capability gain or regression risk | **SUPPORTED (this transfer pair)** |
| median ratio >= 1.0, or K not distinguishable from P (the effect is not content) | **REFUTED for this pair: no transfer of knowledge** |
| K better on cost but worse on regression risk (any SAFE hit absent in arm 0), generalization (> 10 points) or capability | **REFUTED: negative transfer** |
| censoring > 30 %, fewer than 2 held-out IKEv2 target lineages, or the sealed run unavailable | **INCONCLUSIVE** |
| ratio between 0.70 and 1.0, or p >= 0.05 | **INCONCLUSIVE (effect below the bar)** |
Priors [G] (updated for Path B, `PATH_B_PARSER_CHANGE_ADMISSION.md`: a parser arm shares little object content with the NTP rule): SUPPORTED 0.15, REFUTED no transfer 0.40, negative transfer 0.10, INCONCLUSIVE 0.35.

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
6. **Gap class (PI D-053: Path B).** Cycle 2 is a faithful one-arm parser change, `PATH_B_PARSER_CHANGE_ADMISSION.md` rev 2 (B1 to B8 folded in); G2 is computed by the falsifier and only its S_learn part is published.
