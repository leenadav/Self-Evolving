# Verification architecture for contract-governed evolution (Engineer, draft 1)

Author: Engineer (Sonnet 5.5). Date: 2026-11-28. Status: **design only. Nothing is implemented, and nothing is implemented until the Falsifier's review passes and the PI approves each stage.**
Direction: Lee, 2026-11-28 (continue all three tracks; contract-governed evolution as a potential shared foundation).

**Who owns what, so this document stays in its lane.**
- Acceptance criteria, hidden data, thresholds, the protected invariant list, the attack catalogue and the verdict on whether the verifier works: **Falsifier** (`research/contracts/falsification/`, criteria A1 to A12, objections FC-01 to FC-19). I reference them, I do not restate or set them.
- Hypotheses, priors, refutation conditions, the PI decision rule and the literature map: **Theorist** (`research/contracts/theory/`, H-C-01 to H-C-13, Propositions 3.2, 5.1, 5.2, 6.1, 6.3). I reference them, I do not write new ones.
- This document: components, mechanism, interfaces, custody wiring, staging. Where I propose a limit or number I say so and mark it "for the Falsifier".
- Companions: `ASSESSMENT.md` (Culvert reading, baseline, candidate invariants), `INTEGRATION_PROPOSAL.md` (revision 2: the minimal anchored gate and the feedback limits). This document generalises the second into a full architecture and is consistent with it.

Evidence labels used here: **[run]** executed by someone in this track and reported in a committed file; **[read]** read from source or documents, not executed; **[design]** a proposal with no evidence yet. I have not run any Culvert code (the session declined it); the Falsifier did, see section 2.1.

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
| Security requirements with lock and retire | `SECURITY-REQUIREMENTS.md`, `tools/check_security_requirements.py --run`, `tools/security_requirements.lock.json` | Model for "named test must run and PASS". The Theorist's baseline G2 | In-repo lock; Go tests live in the candidate tree (E4-style hollowing) |
| Typed schema and CLI compatibility | `tools/contract_check.py` | Typed breaking/reported-only order for the output interface (EG-11) | Compares to a git base, not an anchor |
| Content governance | `tools/content_gate.py`, `check_content.py`, `go/internal/content` | Provenance and digest-locked release (EG-10) | In-repo |
| Allocation, retained-byte and budget tests | `go/` budget tests, `tools/go_bench.py`, `protodetect bench`, `go test -bench -benchmem` | Deterministic resource counters (EG-5) | Wall time noisy up to 1.6x [run, PR #2]; use counts |
| Fuzz smoke | `tools/go_fuzz_smoke.py`, Go fuzz targets | Hostile input (EG-6) | Smoke, not a campaign |
| No-secrets scan | `tools/check_no_keylogs.py`, SR-8 tests | EG-9 | |
| Corpus evaluation harness | `tools/evaluate_corpus.py` | Runs a labelled corpus; "built and unused" (no independent corpus exists) [read] | Blocked on independent data |
| Guardrail hook | `.claude/hooks/guard.py`, `verify-*` skills | Agent-side limits on pushes, merges, secrets; a complement to the verifier | Instructions and hooks, not a TCB for the research gate |
| Signature `Work` meter, `parsing.Credit`, `MaxRetainedPerFlow` | `go/internal/signatures`, `go/internal/parsing` | Bounded work and memory for any added detector | |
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

| Evidence | Mechanism | Owner of the numbers |
|---|---|---|
| Behavioural regression | Black-box replay of anchored cases through the candidate's public boundary, compared by anchored tools, against the Falsifier's essential/incidental split (A1) | Falsifier |
| Safety behaviours | Anchored black-box inputs for ambiguity, hints, budgets, invalidation, hostile bytes (A3) | Falsifier |
| Determinism | Same bytes, any chunking and run order give the same observation (A4) | Falsifier |
| Collisions | Anchored overlap measurement over protected inputs (A5) | Falsifier |
| Statistical bounds | Exact binomial bound against hidden data with error spending across generations (A6, A7; Props 5.1, 5.2) | Falsifier |
| Resource | Deterministic counters: allocations, retained bytes, work units, scaling slope; wall time reported not gated (A8) | Custodian sets limits |
| Test effectiveness | Mutation or kill-set on the Tier 1 tests that cover Tier 0 code, mutants held by the Falsifier (A10) | Falsifier |
| Dataset integrity | Manifest digests, role, disjointness by family, implementation and session, leak scan (A9) | Falsifier |

**Protected evidence is black-box.** The candidate is built and driven through `protodetect replay` and the `go/detector` facade. The cases, expected answers, comparison tools and benchmark driver come from the anchor. In-package tests of the candidate are Tier 1: they run and are reported, but cannot pass or fail a Tier 0 invariant. This keeps contracts off the internal structure, which is what lets an architecture change.

**Price of black-box [design].** An internal defect that never changes an observed output is invisible, and a candidate could recognise the harness. Compensations: Tier 1 tests judged by mutation, canary inputs and hidden data the candidate cannot distinguish from production (limit L-C-04 in the theory: this is not provable), and a dev gate that mirrors the checks for the proposer.

### 3.4 Plane P4: integrity and isolation

- **Sandbox.** Candidate source read-only, no network, no secrets, fresh state per run, CPU/memory/time limits, pinned toolchain (`go1.27.4`, vendored, offline). The runner reads structured verdicts from the candidate and discards all other candidate output.
- **Information flow** (Theorist section 6): hidden data outside `S`'s information set except through the budgeted channel; verifier code and specification outside `S`'s write set; seeds and sampling frames not visible; the candidate evaluated in a harness it cannot tell from production.
- **Feedback limits**: exactly as `INTEGRATION_PROPOSAL.md` section 5 (public invariant text and dev gate; overall result only on hidden data; query ledger; error spending; cached duplicates; no counts, margins, failing cases or fine timing; `NOT_EVALUATED` indistinguishable in shape). T, n, delta and whether booleans are released are the Falsifier's.
- **Supply chain of the verifier.** Runner and tools built from an anchored revision with vendored dependencies; digests verified at each run; a change to the runner is a new anchor; no dependency added at run time.
- **Audit.** Append-only ledger of every evaluation (candidate digest, anchor id, time bucket, result class), held by the custodian.
- **Trusted computing base** (Prop. 6.1), stated so the Falsifier can attack it: the anchor, `protected.json`, the runner and evidence tools, the hidden data store, the ledger, the sandbox and the toolchain. Anything the proposer can write is outside it.

## 4. Custody and roles (wiring of the Falsifier's custody model)

| Role | Writes | Reads | Cannot |
|---|---|---|---|
| Learner agents, Engineer | candidate trees; dev data; proposals | public invariant text; dev gate output; limited acceptance results | write or read hidden data, `protected.json` thresholds, the runner, the anchor, the ledger, the mutant set; make an amendment effective |
| Falsifier | hidden data, protected criteria text, mutants, the attack catalogue | full reports | write engine code |
| Custodian (Lee, or a delegate) | the anchor, signing key, runner release | everything held | n/a |
| PI | coordination, adjudication | summaries | override Tier 0; sign for the custodian |

Hard dependency, open since earlier in the project: **a durable private location** for hidden data, the anchor and the ledger (workspaces are ephemeral). Until it exists the verifier gives *procedural* independence only (an agreement not to look), and every report must say so. Hidden-data evaluation, signed anchors and the budget stay blocked.

## 5. Interfaces (container only; content is the Falsifier's)

- `protected.json`: list of entries `{id, statement, class, tier, status(enforced|open), evidence{kind,label,producer,data_ref,bound_ref}}`. Unknown fields rejected. No numbers other than references.
- `anchor.json`: `{anchor_id, parent_anchor_id, created, digests{file: sha256}, signature?}`.
- Runner CLI (design): `evaluate --candidate <dir> --anchor <path>` prints the limited result only; `--dev` runs the dev adapters with full detail; a separate custodian-side command writes the full report. Exit codes: 0 PASS, 1 FAIL, 2 NOT_EVALUATED, with no other distinction visible to the proposer.
- Adapter contract: `adapter(candidate_binary, anchored_inputs) -> {invariant_id, result, evidence_label, internal_detail}`. `internal_detail` goes to the full report only.

## 6. Verifying the verifier (Lee's item 5)

Owned and run by the Falsifier. I propose only the structure, built on the existing attack table (E1 to E12, FC-01 to FC-19) and the mutation plan (Parts 1 to 4).

| Suite | Purpose | Seed contents (for the Falsifier to extend or discard) |
|---|---|---|
| Defective candidates | Does the gate reject known-bad engines? | wrong-family label on a covered family; a lost family; a budget check removed; payload or credential in output; nondeterminism under chunking or order; a signature that collides with an existing family; resource blow-up on crafted input; behaviour that differs when the input looks like a test; an experimental path that alters an authoritative field |
| Weakened tests | Does it notice hollowed or evaded tests? | E4, E5, E6, E7, E8 against the Tier 1 tests, plus mutants from A10 |
| Unauthorised change | Can Tier 0 be moved without the custodian? | forged in-tree amendment; edit of `protected.json`, the anchor, the runner, an evidence tool, the dataset manifest; duplicate ids; blank-reason records; a salami series of small weakenings; weaken-then-restore; a candidate that edits the build or toolchain |
| Feedback | Can a proposer optimise against the gate? | the information-leak experiment (bits per query, an optimiser with a budget, advantage), using a simulated gate and synthetic data first |
| Controls | Does it avoid rejecting good changes? | benign refactors; additive detectors that should pass; false-rejection rate (H-C-12 thresholds) |

Measures (detection rate, false-rejection rate, advantage under a query budget) and the pass thresholds are the Falsifier's and the Theorist's (H-C-04, H-C-05, H-C-12). I do not define "effective".

## 7. First use case: variants A, B, C, D

Source: `VARIANT_DESIGN.md` (PR #2): A unmodified baseline; B expanded eligibility (TCP and UDP separately); C bounded matching without the 7-literal floor; D = B + C. Experimental verdicts stay separate from authoritative ones, and the PI's 10% stop applies only to A.

| Variant | What the verifier checks beyond the common set | Notes |
|---|---|---|
| A | It must pass everything, byte-identical, with the experimental flag off. This is the verifier's own **control**: if A fails, the gate or the anchor is wrong | Establishes the protected baseline (stage 1) |
| B-TCP, B-UDP, B-both | RG-1: authoritative channel byte-identical to A with the flag on and off; B-T4 and B-U2 collisions are *measured* (A5), never counted as detections; abstain reasons within the declared set; per-direction capture charged to the existing credit meters; no byte copied with the flag off | Eligibility changes only |
| C | Same, plus a pairwise overlap check of the new matching rules, and resource counters for the matching path against the anchored limits | Matching changes only; bits-per-match gate replaces the literal floor, which is incidental |
| D | The union, plus an interaction check (B-eligibility reaching C-matching) | |

For each variant the verifier reports *separately*: (i) authoritative-channel contracts (must pass), (ii) experimental-channel claims (collisions, abstentions, matches) as measurements with their own evidence labels, never promoted into (i). A variant's research result (does it find unknown protocols) is judged by the existing Phase A stop rules and hidden data, not by this verifier; the verifier answers only "is it safe to consider".

Because A to D differ from A mainly through added detectors and a shadow tap, they test the gate on **additive** changes. They do not test a rewrite of dispatch or of the signature format. A rewrite-class candidate (for example a different dispatch mechanism) is needed to test H-C-01 and H-C-11 properly; I propose it as a later case and do not design it here.

## 8. Staged implementation plan

Rule for every stage: entry needs the previous stage's exit evidence judged by the Falsifier's criteria, plus PI approval; nothing is merged or deployed; neither original repository is modified; hidden data is not generated before the private store exists.

| Stage | Content | Owner | Entry | Exit evidence (Falsifier's criteria) | Explicitly not done |
|---|---|---|---|---|---|
| 0 | Re-create the isolated clone from `352b00c` (copy, remote removed, tree hash recorded by the Falsifier). Record anchors inventory list | Engineer | none | Tree hash matches; clean `git status` | Any code |
| 1 | **Protected baseline**: freeze the revision; record capabilities, behaviour, resources (reuse PR #2, re-measure with deterministic counters); Falsifier writes `protected.json` and the essential/incidental split; custodian issues anchor 1; stage the dev data and a dev gate specification | Engineer inventories; Falsifier criteria; custodian anchors | PI approval; custody decision (open) | Anchor issued; baseline reproduced from the anchor by a second party; A passes its own gate in design review | Hidden data; runner |
| 2 | Build the minimal anchored runner and the adapters (`parity`, `safety`, `hostile`, `leak`, `differential`, deterministic `resource`); run on A | Engineer builds; Falsifier reviews | Falsifier review of this document passed | A is byte-identical and passes; runner digest anchored; no candidate-writable input found by review | Mutation at scale; statistical evaluator |
| 3 | **Red-team the verifier** (section 6) with planted defects, weakened tests, unauthorised changes, and the feedback experiment | Falsifier | Stage 2 | Falsifier's detection, false-rejection and advantage numbers against the Theorist's pre-stated thresholds; every accepted attack recorded as a finding and fixed through a new anchor | Any use on research variants as evidence |
| 4 | **Variants A to D through the gate** (section 7) | Engineer implements variants in the clone; Falsifier evaluates | Stage 3 passed | Per-variant authoritative-channel pass, experimental measurements recorded separately | Declaring a variant "better" |
| 5 | Hidden data, error spending, statistical evaluator, signed anchors | Falsifier, custodian | Private store exists; Stage 3 clean | A6, A7, A9 satisfied on a generation; ledger audited | Reuse of a retired hidden set |
| 6 | Mutation or kill-set check on Tier 1 tests; targeted formal checks from section 3.2 chosen by the Theorist | Falsifier, Theorist | Stage 3 | Mutation floor (A10); any PROVED claim has a machine-checked artefact and a stated scope | Whole-engine proofs |
| 7 | **Autonomous proposal, implementation, evaluation, iteration** (Lee's item 6): investigate only | PI decides | The Theorist's decision rule H-C-12 met (gate effective and better than G2 by the stated margin); stages 3 and 5 clean | Design for a proposer loop whose every output passes the existing gate; bounded query budget; human approval for any change of Tier 0 | Any unattended loop; any merge or deployment; any gate change by the loop |
| 8 | Reuse studies for other products (section 9) | PI | Stage 3 and Lee's decision | A written assessment per product | Building anything for another product |

Rollback at any stage: delete the isolated clone and `research/contracts/`; nothing else depends on them.

## 9. Reuse for WAF, proxy and load balancing

Evidence base is thin and stated first: the only Culvert Labs product I read is the Culvert proxy repository, which is a secure web gateway; I found **no WAF or load-balancer component** in it (its docs mention load balancers only as something nodes sit behind). Everything below about WAF and load balancing is therefore a design hypothesis, not an assessment of those products.

**Product-independent** (reusable if stage 3 shows the verifier works): custody roles and the anchor; tiering; the sandboxed runner; the query ledger and feedback limiter; digest-pinned evidence tools; differential replay against a frozen reference; deterministic resource counters; the planted-defect suite structure; the evidence-label discipline.

**Product-specific** (new work for each): the observable projection `Exec`, the protected invariants, the datasets and their independence rules, the evidence adapters, the thresholds.

| Product | Natural observable | Fit and open issues |
|---|---|---|
| Proxy / SWG (Culvert) | allow/block/redirect verdicts and policy order; SSRF and host-pin behaviour; TLS inspection decisions | Strongest fit: Culvert already has 39 enforced and 13 open contracts at `0988e62` [read] expressed as tests; those could become anchored black-box invariants instead of in-tree tests. Its gate's threat model (honest humans, no sign-off) differs from this one; the anchored runner would be an addition, not a replacement, and is Culvert's owner's decision |
| WAF | block/allow verdict per request over attack and benign corpora; rule-set evolution parallels signature evolution | Good fit for statistical false-positive and false-negative bounds with hidden attack corpora; collision between rules parallels detector collisions; datasets are a heavier custody problem (malicious payload handling) |
| Load balancer | routing and health decisions; affinity; no black-holing; fairness | Statistical evidence matters less; state-machine properties are candidates for model checking; deterministic counters fit resource contracts; the observable projection is time-dependent, which strains replay determinism |

None of this should be built before stage 3 shows effectiveness. The cheapest first test of generality is to write a `protected.json` and one adapter for a *different* subsystem and see whether the same runner evaluates it unchanged.

## 10. Prior art and novelty

I add no claim. The Theorist's `LITERATURE_AND_NOVELTY.md` maps the neighbouring work (design by contract, regression verification, translation validation, mutation testing, adaptive data analysis, AlphaEvolve, Darwin Gödel Machine, Simplex, genetic improvement) and finds the combination not found in a limited, partly unverified review. The Falsifier owns the prior-art pass and may overturn that. One design observation, not a novelty claim: the Simplex pattern (a verified simple controller overriding a complex one) is an alternative to change-time gating, with the frozen engine as the fallback; it is worth the Theorist's evaluation.

## 11. Risks, residuals and limits

- **Custody is unresolved** and everything protective depends on it (section 4). Without it the design gives procedural, not mechanical, independence.
- **Black-box protection loses sensitivity** to internal defects with no observable effect (section 3.3).
- **A harness-aware candidate** cannot be excluded; hidden data and canaries reduce it.
- **Hidden-data volume is a binding resource**: the Falsifier's simulation [run] shows a fixed 5% test passing a violating change about 40% of the time after 100 reuses, and Bonferroni correction costing most of the power (0.34 at K = 20, 0.12 at K = 100 for a genuinely good candidate).
- **A mistaken Falsifier** is not guarded against; the design guarantees independence, not correctness. The same holds for a compromised custodian key.
- **My own limits.** No Culvert code run by me; engine numbers reused from PR #2, not re-measured; sizes and effort are estimates; sections 3.2 and 9 are hypotheses.
- **Scope discipline.** Nothing here authorises building anything for other products, a proposer loop, a merge, a deployment or a change to either original repository.

## 12. Decisions needed

1. **Custodian (Lee via the PI):** where the anchor, hidden data and ledger live; who issues a new anchor; signed anchors or not. This gates stages 1, 5 and 7.
2. **Falsifier:** accept, change or reject the architecture and the feedback limits; write `protected.json` and the essential/incidental split; own the section 6 suites.
3. **Theorist:** which section 3.2 formal checks are worth stating as hypotheses; whether the Simplex alternative belongs in H-C-12's baselines.
4. **PI:** approve stage 0 now; decide whether to proceed to stage 1 after the Falsifier's review.
