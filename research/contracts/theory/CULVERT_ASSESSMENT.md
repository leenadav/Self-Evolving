# CULVERT CONTRACTCHECK: source-level assessment from the theory side (Theorist, draft 1)

Scope: what the mechanism *is*, formally, what it can and cannot guarantee, and which extensions the theory (CONTRACT_THEORY.md) asks for. This is the
Theorist's reading; the Engineer owns reuse feasibility and the Falsifier owns bypass testing. **Nothing was run.** Source read at
`KidCarmi/Culvert` `0988e62` (shallow clone, one commit, so no history analysis was possible): `internal/contracts/contracts.go` (430 lines), `cmd/contractcheck/main.go`
(158), `contracts/registry.yaml` (1415), `docs/engineering/PRODUCT-CONTRACTS.md` (208), `.github/workflows/product-contracts.yml` (55). `leenadav/protocol-detector` `main` was read for the
mechanisms it already has. Neither repository was modified.

## 1. What ContractCheck is, formally

A registry is a finite set of records `(id, area, invariant: text, status, code: globs, tests: (file, func)*, transitions, ...)` plus `amended` and `retired` lists. The checker computes two things:

- **Validate(head, tree):** structural soundness. IDs well formed and unique; unknown YAML fields rejected; every enforced contract has at least one test, a validation tier, and a forbidden
  transition; each named test file parses, is in the default build (`go/build` `MatchFile`, linux/amd64, cgo on), defines the named top-level function, and the function body
  contains no `Skip`, `Skipf` or `SkipNow` call; every code glob matches a file.
- **Assess(base, head, tree, changed):** for each contract in the **base** registry, `weakening(b, h)` lists differences: removed; status downgraded from enforced; owner approval removed *or newly added*; invariant text changed (compared after trimming); a code glob dropped; a test dropped
  from the list; a base-listed test fails `checkTest` at head. A weakening is reported as *Weakened* (gate fails) unless the same change **adds** an `amended` or `retired` record for that ID whose `(id, reason)` pair
  was not already in the base, in which case it is *Recorded* (gate passes, summary lists the reason). Edits to the `protected` globs are always *Recorded*.

In the order language of CONTRACT_THEORY.md §6: ContractCheck implements a **syntactic partial order on registry entries with equality as the only comparison** (any edit is "weaker or different"), a **stepwise reference**
(the merge base), and an **amendment escape** open to whoever can write the registry. It evaluates rung 0 of the assurance ladder (§7: names exist and do not skip). It does not run the
tests; the named tests run in the ordinary test lane (`TestRegistry_IsSoundAgainstThisTree`), and the required-check ruleset is, by the document's own words, an "owner action. Not configurable from the tree".

Design strengths worth keeping (these are theory-relevant, not just good practice):

1. **Base-as-reference.** Editing the registry together with the implementation cannot hide a weakening (`TestAssess_BaseRegistryIsTheReference`). The principle is right; §3 G3 says it needs an anchor.
2. **Trusted checker from the base branch** (`pull_request_target`; the PR tree is only read, never executed). This is a concrete TCB (Proposition 6.1): the gate's code and workflow come from an input the PR cannot write.
3. **Fail-closed parsing** (`DisallowUnknownField`): a typo cannot silently drop a requirement.
4. **Open status** (`open` entries with a `question`, never owner-approved): a first-class place for undecided behaviour. This is the U class of §4.
5. **AST-based skip detection**, not text search; build-constraint exclusion detected via the toolchain's own matcher.
6. **Retired IDs and records are history**, not deleted; a new weakening is not excused by an old record with the same reason string.

## 2. What the repositories already contain that bears on this track

| Mechanism | Where | Relevance |
|---|---|---|
| Registry + weakening gate | Culvert `contracts/`, `internal/contracts`, `cmd/contractcheck` | the subject of the assessment; MIT licence |
| Security requirements lock | protocol-detector `SECURITY-REQUIREMENTS.md`, `tools/check_security_requirements.py` (586 lines), `tools/security_requirements.lock.json` | id set pinned in a lock; a row is removed only with `--write-lock --retire SR-n`; retired ids never reused; `--run` requires each referenced Go test to *PASS* (a skip, expected failure or missing test fails); the note records that mutating each numeric bound named fails at least one test (PRO-403). Already stronger than Culvert at rung 1, and has a one-off mutation argument at rung 2 |
| Typed compatibility order | protocol-detector `tools/contract_check.py` (467 lines) | compares JSON schemas and the CLI between base and head with a **typed breaking/reported-only classification** (bound tightened, property removed, enum value removed, and so on). This is exactly the typed order of CONTRACT_THEORY.md §6 for the wire interface, and it already exists as stdlib Python 3.9 |
| Frozen-answer parity | `migration/fixtures/cases.json`, `golden/`; `make parity-go` | the preservation contract class P, over a finite region (7474 of 7474 at `352b00c`); the Python reference is a *frozen anchor* (tag `python-final`) |
| Workflow lock and policy tools | `tools/check_workflow_policy.py`, `tools/workflows.lock.json` | a lock-pinned governance file set: a second TCB design, with its own lane ownership |
| Guardrail hook | `.claude/hooks/guard.py` | blocks agent-side actions (force-push, tags, merges, secrets, settings, release changes); an *agent-side* enforcement, complementary to the repository-side gate |

**Finding C-1 (the engine already has most of the pieces).** For this track the interesting object is not Culvert's checker in isolation but the three existing mechanisms with different
strengths: Culvert's registry and amendment records (human-owner, stepwise), protocol-detector's lock-and-retire requirements (id-set anchored, stricter), and `contract_check.py`'s typed schema order. The theory's
proposal is to *unify them under one anchored, typed contract order* (CONTRACT_THEORY §6) rather than to import Culvert's checker wholesale. The Engineer should confirm whether importing any Culvert code is
needed at all; the lock-and-retire design in protocol-detector may already carry Tier 0 in practice.

## 3. Gaps relative to this track's requirements

Each item is derived from the source above and is stated as a property of the design, **not** as a demonstrated exploit; demonstration is the Falsifier's task. IDs `G-n` are for the Falsifier to cite.

| ID | Property | Requirement it fails | Evidence | Theory link |
|---|---|---|---|---|
| G1 | Any `amended` or `retired` record with a non-empty reason turns a weakening into a *Recorded* pass. `Validate` only checks the reason is non-blank. | "An amendment record alone must not authorise weakening a protected research invariant" | `contracts.go` `Assess` (Weakened vs Recorded switch); `Validate` reason check; doc §4 "No human sign-off, by design" | Prop. 6.1, Cor. 6.2; tiering |
| G2 | The reference is the merge base, so each change is compared to its predecessor. 24 amended/retired records sit on 51 contracts in the registry at `0988e62`; three IDs carry 9, 5 and 4 records. Cumulative erosion is visible only to a reader of the summaries. | cumulative non-regression against a fixed baseline | `Assess` uses `base` only; registry counts; `AGT-900` has nine amendments | Prop. 3.2, Prop. 6.3 (anchor) |
| G3 | When the base has no registry, `Assess` returns an empty result ("first introduction"). The bootstrap of a registry is unchecked. | a protected baseline that exists before any experimental change | `Assess` early return for `base == nil` | the anchor `D_0`/`Pi_0` must be created and pinned outside the proposer's write set |
| G4 | The weakening order is textual equality. A one-character edit to `invariant` fails; a *numeric loosening inside a prose invariant* is undetectable as such, and a *strengthening* also fails. No field is typed. | machine-checkable monotone order; no false alarms on strengthening | `weakening`: `TrimSpace(b.Invariant) != TrimSpace(h.Invariant)` | CONTRACT_THEORY §6 typed order; H-C-06 |
| G5 | Tests are judged by *existence and absence of a `Skip` call in the named function*. A test can be made vacuous by early `return`, by moving the assertion into a helper that is no longer called, or by calling a helper that skips (the AST check inspects the named function body only). The document lists "a test can be gutted while keeping its name" as a residual risk. | semantic test effectiveness | `callsSkip`, `checkTest` | §8 kill-set ratchet; H-C-05 |
| G6 | `Assess` never executes the tests; a contract test that fails is caught by a different lane, and requiring the lane is an owner setting. | evidence rung must be stated and enforced per contract | doc §4 first row; `Validate` checks existence only | §7 ladder; typed `rung` field |
| G7 | Statistical, resource and dataset contracts have no representation: a contract is "named tests that pass". There is no field for a distribution, a confidence level, a sample size, a counter, or a held-out status. | statistical accuracy, resource constraints and dataset integrity guarantees | `Contract` struct fields | §2 classes E, R; §5 |
| G8 | Code coverage by contract is a set of globs; behaviour in unmapped paths is invisible (the document's "largest gap"). `touches` matches with `path.Match`, which does not cross `/` for `*`; only the `dir/**` suffix form recurses. Moving behaviour to a path outside every glob leaves "Touched" empty. | detector collision prevention needs a map from every claim to every detector | `touches`; doc §4 and §7 | §2 class N; a collision contract needs a *registry of detectors*, not of paths |
| G9 | The `protected` list (checker, command, workflow) is only *reported* on edit, never refused. Once such a change merges, the new checker governs later changes. | verification must not be editable by the party it verifies | `governanceEdits`: "reported, not refused" | Prop. 6.1: the TCB must be outside the proposer's write set |
| G10 | `owner_approved` is a boolean in the same file the proposer can edit; flipping it to `true` is reported as a weakening, flipping it to `false` likewise, but nothing checks *who* set it. In the head registry 0 of 51 contracts are owner-approved. | independently controlled acceptance criteria | `weakening`; registry scan | Prop. 6.1: approval needs a capability the proposer lacks |

**What G1 to G10 do not show.** They do not show Culvert's gate is badly designed for Culvert's purpose. The document states the threat model: a human organisation that wants changes to be *explicit*, with no friction for ordinary
changes. Our requirement is different (an adversarial or merely over-optimising proposer, and a protected tier that must not move). The mismatch is in the threat model, not in the code quality.

## 4. Reuse and modification, as the theory sees it

| Component | Verdict | Why |
|---|---|---|
| `Parse` with `DisallowUnknownField`; AST test lookup and skip detection; `MatchFile` build-constraint check | reuse idea; reuse code only if the Engineer judges the dependency cost acceptable | Culvert uses `goccy/go-yaml`; protocol-detector vendors `x/crypto`, `x/sys` and `rapid` and runs offline (`GOPROXY=off`), so a new vendored dependency and its licence review are needed. A registry in JSON would need none (the repository's tools are standard-library Python 3.9, `tools/check_security_requirements.py` is the precedent) |
| Base-as-reference, trusted-base checker, `pull_request_target` shape | reuse the *design* | this is the TCB idea; adapt it so the anchor, not the base, is the reference |
| `Assess` weakening classifier | **modify** | add the typed order and the anchored reference; keep fail-closed textual comparison for fields that remain free text |
| Amendment records | **restrict** | Tier 1 only (§6); Tier 0 has no in-repo amendment path |
| `open` status | reuse unchanged | U class |
| Test-existence validation | **extend** | add a pass/fail execution result, a kill-set requirement and a stated rung per contract |
| Contract struct | **extend** | typed fields for classes E, R, N, G (distribution id, `alpha`, `delta`, `n`, counter name, bound, held-out status, rung) |
| Everything that names Culvert's product areas (SWG, POL, AUTH, TLS, PKI, UPG...) | do not reuse | product-specific content; the *registry* of the detector's contracts is new work |

**Licensing and reuse boundary [needs the Engineer's confirmation].** Culvert is MIT (copyright 2026 KidCarmi; `LICENSE` read). protocol-detector's `NOTICE` states Apache-2.0 for the whole repository. MIT is compatible with
inclusion in an Apache-2.0 work provided the MIT notice and copyright are retained for the copied portions. The two repositories sit under different GitHub accounts (`KidCarmi` and `leenadav`) and I found no statement of their ownership relationship; the engine's own documents say it is built for
embedding in Culvert and cite Culvert working plans. I therefore do not treat them as one legal party: the question is both a licence and a provenance one, and is for Lee. The research workspace `leenadav/Self-Evolving` has no `LICENSE` yet (the root README is a single heading). Any copied file needs a header naming its origin and licence. No code
was copied in this draft.

## 5. Extensions the theory asks for (ordered by value per unit of complexity)

1. **Anchor and tier.** A Tier 0 section of the registry, pinned by hash (the lock-and-retire pattern the engine already uses) in a file the proposer cannot write, with no amendment path. All preservation contracts reference the anchor. *Cheapest, closes G1, G2, G3, G9, G10.*
2. **Typed fields and a field-wise order** (`alpha`, `delta`, `n`, bound, region, rung, held-out id), with the weakening classifier reading numbers. *Closes G4; enables G7.* The schema comparison in `tools/contract_check.py` is the template.
3. **Executed evidence in the gate**: the gate records pass/fail of the named tests at the claimed rung and fails if a base-listed test is not *run and passing* in the same job (as `check_security_requirements.py --run` already does). *Closes G6.*
4. **Kill-set ratchet** over a pinned mutant list for contract code. *Addresses G5. Highest cost; do after 1 to 3.*
5. **Statistical contract evaluator**: certified bounds (exact binomial), error spending across generations, a query ledger for the held-out feedback channel (Prop. 5.1, 5.2). *Addresses G7; must live in the verifier's side.*
6. **Detector registry for collision contracts** (a map from detector to claimed region, not from contract to path globs). *Addresses G8; applies only when variants B to D put new detectors on routes where existing families also match.*

Items 1 to 3 are a modest change. Items 4 to 6 are research components and each has its own hypothesis (H-C-05, H-C-08, H-C-03, H-C-09).

## 6. What was not examined

- Culvert's tests (`contracts_test.go`, `main_test.go`) were not read in detail and not run. Claims about what the checker detects come from `contracts.go` and the design document.
- The gate workflow has, by its own statement, never run in Culvert (it exists only once merged). No evidence here that it behaves as written.
- The registry's 51 contracts' *content* (SWG, POL, AUTH, and so on) was not reviewed; it is product-specific and is not an input to this theory.
- No engine-side contract inventory exists yet. Which of the engine's behaviours are essential, incidental or undecided is the Engineer's baseline plus Lee's decision (CONTRACT_THEORY §4), not something this document settles.
