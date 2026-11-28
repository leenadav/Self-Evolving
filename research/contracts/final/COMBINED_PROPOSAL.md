# Contract-governed architecture evolution: combined proposal for Lee

Author: Engineer (Sonnet 5.5), compiled for the PI. Date: 2026-11-28. Status: **proposal. Nothing is implemented beyond the isolated-clone re-creation (stage 0).**
Sources, all in this repository: theory `research/contracts/theory/` (Theorist), falsification `research/contracts/falsification/` (Falsifier), engineering `research/contracts/engineering/` (Engineer). Each owner's file governs its own subject; this page summarises and links, it does not restate criteria or hypotheses.

**Merge order.** Links below into `../falsification/`, `../theory/` and `../engineering/` resolve only after PR #8 (falsification), PR #10 (theory) and this PR are merged; merge #8 and #10 first.

**Custody label.** Every Tier 0 result under this proposal carries `custody: convention only`, and the word "independent" is not used for it, until Lee provides enforced custody (section 7).

## 1. What is proposed, in one paragraph

Let the protocol-detector engine change its own architecture, but accept a change only after an **anchored verifier**, which the proposing agents cannot write, has run Falsifier-authored black-box evidence against the built candidate and reported a verdict through a budgeted feedback channel. The verifier combines contract governance (tiers, a digest anchor, no in-tree amendment of protected criteria), exact and formal checks where feasible, statistical certification with per-query error spending, and integrity and isolation (process separation, hidden data in custody). Variants A to D are the first use case. Autonomous proposal comes last and only if the verifier is shown to work.

## 2. Findings that shaped it

| Finding | Evidence | Consequence |
|---|---|---|
| Culvert's ContractCheck lets a blank-reason amendment excuse a full weakening, ignores forbidden transitions and `validation`, passes emptied or non-running tests, and lets edits to the checker through as "recorded" | Falsifier probes E1 to E12, executed (`source-assessment.md`) | **No Culvert code is imported.** Four ideas are kept: trusted checker treats the candidate as data; reference not editable by the change; unknown fields fail closed; an `open` status for undecided behaviour |
| `go test -json` from candidate-controlled tests can be forged | Falsifier X1, executed | Protected tests are Falsifier-authored and run by a gate-owned harness against the candidate as a black box |
| The engine already has lock-and-retire, parity and a typed schema check, but all live in a repository agents can write | Engineer and Theorist readings | They are evidence sources, not a substitute; under convention-only custody the new gate is no stronger than them |
| Reusing a hidden set loses validity; the 24x leakage factor is a worst case, about 2.5x for a proposer who stops at the first acceptance | Theorist Prop. 5.1; Falsifier X2 and alpha simulation (about 40% false accept at 100 reuses without accounting) | Error spending is charged **per query**, accepted or rejected |
| Prior art exists for evaluator locking, held-out custody and verifier hardening | Falsifier spot checks (`REVIEW_THEORY_ROUND2_AND_PLAN_RECONCILIATION.md` section 5) | The novelty claim is narrow (section 8); none is assumed |

## 3. Architecture

Full text: [`VERIFICATION_ARCHITECTURE.md`](../engineering/VERIFICATION_ARCHITECTURE.md) (draft 3); theory view: `theory/VERIFICATION_ARCHITECTURE_AND_STAGES.md`.

- **Trusted core, outside every proposer write set:** the anchor (digests of the protected criteria file, runner, tools, frozen cases, dataset manifest), the Falsifier-authored protected tests, the runner and anchored tooling, the hidden-data store, the query ledger, the sandbox and the toolchain.
- **Tiers:** Tier 0 protected (changes only by a new custodian-issued anchor; in-tree records only annotate); Tier 1 amendable with a recorded reason and Falsifier concurrence; Tier 2 characterisation.
- **Evidence planes:** governance; formal (regex-language overlap, governance model, certifier cross-checks, no whole-engine proofs); empirical and statistical (black-box replay, hostile input, determinism, collisions, exact binomial bounds on hidden data); integrity (process separation, no network, build hygiene, feedback limits).
- **Black-box rule:** nothing in the candidate tree decides a Tier 0 result (not its tests, not its test output, not its scripts, not its exemption list).
- **Process separation:** the candidate runs with no hidden data mounted and talks over a pipe; the evaluator keeps the data.
- **Resources** are measured out-of-process at the gate (cgroup `memory.peak`, rusage CPU and maxrss, instruction counts if available) on public or synthetic inputs only (FC-28).
- **Feedback** to proposers: public invariant text and a dev gate with full detail; on hidden data only an overall result (per-invariant booleans cost bits and need the Falsifier's decision); no counts, margins or failing cases; default 100 queries per hidden set, then the set is retired.
- **Memorisation guard (FC-27):** a Falsifier-held hidden regression companion to A1, with public-case and hidden-case pass rates reported separately.

## 4. Reusable components

Imported code: none. In-repo evidence sources: frozen-answer parity (7,474 cases, 144 pinned deltas), the security-requirement statements, the schema/CLI compatibility check, the content gate, the fuzz smoke, the no-secrets scan, the research clone's Stage 0/1 harnesses. New: anchor and custody, executor, query ledger and certifier, planted-defect corpus. Detail: architecture section 2.

## 5. Hypotheses (Theorist's; not restated)

Current statements: `theory/HYPOTHESES.md` (H-C-01 to H-C-13) and `theory/HYPOTHESES_STAGED.md` (H-C-14 to H-C-25, round 3), with the Falsifier's ratings in `falsification/REVIEW_THEORY_ROUND2_AND_PLAN_RECONCILIATION.md` section 4. Status after review and round 3:

| Status | Hypotheses |
|---|---|
| Withdrawn | **H-C-15(c)** (could not fail) |
| Replaced | **H-C-24** (lines of code cannot be measured on a paper design) by **H-C-24b**, qualitative and checkable in review (the core takes only four inputs from a product adapter and names no product-specific identifier), and **H-C-24c**, the measurable form, deferred until a two-adapter spike that needs Lee's separate approval of implementation scope |
| Revised in round 3 | H-C-14 (lower-bound rules, sample sizes, new classes including safety, memorising and statistical regression), H-C-17, H-C-18 (scored against independent ground truth); read the round 3 text, not the round 2 summaries |
| Accepted with a stated weakness | H-C-16 (relative to the Falsifier's permission set), H-C-21 (about a 26% per-run bound at 0 in 10) |
| Exploratory only | H-C-25 |

Priors quoted to two digits have no stated basis and are not inputs to any decision rule here.

## 6. Acceptance criteria (Falsifier's; not restated)

Protected criteria: [`ACCEPTANCE_CRITERIA_v1_1.md`](../falsification/ACCEPTANCE_CRITERIA_v1_1.md), the consolidated version sent to Lee for signature; it supersedes `ACCEPTANCE_CRITERIA_v1.md` and `acceptance-criteria.md`. Verifier-effectiveness pre-registration: [`VERIFIER_EFFECTIVENESS_EVALUATION.md`](../falsification/VERIFIER_EFFECTIVENESS_EVALUATION.md). Baseline: [`baseline/ANCHOR_D0.md`](../falsification/baseline/ANCHOR_D0.md), [`baseline/UNKNOWN_CLASSIFICATION.md`](../falsification/baseline/UNKNOWN_CLASSIFICATION.md). Not effective until Lee signs; an agent cannot sign. What v1.1 already contains that this proposal relies on: A1 with the PRO-260 exemption unit, protected unknowns and the hidden companion A1h (FC-27); A8 in out-of-process measured quantities (FC-28); A15 as the verifier-effectiveness gate for S6; the memorising-candidate and statistical-regression classes and negative controls (FC-29, FC-30). Thresholds Lee is asked to accept or change are listed in its "Open items for the custodian".

## 7. Custody status

| Item | Status |
|---|---|
| Custody level | **Not chosen.** Options for Lee: (1) owner-enforced ruleset or CODEOWNERS; (2) separate Falsifier-side container with candidate transfer by value; (3) tamper evidence as a floor. Until then: `custody: convention only` |
| Durable private store (hidden data, anchor, ledger) | **Does not exist.** Blocks S5a and any hidden evaluation; workspaces are ephemeral |
| Signer of Tier 0 and of the anchor | Lee; delegation to an agent removes the protection |
| Shared project folder | World-readable and writable by every thread; must never hold hidden data, keys, ledger or unreleased criteria. `heldout_training/B-HUM/` is shared training data by design |
| Isolated clone | Re-created: `/home/user/research-clone-352b00c`, branch `research/variants`, no remote, `HEAD` `352b00cce317ec513494ce4ce0e93fc25643ba63`, tree `502424a0b4e27313b445a64e21384949d6c7f7eb`, clean. Ephemeral; the Falsifier computes its own tree hash |

## 8. Prior art and novelty

None assumed. Neighbouring published work covers agent-proposes/evaluator-accepts loops, regression verification, adaptive data analysis, reward-hacking of evaluators, evaluator locking and verifier hardening (Theorist `LITERATURE_AND_NOVELTY.md`, `PRIOR_ART_DEEPENED.md`; Falsifier spot checks, abstract level only). What may remain is the anchored, tiered authority applied to architecture-level change with preservation, statistical and resource contracts together on a real classifier, plus measured verifier-effectiveness numbers: a methodology and measurement contribution at best. A full prior-art search and full reads of the closest papers are still owed by the Falsifier before any novelty statement leaves the project.

## 9. Merged staged plan (Falsifier's, adopted by the PI)

| Stage | Content | Entry | Exit |
|---|---|---|---|
| S0 | Reviews; clone re-created | done | PI reads |
| S1 | Protected baseline: anchor `D_0` (made and hashed by the Falsifier from an independent checkout), frozen answers, `Pi_0`, essential/incidental classification of the 489 frozen `unknown` answers, hidden regression companion A1h, baseline measured by the Falsifier-side harness and reproduced by a second party, criteria and anchor signed. Engineer inputs are in `research/contracts/baseline/` (parity reproduction, distinct-payload counts, reason-code table) | custody level chosen or convention-only accepted | baseline reproduced; criteria and anchor signed |
| S2 | Minimum verifier: Tier 0 pinning, black-box executor, Tier 1 hard fixes with a planted reject case each, certifier and ledger on synthetic data, the gate's own tests mutation-tested | S1 | public regression set all detected; certifier cross-checks clean; no candidate-writable input |
| S3 | Verifier-effectiveness evaluation with negative controls and open red team; at most three repair rounds, each on a fresh draw; a Tier 0 bypass (U1, U2) open after round three means the gate is not fit for S6 | S2 | pre-registered targets met |
| S4 | Variants A and B judged on authoritative contracts; C and D measured only; regex analyser built before C and D | S3 | per-variant report, channels separate |
| S5a | Hidden data in custody, ledger live, A6 and A7, class S1; C and D can now be judged | private store; custody level 1 or 2 | A6, A7, A9 on a generation |
| S5 | Decision point for Lee: effective, and better than the engine's lock-and-retire by the stated margin? | S3, S4, S5a | written decision |
| S6, S7 | Autonomous proposal and iteration; reuse studies for WAF, proxy and load balancing (paper only) | S5 go | unchanged; not accepted yet |

Engineer's lane: S1 inputs, S2 build of the reduced scope, S4 variant implementation in the clone. Never merge code.

## 10. Reuse for WAF, proxy and load balancing

Product-independent if the verifier works: custody, anchor, tiers, sandboxed runner, ledger and feedback limiter, differential replay, resource measurement, the planted-defect structure. Product-specific: the observable projection, the protected invariants, datasets and adapters. Evidence is thin: the only Culvert Labs product read is the Culvert proxy (38 enforced and 13 open contracts at `0988e62`); no WAF or load-balancer component was found. Paper study only, after the S5 go decision.

## 11. Limits and what was not verified

No Culvert code run by the Engineer (the Falsifier ran it); engine performance numbers are from the earlier baseline and must be re-measured by the Falsifier-side harness; no real-traffic accuracy baseline exists (the frozen corpus is authored by the engine's authors, a regression screen only); black-box protection is blind to internal defects with no observable effect; a harness-aware candidate cannot be excluded; hidden-data volume is a binding resource (zero-failure certification at 1e-3, 95% needs 2,995 independent draws, about 5,300 under the default per-query spending).

## 12. Open decisions for Lee

1. Choose a custody level (1 or 2), or confirm that all reports keep `custody: convention only`.
2. Provide a durable private location for hidden data, the anchor and the ledger.
3. Sign `ACCEPTANCE_CRITERIA_v1_1.md` and `baseline/ANCHOR_D0.md`, or reject them; an agent cannot sign. Accept or change the thresholds it lists (A1c retention 99.5%, A8 ratios 1.10x and 1.25x, A7 margin 0.02).
4. Decide the U items of `baseline/UNKNOWN_CLASSIFICATION.md` (built on the Engineer's reason-code table, `baseline/UNKNOWN_SPLIT.md`).
5. Whether the paper study for other products (S7) is wanted before the S5 decision.

## 13. Approval boundaries preserved

`KidCarmi/Culvert` and `leenadav/protocol-detector` are not modified. Nothing is merged or deployed. Hidden data is not created before the private store exists. The 10% stop applies to variant A only, experimental and authoritative verdicts stay separate, synthesis stays gated, and the existing research gates and licences stand.
