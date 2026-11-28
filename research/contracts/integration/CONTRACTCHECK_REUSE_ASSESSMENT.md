# ContractCheck reuse and integration assessment

Author: Engineer (this thread, Lee's directive of 2026-11-28 21:00 UTC, section 7 "Engineer"). Status: **design for review by the
contract falsifier and the theorist. Nothing is implemented.** It supersedes nothing: it re-checks `../engineering/ASSESSMENT.md`
(PR #9) against the current sources and answers the directive's new questions (direct integration, licence, the five findings).

## 0. Sources read (all read-only; nothing pushed anywhere)

| Source | Revision | What |
|---|---|---|
| `KidCarmi/Culvert` | `05976791` (HEAD, 2026-11-28) | `internal/contracts/contracts.go` (430 lines), `cmd/contractcheck/main.go` (158), tests, `contracts/registry.yaml`, `docs/engineering/PRODUCT-CONTRACTS.md`, `.github/workflows/product-contracts.yml`, `LICENSE`, `go.mod` |
| Self-Evolving `main` | `a02caed` | L1 loop v5 (`research/engineering/l1_loop/`), verifier v1/v2 (`research/contracts/falsification/verifier/`), criteria v1.1 |
| PR #58 (open) | `1485e1a` | L1 v6, gate hardened W1 to W8, pinned to verifier v2 `2fe8f8ac…47bd` |
| PR #63 (open) | `53c0b77` | rule-set-to-binary build and canary, design only |

**Culvert's checker is unchanged since the PR #9 assessment.** `git log 0988e62..05976791 -- cmd/contractcheck internal/contracts
.github/workflows/product-contracts.yml docs/engineering/PRODUCT-CONTRACTS.md` is empty. Only `contracts/registry.yaml` moved (+92/-4):
now 54 contracts, 42 enforced, 12 open, 1 `owner_approved: true` (AGT-010, today). So the Falsifier's executed findings of PR #8
(`../falsification/source-assessment.md`) still apply to the current code.

**Licence.** `LICENSE` is MIT, "Copyright (c) 2026 KidCarmi". Copying or adapting the code is permitted provided the copyright and
permission notice are kept in every copied or substantially derived file. Self-Evolving has no licence of its own (project memory:
"LICENSE: none"), so an adapted file must carry the MIT notice in its header and a `THIRD_PARTY.md` entry naming the upstream commit.

## 1. The five findings, re-checked against the current state

| # | Finding | Verdict | Evidence |
|---|---|---|---|
| 1 | Verification is optional when `Config.Contract` is nil | **True on `main` (v5); fixed in PR #58 (v6, W1), not yet merged** | v5 README: "`Config.Contract` (nil = off)" and a configurable `ContractFromTier`. v6: `contractFromTier = P1` is a constant, a nil `Contract` or nil `Signer` logs `no-checker` and halts. Stays open until the contract falsifier re-verifies #58 and it merges. |
| 2 | Tested only with a mock verifier | **True, also in v6** | v6 README: "the real verifier has not been run through `ExecChecker` (it needs the engine build and the falsifier's private data)". All v6 tests use a scripted stand-in or a test-only accepting checker. |
| 3 | No candidate build mechanism | **True** | v6 W4: "`Build` is a hook the gate's owner must implement". PR #63 is a design only. With no build, no real promotion can pass the gate today, so the gate is currently fail-closed by absence, not verified. |
| 4 | Culvert's ContractCheck not directly integrated | **True, by decision** | PR #9 decided to import no Culvert code and keep four ideas. No file in Self-Evolving imports or vendors it. The loop's `ContractChecker` is the behavioural verifier (Layer B), despite its name; there is no Layer A in the loop at all. |
| 5 | The verifier does not implement every signed criterion | **True** | Verifier README: implements A1 and A8 only, and says what of those is missing (the 271 protected-unknown list as a named set, the A8 ceiling test, scaling slope, 16 MiB single-flow growth, A1(d) triples, datagram/session retention beyond exact equality). A2 to A7 and A9 to A15 are not in it. A6/A7 live in the E-AUTH1 track (statistical, not wired to the loop); A9 to A11 have hash or design-level checks only. |

One finding the review did not list, found while checking 3: **verifier v2 rejects any new identification on the public and
companion inputs** (rules "0 new identification"). A genuine new capability that fires on an anchor `unknown` is therefore rejected by
Layer B as a regression. Admissible new capability today must be off-anchor (new families from the traffic lab). Whether some anchor
`unknown`s may become identified (A1(b) protects only the 271 listed) is a criteria question for the Falsifier and Lee, not an
engineering one. It does not block the cycle: the first candidates (echo ∧ const rules for lab families) are off-anchor.

## 2. What ContractCheck does, in one paragraph

A registry validator and base-vs-head differ. `validate`: strict YAML, unique ids, an enforced entry needs a test, a `validation`
kind and a forbidden transition, every `code` glob matches, every named test is a top-level function with a body in a `_test.go` of the
default build, with no `Skip`/`Skipf`/`SkipNow` call (AST walk). `impact -base REV`: loads the registry at the base revision and fails
on a removed contract, a status downgrade, an `owner_approved` flip, changed invariant text, a dropped code glob, a dropped or no longer
valid test, **unless the head adds a new `{id, reason}` record** in `amended`/`retired`. Edits to `protected` paths are listed, not
refused. Touched contracts are listed. The gate uses `pull_request_target`, so checker and workflow come from the base branch and the
PR tree is only read.

## 3. Three options

| | (a) Direct reuse | (b) Selective adaptation | (c) Independent reimplementation |
|---|---|---|---|
| What | Run Culvert's `contractcheck` binary (built from `05976791`) on a research registry | Port `checkTest` (AST test checks) and the shape of `Assess`/`weakening` into a research Go package, MIT notice kept, then extend | Write a new governance checker from the design only |
| Fits L1? | **No.** Its reference is a git base revision; in the clone there is no remote or PR and the proposer can write the base (PR #9 F2). It reads `code` globs over a git diff; L1 candidates change a **rule set (data)**, not code. | Yes, with a new reference (custodian-signed registry snapshot) and a new change model (rule set plus protected-file manifest). | Yes |
| Protected-tier safety | **No.** A blank or one-word reason excuses any weakening (F1, executed in PR #8); only 5 fields compared, so deleting a forbidden transition, a `validation` kind or a threshold is invisible; a duplicate id shadows the base entry; protected-path edits pass. | Fixed by the extensions in section 4 | Same extensions needed |
| Dependency | `goccy/go-yaml` (not in the clone's vendor tree; offline build) | stdlib only (`encoding/json`, `go/parser`, `go/build`, `crypto/ed25519`) | stdlib only |
| Cost | Low to run, but unusable as the protected gate | about 250 ported lines plus about 300 new | about 550 new; loses the tested AST logic |
| Traceability to upstream | Exact | Kept by a `THIRD_PARTY.md` entry and a differential test (below) | None |

**Recommendation: (b) selective adaptation, plus a bounded direct use of (a) as a test oracle.**

- Port only what is sound and domain-independent: the test-existence checks (`checkTest`: build-constraint aware, AST parse, top-level
  function with a body, Skip scan) and the base-vs-head comparison shape with the base as the reference.
- **Direct integration, where it is safe:** build Culvert's unmodified checker at `05976791` in a scratch directory and use it as a
  **differential oracle** in the adapted package's tests: on every registry pair Culvert's `Assess` flags as weakened, ours must also
  refuse (ours is a strict superset on the fields Culvert compares). The planted inputs of PR #8 (E1 to E12) are the first corpus.
  Culvert's binary is never in the admission path, because it would accept what our protected tier must refuse.
- Do **not** reuse: the `amended`/`retired` excuse for Tier 0; the git-base reference; "listed, not refused" for protected paths; the
  YAML format; Culvert's 54 product contracts (product-specific).

## 4. Extensions the adapted Layer A needs (none is optional for Tier 0)

| Gap in Culvert | Extension | Directive §6 item it serves |
|---|---|---|
| Reference is the git base, writable by the proposer here | Reference is a **registry snapshot signed by the custodian** (Ed25519, public key pinned in the gate; private key never in the loop's or the learner's process or files). The gate refuses an unsigned or differently signed reference. | Hash pinning backed by independent custody |
| An in-tree record excuses a weakening (blank reason accepted) | Tier 0 ignores `amended`/`retired`. A Tier 0 change is valid only with a **detached amendment signed by the custodian key** naming the old and new entry digests. Tier 1: recorded reason plus Falsifier concurrence (criteria v1.1 rule), also as a signed record. Tier 2: Culvert's rule. | The learner cannot approve its own amendment |
| Only 5 fields compared | Compare **every** field by canonical digest (transitions, validation, evidence kinds, thresholds, dataset ids, owner); any byte change of a Tier 0 entry is a change, and every change is a weakening unless signed. No "is this weaker" judgement in code. | Unauthorized weakening |
| Duplicate id shadows the base | Duplicate ids are a parse error, before comparison | Contract weakening |
| Protected paths listed, not refused | A **protected manifest** (verifier script, anchor binary, public cases, criteria file, registry, build tree hash, toolchain pin, gate binary) whose digests must equal the signed manifest; any difference refuses. | Candidate modifying verification infrastructure |
| Test exists, not "test ran and passed" | Layer A keeps the existence checks as a cheap pre-filter only; running and judging tests is Layer B's job and is done by the gate, never by trusting candidate output (PR #9: `go test -json` is forgeable). | Removal or invalidation of required tests |
| `code` globs over a git diff | **Impact** is computed from the rule-set delta: each rule's family and transport map to the contracts that govern it (A1 retention for every rule; A5 collision when the family is already claimed; A6/A7 for an authoritative claim). The impact list tells Layers B and C which evidence is required; a rule whose impact cannot be computed is refused. | Identify affected contracts |
| No traceability record | Each verdict records `capability (family) → contract ids → evidence kinds required → evidence digests attached`, in the loop's hash chain by digest. | Traceability |

What the adapted Layer A still cannot do (stated in advance): it cannot tell whether a test asserts its invariant (that is mutation
testing, Layer B and the Falsifier's W1 class); it cannot protect against code running inside the gate's own process; and with custody
`convention only` the custodian key lives in a container the Falsifier controls by convention, so a signature proves "the key holder
signed", not "Lee signed".

## 5. Where Layer A plugs into L1 without forking it

L1 v6 has one gate slot, `Config.Contract ContractChecker`, called on every promotion, fail closed. Layer A is added as a
**composite checker** in a new package next to L1 (no edit to `loop.go`): `Chain{A, B, C}` calls each layer in order and accepts only
if every layer returns accept; any reject is a reject naming the layer; any error, panic or missing layer is an error (loop halts).
The verdict `Reason` carries one digest per layer, so the hash chain shows that each layer ran; replay re-applies the logged verdicts
as today. Details and the order are in `INTEGRATED_VERIFICATION_ARCHITECTURE.md`. If the engineer of #58 prefers per-layer events in
the chain, that is a small L1 change for them to make; this design does not need it.

## 6. Questions for the reviewers

- **Falsifier:** is the differential-oracle use of unmodified Culvert enough "direct integration", or do you want Culvert's binary run
  on every promotion as an advisory signal (it can only add rejections, never accepts on its own)? Who holds the custodian key under
  `convention only`, you or a separate custodian container?
- **Theorist:** is "every byte change of a Tier 0 entry is a weakening unless signed" the right formal reading, rather than a
  partial order on contracts? It gives up any automatic strengthening, by design.
