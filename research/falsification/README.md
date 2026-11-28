# Falsification track (Sonnet 2)

Phase A independence: written without reading `research/theory/`. Phase B (this update) reads the theory track's hypotheses and challenges them; see `THEORY_CHALLENGE.md`.

Evidence labels used throughout:
- **[V]** verified in this session from a fetched source or the repository.
- **[B]** from the author's background knowledge, not re-verified this session. Treat as a lead to check, not a citation.
- **[U]** unknown; no evidence found or not read.

Files (29, in `research/falsification/`):

Phase A and B (analysis, no code run):
- `PRIOR_ART_ANALYSIS.md`, `FALSIFICATION_REPORT.md` (F-01 .. F-14), `COUNTEREXAMPLES.md`, `THREAT_MODEL.md`, `BENCHMARK_CRITIQUE.md`
- `INDEPENDENT_EVALUATION.md` (held-out plan; no specs committed)
- `THEORY_CHALLENGE.md` (C-01..C-14, Q-04 verified against the Go code)
- `LIMITATION_CLASSIFICATION.md`, `MVE_REVIEW.md`, `MVE_REVIEW_R4.md`

Variant reviews and sign-offs:
- `VARIANT_REVIEW.md`, `VARIANT_REVIEW_R2.md`
- `RELATIONS_SIGNOFF.md`, `RELATIONS_V2_SIGNOFF.md`
- `BAGENT_FREEZE.md`, `STAGE2_BASELINES.md`

Held-out commitments (hashes and category-level plans only):
- `HELDOUT_COMMITMENT.md`, `_2.md`, `_3.md`, `_4.md`, `_4B.md`, `_H2.md`, and `HELDOUT_DRAW_BHUM.md`

Evaluations that have been run (frozen builds, one look each; failures and gaps included):
- `VARIANT_RESULTS_H3.md` (v1), `VARIANT_RESULTS_H3_V2.md` (v2 re-run and the v1 ruling)
- `VARIANT_RESULTS_H4.md` (40 real-capture headings; `H4_PER_RULE_TABLE.md` is the per-rule table)
- `VARIANT_RESULTS_H2.md` (independent agent-authored descriptions on the H4 messages, reuse count 2)

Held-out specs, generators, label maps and data are deliberately not in this repository; only SHA-256 commitments are. Any H4 look after commitment 4B is non-blind (see `VARIANT_RESULTS_H4.md` section 6.7).
