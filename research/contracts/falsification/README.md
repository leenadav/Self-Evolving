# Contract-governed evolution: Falsifier workspace (index)

Role: Falsifier. Independent of `research/contracts/theory/` and `research/contracts/engineering/` for the first draft; from Phase B the Theorist's and Engineer's PRs (#10, #9) were read and reviewed (see the review files below). Custody label for everything here: `custody: convention only` until Lee chooses a level. Nothing here is a merge candidate on its own: v1.1 and `baseline/ANCHOR_D0.md` wait for Lee's signature, and the probe sources are research code.

## Current state in one paragraph

ContractCheck as built does not meet the brief (confirmed by execution on in-memory trees); a hardened, anchored, black-box verifier is accepted for S1 and S2 under six conditions; the merged stage plan (S0 to S7) is authoritative; the protected criteria are consolidated in `ACCEPTANCE_CRITERIA_v1_1.md` and are not effective until signed; a hidden regression companion and a first batch of the verifier-effectiveness corpus exist, committed by hash only, with several classes still blocked (see `SEALED_COMMITMENTS.md`).

## Files (read in this order)

| File | What it is | Status |
|---|---|---|
| `ACCEPTANCE_CRITERIA_v1_1.md` | **Current** protected acceptance criteria A1 to A15, for custodian signature | current, unsigned |
| `baseline/ANCHOR_D0.md` | Anchor D_0: revision, tree, digests, parity reproduction, PRO-260 exemption unit | current, unsigned |
| `baseline/UNKNOWN_CLASSIFICATION.md`, `baseline/unknown_classification.py` | Proposed essential/incidental split of the 489 frozen `unknown` answers; 58 cases marked for Lee | proposed |
| `SEALED_COMMITMENTS.md` | Merkle roots, counts, measured outcomes and shortfalls for the hidden companion and corpus; items are not in the repository | current |
| `VERIFIER_EFFECTIVENESS_EVALUATION.md` | Pre-registered evaluation of the verifier (classes, sample sizes, targets, burn rules) | current, with D5 and S1 added by `REVIEW_VERIFICATION_ARCHITECTURE_D2.md` and `SEALED_COMMITMENTS.md` |
| `BASELINE_DEFINITION.md` | How the protected behavioural baseline is defined and pinned | current |
| `CONTRACT_DESIGN_REVIEW.md` | Phase B review of the theory and the Engineer's gate; experiments X1 (forged `go test -json`), X2 (feedback leakage), X3 | current |
| `REVIEW_VERIFICATION_ARCHITECTURE_D2.md` | Check of the Engineer's draft 2 against my six conditions; FC-27 to FC-30 | current |
| `REVIEW_THEORY_ROUND2_AND_PLAN_RECONCILIATION.md` | Review of H-C-14 to H-C-25, merged stage plan, falsifiability ratings, prior-art spot checks | current; merged plan authoritative |
| `source-assessment.md` | Source-level read of Culvert ContractCheck at `0988e62` with 15 probe results (E1 to E12) | current |
| `custody.md` | Custody and amendment model | current (levels discussed in `CONTRACT_DESIGN_REVIEW.md` section 4) |
| `mutation-plan.md` | Bypass campaign and mutation plan | current plan; its governance-attack classes are not built yet |
| `alpha-budget-simulation.md` | Simulation of holdout reuse and error spending | current |
| `prior-art.md` | Prior-art list from memory | **provisional**; see the spot checks in the round-2 review |
| `README.md` | this index | current |
| `ACCEPTANCE_CRITERIA_v1.md` | Earlier criteria | **superseded by v1.1** |
| `acceptance-criteria.md` | Draft 1 criteria | **superseded by v1.1** |
| `experiments/alpha.py`, `experiments/zero_failure_check.py` | Simulation scripts (Python, standard library) | research code |
| `experiments/checker_probe.go.txt`, `experiments/forge_probe_x_test.go.txt` | Probe sources, stored as `.txt` so nothing builds them by accident; rename to `.go` in a scratch module to run (instructions in each header) | research code |

## Objection ids

FC-01 to FC-16 (`README` of draft 1, kept in `custody.md` and `source-assessment.md` context), FC-17 to FC-19 (`source-assessment.md`), FC-20 to FC-26 (`CONTRACT_DESIGN_REVIEW.md`), FC-27 to FC-30 (`REVIEW_VERIFICATION_ARCHITECTURE_D2.md`).

## What is not here

No hidden data, seeds, corpus items or mutated sources; no Culvert code; no changes to either original repository. The sealed material is in the Falsifier's container only and is lost if that container is reclaimed (see `SEALED_COMMITMENTS.md`).
