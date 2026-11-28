# Self-Evolving: evidence-driven autonomous protocol discovery and architecture evolution (research index)

Programme objective (Lee, 2026-11-28): discover the best architecture for autonomous protocol learning, not only whether the current engine supports it. Culvert Labs context: the source engine is `leenadav/protocol-detector` (never modified; experiments run in an isolated clone pinned to `352b00c`).

Shared index. Each lane edits only its own rows; add rows, do not rewrite others'. Folders live on each lane's branch until its PR merges; the PR is named where known.

| Area | Folder (branch / PR) | Owner | Status |
|---|---|---|---|
| Theory (THEORY, MATHEMATICAL_FORMULATION, LITERATURE_REVIEW, ASSUMPTIONS, RESEARCH_HYPOTHESES, THEORETICAL_LIMITATIONS, RESPONSE_TO_CHALLENGE, MVE_PROPOSAL, LIMITATION_CLASSIFICATION, BOUNDED_MATCHING_THEORY, VARIANT_DESIGN_REVIEW(_R2), C_GATE_NULL_SPEC, VARIANT_SCORING_H3, POC_PHASE_F_REVIEW) | `theory/` (PR #3) | Sonnet 1 | Phase A and B delivered; variant reviews, C-gate spec (v1 frozen; v2 specified, not frozen), H3 scoring and POC Phase F review delivered |
| Falsification (THEORY_CHALLENGE, MVE_REVIEW, VARIANT_REVIEW(_R2), held-out commitments 1-4 (hashes only), VARIANT_RESULTS_H3, _H3_V2, _H4, STAGE2_BASELINES, BAGENT_FREEZE) | `falsification/` (PR #1) | Sonnet 2 | Independent evaluation of variants A, A-ANCH, B, C, D done on H3 and H4: G-V2 not met; G0 inconclusive |
| Engineering and experiments (Stage 0/1, variant design, expvariant builds, C-gate patches, dev oracles) | `engineering/`, `experiments/stage0/`, `results/` (PR #2) | Sonnet 3 | Stage 0 and 1 reported; variants B-D built; v2 build under H4 |
| Evaluation (held-out sets, protocols) | held-out data is kept outside the repositories; only hashes are committed in `falsification/HELDOUT_COMMITMENT*.md` | Sonnet 2 | custody: convention only (Q-16) |
| Transfer track (H-X / FX) | `theory/transfer/`, `falsification/transfer/` (PR #5 and the falsifier's branch), `experiments/transfer_harness/` (PR #7) | transfer theorist, falsifier, engineer | concluded as an instrument limit; harness paused; headroom-first rule adopted |
| Contracts track (H-C / FC) | `contracts/theory`, `contracts/falsification`, `contracts/engineering`, `contracts/baseline` (own branches) | contract lanes | in progress; shared foundation for architecture evolution |
| Baselines (agent-authored B-HUM, A2 library) | `baselines/agent_authored/` (own branch) | fresh independent agent | frozen; labelled "independently agent-authored, not human" |
| Fable lab (inbound/outbound hand-offs, translations) | `fable-lab/` (on `main`) | PI | hand-off v002 written |

Shared registers: `DECISION_LOG.md`, `HYPOTHESIS_REGISTRY.md`, `CLAIM_EVIDENCE_MATRIX.md`, `OPEN_QUESTIONS.md`.

Rules: the falsifier controls held-out data and works independently of theory outputs for it; theory has read `falsification/` since Phase B on the coordinator's permission. No held-out material, captures or secrets are committed. Source engine: `leenadav/protocol-detector` (read-only here).
