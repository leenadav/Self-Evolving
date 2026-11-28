# Verification architecture for contract-governed evolution (Engineer, draft 3)

Author: Engineer (Sonnet 5.5). Date: 2026-11-28. Status: **design only. Nothing is implemented, and nothing is implemented until the Falsifier's review passes and the PI approves each stage.**
Direction: Lee, 2026-11-28 (continue all three tracks; contract-governed evolution as a potential shared foundation).

**Who owns what, so this document stays in its lane.**
- Acceptance criteria, hidden data, thresholds, the protected invariant list, the attack catalogue and the verdict on whether the verifier works: **Falsifier** (`research/contracts/falsification/`, criteria A1 to A12, objections FC-01 to FC-19). I reference them, I do not restate or set them.
- Hypotheses, priors, refutation conditions, the PI decision rule and the literature map: **Theorist** (`research/contracts/theory/`, H-C-01 to H-C-13, Propositions 3.2, 5.1, 5.2, 6.1, 6.3). I reference them, I do not write new ones.
- This document: components, mechanism, interfaces, custody wiring, staging. Where I propose a limit or number I say so and mark it "for the Falsifier".
- Companions: `ASSESSMENT.md` (Culvert reading, baseline, candidate invariants), `INTEGRATION_PROPOSAL.md` (revision 2: the minimal anchored gate and the feedback limits). This document generalises the second into a full architecture and is consistent with it.

**Custody label (applies to everything below).** Until Lee provides enforced custody (an owner-enforced ruleset, or a separate container, see section 4), **every Tier 0 result produced under this design carries the label `custody: convention only`, and the word "independent" is not used for it** (Falsifier, ACCEPTANCE_CRITERIA_v1_1 rule 4). Under that label the anchored gate is, at best, no stronger than the engine's own lock-and-retire (the Theorist's G2), because both live in a repository that agents can write (CONTRACT_DESIGN_REVIEW section 4).

**Draft 3 changes (after the Falsifier's review of draft 2, `REVIEW_VERIFICATION_ARCHITECTURE_D2.md` and `REVIEW_THEORY_ROUND2_AND_PLAN_RECONCILIATION.md`, and the PI's decisions).** (1) The Falsifier's merged stage plan S0 to S7 replaces section 8: the certifier is built early on synthetic data, the regex analyser comes before variants C and D, C and D are measured but not accepted until hidden data exists, and repairs are limited to three rounds on fresh draws. (2) **FC-27**: a Falsifier-held hidden regression companion to A1 and a memorising-candidate defect class D5, because black-box checks on public anchor cases can be passed by a lookup table. (3) **FC-28**: resources are measured out-of-process at the gate (cgroup and rusage counters), not by in-process allocation counting, which conflicted with process separation. (4) **FC-29**: variant A is paired with a negative-control variant (A plus one planted defect per class, which must be rejected), so A passing is not read as evidence of effectiveness. (5) **FC-30**: a sealed statistical-regression class S1 is scheduled for stage 5.

**Draft 2 changes.** Draft 1 was reviewed by the Falsifier (`CONTRACT_DESIGN_REVIEW.md`, `ACCEPTANCE_CRITERIA_v1_1.md`, `BASELINE_DEFINITION.md`, `VERIFIER_EFFECTIVENESS_EVALUATION.md`, PR #8). The review rejected the gate as first proposed and accepted a reduced, hardened scope on six conditions; section 0 lists them and where each is met. Criteria ids now follow `ACCEPTANCE_CRITERIA_v1_1` (A1 to A14); draft 1 used the older numbering.

Evidence labels used here: **[run]** executed by someone in this track and reported in a committed file; **[read]** read from source or documents, not executed; **[design]** a proposal with no evidence yet. I have not run any Culvert code (the session declined it); the Falsifier did, see section 2.1.

## 0. The Falsifier's six conditions, and how this design meets them

The review (section 7 there) allows implementation to start only for a reduced scope: a JSON registry with tier and typed fields (C1), reference-by-digest assessment comparing every field (C3), a report (C8) and a hardened evidence executor (C4). It defers resource adapters, the held-out adapter, mutation as a per-candidate gate and the statistical evaluator. Draft 2 adopts that scope.

| # | Condition | How this design meets it | Where |
|---|---|---|---|
| 1 | **Custody level** chosen, or every report says `custody: convention only` | Label adopted as above. Levels offered: 1 owner ruleset, 2 separate container with candidate transfer by value, 3 tamper evidence as a floor. Lee chooses | section 4 |
| 2 | **Evidence execution.** Protected tests are Falsifier-authored and run by a gate-owned harness against the candidate as a black box. Candidate-authored tests are informational. Never trust `go test -json` from the candidate (X1: a `TestMain` can forge PASS events, FC-20) | The earlier "require PASS by name from `go test -json`" idea is **withdrawn**. The candidate is built to a binary or a narrow library interface; the gate-owned harness feeds it inputs and compares outputs itself | 3.3 |
| 3 | **Anchored tooling.** No gate tooling, comparator or exemption list is read from the candidate tree (FC-21) | Comparator, the 144-delta exemption list, runners and the benchmark driver are copied from the anchor revision, hashed, and verified before each run; the candidate's copies are ignored | 3.1, 3.4 |
| 4 | **Process separation.** Candidate and hidden data never share a filesystem; no network (FC-22) | Two processes: the candidate runs with no data mounted and talks over a pipe; the evaluator holds data and sees only I/O. Candidate output other than structured verdicts is discarded | 3.4 |
| 5 | **Hard fixes from the probes:** compare every contract field; the registered thing must be a `func TestX(t *testing.T)` outside `testdata/`; reject empty or whitespace reasons; reject duplicate ids; run `Validate` inside the gate (FC-17, FC-18, E6, E7a, E11) | Apply to every registry-like input the gate parses (`protected.json` and any Tier 1 registry): unknown fields, duplicate ids and blank statements or reasons are parse errors; Tier 1 test references are checked for signature and path; validation and assessment are one step. Tier 0 is compared by digest, so field-wise comparison matters only for Tier 1 | 3.1, 5 |
| 6 | **Held-out decision.** Answer the `heldout_training` folder question; create no hidden data before a durable private store exists | Answered by the PI: `heldout_training/B-HUM/` is shared training data for the baseline author; no held-out evaluation data is there. Recorded rule: the shared folder is world-readable to every thread and must never hold hidden data. Hidden data still waits for the private store | 4 |

Also adopted from the review: **FC-23** resource counters are measured by the gate, never self-reported (3.3); **FC-25** the candidate build is hygiene-checked (reject `replace` directives, new vendored modules and cgo unless on a custodian allowlist; build in a throwaway sandbox) (3.4); **FC-26** the trusted code stays small, and the gate's own tests are mutation-tested before the gate is trusted (stage 2); the **error budget is charged per query**, accepted or rejected (3.4).

## 1. Requirements trace

| Lee's item | Where it is met |
|---|---|
| 1. Independent source-level assessment of ContractCheck, reusable components | `ASSESSMENT.md`; Falsifier's `source-assessment.md` [run]; inventory in section 2 |
| 2. A verification engine combining governance, formal, empirical/statistical, and integrity/isolation | Section 3 (four planes) and section 4 (custody) |
| 3. Protected behavioural baseline; engineers and learners cannot change criteria, hidden data or verifier logic | Section 4, and stage 1 of section 8 |
| 4. Variants A, B, C, D as the first use case | Section 7 |
| 5. Independent evaluation: rejects defective candidates, detects weakened tests, blocks unauthorised changes to protected contracts | Section 6 (the Falsifier runs it; I supply structure only) |
| 6. After demonstrated effectiveness, autonomous proposal and improvement | Section 8, stage 7, as design preconditions only |
| Reuse for WAF, proxy, load balancing | Section 9 |
| Prior art, no assumed novelty | Section 10 (pointer to the Theorist's map; no new claim) |
| Preserve gates, licence, isolation, approval boundaries; do not expand scope early | Section 11 and the stage entry conditions |

## 2. Reusable-component inventory

### 2.1 From Culvert ContractCheck (MIT, `0988e62`)

Decision, repeated from `INTEGRATION_PROPOSAL.md` section 1: **import no code.** The Falsifier's executed probes [run] confirm the gaps I read: an `amended` record with a blank reason excuses a total weakening (E1); forbidden transitions and `validation` are not compared (E2, E3); an emptied or early-returning test passes (E4, E8); a helper or aliased `Skip` evades the scan (E5); a non-runnable "test" passes (E6, E7a); edits to the checker, workflow or `protected` list are only recorded (E10, E12); a duplicate id shadows the base one (E11); and a merged edit to the checker lowers every later gate (FC-19).

| Culvert piece | Reuse as | Why |
|---|---|---|
| Trusted checker reads the candidate as data and never executes it | **Principle** (keep) | The structure of the anchored gate |
| Reference not editable by the change under review | **Principle** (strengthened to an out-of-tree anchor) | Base branch is not independent in a clone with no remote or PR (F2) |
| Unknown fields rejected | **Principle** | Applies to `protected.json` parsing |
| `open` status, "recorded but not a rule" | **Concept** (keep) | Holds incidental or undecided behaviour without freezing it |
| Retired ids and records kept as history | **Concept** | Anchor history (old anchors are never deleted) |
| `--no-renames -z` diff hardening | Idea only | Useful only if a git diff is ever used as input |
| AST skip detection | **Not used** | Syntactic and evadable (E5, E6); replaced by execution and mutation |
| `Assess` weakening classifier, amendment records for Tier 0 | **Not used** | E1 to E3, E10 to E12 |
| `goccy/go-yaml`, the 52 product contracts, the ADR text | **Not used** | Dependency and product content |

### 2.2 Already in `protocol-detector@352b00c` (read-only; evidence producers for the verifier)

| Asset | Path | Role in the verifier | Caveat |
|---|---|---|---|
| Frozen-answer parity | `migration/fixtures/cases.json`, `golden/`, `migration/parity/compare.py`, `deltas.json`, `protodetect replay` | Behavioural regression (EG-1, EG-2, EG-7). 7474 compared, 7474 matched, 144 pinned deltas [run, PR #2] | Authored by the engine's authors; a regression screen, not accuracy. Needs the Falsifier's essential/incidental split |
| Security requirements with lock and retire | `SECURITY-REQUIREMENTS.md`, `tools/check_security_requirements.py --run`, `tools/security_requirements.lock.json` | The Theorist's baseline G2; a source of *requirement statements* for the Falsifier to re-express as black-box tests | In-repo lock; its Go tests live in the candidate tree and its PASS results can be forged (X1), so **not** used as evidence |
| Typed schema and CLI compatibility | `tools/contract_check.py` | Typed breaking/reported-only order for the output interface (EG-11) | Compares to a git base, not an anchor |
| Content governance | `tools/content_gate.py`, `check_content.py`, `go/internal/content` | Provenance and digest-locked release (EG-10) | In-repo |
| Allocation, retained-byte and budget tests | `go/` budget tests, `tools/go_bench.py`, `protodetect bench`, `go test -bench -benchmem` | Reference baseline for resource ratios (EG-5, A8) | Wall time noisy up to 1.6x [run, PR #2]; use counts. The gate re-measures baseline and candidate **itself on the same host**; PR #2 figures are inputs, not the baseline (BASELINE_DEFINITION 4) |
| Fuzz smoke | `tools/go_fuzz_smoke.py`, Go fuzz targets | Hostile input (EG-6) | Smoke, not a campaign |
| No-secrets scan | `tools/check_no_keylogs.py`, SR-8 tests | EG-9 | |
| Corpus evaluation harness | `tools/evaluate_corpus.py` | Runs a labelled corpus; "built and unused" (no independent corpus exists) [read] | Blocked on independent data |
| Guardrail hook | `.claude/hooks/guard.py`, `verify-*` skills | Agent-side limits on pushes, merges, secrets; a complement to the verifier | Instructions and hooks, not a TCB for the research gate |
| Signature `Work` meter, `parsing.Credit`, `MaxRetainedPerFlow` | `go/internal/signatures`, `go/internal/parsing` | Bounded work and memory for any added detector | **Self-reported by the candidate: advisory only** (FC-23). A rewritten architecture can under-charge |
| `rapid` property testing (vendored) | `go/vendor/pgregory.net/rapid` | Property evidence (rung 2) without a new dependency | |

### 2.3 Already produced in this research workspace

| Asset | Source | Use |
|---|---|---|
| Stage 0 reachability, Stage 1 safety differential, leave-one-protocol-out probe, harness files | PR #2 `research/experiments/`, `research/engineering/feasibility/` | Template for the `parity`, `differential` adapters and for the variant tap; dev data only |
| Variant rules (two output channels, flag off must be byte-identical, collisions, abstention reasons) | PR #2 `VARIANT_DESIGN.md` | Defines RG-1 and what the gate checks per variant |
| `checker_probe.go`, attack table E1 to E12 | PR #8 | Seed of the bypass suite; the same attacks re-aimed at the new gate |
| `alpha.py`, alpha-budget simulation | PR #8 | Seed for the feedback and error-spending experiment |
| Custody model, criteria A1 to A12, mutation plan | PR #8 | Specification of what the verifier enforces |
| Formal frame: order, anchor, TCB, ladder, Props 5.1 to 6.3 | PR #10 | Specification of the verifier's guarantees |

### 2.4 External tools (not verified; check licence, maintenance and offline build before any use)

Go mutation tools named by the Falsifier (`go-mutesting`, `gremlins`) [from memory]; an in-house stdlib mutator is the fallback. Lean, Coq or SMT solvers are **not** proposed (section 3.2).

### 2.5 What is genuinely new

(a) The anchor and custody mechanism with an out-of-tree amendment path; (b) the query ledger and feedback limiter; (c) the executor that runs anchored evidence on an untrusted candidate in a sandbox; (d) the planted-defect catalogue and its measurement harness; (e) a mutation or kill-set check on tests that guard Tier 0 code. Everything else is wiring of existing pieces.

## 3. Architecture: four planes over one trusted core

```
                           CUSTODIAN-HELD (outside every proposer write set)
        +--------------------------------------------------------------------------+
        | anchor.json  --digests-->  protected.json | runner | evidence tools |    |
        |                            frozen cases   | dataset manifest | mutants    |
        | hidden data (never in a repo)   query ledger   full reports   ed25519 key |
        +------------------------------+-------------------------------------------+
                                       |  read by the runner only
 PROPOSER SIDE                         v
 +------------------+     candidate  +--------------------------------------------+
 | learner / engineer| ------------> | SANDBOX (no network, read-only source,     |
 | agents            |   (tree)      | fresh state per run, limits)               |
 | public: invariant |               |  build with pinned toolchain               |
 | text, dev data,   |               |  P1 governance checks                      |
 | dev gate          | <------------ |  P2 formal / exhaustive checks             |
 +------------------+   limited      |  P3 empirical + statistical evidence       |
                        result       |  P4 integrity checks (digests, leakage)    |
                        (section 5)  +--------------------------------------------+
                                       full report -> custodian / Falsifier only
```

### 3.1 Plane P1: contract governance

- **Tiers** (Theorist section 6): Tier 0 protected (criteria, hidden data, the projection `Exec`, the anchor, typed bounds); Tier 1 amendable by recorded, reasoned change (Culvert's mechanism, kept for ordinary guarantees and for audit); Tier 2 characterisation with expiry.
- **Anchor.** `anchor.json` lists SHA-256 digests of `protected.json`, the runner, the evidence tools, the frozen cases and the dataset manifest, with an identifier. It lives with the custodian. A candidate is always judged against the anchor, never against its predecessor (Prop. 3.2, Prop. 6.3, FC-15).
- **Amendment of Tier 0 = a new anchor** issued by the custodian (optionally an ed25519 signature over old and new digests, evidence digest and expiry, as in the Falsifier's custody model). The old anchor stays. In-tree records only annotate.
- **Contracts on observable behaviour.** `protected.json` entries are implementation-free (no package, glob or parser name). Each has: id, statement, class, tier, evidence kind and label (CHECKED, STATISTICAL, PROVED), producer id, data reference, and a bound reference whose value is held by the custodian. Incidental and undecided behaviours are listed as `open` and never enforced (assessment 7.3, 7.4). **The content of `protected.json` is the Falsifier's, not mine.**
- **Tier 1 ordinary contracts** may later use the typed field-wise order (Theorist extension 2, H-C-06). Not needed for Tier 0.

### 3.2 Plane P2: mathematical and formal verification where feasible

Principle (Theorist rung ladder, FC-13): a test is not a proof, and the verifier never labels one as such. I list only what looks feasible to me; the Theorist decides which are worth stating.

| Candidate | Why it may be feasible | Why it is bounded | Status |
|---|---|---|---|
| Exhaustive check of the first-byte dispatch table (256 entries) for totality, determinism and agreement with the frozen answers | Finite, small | Only the first byte; the 24-byte lookahead is not enumerable | [design] |
| Pairwise overlap of custom signatures in the restricted language (literal run >= 7, no nested quantifiers, <= 512 chars) by automaton product emptiness, for collision prevention | The subset is regular and bounded | Proves non-overlap of signature languages, not absence of collision with parser-validated families | [design], H-C-08 |
| Worst-case work bound of the signature matcher from its own meter and structure | The matcher has an explicit `Work` meter | Bound on the matcher, not on whole-engine latency | [design] |
| Monotonicity of the typed contract order and of anchor drift (Props 3.2, 6.3, 5.2) | Pure arithmetic | Proves properties of the gate, not of the engine | [design] |
| Equivalence of two engine versions modulo a stated deviation set on a finite region ("regression verification", Godlin and Strichman) | Differential replay over the anchored region is a bounded check | Equivalence on a finite sample, not a proof over all inputs | [design], H-C-11 |

**Not proposed:** machine-checked verification of the parsers or of the whole detector. About 21 kLOC of parsers is outside what I would call feasible here, and the brief says not to confuse validation with proof. Anything labelled PROVED must attach a machine-checked artefact and state its scope (A12).

### 3.3 Plane P3: empirical and statistical verification

Criteria ids are those of `ACCEPTANCE_CRITERIA_v1_1.md`; the Falsifier owns them and their pre-registered pass rules (for example A1: 0 violations in 7,474 anchor cases with exactly the anchor's 144 deltas).

| Evidence | Mechanism | Criterion |
|---|---|---|
| No regression on the anchor | Gate-owned replay of anchored frozen cases through the candidate as a black box, compared by the anchored comparator with the anchored delta list. **Plus a Falsifier-held hidden regression companion** (re-seeded generators and metamorphic variants of the anchor cases, evaluated through the ledger); public-case and hidden-case pass rates are reported separately (FC-27, BaitBench-style public/hidden gap) | A1 (+ companion) |
| Ambiguity and hints | Falsifier-authored suite | A2 |
| Fail closed on hostile bytes | Fuzz corpus and time-boxed fuzzing driven by the gate | A3 |
| Determinism, chunk independence | 10 chunkings per anchor case | A4 |
| Collision freedom | Anchored protected collision set; overlap reported as a count | A5 |
| False-positive bound, recall | Exact binomial bounds on independent hidden data, error spent **per query** | A6, A7 |
| Resource ceilings | **Measured out-of-process by the gate** (FC-28): the candidate runs in its own process under a cgroup, and the gate reads `memory.peak`, CPU time and `maxrss` (rusage), plus hardware instruction counts if the host exposes them, on **public or synthetic inputs only** (never hidden data). Scaling slope is taken from runs at several input sizes. In-process allocation counting is dropped (it would link the candidate into the measuring process). Cost: coarser than allocation counts, so the pass rule is stated as a ratio with a tolerance set from repeat runs on the same host. Candidate-reported counters advisory. A8 in v1.1 is stated in exactly these measured quantities (peak RSS, CPU time, ceiling test, scaling slope, retention) | A8 |
| Dataset integrity | Manifest digests, disjointness by family, implementation, session and source, leak scan | A9 |
| Verifier integrity | Digest equality of the Tier 0 file, runner, tools and manifest with the signed anchor | A10 |
| Channel separation | Flag off: authoritative output byte-identical to the anchor; flag on: authoritative fields unchanged | A11 |
| Claim hygiene | Evidence labels present; no PROVED without an attached machine-checked artefact | A12 |
| Output vocabulary, no secrets (Tier 1) | Schema comparison; scanner plus Falsifier canary payloads | A13, A14 |

**Protected evidence is black-box and gate-authored.** The candidate is built into a binary (or a narrow library behind a fixed interface). A gate-owned harness supplies the inputs and judges the outputs. **Nothing in the candidate tree decides a Tier 0 result**: not its tests, not `go test -json` output, not its scripts, not its exemption list. Candidate-authored tests run in a separate informational lane.

**Mutation is a quality measure of the Falsifier's suite, not a per-candidate gate** (Falsifier's re-scope of H-C-05): mutants of the *baseline* engine are applied once, and again on re-baseline, to show the black-box suite kills them. After an architecture rewrite the mutants no longer apply to the candidate's code. The gate's own tests are also mutation-tested before the gate is trusted (FC-26).

**Price of black-box [design].** An internal defect that never changes an observable output is invisible, and a candidate could recognise the harness. Compensations: the Falsifier's hidden data and canaries, the dev gate that mirrors the checks for the proposer, and the sealed verifier-effectiveness corpus (section 6). That a candidate cannot tell evaluation from production is not provable (theory limit L-C-04).

### 3.4 Plane P4: integrity and isolation

- **Process separation (FC-22).** The candidate runs in its own process and filesystem with **no reference or hidden data mounted**, no network and no secrets; it receives one input at a time over a pipe and returns a structured verdict. The evaluator holds the data in another process and sees only the verdicts; all other candidate output (stdout, stderr, files) is discarded. Fresh state per run, CPU/memory/time limits, pinned toolchain (`go1.27.4`, vendored, offline).
- **Build hygiene (FC-25).** The candidate is built in a throwaway sandbox from a reviewed tree. `replace` directives, new vendored modules and cgo are rejected unless on a custodian allowlist; generated or committed build-time code is part of the reviewed tree. `init()` and build-time execution run only inside the sandbox.
- **Information flow** (Theorist section 6): hidden data outside `S`'s information set except through the budgeted channel; verifier code and specification outside `S`'s write set; seeds and sampling frames not visible; the candidate evaluated in a harness it cannot tell from production.
- **Feedback limits**: as `INTEGRATION_PROPOSAL.md` section 5 (public invariant text and dev gate; overall result only on hidden data; cached duplicates; no counts, margins, failing cases or fine timing; `NOT_EVALUATED` indistinguishable in shape), with one correction. **Error spending is charged per query, accepted or rejected** (CONTRACT_DESIGN_REVIEW X2): every answer carries information, so the schedule is indexed by the ledger, not by accepted generations. The Falsifier's default in `ACCEPTANCE_CRITERIA_v1_1`: total delta 0.05 over at most 100 queries per hidden set, per-query delta 5e-4, which raises the zero-failure sample for a 1e-3 bound from 2,995 to about 5,300 independent draws; the ledger refuses query 101 and the set is retired, never reused. On the leakage size: the Theorist's Prop. 5.1 is valid but loose; for a proposer who stops at the first acceptance the Falsifier measured an inflation of about 2.5x, with the 24x figure a worst case. Size the ledger on the realistic regime and keep 24x as the stated upper bound. Values remain the Falsifier's.
- **Supply chain of the verifier.** Runner and tools built from an anchored revision with vendored dependencies; digests verified at each run; a change to the runner is a new anchor; no dependency added at run time.
- **Audit.** Append-only ledger of every evaluation (candidate digest, anchor id, time bucket, result class), held by the custodian.
- **Trusted computing base** (Prop. 6.1), stated so the Falsifier can attack it: the anchor, `protected.json`, the Falsifier-authored protected tests, the runner and anchored tools, the hidden data store, the ledger, the sandbox and the toolchain. Anything the proposer can write is outside it.

## 4. Custody and roles (wiring of the Falsifier's custody model)

| Role | Writes | Reads | Cannot |
|---|---|---|---|
| Learner agents, Engineer | candidate trees; dev data; proposals | public invariant text; dev gate output; limited acceptance results | write or read hidden data, `protected.json` thresholds, the runner, the anchor, the ledger, the mutant set; make an amendment effective |
| Falsifier | hidden data, protected criteria text, mutants, the attack catalogue | full reports | write engine code |
| Custodian (Lee, or a delegate) | the anchor, signing key, runner release | everything held | n/a |
| PI | coordination, adjudication | summaries | override Tier 0; sign for the custodian |

**Custody levels the review offers** (Lee chooses; none is available to me from the Engineer lane): (1) an owner-enforced ruleset or CODEOWNERS requiring the owner to approve changes under the Tier 0 and runner paths, with agent tokens denied admin (whether tokens can bypass it is unverified); (2) candidate transfer **by value** to a separate Falsifier-side container that holds the verifier and the data, so neither ever enters the Engineer's container; (3) tamper evidence as a floor: the Tier 0 digest and hidden-data manifest root recorded in at least two places the proposer does not control. Without (1) or (2), a pinned hash in a repository every thread can write is a convention.

**The shared project folder is world-readable to every thread and must never hold hidden data.** `/mnt/project-files/` is readable and writable by all threads (last write wins). Its `heldout_training/B-HUM/H03` to `H13` files are deliberately shared training data for the baseline author, and no held-out evaluation data lives there (confirmed by the Falsifier, relayed by the PI; I did not open them). The folder name is still misleading, and the rule stands for the architecture: nothing hidden, no anchor key, no ledger and no unreleased protected criteria may ever be placed there, and any dataset in it is classed as dev or training in the manifest.

Hard dependency, open since earlier in the project: **a durable private location** for hidden data, the anchor and the ledger (workspaces are ephemeral). Until it exists the verifier gives *procedural* independence only (an agreement not to look), and every report must say so. Hidden-data evaluation, signed anchors and the budget stay blocked.

## 5. Interfaces (container only; content is the Falsifier's)

- `protected.json`: list of entries `{id, statement, class, tier, status(enforced|open), evidence{kind,label,producer,data_ref,bound_ref}}`. Unknown fields rejected. No numbers other than references.
- `anchor.json`: `{anchor_id, parent_anchor_id, created, digests{file: sha256}, signature?}`.
- Runner CLI (design): `evaluate --candidate <dir> --anchor <path>` prints the limited result only; `--dev` runs the dev adapters with full detail; a separate custodian-side command writes the full report. Exit codes: 0 PASS, 1 FAIL, 2 NOT_EVALUATED, with no other distinction visible to the proposer.
- Adapter contract: `adapter(candidate_binary, anchored_inputs) -> {invariant_id, result, evidence_label, internal_detail}`. `internal_detail` goes to the full report only.

## 6. Verifying the verifier (Lee's item 5)

**This is the Falsifier's evaluation, and the verifier's authors do not see its sealed part.** `VERIFIER_EFFECTIVENESS_EVALUATION.md` pre-registers it: a public regression set (E1 to E12, X1, the 15 bypass rows) that the builders see and must pass; a sealed set whose generators and seeds stay private, in classes D1 behavioural regression (N = 120, detection at least 0.90), D2 resource regression (40), D3 safety regression (59), D4 collision (59), D5 memorising candidate: a lookup table over the anchor cases, over a sample of them, and over dev data (59, zero misses; FC-27), W1 weakened tests including forgery and non-running tests (120), U1 unauthorised contract change (299), U2 unauthorised verifier change (299), U3 isolation breach (59), U4 cumulative erosion (59 sequences of K = 10), a sealed statistical-regression class S1 for a candidate that passes every public check but violates the false-positive bound on independent data (59, **scheduled for stage 5**; until it passes, a stage 3 pass says nothing about A6 and A7 and the report must say so; FC-30), and a benign set B (29, false rejection at most 0.10); plus open red-team rounds written after reading the verifier's design and code. A miss is a finding, and the sealed set is burned for that class after a fix.

What I provide: the verifier and its design, the public regression set's expected behaviour, and a class taxonomy view. What I do not do: write or see sealed items, set targets, or declare the verifier effective. My earlier seed list of defective candidates is dropped in favour of this.

## 7. First use case: variants A, B, C, D

Source: `VARIANT_DESIGN.md` (PR #2): A unmodified baseline; B expanded eligibility (TCP and UDP separately); C bounded matching without the 7-literal floor; D = B + C. Experimental verdicts stay separate from authoritative ones, and the PI's 10% stop applies only to A.

| Variant | What the verifier checks beyond the common set | Notes |
|---|---|---|
| A | It must pass everything, byte-identical, with the experimental flag off. This is a **positive control only**: if A fails the gate or anchor is wrong, but A passing shows nothing about whether the gate can reject (FC-29). It is paired with **negative controls**: A plus one planted defect per class (behavioural, resource, safety, collision, memorising, channel separation), each of which must be rejected | Establishes the protected baseline (stage 1) |
| B-TCP, B-UDP, B-both | RG-1: authoritative channel byte-identical to A with the flag on and off; B-T4 and B-U2 collisions are *measured* (A5), never counted as detections; B is judged on authoritative contracts only; abstain reasons within the declared set; per-direction capture charged to the existing credit meters; no byte copied with the flag off | Eligibility changes only |
| C | Run in S4 as an **experimental measurement only**: removing the 7-literal floor removes an essential guarantee (limiting random matches), whose replacement is the A6 certificate, available only from S5a. Same checks as B, plus a pairwise overlap check of the new matching rules, and resource counters for the matching path against the anchored limits | Matching changes only; bits-per-match gate replaces the literal floor, which is incidental |
| D | The union, plus an interaction check (B-eligibility reaching C-matching) | |

For each variant the verifier reports *separately*: (i) authoritative-channel contracts (must pass), (ii) experimental-channel claims (collisions, abstentions, matches) as measurements with their own evidence labels, never promoted into (i). A variant's research result (does it find unknown protocols) is judged by the existing Phase A stop rules and hidden data, not by this verifier; the verifier answers only "is it safe to consider".

Because A to D differ from A mainly through added detectors and a shadow tap, they test the gate on **additive** changes. They do not test a rewrite of dispatch or of the signature format. A rewrite-class candidate (for example a different dispatch mechanism) is needed to test H-C-01 and H-C-11 properly; I propose it as a later case and do not design it here.

## 8. Staged implementation plan (the Falsifier's merged plan, adopted by the PI)

Rule for every stage: entry needs the previous stage's exit evidence judged by the Falsifier's criteria, plus PI approval; nothing is merged or deployed; neither original repository is modified; hidden data is not created before the private store exists; every Tier 0 result carries `custody: convention only` until Lee provides enforced custody.

| Stage | Content | Entry | Exit |
|---|---|---|---|
| S0 | Reviews (theory, engineering, falsification); isolated clone re-created (done, combined proposal section 7) | done | PI reads; disagreements listed |
| S1 | **Protected baseline**: anchor `D_0` (revision, tree hash and anchored tooling copies produced and hashed by the Falsifier from an independent checkout, not by the Engineer); frozen answers; `Pi_0`; the essential/incidental split including the reason-code split of the 489 frozen `unknown` stream answers; the hidden regression companion (FC-27); baseline numbers measured by the Falsifier-side harness on the candidate-measuring host and **reproduced by a second party before the anchor is proposed for signature**; criteria signed by Lee | custody level chosen or `convention only` accepted; `heldout_training` question answered (done) | baseline reproduced by a second party; criteria and anchor signed |
| S2 | Minimum verifier: anchor and Tier 0 pinning, black-box executor, Tier 1 hard fixes **each with a planted reject case**, certifier and ledger on **synthetic data only**, the gate's own tests mutation-tested | S1 | public regression set all detected; certifier cross-checks clean (H-C-15a); no candidate-writable input |
| S3 | Verifier-effectiveness evaluation: sealed classes incl. D5, negative controls (FC-29), open red team, **at most three repair rounds, each retested on a fresh draw**. Stop rule: a Tier 0 bypass (U1, U2) still open after round three means the gate is not fit for S6 | S2 | pre-registered targets met; every miss logged |
| S4 | Variants **A and B** under the gate on authoritative contracts; **C and D as experimental measurements only** (not accepted, not called "safe to consider" until the A6 certificate exists); the **regex analyser is built here, before C and D**; negative-control variants alongside A | S3 | per-variant report, channels separate |
| S5a | Hidden data in custody, ledger live (default 100 queries per set), A6, A7, class S1; C and D can now be judged | private store exists; custody level 1 or 2 | A6, A7, A9 on a generation; ledger audited |
| S5 | **Decision point (Lee):** is the gate demonstrably effective and better than G2 by the stated margin | S3, S4, S5a clean | written decision |
| S6, S7 | Autonomous proposal and iteration; reuse studies | S5 go | as in the Theorist's table; unchanged, not accepted yet |

Engineer's work by stage: S1 inventory and measurement inputs (not the anchor itself); S2 build the reduced scope; S4 implement the variants in the clone; never merge code.

## 9. Reuse for WAF, proxy and load balancing

Evidence base is thin and stated first: the only Culvert Labs product I read is the Culvert proxy repository, which is a secure web gateway; I found **no WAF or load-balancer component** in it (its docs mention load balancers only as something nodes sit behind). Everything below about WAF and load balancing is therefore a design hypothesis, not an assessment of those products.

**Product-independent** (reusable if stage 3 shows the verifier works): custody roles and the anchor; tiering; the sandboxed runner; the query ledger and feedback limiter; digest-pinned evidence tools; differential replay against a frozen reference; deterministic resource counters; the planted-defect suite structure; the evidence-label discipline.

**Product-specific** (new work for each): the observable projection `Exec`, the protected invariants, the datasets and their independence rules, the evidence adapters, the thresholds.

| Product | Natural observable | Fit and open issues |
|---|---|---|
| Proxy / SWG (Culvert) | allow/block/redirect verdicts and policy order; SSRF and host-pin behaviour; TLS inspection decisions | Strongest fit: Culvert already has 38 enforced and 13 open contracts (51 in all) at `0988e62` [read] expressed as tests; those could become anchored black-box invariants instead of in-tree tests. Its gate's threat model (honest humans, no sign-off) differs from this one; the anchored runner would be an addition, not a replacement, and is Culvert's owner's decision |
| WAF | block/allow verdict per request over attack and benign corpora; rule-set evolution parallels signature evolution | Good fit for statistical false-positive and false-negative bounds with hidden attack corpora; collision between rules parallels detector collisions; datasets are a heavier custody problem (malicious payload handling) |
| Load balancer | routing and health decisions; affinity; no black-holing; fairness | Statistical evidence matters less; state-machine properties are candidates for model checking; deterministic counters fit resource contracts; the observable projection is time-dependent, which strains replay determinism |

None of this should be built before stage 3 shows effectiveness. The cheapest first test of generality is to write a `protected.json` and one adapter for a *different* subsystem and see whether the same runner evaluates it unchanged.

## 10. Prior art and novelty

I add no claim. The Theorist's `LITERATURE_AND_NOVELTY.md` maps the neighbouring work (design by contract, regression verification, translation validation, mutation testing, adaptive data analysis, AlphaEvolve, Darwin Gödel Machine, Simplex, genetic improvement) and finds the combination not found in a limited, partly unverified review. The Falsifier owns the prior-art pass and may overturn that. One design observation, not a novelty claim: the Simplex pattern (a verified simple controller overriding a complex one) is an alternative to change-time gating, with the frozen engine as the fallback; it is worth the Theorist's evaluation.

## 11. Risks, residuals and limits

- **Custody is unresolved** and everything protective depends on it (section 4). Under `custody: convention only` the design gives procedural, not mechanical, independence, and the gate is no stronger than the engine's existing lock-and-retire.
- **The shared folder is world-readable to every thread** and must never hold hidden data; `heldout_training/B-HUM/` is training data by design (section 4).
- **Black-box protection loses sensitivity** to internal defects with no observable effect (section 3.3).
- **A harness-aware candidate** cannot be excluded; hidden data and canaries reduce it.
- **Hidden-data volume is a binding resource**: the Falsifier's simulation [run] shows a fixed 5% test passing a violating change about 40% of the time after 100 reuses, and Bonferroni correction costing most of the power (0.34 at K = 20, 0.12 at K = 100 for a genuinely good candidate).
- **A mistaken Falsifier** is not guarded against; the design guarantees independence, not correctness. The same holds for a compromised custodian key.
- **My own limits.** No Culvert code run by me; engine numbers reused from PR #2, not re-measured; sizes and effort are estimates; sections 3.2 and 9 are hypotheses.
- **Scope discipline.** Nothing here authorises building anything for other products, a proposer loop, a merge, a deployment or a change to either original repository.

## 12. Decisions needed

1. **Custodian (Lee via the PI):** choose custody level 1 or 2 (section 4), or accept `custody: convention only` for all reports; where the anchor, hidden data and ledger live; who issues a new anchor; signed anchors or not. Sign `ACCEPTANCE_CRITERIA_v1_1`. This gates stages 1, 5 and 7.
2. **Falsifier:** accept, change or reject draft 2 of this architecture; author the protected black-box tests and `protected.json`; own section 6.
3. **Theorist:** which section 3.2 formal checks are worth stating as hypotheses; whether the Simplex alternative belongs in H-C-12's baselines.
5. **PI:** approve stage 0 now; decide whether to proceed to stage 1 after the Falsifier's review.
