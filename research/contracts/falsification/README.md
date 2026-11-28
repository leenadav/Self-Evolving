# Contract-governed evolution: falsifier draft 1

Status: DRAFT, independent of `research/contracts/theory/` and `research/contracts/engineering/` (not read).
Role: Falsifier. No implementation is proposed or justified here.

## Evidence base and its limits

Read verbatim from KidCarmi/Culvert `main` (public raw fetch): `docs/engineering/PRODUCT-CONTRACTS.md` (full), `.github/workflows/product-contracts.yml` (full), the first ~40k of 126k characters of `contracts/registry.yaml`.

**NOT read: `cmd/contractcheck/` and `internal/contracts/` source.** Any claim below about checker internals comes from the design doc, not the code. Items marked `[needs source]` must be confirmed by reading the Go before they count. Culvert is outside this session's repo scope, so a source-level pass needs the repo to be added or the files supplied.
Licence of Culvert was not checked yet (open item FC-12).

## What the design doc itself concedes (quoted facts)

- Status is "proposal, not ratified"; every entry is `owner_approved: false`.
- The checker proves a test exists and does not skip; it "does not prove the test asserts the invariant".
- A required check is an owner action outside the tree; the workflow had not run.
- `amended` records carry only `id` and `reason`; the reason is not judged.
- `protected:` lists `internal/contracts/**`, `cmd/contractcheck/**` and the workflow, but not `contracts/registry.yaml` itself.

## Objections

Severity: S1 breaks the guarantee the brief requires, S2 weakens it, S3 hygiene.

| ID | Sev | Objection | Why it matters here | Required answer |
|---|---|---|---|---|
| FC-01 | S1 | Self-serve amendment: an `amended` record with any reason turns a "Weakened" fail into a pass. | Brief: an amendment record alone must not weaken a protected invariant. Ratified design permits exactly this. | Protected invariants cannot be amended by any in-tree record; change needs out-of-tree signed authorisation (see custody.md). |
| FC-02 | S1 | The registry is not in `protected:`. An agent can edit the registry and the tests in one PR. | The base registry is the reference, but protected-path edits are what are blocked, and the registry's own non-membership means the weakening path is the amendment path (FC-01). | Registry split: protected invariant file owned out of tree, hash-pinned. |
| FC-03 | S1 | Required check is configured outside the tree; the agent that owns the repo can be the admin. | Check can be removed or made non-required with no diff. | Custody outside the agents' credentials; drift monitor that compares live ruleset to a pinned hash. |
| FC-04 | S1 | Existence-not-assertion: a test can be gutted while keeping its name and file. | Goodhart: the metric (test exists, no skip) is satisfiable without protecting anything. | Mutation-score gate on protected tests, run by a party that does not author tests (mutation-plan.md). |
| FC-05 | S1 | `pull_request_target` plus a checker built from the base branch: the trust anchor is whoever controls base. In a self-evolving setting the engine's own branch is base for the next change. | Evolution compounds: a weakened gate merged once becomes the reference forever. | Anchor the checker and invariants to an immutable, externally held revision, not to the moving base. |
| FC-06 | S2 | Skip detection looks for `t.Skip` `[needs source]`. Equivalent evasions: early `return`, `if false`, build tags, `t.Parallel` misuse, `TestMain` that exits 0, test names renamed in a table, subtests that never run, assertions on constants. | Name-and-token matching is syntactic. | Execution-based check: the test must run, must fail under the mutants, and its coverage of the contract's code must be observed. |
| FC-07 | S2 | Name binding by `{file,name}`: replace the body of a test with another that has the same name; or move the real assertion to a helper that is now a no-op. | Same as FC-04 at helper depth. | Mutants applied to helpers and to code under contract, not only to test files. |
| FC-08 | S2 | Unmapped critical code is "invisible" (doc's own words). | An engine that proposes architecture changes can route behaviour through code no contract maps. | Contracts bind observable behaviour at the I/O boundary (black-box corpus), not code paths. |
| FC-09 | S2 | Contracts keyed to code globs and Go test names freeze the implementation. The brief forbids turning current limitations into permanent contracts. | A glob + test-name contract cannot survive a rewrite of dispatch/signature format; it blocks the evolution it is meant to enable, or gets amended away (FC-01). | Two layers: protected external guarantees (implementation-free) vs implementation notes that may change freely. Each guarantee carries a tag: ESSENTIAL / INCIDENTAL, with evidence. |
| FC-10 | S2 | Statistical guarantees are unrepresentable in a pass/fail registry of unit tests. | Accuracy claims need datasets, sample size, intervals, multiple-comparison control. A single run on a reused held-out set overfits (adaptive data analysis). | Gate on a pre-registered test with an alpha budget spent across evolution steps; fresh or rotated held-out data. |
| FC-11 | S2 | Resource constraints (CPU, memory, retained bytes, wall time) are noisy and environment dependent. | Fixed thresholds flake or get loosened. | Deterministic proxies (allocation counts, instruction counts, input-size scaling slope) plus a margin set by the custodian. |
| FC-12 | S3 | Licence and reuse boundary unchecked. | Brief requires review. | Read Culvert LICENSE before copying code; prefer reusing the idea and reimplementing. |
| FC-13 | S2 | Contract validation is not proof. Docs and reports may blur it. | Brief says do not confuse. | Every claim carries a label: CHECKED (tests), STATISTICAL (with interval), PROVED (machine-checked, stated scope). Default CHECKED. |
| FC-14 | S1 | Learning/engineering agents author the tests and the code in one loop; they see failures from the gate. | A gate whose feedback is queryable can be optimised against (Goodhart by search). | Rate-limited, coarse feedback from hidden criteria (pass/fail + at most a bit budget), no per-case output. |
| FC-15 | S2 | Concurrency cancel-in-progress and PR-number grouping: only the latest push is checked; intermediate states are never evaluated. | Weakening then restoring in different commits is invisible to history-blind checks; a final-diff-only check misses a transient bypass of a release. | Gate evaluates each commit that can become a release artefact, and the cumulative diff against the pinned anchor, not just the PR diff. |
| FC-16 | S2 | Thin-reason records are accepted "by design". The doc estimates ~36 entries as near the owner's honest limit. | Human attention does not scale to an engine that proposes many changes. | Protected core is small and stable (target: tens of properties); everything else is checked by automated evidence, not by owner reading. |

## Initial verdict on the hypotheses

1. **Reuse Culvert as-is: not justified.** Its threat model is a human or agent making honest-but-risky edits to a product. It does not assume an adversary optimising against the gate, which our setting does (FC-01..FC-05, FC-14).
2. **Reusable ideas:** base-registry-as-reference, no-execution of PR content, protected paths read from base, impact classification (touched / weakened / recorded). These are good and cheap.
3. **Need new components:** out-of-tree custody, behavioural black-box contracts, mutation gate, statistical gate with an alpha budget, resource proxies.

This is the falsifier's recommendation, not the PI's decision. It should be revisited after the source-level read (`[needs source]` items).

## Files

- `acceptance-criteria.md`: protected acceptance criteria (draft)
- `custody.md`: custody model and amendment rule
- `mutation-plan.md`: mutation-testing plan and bypass test campaign
- `prior-art.md`: novelty assessment (from memory, unverified)
