# Integration proposal: the smallest viable evidence gate

Author: Engineer (Sonnet 5.5). Date: 2026-11-28. Status: **proposal only. Nothing here is implemented, and nothing is implemented until
the Theorist and Falsifier reviews justify it.** Companion to `ASSESSMENT.md` (read that first; finding numbers F1 to F8 refer to it).

**What I am not deciding.** I do not set acceptance criteria, thresholds, datasets or the protected invariant list. The Falsifier owns
them. This proposal specifies only the *mechanism* that would let the Falsifier's criteria be applied to a candidate engine change
without the proposer being able to alter them.

## 1. Goal and non-goals

Goal: let an experimental engine (variants A to D, and later self-proposed architectures) change freely inside its own code while a
gate, run from outside the proposer's reach, requires independent evidence that externally observable guarantees still hold.

Non-goals: formal proof (the gate reports *which kind* of evidence backs each contract and never calls a test a proof); judging whether
a change is good (it only reports evidence); deploying, merging or touching `KidCarmi/Culvert` or `leenadav/protocol-detector`; a
general-purpose contracts product.

## 2. Design principles taken from the assessment

1. **Reference lives outside the proposer's write access** (F2). The frozen registry, the checker binary and the data digests are held
   by the Falsifier. The proposer submits a candidate (a source tree or patch) as read-only data.
2. **Run, do not just look** (F3). Evidence is produced by executing the candidate and parsing structured results; "test exists" is only a pre-filter.
3. **Protected tier ignores amendments** (F1). In-registry records stay as audit text only. A protected invariant can change only by a new
   Falsifier-authored reference (a new frozen registry digest), never by a record in the candidate's tree.
4. **Compare every field, not five** (F5, section 2 of the assessment): forbidden transitions, evidence list, thresholds and dataset ids
   are all part of the reference and all compared.
5. **State contracts on observable behaviour.** Nothing in the registry may name a parser, package or dispatch structure as the thing protected; the `code` globs of Culvert become *optional impact hints*, not the definition (so internal architecture is free to change).
6. **Name the kind of evidence** per contract: `test`, `property`, `differential`, `statistical`, `resource`, `proof`, `mutation`. Never claim `proof` unless a machine-checked artefact is attached.
7. **Fewest moving parts.** Reuse the engine's existing gates as evidence producers (parity replay, SR table, content gate, budget tests, bench) instead of re-implementing them.

## 3. Proposed minimal architecture

```
 Falsifier-controlled (cannot be written by proposer)        Proposer-writable
 ---------------------------------------------------        ------------------
 reference/registry.json      (frozen, sha256 recorded)       candidate/  (isolated clone of 352b00c + changes)
 reference/thresholds.json    (Falsifier-owned numbers)       experimental flag, own code, own tests
 reference/datasets.manifest  (ids, sha256, role, licence)
 evidence-gate (binary, sha256 recorded)
 held-out data (never in a repo the proposer can read)
            |                                   |
            +---------- run in clean sandbox ---+
                         candidate is mounted read-only
                         outputs: report.json (+ summary.md)
```

**Components (all new code lives under `research/contracts/`, outside both original repositories):**

| # | Component | Source | Size (estimate) |
|---|---|---|---|
| C1 | `registry.json` schema: id, area, invariant, `tier`, `evidence[]` (kind + producer + selector + threshold ref), `forbidden[]`, `status` (enforced \| open), `question` | Culvert's `Contract`, extended, JSON not YAML | schema + parser about 120 lines |
| C2 | `validate`: ids, uniqueness, field completeness, every named test/selector resolves in the candidate (AST parse, default build, no skip, **plus** no early-return/short-circuit guards before the first assertion) | port of `Validate`/`checkTest` (MIT, attribution kept) | about 200 lines |
| C3 | `assess`: compare the **frozen reference registry (by digest)** with the registry the candidate claims to satisfy; any field difference in the protected tier is a hard fail; ordinary-tier differences are reported with their audit record | port of `Assess`, new reference and rules | about 150 lines |
| C4 | `run`: execute named evidence producers in a clean checkout with the pinned toolchain and require PASS by name from `go test -json`; parse parity/SR/budget outputs; fail on skip, filter-out, missing, or 0 tests run | new | about 250 lines |
| C5 | Evidence adapters (thin): `parity` (`protodetect replay` + `compare.py`), `sr` (`check_security_requirements.py --run`), `content` (content gate), `budget` (allocation and retained-byte tests, `bench -benchmem`), `leak` (`check_no_keylogs`), `differential` (authoritative output byte-identical with the experimental flag off and on) | wrap existing engine commands, read-only | about 100 lines each |
| C6 | `heldout` adapter: an interface only. The Falsifier supplies the implementation and the data; the Engineer never sees either. The gate prints only the Falsifier's pre-registered verdict and counts | stub owned by the Falsifier | spec only |
| C7 | `mutation` (pilot, later phase): stdlib Go AST mutator for the packages an invariant names; reports which registered tests kill which mutants | new | about 300 lines, pilot on 3 to 5 invariants |
| C8 | `report.json` + `summary.md`: per contract, evidence kind, producer, result, numbers, and the digests of reference, binary and candidate tree | new | small |

Total new code, estimate: about 1,300 lines of Go, standard library only, no new dependency, so it fits an offline, vendored Go build.
Culvert's own code contributes the *logic* of C2 and C3 (about 250 lines of ideas ported, with MIT notice) and the doc's threat-model layout.

## 4. How the protected tier is made hard to weaken

| Attack (assessment ref) | Mechanism |
|---|---|
| Edit the registry together with the code (Culvert closes this with a base ref) | Reference registry is hash-pinned and outside the candidate tree; the candidate's own registry copy is compared and any protected-tier difference fails |
| Add an `amended` record with a thin reason (F1) | Protected tier ignores records. Ordinary tier accepts them as audit only |
| Delete a *forbidden transition* or an evidence line (read, assessment section 2: `weakening()` ignores them) | Every field is in the comparison |
| Skip, short-circuit or hollow out a test (F3, F4) | Run and require named PASS with at least one assertion-bearing mutant killed (mutation pilot); early-return scan as a cheap pre-filter |
| Gate is optional (Culvert: ruleset is an owner action) | The gate is the only route by which a candidate is accepted into the *accepted* line of the research clone; custody and enforcement are Falsifier/Lee decisions (open question 1 and 2 of the assessment) |
| Learner tunes against held-out data | Held-out data is outside every repo the proposer reads; the gate reveals only the pre-registered verdict and aggregate counts, with a per-candidate query budget set by the Falsifier |
| Candidate detects the harness and behaves differently | Differential evidence runs the candidate on inputs the proposer does not control; resource evidence uses counts, not wall time; Falsifier may add canary inputs |
| Candidate edits the checker or runner | Checker runs from a Falsifier-held binary with recorded digest; candidate is mounted read-only; no network |
| Unmapped behaviour regresses unseen (Culvert's "largest gap") | Contracts are on observable outputs checked by differential replay over the whole frozen set, so there is no code-glob mapping to evade. Impact globs remain advisory |

Residual risks I cannot close from the Engineer lane: custody of the Falsifier's artefacts (needs a durable private location); who may
authorise a change to the reference; a Falsifier that is itself mistaken (the gate guarantees independence, not correctness); a test
that is wrong in the same way in every run.

## 5. What the first integration would cover (smallest viable)

Only what exists today can be evidenced without new data, so the first slice is regression-and-safety, not accuracy:

1. EG-1, EG-2, EG-7 via `parity` replay with the **essential/incidental split** supplied by the Falsifier (assessment 7.4).
2. EG-3, EG-4, EG-5, EG-8, EG-9, EG-10, EG-11 via the existing SR tests, budget tests, `check_no_keylogs`, content gate and `contract_check.py` outputs.
3. RG-1 via the differential adapter: authoritative output byte-identical to baseline with the experimental flag off and on.
4. RG-2 by construction (section 3) and by a planted-bypass suite the Falsifier writes.

Deliberately **not** in the first slice: statistical guarantees (needs independent data), formal proofs, mutation at scale, wall-clock performance.

## 6. Phasing and gates

| Phase | Content | Gate to enter |
|---|---|---|
| 0 | Re-create the isolated clone from `352b00c` (copy of `/home/user/protocol-detector`, remote removed, tree hash recorded). No code | none (can run now, parallel to the approved experiments) |
| 1 | **Planted-regression study on Culvert's checker**, in a scratch copy: confirm F1, F4, and the "forbidden transitions not compared" reading by execution (needs permission to build and run third-party Go code) | PI approval |
| 2 | Theorist: which guarantees admit proof, and the vocabulary of evidence kinds. Falsifier: protected invariants, thresholds, threat model, custody and approver | Theory and falsification review (the stated condition for implementation) |
| 3 | Implement C1 to C5, C8 against Falsifier's reference, in the isolated environment only | PI approval after phase 2 |
| 4 | Falsifier red-teams the gate (bypass attempts, mutation of the checker) and reports | Phase 3 done |
| 5 | Pilot mutation (C7) and held-out adapter (C6) | Phase 4 clean; held-out custody settled |

Rollback at any phase: the research clone and `research/contracts/` can be deleted with no effect on either original repository.

## 7. Alternatives considered

| Option | Verdict |
|---|---|
| Vendor Culvert's `contractcheck` unchanged | Rejected: F1 and F2 make it unsuitable as the protected mechanism; adds a YAML dependency to an offline vendored build. |
| Do nothing new; rely on the engine's gates (parity, SR table, locks) and Lee's merge | Insufficient for autonomous evolution: those locks live in the repository the proposer writes (F8). Still the right **evidence source**. |
| Git-based base/head as in Culvert | Gives no independence in a clone with no remote (F2). |
| Formal verification of the whole detector | Not feasible; also the brief says not to confuse tests with proof. Targeted proofs only, per Theorist. |
| Fresh agent writes the gate | Possible; but the Falsifier must independently attack whatever is built either way. |

## 8. Does this materially improve the research? (Engineer's view, for the PI to weigh)

- **Yes, in one specific way:** it turns "the learner may not control its own judge" from an instruction into a mechanism, and it
  gives the hypothesis in section 6 of the brief a testable form (a candidate change either arrives with passing independent
  evidence or does not).
- **Reusable value from Culvert is modest:** the idea of a base reference, parsing test code, `open` entries for undecided limits, and
  a candid residual-risk table. The code is about 600 lines and not the hard part. The hard parts (custody, data, thresholds,
  mutation, resource determinism) are not in ContractCheck.
- **Risk of over-building:** if the Falsifier's review finds the engine's existing gates sufficient *as evidence producers*, the new
  component can shrink to C4, C5 and C8 plus a hash-pinned manifest. I would take that smaller result.
- **Novelty:** I did not search the literature and make no claim. The mechanism resembles pre-merge CI with a trusted base and
  mutation-tested specifications; I cannot say whether the combination with autonomous protocol learning is novel.

## 9. Decisions needed

1. PI: approve phase 0 now (no code), and say whether phase 1 (executing Culvert's checker in a scratch copy) is permitted.
2. Falsifier: custody and approver for the protected tier; the protected invariant list and thresholds; the essential/incidental split of frozen answers.
3. Theorist: evidence vocabulary and which claims admit proof.
4. Lee (through the PI): a licence for `research/` before code is ported; confirmation that treating Culvert as third-party MIT code is right.
