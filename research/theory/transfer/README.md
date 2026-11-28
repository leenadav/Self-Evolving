# Transfer track: cross-protocol knowledge transfer and compositional learning

Author: Sonnet 1 (Theorist), Phase A, track X. Date: 2026-11-28. Status: draft for PI review. **No implementation.**

**Status (2026-11-28): the track is paused and concluded.** `PHASE_F_REVIEW.md` is the conclusion (an instrument limit, not a negative on transfer); the engineer closeout is `CLOSEOUT` in PR #7. Nothing is being built. The Phase A text below is kept as the record of the original design.

## Scope guard

This is a *separate* research track, requested by Lee on 2026-11-28. It does not change, extend or depend on the
approved POC (first-message templates landing as custom-signature JSON in `leenadav/protocol-detector`). Nothing
here modifies `protocol-detector`. I read `research/theory/` and `research/engineering/` (PR #3, PR #2 heads) and did
**not** read `research/falsification/`; the transfer falsifier is to work independently of this track.

## Files

| File | Contents |
|---|---|
| `TRANSFER_THEORY.md` | Primitives, knowledge base as MDL codebook / hierarchical prior, what transfers, sample-complexity predictions, accumulation curve, negative transfer, certification independence, limits |
| `TRANSFER_HYPOTHESES.md` | Registry and per-hypothesis cards H-X-01..H-X-11: assumptions, measurable predictions, priors, nulls, what falsifies |
| `TRANSFER_ASSUMPTIONS.md` | A-X-nn assumptions and L-X-nn limitations |
| `RESPONSE_TO_CHALLENGE.md` | Point-by-point reply to FX-11..22: concessions, narrowings, updated priors, LLM-use declaration |
| `../../experiments/transfer/` | Pre-registered Step 0 (structure share): method, script, result (0.222, prediction not met) |
| `DESIGN_FREEZE.md` | What is frozen, what awaits an external input, amendment log |
| `SOURCE_POOL_PROPOSAL.md` | Proposal (not built) for growing the source pool with real independent protocols |
| `TRANSFER_EXPERIMENT_DESIGN.md` (revision 2) | Scratch vs accumulated protocol under identical conditions: arms, leave-k-families-out curriculum, private synthetic target, metrics, statistics, leakage controls, hand-offs |

Relative links to `../MATHEMATICAL_FORMULATION.md` (and `A-nn`, `L-nn`, `H-T-nn`) refer to the Phase A theory of PR #3 and
resolve once it is merged; this branch is cut from `main`.

## Status legend

Same as PR #3: **[Established]** published/elementary result with conditions; **[Derived]** follows from
established results plus stated assumptions; **[Conjecture]**; **[Definition]**. Citations are from memory and **not
verified in this session**; prior-art verification belongs to the falsifier.

## Headline (the honest version)

1. Transfer is not free: by a no-free-lunch argument it can only help where target protocols share structure with the
   sources, and that is an empirical question about how real protocols are designed.
2. In description-length terms, *structure* transfer is bounded by the share of a protocol's model cost spent on
   structure rather than on content (specific constants, value sets). That share is modest (measured 0.22 on the engine fixtures, Step 0), so a large
   sample-complexity reduction from macro-primitives alone is **not** expected; larger effects, if any, come from
   ambiguity resolution at very small n, search guidance, and expressive primitives (TRANSFER_THEORY.md 3, 4).
3. Negative transfer is bounded to 1 bit *in code length* by a one-line construction, but not in generalization or
   synthesis time, and not under a poisoned knowledge base. Those are the tests that matter.
4. Transfer cannot raise the certified false-positive bound, because certification (PR #3 section 5) does not look at how
   a model was proposed. It can raise abstention.
5. Novelty is unestablished and is probably narrow (library learning exists in program synthesis; protocol
   reverse engineering exists separately). See H-X-11.
