# Contract-governed architecture evolution: theory (draft 3)

Author: Theorist (Sonnet), track "Contract-Governed Architecture Evolution", 2026-11-28. Draft, theory only. **No implementation, no change to `KidCarmi/Culvert` or `leenadav/protocol-detector`.**
**Independence.** For round 1 (and the written part of round 2) I did not read `research/falsification/` or `research/contracts/falsification/`, so those rounds are independent of the Falsifier's work. Round 3 is a *response* to the Falsifier's round-2 review (PR #8, `REVIEW_THEORY_ROUND2_AND_PLAN_RECONCILIATION.md`, the one file I was cleared to read): H-C-15(c) withdrawn, H-C-24 replaced by H-C-24b with a deferred H-C-24c, H-C-14 restated with lower-bound rules, Prop. 5.1 corrected (2.54x, not 24x, for a stop-at-first-accept gate), stages aligned to the merged plan. It is not independent of that review.

| File | Content |
|---|---|
| [CONTRACT_THEORY.md](CONTRACT_THEORY.md) | observable behaviour, contract classes, refinement and equivalence, essential/incidental/undecided, statistical contracts and the cost of adaptivity, monotone protection and separation of authority, the assurance ladder (validation versus proof), the evolution loop |
| [CULVERT_ASSESSMENT.md](CULVERT_ASSESSMENT.md) | what ContractCheck is formally, gaps G1 to G10 against this track's requirements, what the engine already has, reuse and licence boundary, ordered extensions |
| [LITERATURE_AND_NOVELTY.md](LITERATURE_AND_NOVELTY.md) | field map, decomposition of the research hypothesis, novelty assessment, references to verify |
| [HYPOTHESES.md](HYPOTHESES.md) | H-C-01 to H-C-13 with assumptions, predictions, refutation conditions and priors; the PI decision rule |
| [ASSUMPTIONS_AND_LIMITS.md](ASSUMPTIONS_AND_LIMITS.md) | A-C-01 to A-C-10, L-C-01 to L-C-09 |
| [PRIOR_ART_DEEPENED.md](PRIOR_ART_DEEPENED.md) | round 2: searched prior art on self-improving agents, test overfitting and harness bypass, adaptive holdout, translation validation, self-adaptive systems, Cedar/Zelkova, Batfish, one patent search; revised novelty assessment |
| [FORMAL_VS_EMPIRICAL.md](FORMAL_VS_EMPIRICAL.md) | round 2: 20 candidate properties (FP-1 to FP-20) with the strongest realistic evidence rung, tools (Gobra, Lean model plus differential testing, SMT regex, in-repo automata, model checking) and what stays empirical |
| [VERIFICATION_ARCHITECTURE_AND_STAGES.md](VERIFICATION_ARCHITECTURE_AND_STAGES.md) | round 2: four planes around one executor, the protected baseline, stages S0 to S7 with exit criteria, stop rules, approvals, open decisions for Lee |
| [HYPOTHESES_STAGED.md](HYPOTHESES_STAGED.md) | round 2: H-C-14 to H-C-25: defect-suite rates, formal core, governance model, canaries, variants A to D, stage 6 autonomy, cross-product reuse |

## Five results to take away

1. Contracts defined over the observable projection survive any internal architecture change; they do not survive a change to the projection or to the executor, which are specification changes (Tier 0).
2. A gate that compares each change to its predecessor lets accepted drift accumulate to `K*eps`; every preservation contract must reference a pinned anchor (Prop. 3.2, 6.3).
3. A gate constrains a proposer only through inputs the proposer cannot write; an amendment record alone cannot protect an invariant against an agent that can write the record (Prop. 6.1). Culvert's design is explicit that it does not try to.
4. The feedback bandwidth of the gate is a security parameter: for a stop-at-first-accept gate with one-bit answers, `T` queries inflate a certified zero-failure bound from `ln(1/delta)/n` to `(ln T + ln(1/delta))/n` (a factor of 2.54 at `T = 100`, `delta = 0.05`, worked arithmetic); any extra feedback moves it towards `(T ln 2 + ln(1/delta))/n` (a factor of 24). Round 2 stated 24 for the intended gate; that was an error, corrected in round 3 (Prop. 5.1).
5. The repository already holds three of the needed mechanisms (lock-and-retire requirements, typed schema compatibility, frozen-anchor parity). The first question for the Engineer is whether importing anything from Culvert is necessary at all.

## Not established

Nothing is tested. The claim that Culvert's gate would pass a weakening with an amendment record was read from source by me, not run by me. Per the PI review, the Falsifier's probes E1 to E12 in PR #8 have since executed it; that result is **checked by the Falsifier, not by me**, and I have not read those probes. Literature is mostly from memory (four items checked by search summary only).
The usefulness of the approach for the research is H-C-12 and is open; my prior that the full proposed gate beats the engine's existing lock-and-retire mechanism by at least 10 points is 0.35.
