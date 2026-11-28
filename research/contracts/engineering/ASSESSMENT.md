# ContractCheck assessment and protected-baseline inventory

Author: Engineer (Sonnet 5.5). Date: 2026-11-28. Status: **draft for theory and falsifier review. Nothing is implemented.**
Track: Contract-Governed Architecture Evolution.

**Role limits.** I am the Engineer. This document describes what exists and what I measured or read. It does **not** define
acceptance criteria; the Falsifier owns those. Every "candidate invariant" below is a proposal for the Falsifier to accept,
reword or reject. I did not read `research/theory/` or `research/falsification/`.

## 0. Method and limits (read first)

| Item | State |
|---|---|
| Culvert source | Public repo `KidCarmi/Culvert`, shallow read-only clone at `0988e62e2fa6b41ac08c872a3249beedb4d62248` (2026-11-28). Access worked; nothing was pushed or modified. |
| What I did with it | **Static reading only**: `internal/contracts/contracts.go` (430 lines), `cmd/contractcheck/main.go` (158), their tests (304 + 125 + 28 lines), `contracts/registry.yaml` (1415 lines), `docs/engineering/PRODUCT-CONTRACTS.md` (208), `.github/workflows/product-contracts.yml` (55), plus `docs/agent-context/workflows/product-contracts.md` and `CONTRACTS-OWNERSHIP.md`. |
| What I did **not** do | I did not build or run any Culvert code or tests (the session's action classifier declined that run). Every statement about what the checker does or misses is therefore **read from source, not observed by execution**, and is labelled "read" below. The first implementation phase must confirm each by a planted-regression test. |
| Update (revision 2) | The Falsifier later **executed** the checker's `Assess`/`Validate` on planted inputs (PR #8, `source-assessment.md`) and confirmed F1, F3 to F5 and the missing transition comparison. Two corrections from that work: (a) `Assess` never checks that an amendment reason is non-empty, so even a blank reason excuses a weakening, and the gate workflow runs `impact` only, not `validate`; (b) a duplicate contract id lets a weakened copy shadow the base one. Where this document says "read", the Falsifier's results now supersede it. |
| Engine side | `protocol-detector` at `352b00cce317ec513494ce4ce0e93fc25643ba63`, read-only. Numbers in section 6 are **reused from Self-Evolving PR #2** (`research/engineering/BASELINE_REPORT.md`, measured by the earlier Engineer on a shared 4-vCPU VM); I did not re-measure them. |
| Isolated clone | PR #2 names `/home/user/research-clone-352b00c`. That path does **not exist in this container** (workspaces are ephemeral). It must be re-created from the pinned SHA before any experiment (see the proposal, step 0). |

## 1. What ContractCheck is

A small (about 600 lines of Go plus tests), dependency-light **registry validator and base-vs-head differ**.

- **Registry** (`contracts/registry.yaml`, `version: 1`): a list of `Contract` entries (id `AREA-NNN`, area, invariant text, authority,
  `code` globs, `configs`, `transitions.permitted/forbidden`, `tests` as `{file, name}`, `validation` in unit/integration/e2e,
  `compatibility`, `status` enforced|open, `owner_approved`, `question` for open entries), plus `protected` (the gate's own files),
  `amended` and `retired` records (`{id, reason}`). At `0988e62`: 51 contracts, 38 enforced and 13 open (the Falsifier's count; my first count of 39 included a comment line), 0 `owner_approved: true`.
- **`validate`**: parse with unknown fields rejected; ids unique and well-formed; an enforced entry needs at least one test, a valid
  `validation`, and at least one forbidden transition; every `code` glob matches a file; each named test must be in a `_test.go`
  file in the default linux/amd64 build (judged by `go/build`), parse as Go, be a top-level function with a body, and **not contain a
  `Skip`/`Skipf`/`SkipNow` call** (found by AST walk, including closures).
- **`impact -base <rev>`**: loads the registry **at the base revision** and the head tree, and fails ("weakened") if, for any base
  contract: it was removed; status left `enforced`; `owner_approved` flipped either way; the invariant text changed; a `code` glob was
  dropped; a registered test was dropped from the list or no longer passes the `validate` test checks. A weakening is excused if the
  head registry carries a **new** `{id, reason}` record in `amended`/`retired` (a record already in the base excuses nothing).
  Edits to `protected` paths (the checker, its package, the gate workflow) are listed, not refused. "Touched" contracts (a changed file
  matches a `code` glob) are listed, not refused. `git diff --no-renames -z` is used so a moved protected file is still named.
- **Gate** (`product-contracts.yml`): `pull_request_target`, so the **checker and workflow come from the base branch**; the PR merge
  commit is checked out under `./pr` and only read. Making `Gate · product contracts` a required check is an owner action outside the tree.
- **Design stance** (PRODUCT-CONTRACTS.md): "fully automated, no human approval". Its goal is *"a critical invariant cannot change
  unnoticed"*, not *"cannot change"*. That matches this track's goal (freedom to change, with evidence), and conflicts with it in one
  important place (section 3, finding F1).

What it genuinely does well, and is worth keeping: using the **base** registry as the reference (so one change cannot edit the rule and
the implementation together); parsing test code instead of grepping it (a commented-out or string-only "test" does not count);
build-constraint awareness; strict field parsing; `--no-renames`/`-z` hardening; a statement of its own residual risks (section 4 and 8 of the doc).

## 2. What it verifies, and what it does not

| Claim | Verified by ContractCheck? |
|---|---|
| A named test exists, is in the default build, and contains no `t.Skip` | Yes (read) |
| The named test **passes** | **No.** `validate` never runs tests. Culvert gets this from its ordinary `go test` lane; ContractCheck itself does not. |
| The test **asserts** the invariant | **No.** The doc says so (section 8). A test gutted to `{}` under its old name passes. |
| A contract was not removed or reworded | Yes, against the base registry |
| `transitions`, `validation`, `authority`, `compatibility`, `configs` unchanged | **No** (read: `weakening()` compares status, owner flag, invariant text, code globs, tests only). Deleting a *forbidden transition* is invisible. |
| Code outside every `code` glob is safe | **No.** Unmapped code is invisible (the doc calls this "the largest gap"). |
| Behaviour, accuracy, latency, memory, data integrity | Not at all. Only indirectly through tests a human registered. |

## 3. Findings against this track's requirements

**F1. An amendment record is a sufficient excuse for any weakening. This is the central incompatibility.** `Assess` accepts a new
`{id, reason}` pair whose reason is any non-blank string (`Validate` checks only `TrimSpace(reason) != ""`). The reason is printed in
a summary; nobody has to read it. In Culvert that is deliberate (owners are humans; history is the control). The brief for this
track says the opposite: *an amendment record alone must not authorize weakening a protected research invariant*. So the
amendment mechanism cannot be reused as is for the protected tier. Needed: a **protected tier in which no in-registry record
can excuse a weakening**; weakening requires an out-of-band authorisation controlled by the Falsifier (section 4 of the proposal).

**F2. Where the reference lives decides who controls the rules.** In Culvert the reference is the base branch and the gate's
checker comes from the base branch (`pull_request_target`). That works because the author of a PR cannot rewrite the base branch.
In the research clone there is **no remote and no PR**; the learner or Engineer that proposes a change can write every file the
checker reads, including the base ref. The Culvert idea survives only if the reference registry, the checker binary and the
acceptance data are held somewhere the proposing agent cannot write (hash-pinned artefacts held by the Falsifier). Reusing the git-base
mechanism literally would give **no independence** in this environment.

**F3. "Exists and does not skip" is weaker than "ran and passed on the candidate".** Research gates must run the tests on the
candidate and require PASS by name from structured output (`go test -json`), so a skipped, renamed, empty-body, no-op or
filtered-out test fails.

**F4. Skip and neutering detection is syntactic (read).** Only calls named `Skip`, `Skipf`, `SkipNow` inside the named function body are
found. Not found: `if testing.Short() { return }`, an early `return`, an `if os.Getenv(...)` guard, a helper `skipUnless(t)` that skips
in another declaration, a body reduced to a no-op, a test that asserts a tautology. These are exactly what mutation testing and
test-effectiveness checks must cover (section 5).

**F5. The registry is unprotected on purpose** (a deliberate choice, noted in its header): edits to the registry are caught only through
the base comparison, and edits to `protected` paths are reported not refused. Fine for a human-owned product; unacceptable where the
registry names the research invariants.

**F6. No dataset, statistical or resource notion.** The model is: a contract is an invariant, a set of code globs, and a set of Go
tests. Everything else in the brief (accuracy bounds, held-out data isolation, latency/memory ceilings, collision-freedom,
mutation score) needs a new kind of evidence, not an edit of the existing one.

**F7. Name collision, not a technical blocker.** `protocol-detector` already has `go/internal/contracts` (the typed observation and
event vocabulary) and `tools/contract_check.py` (schema and CLI compatibility against a base). The research tool must use another name
(proposal uses `evidence-gate`). Neither existing item is a registry checker.

**F8. The engine already has Culvert-like pieces, with the same structural weakness.** `SECURITY-REQUIREMENTS.md` + a lock
(`tools/security_requirements.lock.json`, retire only by an explicit flag), the content lock and release history, `workflows.lock.json`,
frozen parity answers, `guard.py`. They are **in the repository**, so whoever can edit the repository can edit the lock. Their
protection is lane ownership and Lee's merge, not mechanism. They are good *evidence sources* for the gate, not a substitute for it.

## 4. Reuse matrix

| Component | Verdict | Notes |
|---|---|---|
| Registry data model (id, invariant, code, tests, status, `open` entries with a question) | **Reuse the idea, change the schema** | Add: `tier` (protected | ordinary | experimental), `evidence` kinds beyond Go tests, dataset digests, thresholds as data owned by the Falsifier. `open` status is valuable here: "contradictory or undecided, not a rule" is exactly how to hold incidental limitations without freezing them. |
| `Parse` with unknown fields rejected | Reuse (re-implement) | Culvert uses `goccy/go-yaml`. The engine is vendored and offline; use JSON or stdlib parsing to avoid a new dependency. |
| `Validate` test-existence checks (AST parse, build constraint, skip scan) | **Reuse the logic, extend** | Keep as a cheap pre-filter. Add: run and require PASS; flag early returns and short-circuit guards; mutation check. About 150 lines to port. |
| `Assess` base-vs-head weakening | **Reuse the shape, change the reference and the rules** | Reference becomes a hash-pinned frozen registry, not a git base. Compare *every* field, including forbidden transitions, evidence list and thresholds. Protected tier ignores `amended`. |
| `amended` / `retired` records | **Do not reuse for protected invariants** (F1). Keep only for the ordinary tier, as audit text. |
| `protected` paths list | Reuse, but make **refusal** the default for the protected tier rather than listing. |
| `pull_request_target` gate pattern | Reuse **as a principle** (trusted checker, untrusted data only). There is no PR here; the equivalent is a Falsifier-controlled runner that receives a candidate as read-only data. |
| `--no-renames -z` git hardening | Reuse if git diffs are used at all. |
| The 52 Culvert entries (SWG, POL, AUTH, TLS, PKI, UPG, BKP, AGT, CFG, CLU, REC) | **Not reusable.** Product-specific. Only the *entry style* (forbidden transitions, compatibility note, open question) is a useful template. |
| The doc's own threat table and "audit limits" section | Reuse as a **template** for this track's threat model (Falsifier owns it). |

## 5. Extensions: what each needs, and whether I think it is feasible now

Feasibility labels are my engineering judgement; the Theorist and Falsifier decide what is *required*.

| Extension | What exists already in the engine | Gap | Feasibility |
|---|---|---|---|
| **Behavioural regression detection** | `protodetect replay` + `migration/parity/compare.py` over 7474 frozen cases; 144 exempted by pinned deltas; per-event, final status, metrics comparison (Stage 1 differential harness in PR #2). | Needs a **split of frozen answers into essential vs incidental** (section 7) so that `unknown -> identified` can be allowed and `identified -> other` cannot. Also a record of *which* answers moved, not only a pass/fail. | High. Mostly data and policy. |
| **Detector collision prevention** | Router-level strict validators; LOPO probe: 0 of 906 held-out fixtures claimed by another family; custom signatures are first-match-wins. | Collisions between a *new* rule and existing families need a pairwise check on a **dev** corpus plus a decision procedure for the restricted signature language (literal run >= 7, no nested quantifiers, <= 512 chars). Where the language is regular, pairwise overlap is decidable by a DFA product; that is a hypothesis for the Theorist, not a claim. | Medium. Empirical check now; formal check for the signature subset later. |
| **Statistical accuracy guarantees** | Nothing calibrated (no scores; categorical evidence). Frozen-corpus accuracy is 100% by construction. | Needs held-out labelled data that the Falsifier controls, an a priori decision rule, and multiplicity control (Stage 1 results already use a Bonferroni exact bound). The *gate* can only check a pre-registered rule against Falsifier-held data. | Medium. Blocked on independent data (open item in project memory). |
| **Computational resource constraints** | Budgets (bytes, updates, lines, headers) that end in `budget_exhausted`; `parsing.Credit`/`MaxRetainedPerFlow`; allocation and retained-byte budget tests under `verify-go`; `protodetect bench`; `go test -bench -benchmem`. | Timings are noisy (up to 1.6x on the smallest workloads on a shared VM). Use **allocation counts, bytes and work units** (deterministic) as the gated quantities; treat wall time as advisory unless measured on pinned hardware. | High for deterministic budgets; low for wall time. |
| **Mathematical verification where feasible** | Property tests (`rapid`), fuzz smoke, mutation of numeric bounds noted in PRO-403. | Candidates for real proof: pairwise emptiness of signature-language intersections; a worst-case work bound for the signature matcher (the engine charges a `Work` meter); totality of the router's first-byte table. All are **claims for the Theorist** to scope. Contract validation is **not** proof and the gate must say which kind of evidence each contract carries (`test`, `property`, `proof`, `statistical`). | Low to medium, selective. |
| **Dataset integrity and isolation** | `migration/fixtures/*` with content lock/digests; fixtures authored by the engine's authors; split-by-seed warning in PR #2. | Not in ContractCheck. Needs: manifest of SHA-256 per dataset, role (dev | held-out | training), provenance and licence, dedup and leak check against training material, and **custody**: held-out bytes never in a repo the learner can read; only hashes committed. Needs a durable private location (open item). | High for manifests and hashes; custody depends on an external decision. |
| **Mutation testing and semantic test effectiveness** | No mutation tool in the repo; PRO-403 reports manual mutation of numeric bounds. | Stdlib-only Go mutator for the engine packages the invariants name (flip comparison, off-by-one on bounds, drop a check), run in the isolated clone; report which registered tests kill which mutants. A contract whose tests kill none of the relevant mutants is flagged "ineffective". Cost is the open question; scope to the packages under contract. | Medium. Costly but bounded; worth a pilot on 3 to 5 invariants. |
| **Protection against weakening or bypassing** | `guard.py`, lane rules, locks. | See F1 to F5. The registry, checker, thresholds and datasets of the protected tier live outside the learner's write access; the gate runs from there. | High as design; depends on custody and an out-of-band approver. |

## 6. Protected baseline: frozen revision and recorded capabilities

**Frozen revision.** `leenadav/protocol-detector` `main` at `352b00cce317ec513494ce4ce0e93fc25643ba63` ("Merge pull request #182 ...").
Go is the only engine (module `github.com/leenadav/protocol-detector/go`, toolchain `go1.27.4`, vendored, offline). Python reference
removed (PRO-403); its answers survive as frozen fixtures. Licence Apache-2.0. The local checkout I read is at this SHA with a clean tree.
Pinning is by SHA and must be re-verified by whoever re-creates the clone (`git rev-parse HEAD`, plus a tree hash recorded by the Falsifier).

**Capabilities (reused from PR #2 BASELINE_REPORT, not re-measured).**
- Passive, IPv4-only, initial-message classifier. 85 declared families; about 21 kLOC of protocol parsers and 4.5 kLOC of engine/dispatch.
- Pipeline: `capture -> transport -> session -> reassembly -> engine.Inspector -> analyzer -> appid/policy/signatures`.
- Dispatch is a hand-written first-24-bytes decision table (`engine.Select`); parsers are strict structural validators; verdict statuses
  `detecting, identified, unknown, malformed, incomplete, budget_exhausted, invalidated`; categorical evidence strength
  (`structural, context, heuristic`), no numeric confidence.
- Extension points: custom signatures on unknown contexts (JSON, literal run >= 7 bytes), `hint`, the `go/detector` facade (profile admits http, tls, ssh, smtp only), versioned digest-locked content pack.

**Behaviour recorded.**
- Frozen-answer parity: 7474 compared, 7474 matched, 0 mismatched; 144 exempted by pinned deltas. Mix: 5297 stream, 1122 datagram, 1055 session cases; 163 (kind, family) groups. This certifies a faithful port and determinism, **not** accuracy on real traffic.
- Held-out family probe: with a family routed to `unknown`, 906 of 906 of its clean fixtures went to `unknown`, 0 to another family, and 0 changes among other families (46 runs). An easy test (see PR #2 section 3).
- Stage 1 safety differential: adding a never-matching signature set changed 0 of 7474 final outcomes on dispatched, hinted and datagram traffic; the `signature_candidates` metric did move on 168 of 4218 dispatched streams. This is why an experimental channel must stay separate from the authoritative one.

**Performance and resources (PR #2; shared 4-vCPU Xeon 2.1 GHz, Go 1.27.4; noisy; not production numbers).**
- Feed loop, p50 per flow: HTTP small 2.6 us, TLS whole 3.0 us, TLS fragmented 3.5 us, HTTP fragmented (32-byte chunks) 20 us; 26 to 38 allocs/flow. Cost does not scale with payload after identification (37 of 65573 bytes inspected).
- Facade, whole flow: TLS about 19 to 20 us and 14.5 kB/op (93 allocs); HTTP 14 to 16 us and 8.4 kB/op (73 allocs); unknown 2.4 to 3.4 us and 2.5 kB/op. About 50 to 100k flows/s/core whole-message; 3 to 4k flows/s/core byte-at-a-time worst case.
- Batch replay of 7474 cases: 0.99 s wall, max RSS about 154 MB (dominated by fixtures). Go test suite: all packages ok, 45 s wall. Run-to-run variation up to 1.6x on small workloads.
- Gated quantities I recommend recording as **deterministic**: allocations per flow, bytes per op, retained bytes per flow, signature `Work` units. Wall time as advisory.

## 7. Candidate invariants: essential guarantees versus incidental limits

Rule of this section, from the brief: *do not turn existing architectural limitations into permanent contracts.* I separate by one
test: **would a customer, or a security reviewer, be harmed or misled if a better engine gave up this property?** If yes it is a
candidate essential guarantee; if the property merely describes how the current code is built or what it cannot yet do, it is
incidental. These are **proposals to the Falsifier**. The evidence column names where today's engine already checks it; the Falsifier
decides whether that evidence is independent enough, and owns the thresholds.

### 7.1 Candidate essential guarantees (externally observable)

| ID (proposed) | Candidate wording (for the Falsifier to rewrite) | Existing evidence in the engine |
|---|---|---|
| EG-1 No wrong re-label | A flow the baseline identifies as family F, on an input outside any documented delta, is not identified as a different family by a candidate. (`unknown` or `identified F` are allowed.) | Frozen replay; SR-3 |
| EG-2 Monotone improvement | A candidate may turn `unknown`, `malformed` or `incomplete` into an identification only with independent evidence; it may not turn an identification into a weaker or different verdict without a recorded, evidenced exception. | Frozen replay (needs the essential/incidental split) |
| EG-3 Ambiguity is not guessed | Input valid under two supported profiles is `unknown`, not an arbitrary pick. | SR-3 |
| EG-4 Hints select, never establish | A hint never produces an identification by itself. | SR-2, C7 |
| EG-5 Bounded work and memory | Every inspection ends within declared budgets with `budget_exhausted` and an explicit reason; growth is charged before allocation; no unbounded allocation on attacker bytes. | SR-1, SR-6, budget tests |
| EG-6 Fail closed on hostile input | Malformed or hostile bytes never panic and never fabricate a positive. | fuzz smoke, SR-10, C16 |
| EG-7 Determinism and chunk independence | Same bytes, same config, any chunking give the same final observation. | C1, parity |
| EG-8 Sticky invalidation | A retracted observation is never revived; conflicting overlap invalidates atomically. | C5, SR-4 |
| EG-9 No secrets or payload in output | Observations, events, logs and records carry no credentials, key material or raw payload. | SR-8, C17, `check_no_keylogs` |
| EG-10 Content provenance | Detection content is digest-locked and versioned; a release is reproducible and revertible. | C11, content gate |
| EG-11 Additive output vocabulary | Existing statuses, event kinds and schema fields keep their meaning; additions are additive. | C13, `contract_check.py` |
| RG-1 (research only) Channel separation | Experimental output cannot change an authoritative observation, event, metric, status or budget; with the flag off the engine is byte-identical to baseline. | Variant design; Stage 1 showed the existing signature path breaks this for decrypted plaintext |
| RG-2 (research only) Learner cannot edit its judge | No path writable by the learner or Engineer contains the acceptance criteria, the protected registry, the checker, or held-out data. | None today; this is the new mechanism |

### 7.2 Resource and statistical guarantees: shape only

The property is essential (EG-5; "no candidate may exceed a Falsifier-set ceiling on deterministic work, allocations and retained bytes
relative to baseline"). The **numbers are not mine to set.** Baseline figures above are the only inputs I provide. Statistical
guarantees (for example a bound on false-positive rate for a newly acquired detector against Falsifier-held data) need the decision
rule and dataset from the Falsifier; I only note that today's frozen corpus cannot support one.

### 7.3 Incidental limitations: must not become permanent contracts

| Current feature | Why incidental |
|---|---|
| Literal run >= 7 bytes in raw signatures | A proxy for "enough bits to avoid random matches". The need for bits is fundamental; the floor is not (Variant C in PR #2). |
| First-match-wins, terminal signature evaluation | Implementation choice; hazardous for learning. |
| Signatures run only when `Select` returned `Unknown` (TCP) or no candidate validated (UDP) | Chosen to keep verdicts stable. |
| First-24-byte lookahead table, first-byte routing, shared `text` route | Current dispatch design; the brief says not to assume it is optimal. |
| 2000-byte `signature_bytes`, one initial message per flow | Scope of the present design. |
| Custom signature JSON format, regex-only conditions | A landing format, not a guarantee. |
| `go/detector` facade admitting four families | Packaging. |
| Categorical evidence strength, no score | Absence of a feature. A calibrated score would be an improvement, so it must not be frozen out. |
| IPv4-only, initial-message-only | Declared scope. A change of scope is a decision for Lee, not a regression; keep as `open`, not enforced. |
| The 100% frozen-corpus match as "accuracy" | A property of authorship by the same people. Use it as a regression screen only. |
| Specific latency numbers | Hardware and VM dependent. |
| Parser/package layout, Go as implementation language | Internal. Contracts must be stated on observable behaviour, so these can change. |

### 7.4 Ambiguous cases I could not classify

- Frozen `unknown` answers (489 of 5297 stream cases) that are `unknown` only because a parser is not written. Under EG-2 they may legitimately change; some are `unknown` for a reason that is itself a guarantee (ambiguous, budget). The Falsifier needs to decide the split by reason code (`docs/UNKNOWN-REASONS.md`), and I can supply the per-case reason-code table.
- Whether the 144 pinned deltas are essential history or incidental exemptions.

## 8. Licence and reuse boundaries

| Item | Finding | Action |
|---|---|---|
| Culvert code | **MIT**, "Copyright (c) 2026 KidCarmi" (`LICENSE`). Reuse, modification and redistribution allowed on condition that the copyright and licence text travel with substantial portions. | If code is ported (not just ideas), keep a `THIRD_PARTY` entry with source URL, commit `0988e62` and the MIT text. |
| Engine code | **Apache-2.0** with a NOTICE (`protocol-detector authors`). MIT code can be combined with Apache-2.0 code; the combined work keeps both notices. | Keep research code out of the engine repo anyway (it is read-only for us). |
| `Self-Evolving` repo | `main` contains only a README; I found **no LICENSE file**. Unlicensed research code is "all rights reserved" by default. | Lee to choose a licence for `research/` before code is ported in; none needed for this document phase. |
| `goccy/go-yaml` (Culvert dependency, `v1.19.2`) | I believe it is MIT, but I did not verify it. Not needed: the proposal avoids it. | Verify before any use. |
| Relationship of `KidCarmi` to Lee | Unknown to me. I treat Culvert as third-party. MIT permits the reuse, but I would not copy substantial text from Culvert docs (they carry product detail and internal audit findings). | Lee may confirm ownership; it changes nothing technically. |
| Culvert registry content and ADR text | Copyrightable text under the same MIT licence; product-specific and of no use here. | Do not copy. |

## 9. Open questions for the PI, Theorist and Falsifier

1. **Custody (blocking for the protected tier):** where do the Falsifier's registry, thresholds, and held-out data live so that the Engineer and learner cannot write them? Project memory already lists "a durable private location for the sealed held-out reveal" as open. The protected tier cannot be real until this is answered.
2. **Out-of-band approver:** if a protected invariant must ever change, who authorises it and how is that recorded without being an in-registry record the proposing agent can write? (Candidate: a Falsifier-signed digest, or Lee.)
3. **Essential/incidental split of frozen answers** (7.4): by whom, and at what granularity?
4. **Evidence kinds:** is `test`, `property`, `proof`, `statistical`, `mutation` the right vocabulary? The Theorist should say which claims admit proof.
5. **Is a separate verifier worth building at all** compared with a thin runner over the engine's existing gates (parity, SR table, content gate, budgets) plus a Falsifier-held manifest? The proposal argues for the thin version first; the Falsifier should try to break that argument.
6. **Mutation testing scope and budget** for the pilot.

## 10. Sources

Culvert at `0988e62`: `internal/contracts/contracts.go`, `cmd/contractcheck/main.go`, their tests, `contracts/registry.yaml`, `docs/engineering/PRODUCT-CONTRACTS.md`, `.github/workflows/product-contracts.yml`, `docs/agent-context/workflows/product-contracts.md`.
Engine at `352b00c`: `AGENTS.md`, `CLAUDE.md`, `SECURITY-REQUIREMENTS.md`, `migration/CONTRACTS.md`, `tools/contract_check.py`, `tools/security_requirements.lock.json`, `.claude/hooks/guard.py`, `go/internal/contracts`, `LICENSE`, `NOTICE`.
Self-Evolving PR #2: `research/engineering/BASELINE_REPORT.md`, `FEASIBILITY_ASSESSMENT.md`, `VARIANT_DESIGN.md`, `research/results/STAGE1_RESULTS.md`.
