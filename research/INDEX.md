# Culvert Labs: Autonomous Protocol Discovery research index

Shared index. Each lane edits only its own rows; add rows, do not rewrite others'.

| Area | Folder | Owner | Status |
|---|---|---|---|
| Theory (THEORY, MATHEMATICAL_FORMULATION, LITERATURE_REVIEW, ASSUMPTIONS, RESEARCH_HYPOTHESES, THEORETICAL_LIMITATIONS) | `theory/` | Sonnet 1 (Theorist) | Phase A delivered; Phase B response and MVE proposal delivered |
| Falsification (FALSIFICATION_REPORT, PRIOR_ART_ANALYSIS, COUNTEREXAMPLES, THREAT_MODEL, BENCHMARK_CRITIQUE, INDEPENDENT_EVALUATION) | `falsification/` | Sonnet 2 (Falsifier) | not started here |
| Experiments (implementation, results) | `experiments/` | Sonnet 3 (Engineer) | not started |
| Evaluation (held-out sets, protocols) | `evaluation/` | Sonnet 2 | not started |

Shared registers: `DECISION_LOG.md`, `HYPOTHESIS_REGISTRY.md`, `CLAIM_EVIDENCE_MATRIX.md`, `OPEN_QUESTIONS.md`.

Rule: the falsifier works independently of the theory until it has finished its own prior-art search; the theory
lane does not read `falsification/`. Source engine under study: `leenadav/protocol-detector` (read-only here).
