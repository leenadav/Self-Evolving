# Decision log

Append-only. Format: date, ID, decision, reason, who.

| Date | ID | Decision | Reason | By |
|---|---|---|---|---|
| 2026-11-28 | D-001 | Theory lane scopes the first experiment to cleartext first-message templates synthesized into the existing signature DSL (`unknown-req-*` contexts). | Smallest experiment where certified constraints and non-regression are checkable; keeps the engine's ordering property (SIGNATURES.md). | Sonnet 1 (proposal; PI to ratify) |
| 2026-11-28 | D-002 | Hypothesis priors and numeric thresholds are recorded in `theory/RESEARCH_HYPOTHESES.md` before any experiment. | Pre-registration; prevents post-hoc threshold choice. | Sonnet 1 |
| 2026-11-28 | D-003 | `research/` skeleton created by the theory lane because absent. Other lanes: merge, do not overwrite. | Brief asked for creation if absent. | Sonnet 1 |
| 2026-11-28 | D-004 | Phase B: theory concedes C-10, C-06, C-11, C-13, C-02, C-01, C-03, C-08, C-09 (partly C-05); H-T-12 dropped; H-T-10/06/11/02/01 restated as primed variants in theory/RESPONSE_TO_CHALLENGE.md. | Verified against Go at `352b00c`; evidence in the response. | Sonnet 1 |
| 2026-11-28 | D-005 | Proposed (not yet ratified): MVE Stage 0 (coverage of reachable ∩ expressible) and Stage 1 (safety differential) first, with gates G0/G1; Stage 2 synthesis only after. Thresholds pre-registered in theory/MVE_PROPOSAL.md. | The landing format is a gated slice of protocol space; measuring it is cheaper and more decisive than learning. | Sonnet 1 (PI to decide) |
| 2026-11-28 | D-006 | MVE revised (rev 2) after falsifier MVE_REVIEW: unknown-path negatives in independent units; spec-assigned strata (S_A/S_B); decisions by confidence limits, inconclusive kept; Lemma 3′ for non-monotone rules; human-rule and memorization baselines; Stage 2 stays blocked until accepted. | Review items T1-T10 verified or conceded in theory/MVE_PROPOSAL.md §0. | Sonnet 1 |
| 2026-11-28 | D-007 | MVE revision 3: adopt all seven round-3 fixes (N-A..N-F, parent unit); concede my sample-size figure (50 % power) and the 2⁻³⁴ floor. | MVE_REVIEW §8, recomputed (n=25/223; CP 1/30=14.86 %). | Sonnet 1 |
| 2026-11-28 | D-008 | Scope change (Lee): implementation limits I1-I10 treated as artificial; variants A-D in an isolated pinned clone; variant predictions V1-V18 pre-registered in MVE §10; G0 closes variant A only. | Lee, 2026-11-28. | Sonnet 1 (proposal); engineer records pinned SHA/tree hash before first run |
| 2026-11-28 | D-009 | After reviewing VARIANT_DESIGN.md (no variant run yet): V11 amended (P_max ≈ 320, not 64), V12 requires `decision_offset`, V19 added; design mismatches M1-M9 sent to the engineer; Stage 0 (G0 passes, 32.7 %, 20.3-47.1 %) and Stage 1 (restated (i) holds; inner-phase verdict change demonstrated) recorded. | VARIANT_DESIGN_REVIEW.md. | Sonnet 1 |
| 2026-11-28 | D-010 | Accept VARIANT_DESIGN rev 2 with conditions C1-C6; rebase V1/V3/V4/V5/V6 priors onto held-out coverage (A: 3.8-11.5 %); withdraw the 12.5 % false-identification reading (4/1822). Made before any variant ran. | VARIANT_DESIGN_REVIEW_R2.md; STAGE0_FOLLOWUP.md. | Sonnet 1 |
