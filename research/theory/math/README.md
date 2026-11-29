# Mathematical research lane (research/theory/math/)

Domain-independent mathematics of the evolution mechanism: gap discovery, candidate-space construction, cumulative learning, and their limits. This lane replaces the paused Fable lab (Lee, 2026-11-29). It answers the questions of handoff v008 (`research/fable-lab/outbound/HANDOFF-v008-2026-11-29.md`), Q-FL-34 to Q-FL-41, and the open Q-FL-29 and Q-FL-30 of v007. It works alongside the theorist thread ("Formulate protocol discovery theory"), which owns the checks of Fable's H3, H4, H7, H8, H10 and H12.

Everything here is a proposal. Nothing in it changes a gate, an acceptance criterion, a permission or a pre-registration. Results reach experiments only through the theorist, falsifier and PI gates.

## Rules this lane follows

- No sealed or held-out data, no `.enc` files, no baseline prompts, no PR #6 history and no handoff folders' sealed material were read for any note here.
- Fable's claims (H1 to H12, inbound FABLE-003) are **unverified third-party claims**. A note that uses one says so, and never rests a [P] result on one.
- Novelty is not claimed. The tools are standard, and each note names its prior art. Prior-art citations are **recalled, not re-read** unless a note says otherwise.

## Evidence labels

| Label | Meaning |
|---|---|
| [P] | Proved in the note, by hand. Not machine-checked. |
| [K] | Known result from prior art, cited. |
| [N] | Checked numerically on finite instances (the note gives the size). Not a proof. |
| [C] | Conjecture. |
| [G] | Judgement or guess. |

These map to v008's labels as follows: [P] and [K] are T (argued), [N] is M (measured, on synthetic instances only), [G] is G.

## Notes

| Note | Questions | Main results |
|---|---|---|
| [M01_GAIN_BOUND.md](M01_GAIN_BOUND.md) | Q-FL-29, Q-FL-30; parts of Q-FL-31, Q-FL-38, Q-FL-39a | In code-length bits, the saving from accumulated knowledge over the best data-free proposer is exactly I(Y_t ; D_{t−1} \| X_t). The headroom against a cold start is I(Y ; Θ \| X) + D(P̄ ‖ q₀ \| X). The total learning cost is at most I(Θ ; D_n). Transfer headroom is at most H(Y \| X). Gains saturate in a stationary environment. In code length, a Bayesian mixture with cold start costs at most 1 bit in total, but not in ranks (use the theorist's interleave there). About 32 tasks suffice for half of a 3-bit ceiling with 19 parameters. Also: 𝓘 (the theorist's Rényi-½ information) satisfies data processing and 𝓘 ≤ log₂ \|Θ\|, which closes the open step of the theorist's §5.1. |
| [M02_IDENTIFIABILITY_BY_REFERENCE.md](M02_IDENTIFIABILITY_BY_REFERENCE.md) | Q-FL-35; parts of Q-FL-36, Q-FL-40 | The identifiable gap is the intersection over observationally equivalent targets. Under R-none, abstention gaps are identifiable and misclassification gaps are not, so H-M1-ref should be stratified by knockout effect type. A second implementation is blind to common-mode errors. Pointwise references only add up; relational spec plus labels can identify more than either alone. |
| [M03_SPACE_CONSTRUCTION_BITS.md](M03_SPACE_CONSTRUCTION_BITS.md) | Q-FL-37 | List Fano: I ≥ c·log₂(N/m) − 1. A hazard rule gives the cost-optimal space size. Rejection-adaptive construction costs only ln T per gap under a one-bit gate with stop-at-first-accept, where T counts submissions, not space size. One-at-a-time ablation misattributes bits, so the full subset lattice is needed. |
| [M04_INSTRUMENT_VALIDITY.md](M04_INSTRUMENT_VALIDITY.md) | Q-FL-41; sharpens Q-FL-12, Q-FL-33 | "Identical by construction" is checkable before the run from frozen proposers. Counterfactual rank lets one gate run per task give a paired comparison. Sample size is a paired test in bits: about 14 to 25 tasks for 1 to 2 bits of effect, if the pilot σ is 2 to 3 bits. |
| [M05_SELF_IMPROVEMENT_AND_LIMITS.md](M05_SELF_IMPROVEMENT_AND_LIMITS.md) | Q-FL-39, Q-FL-40, Q-FL-38 (rest) | Self-improvement is certified under W1 to W4 (acceptance outside the write set, frozen edits, fresh batches, bounded scores) and saturates at (headroom)/m. Reusing a meta-batch costs a·log₂(E + 1) + log₂ E bits per test, but uses about E times fewer tasks than fresh batches. Goodhart onset on a reused k-point gate is between about ε·k and k·log₂(M/k) bits, with a group-testing attack. Any test needs about n ≳ 2σ²·d(β ‖ 1 − α)/μ² tasks for power 1 − β: 30 for a 0.357-nat shift at σ = 1. Acquired information ≤ reference + gate transcript. Generator-to-real is guaranteed if 2·TV < m (sufficient). A fresh referee found 10 issues in M05, including two errors (the reuse-versus-fresh comparison and the chain-rule order in Thm 8); all were fixed. |
| [M06_ENGINE_KNOWLEDGE_AND_ROOT_CAUSES.md](M06_ENGINE_KNOWLEDGE_AND_ROOT_CAUSES.md) | Q-FL-34, Q-FL-36 (rest) | Knowledge is a relation (engine, target), not a property of the engine. The canonical object given a reference is the identifiable correct region c_*, dual to g_*; under R-none it is empty. Bits need a declared prior: chain-rule or Shapley credit, and the prior-free candidate is uncomputable. The manifest audit: zero target-specific researcher bytes give zero supplied bits, and compressed length bounds the rest (algorithmically, or on average). Root causes are unique iff the closing family is intersection-closed. Minimum root cause is NP-hard (vertex cover). Under unique per-input fixes the causes are canonical, and their count has no finite-sample upper bound. A fresh referee found 11 issues, including two errors (c_* under R-none, and the pointwise manifest bound); all were fixed. |
| [M07_NEGATIVE_TRANSFER.md](M07_NEGATIVE_TRANSFER.md) | Negative transfer (coordinator, round 4); M3 generator properties | In code length, K hurts iff it is a worse model of the target than cold. Harm is exactly 0 off the key overlap. Rank harm is at most log₂ N − E log₂ G₀ (below 1.44 bits with a random cold order), so large harm needs an informative cold proposer. Confidence drives code-length harm and breadth drives rank harm. Carried source counts give harm growing like n_S·log₂ m; a Bayes mix with a target-fresh learner caps it. K − P is 0 in expectation on an independent target apart from a frequency-confidence covariance artefact, and (c_mis − c_al)/F on a key-swap target. Test T-NT with two contrasts, three controls and a 5-row outcome table; generator properties G1 to G8. |
| [M08_DECLARATIONS_TYPED_STRUCTURE_ECHO.md](M08_DECLARATIONS_TYPED_STRUCTURE_ECHO.md) | Knowledge-extraction questions from the Hermes-assessment thread | Typed refusals as a reference (R-intent) carry no information beyond T; under the assumption U-D they move a frozen declared region E₀ from g_* to c_* and give the profile boundary. Over-declaration is hidden, under-declaration visible; freeze E₀ at a version. Structure is credited separately from slot-indexed constants by the chain rule, with co-information bounds. A coupon-collector curve with a Good–Turing predictor for a shared primitive vocabulary. Echo false positives: P = Σ w(π + (1 − ρ)c), where the measured zero-pass bound governs and D-039's prior governs the chance term. |
| [GKO_V3_SUPPLY_RISK.md](GKO_V3_SUPPLY_RISK.md) | The PI's G-KO v3 supply question | Under the registered walk (at most 426 tested sites, 210 left), P(≥ 30 distinct clusters) is about 1 % to 13 %, central 5 %, the spread coming from the prior over kinds; only a productive K11 gets there. An end-of-phase-1 total of 12 or fewer gives P ≲ 0.002 under every prior. Power at N = 15, 20 and 25, descriptive only. Compared with #204. |
| [S_TH_THM2_FLOOR.md](S_TH_THM2_FLOOR.md) | The PI's request for #206 (PREREG_M1_SYNTH): the exact n\* form and the ρ_min table, cited by hash | In the discovery mixture β′ = β, so n\*_pooled = 38.2 at β ∈ [10⁻², 5·10⁻²] is exact. A labelled draw carries at most β·log₂M bits; list-Fano gives n_½ ≥ ρ_min(M)/β, with ρ_min = 0 for M ≤ 40 and 0.17 at M = 256. The floor needs a no-traffic-information premise that the design does not provide, so it is a diagnostic only. |
| [RESEARCH_RECORD.md](RESEARCH_RECORD.md) | Lee's directive, section 3: the lane's persistent research record | Ranked agenda R1 to R10 (active acquisition first), a six-point critique of M1/M2, the representations to compare for the store, a hypothesis register, rejected approaches, open questions Q-M-21 to Q-M-24, engineering implications and a log. Updated every round. |
| [M09_ACTIVE_ACQUISITION.md](M09_ACTIVE_ACQUISITION.md) | R1 and the PI's ACQ-1 track | With single-candidate queries the optimum is (H_eff + 1)/2 calls (log₂H needs group tests). Active beats passive iff H_eff < 1/β. Pool selection by surface features is measured as no better than passive. ACQ-1 needs relabel tasks plus V11, and comes with a ready prereg spec. |
| [M10_ECUM_CEILING_ON_M3.md](M10_ECUM_CEILING_ON_M3.md) | Own initiative: what E-CUM can show on M3 | M3 tasks are in-space by construction. The recipe-layer ceiling is KL(P ‖ cold) ≈ 2.3 bits per task. A K-prior store reaches 0.94 bits after 10 accepted fixes, so it passes on M3 by table learning alone. Under a table shift (E1 → E3) the pure store loses 1.76 bits; the w = ½ mixture caps the loss at 0.32. Readout: efficiency per layer; the informative contrast is the shift. |

## Proposals to the plan that follow from these notes

1. **Stratify H-M1-ref by knockout effect type**, abstain versus relabel (M02 Corollary 1). This is for the protocol falsifier, before G-KO is frozen.
2. **Replace "a source whose ablation adds nothing is dropped" in H-M2-bits** by a full ablation lattice over at most 4 sources (M03 Proposition 6).
3. **For proposers that expose probabilities, consider Bayesian mixing** of the K proposer and the cold start (M01 Proposition 7): at most 1 bit of loss in code length over the whole sequence, against the better single proposer. For rank cost, the theorist's interleave (Thm 9c) is the right guarantee, and this note does not replace it.
4. **Require proposers to expose a ranking, and if possible probabilities**, so that S1 and S2 (M04) and the counterfactual paired comparison are available.
5. **Pre-registration criteria IC-1 to IC-5** (M04) for every knowledge-versus-cold comparison, including M3.
7. **G-KO keys should list every minimal closer of a knockout**, not only the deleted site (M06 Prop 5). Localisation scoring then accepts any of them.
8. **Register the edit language with any root-cause count** (M06 Prop 7, granularity).
9. **Negative-transfer test T-NT and generator properties G1 to G8** (M07 sections 5 and 6), for the theorist's M3 generator: key overlap, a four-setting alignment dial including a key swap, an informative cold proposer, a placebo permuted within source-count strata.
10. **Mix K with a learner fresh on the target, or discount source counts** (M07 Prop 5), so that harm on a conflicting target stays bounded in total.
6. **The M3 task generator should vary the fix within each archetype** (M01 section 9), otherwise transfer has no headroom to act on.

## Review

Before the PR, a fresh Opus reviewer refereed M01 to M04 adversarially, with no access to the drafting context. It found 20 issues. Two were errors that are now corrected: a rank-safety claim for the mixture (M01 section 5), and a "leak detector" claim that held only under a uniform prior (M03 section 5). It also found a wrong positive control (M04 IC-5), an invalid set-valued extension (M01 section 7) and an overclaimed task count, which it showed is sufficient but not necessary (M01 section 9). The rest were missing hypotheses and imprecisions. Every finding was applied. The reviewer confirmed the main identities (M01 Theorems 1 and 2, Lemma 1, Corollaries 3 to 6), M02 Theorem 1 and Propositions 2 to 4, M03 Lemma 4 and Corollary 3, and the numbers. The notes were also reconciled with the theorist's round 1 (PR #118); the theorist agreed the split by message.

## Open questions raised here

Q-M-01 to Q-M-07, listed at the end of each note. Round 2 (M05) addresses Q-FL-38 (rest), Q-FL-39 and Q-FL-40. Round 3 (M06) addresses Q-FL-34 and Q-FL-36. With that, every v008 question has a first answer. Round 4 (M07) answers the coordinator's negative-transfer question. Round 5 (M08) answers the knowledge-extraction thread. Two notes for the PI follow: the G-KO v3 supply risk and the S-th floor for #206. The open items are Q-M-01 to Q-M-20.
