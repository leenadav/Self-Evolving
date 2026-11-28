# ASSUMPTIONS AND LIMITS (Theorist, draft 1)

Status of an assumption: **given** (stated by a repository, the brief or a PI decision), **modelling** (my choice, open to challenge), **empirical** (must be measured).

## Assumptions `A-C-nn`

| ID | Assumption | Status | Used by | How it fails |
|---|---|---|---|---|
| A-C-01 | The detector is deterministic and its externally observable behaviour is exactly `Exec`: verdict, family, reason code, evidence strength and scope, plus declared work counters. | given for determinism (engine contract, to be confirmed by the Engineer as a tested property); modelling for the projection `pi` | H-C-01, H-C-11 | Hidden state, map-iteration order, time or environment dependence make `D` a relation, not a function; then equivalence is statistical and the contracts weaken. |
| A-C-02 | The proposer cannot write the TCB: the Tier 0 file, its hash pin, the harness, the held-out data, the checker and the workflow that runs it. | modelling (an access-control fact to be established, not assumed) | H-C-04, H-C-13(b), Prop. 6.1 | Branch protection, rulesets, secrets or runner configuration are owner-side settings the repository cannot show; if the proposer holds a token with write access to any of them the assumption is false. |
| A-C-03 | A preservation region `P` and an anchor `D_0` exist and are pinned before any experimental change. The frozen answers (tag `python-final`, `migration/fixtures/`) and `352b00c` are the anchor. | given (PI decision; the Engineer's baseline) | H-C-02, H-C-11 | The anchor contains incidental or mistaken answers; they are released only through an owner-approved `Delta` (CONTRACT_THEORY §3). |
| A-C-04 | **Isolation.** The proposer's information about the held-out set `H` comes only through the budgeted gate channel. Candidates are functions of training data and earlier answers. | modelling | Prop. 5.1, 5.2, H-C-03, H-C-09, H-C-10 | The proposer's model or tools carry prior knowledge of `H`'s source (public captures); `H` is derived from data the proposer used; the failing example is shown; logs leak. The union bound then does not apply. |
| A-C-05 | Essential contracts can be stated in a typed schema over `Exec` for most cases (the exceptions are named). | modelling, empirical | H-C-01, H-C-06 | Many essential properties are inherently prose or depend on internal structure. |
| A-C-06 | The owner is a principal outside the proposer, and an owner-signed anchor change is possible and recorded. | given (Lee decides pinned divergences; the engine already pins them) | H-C-04 | The owner delegates approval to an automated agent or approves in bulk; then Tier 0 is amendable by whoever the owner delegates to. |
| A-C-07 | Mutants of contract code are a meaningful proxy for real faults in it (the coupling effect), and the pinned mutant list is not itself written by the proposer. | modelling, empirical | H-C-05 | Real regressions are semantic, not syntactic, and survive the mutant list; the proposer can adapt code to keep kill sets while changing behaviour. |
| A-C-08 | Deterministic work counters are well defined for each architecture (instruction counts of the matcher, allocations, retained bytes) and track cost. | modelling, empirical | H-C-07 | A new architecture changes what is counted (a new engine without RE2 program counts); counters are then incomparable and the contract must be restated, which is a Tier 0 change. |
| A-C-09 | Dispatch is a function of a bounded prefix and the family routes are finite-state at the needed granularity. | modelling, empirical (read from docs; not proved) | H-C-08(b) | Parsers and probes branch on data deep in the message; only the statistical form of N remains. |
| A-C-10 | Public or loopback data used for the held-out set is independent of data the proposer saw, at the level of source, implementation, session and family (PI decision: strict separation, falsifier control). | given | H-C-10 | See A-C-04; near-duplicates across corpora. |

## Limits `L-C-nn` (what this theory cannot give)

| ID | Limit | Why | Consequence |
|---|---|---|---|
| L-C-01 | **Validation is not proof.** Rungs 0 to 4 show absence of violation on a region; rung 5 proves a model. | CONTRACT_THEORY §7 | Every contract states its rung; claims of "verified" are rung-qualified. |
| L-C-02 | **The specification may be wrong or incomplete.** A perfect gate protects exactly `Pi_0`. | Unmapped behaviour is invisible (Culvert's own "largest gap"). | Completeness of `Pi_0` is an owner judgement and an audit task, never a result. |
| L-C-03 | **Statistical contracts are claims about `Q` only.** Off-support behaviour is unconstrained. | §5 | Under shift a bound is void; rare-event contracts (`1e-9`) are inconclusive on feasible `n` and need exact bounds. |
| L-C-04 | **A candidate can behave differently under test than in production** ("test detection"). | no black-box harness can exclude it in general | Mitigations only: fresh data, identical harness path, no environment marker; the Falsifier probes it. |
| L-C-05 | **Knowledge leakage is not auditable.** Data flow can be controlled; what a proposing model already knows cannot. | A-C-04 | Held-out data should be generated after the proposer's cut-off where possible, or synthetic with private seeds. |
| L-C-06 | **Equivalence of architectures is not decidable in general**, and regression verification works for *closely related* versions. | Rice's theorem; Godlin and Strichman note undecidability | Architectural freedom is paid for in evidence rung: more change, less exactness. |
| L-C-07 | **Benefit is not a safety property.** It cannot be refuted in finite time and depends on the utility metric. | §2, Goodhart | A benefit claim needs data that did not select the candidate and stays "inconclusive" under low power. |
| L-C-08 | **The TCB is a trust assumption.** A compromised runner, token or repository setting defeats the gate and is invisible from inside the repository. | Prop. 6.1 | The owner's settings audit is part of the protected baseline (Culvert's "owner action" items). |
| L-C-09 | **Alert fatigue and maintenance.** A registry that is too large or too noisy is ignored; Culvert's own audit says about 36 entries is near the upper end for one owner. | operational | Protect few, essential, typed contracts. |
