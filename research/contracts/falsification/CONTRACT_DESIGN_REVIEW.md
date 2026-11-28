# Contract design review (Falsifier, Phase B)

Reviewed: Theorist PR #10 (`research/contracts/theory/`, all six files read via the PR diff) and Engineer PR #9 (`research/contracts/engineering/ASSESSMENT.md`, `INTEGRATION_PROPOSAL.md`). Evidence: my probes (`source-assessment.md`, `experiments/`), the alpha simulation, and two new experiments below. Everything marked CONFIRMED was observed by execution on a scratch copy; READ means from source or text only.

## 1. Decision

**The gate as proposed is not accepted. A reduced, hardened scope is accepted for implementation, conditional on six items (section 7).** The proposal's central mechanism is sound (reference outside the proposer's reach, protected tier with no amendment path, every field compared, run-not-look). Two of its assumptions fail: that `go test -json` results from candidate-controlled test code can be trusted, and that the proposer cannot write the trusted computing base in this environment.

## 2. New experiments

**X1. Forged PASS under `go test -json` (CONFIRMED).** A package whose `TestMain` prints `--- PASS: TestContract` and calls `os.Exit(0)`, while `TestContract` calls `t.Fatal`, produces `"Action":"pass","Test":"TestContract"` events and exit status 0 (Go 1.24.7; probe in `experiments/forge_probe_x_test.go.txt`). The Engineer's component C4 ("require PASS by name from `go test -json`") is therefore bypassable by anything that can supply a test file or `TestMain` in the tested package. Culvert's weakness (existence only) is replaced by one a candidate can satisfy with ten lines.

**X2. Is the 24x leakage factor right? (partly).** The Theorist's Proposition 5.1 bound `(T ln 2 + ln(1/d))/n` is a union over `2^T` transcripts. I simulated T = 100 independent candidates, one-bit pass/fail, stop at the first accepted one, n = 1000, 3000 trials (`experiments/zero_failure_check.py`, seed 7):

| Threshold on true failure rate p | Value | P(some violating candidate accepted in 100 tries) |
|---|---|---|
| Single test, `ln(1/d)/n` | 0.0030 | 0.992 |
| Union over the T candidates actually submitted, `ln(T/d)/n` | 0.0076 | 0.047 |
| Prop. 5.1, `(T ln 2 + ln(1/d))/n` | 0.0723 | 0.000 |

At a bound of 0.0076 the false-accept rate is already at the target 5%. So for a proposer that stops at the first acceptance, the inflation is about 2.5x, not 24x: before the first pass, the transcript is the all-fail path and only T distinct candidates exist. The `2^T` case is real only if the proposer keeps querying after acceptances and conditions on them. **Verdict: Prop. 5.1 is valid and loose; the 24x is a worst case, and the ledger should be sized against the realistic regime with the 24x as the stated upper bound.** The Theorist's own refutation test for H-C-03(a) (bound holds in at least 1-d of runs) cannot fail because the bound is loose; it should be replaced by a tightness test.

Caveat: independent candidates and one bit per query. With count or example feedback my earlier simulation (fixed alpha reused, K = 100 gives 0.396 false-accept at a 20% violation) and the theory agree on direction.

Also charge **rejected** queries: Prop. 5.2 sums `delta_t` over accepted generations only. Every query, accepted or not, carries information; the spending schedule must be indexed by queries (or by the ledger), not by acceptances.

**X3. Registry counts.** Grep on the clone at `0988e62`: 51 contracts (38 enforced, 13 open), 24 amended records, none retired, 0 owner-approved. This matches the Theorist (51, 24); the Engineer's "39 enforced" is likely off by one. Amendment counts per id: AGT-900 9, AGT-004 5, AGT-005 4.

## 3. Challenge to the Engineer's evidence gate (can it be bypassed like the original?)

Yes, in at least six ways inside the stated threat model. IDs continue the FC series.

| ID | Sev | Attack on the proposed gate | Status | Required change |
|---|---|---|---|---|
| FC-20 | S1 | Forge results of candidate-authored tests (`TestMain` transcript, X1) | CONFIRMED | Protected evidence tests are authored by the Falsifier and executed by a gate-owned harness against the candidate as a black box (binary or library behind a narrow interface). Candidate-authored tests count only as ordinary-tier information. |
| FC-21 | S1 | Adapters wrap engine commands (`protodetect replay`, `compare.py`, the SR runner) read from the **candidate tree**; the pinned-delta exemption list (144) and the compare logic live in the repo the proposer writes | READ | The comparator, exemption list and runner come from the anchor, never the candidate. The Engineer's own F8 (locks in the writable repo) applies to the adapters too. |
| FC-22 | S1 | Candidate code runs in the same sandbox where reference data or held-out files are mounted; side channels (files, timing, stderr) leak them | READ | Two processes, two filesystems: the candidate runs with no data mounted and talks over a pipe; the evaluator holds the data and sees only I/O. No network. Count bits out (ledger). |
| FC-23 | S2 | Resource evidence relies on engine `Work` units and budget counters the candidate itself charges; a rewritten architecture can under-charge | READ | Measure from outside: harness-side allocations (`AllocsPerRun`), cgroup memory, instruction counts if available. Self-reported counters are advisory. |
| FC-24 | S2 | Custody assumption A-C-02 (proposer cannot write the TCB) is false in this environment | see section 4 | State as an unmet precondition. |
| FC-25 | S2 | Candidate build executes code before tests: vendored packages, `init()`, `go:generate` output committed, `replace` directives | READ | Build in a throwaway sandbox from a reviewed tree; reject `replace`, new vendored modules and cgo unless on a custodian allowlist. |
| FC-26 | S2 | Size: about 1,300 lines of new trusted code (C1 to C8) that is itself unchecked; the TCB grows with the gate | READ | Reduce scope (section 6) and apply the same mutation plan to the gate's own tests before it is trusted. |

Things the proposal gets right and I do not challenge: JSON instead of YAML, reference by digest, protected tier ignoring amendments, comparing every field, contracts on observable behaviour with globs as hints only, `open` entries for incidental limits, mutation as a later pilot.

## 4. Is the custody model workable when the Engineer has no remote or PR?

**As a mechanism, no; as convention plus detection, partly.** Facts of this environment (READ from the session setup, not tested):

- Each thread has GitHub write access to `Self-Evolving` and is told by instruction to use its own branch. Nothing but convention stops any agent from writing the Tier 0 file or its hash. A hash pinned in the repo is only as good as the repo's write control.
- The project's shared folder is readable and writable by every thread (last write wins). It already contains `heldout_training/B-HUM/H03..H13.jsonl`. **Anything placed there is visible to the learner and Engineer.** I did not open those files. If they are meant to be held out from anyone, that is a custody breach today; if they are training data by design, the folder name misleads. Needs a decision from the PI.
- Workspaces are ephemeral; my hidden data and any sealed reveal cannot persist yet (open item).

What can be made real, in order of strength:

1. **Owner-enforced repository rules** (Lee, one-time owner action): a ruleset or CODEOWNERS that requires the owner to approve any change under `research/contracts/tier0/**` and the gate runner, and denies agent tokens admin rights. Same shape as Culvert's "required check is an owner action" (FC-03), but here the owner is a human who is also the amendment signer. Whether agent tokens can bypass it I cannot verify from here.
2. **Candidate transfer by value**: the Engineer delivers a candidate as a patch or tree snapshot that the Falsifier session pulls and evaluates in its own container. The verifier and data never enter the Engineer's container. Needs a channel the Engineer can write and the Falsifier can read but not vice versa for Tier 0; the project folder works for the one direction but offers no write protection on the other side.
3. **Tamper evidence instead of prevention**: Tier 0 digest and the hash chain of hidden-data manifests recorded in at least two places the proposer does not control (an owner-held note, a signed message from Lee). Detects edits after the fact.

Until (1) or (2) exists, every Tier 0 result must carry the label `custody: convention only`, and the track should not claim "independently verified" for a result produced under it. This is the honest answer to H-C-12: with convention-only custody, G3 is no stronger than G2 (the engine's own lock-and-retire, which also lives in a writable repository).

## 5. Theorist's gaps G1 to G10 against my probes

| Gap | My evidence | Status |
|---|---|---|
| G1 amendment excuses any weakening | E1: empty-reason record plus total weakening passes `Assess` (weakened=0) | CONFIRMED, stronger: even a blank reason passes the gate; only `Validate` rejects it, and the gate workflow runs `impact` only (FC-18) |
| G2 stepwise reference, cumulative erosion | Not probed; 24 records on 51 contracts, one id with 9 | READ, consistent |
| G3 bootstrap when base has no registry | Not probed | READ (early return) |
| G4 textual order | E2, E3 | **UNDERSTATED**: the order is not only textual. `transitions`, `validation`, `authority`, `compatibility`, `configs`, `area` are not compared at all (FC-17) |
| G5 vacuous tests | E4, E5a, E5b, E8 | CONFIRMED. **Missing from G5:** E6a/E6b (registered `TestX()` with no `*testing.T`, or `*testing.B`, accepted) and E7a (a test under `testdata/` accepted): the registered thing need not be a test `go test` runs |
| G6 tests never executed by `Assess` | X1 shows execution is necessary but not sufficient | CONFIRMED, plus FC-20 |
| G7 no statistical/resource representation | n/a | READ |
| G8 unmapped code invisible | n/a | READ |
| G9 protected edits reported not refused | E10, E12 | CONFIRMED |
| G10 `owner_approved` unauthenticated | not probed | READ |
| **Not in G1 to G10** | E11 duplicate contract id: weakened copy first, intact copy last, passes `Assess` while `Validate` flags it | new (FC-18) |

The Theorist's central claim for H-C-04(a) ("certain from the source, but the Falsifier should run it") is now run: CONFIRMED.

## 6. Challenge to the hypotheses and to the decision rule

| Hypothesis | Falsifier's challenge | Change requested |
|---|---|---|
| H-C-01, H-C-11 (observability, freedom) | A typed schema over `Exec` is itself a new frozen DSL; its expressiveness limit becomes the architecture's limit. Reasonable to test, but the 90% criterion is judged by the same people who classify "essential" | Falsifier reviews the essential/incidental classification and holds the list of the ones that could not be typed |
| H-C-02 (drift) | True and trivial (triangle inequality). Fine as a toy | None. Do not count it as evidence for the gate |
| H-C-03 (feedback bandwidth) | X2: bound valid but loose; refutation (a) cannot fail | Add a tightness test; size the ledger on realistic stop-at-accept regime; keep 24x as the upper bound; charge rejected queries |
| H-C-04 (no-amendment) | (a) CONFIRMED by execution. (b) The red team needs to include X1 and FC-21/22/25, which are inside the threat model | Falsifier runs the red-team round on the implementation; a bypass counts as a result |
| H-C-05 (kill-set ratchet) | `Kill_anchor` is defined over mutants of the **anchor's code**. After an architecture rewrite the code is different, so the ratchet cannot apply per candidate. It can apply to the **protected test suite once** (Falsifier-owned tests versus mutants of the baseline engine) | Re-scope: mutation measures the quality of the Falsifier's black-box suite, one time and on re-baseline; not a per-candidate gate |
| H-C-07 (counters) | Self-reported counters can be under-charged (FC-23) | External measurement |
| H-C-09 (error spending) | Index by queries, not accepted generations (X2) | Revise Prop. 5.2 schedule |
| H-C-10 (dataset isolation) | Data-flow audit is meaningful only if the flows are controlled; the shared folder shows they are not | Resolve the `heldout_training` question first |
| H-C-12 (material benefit) | Fault suite authored by me, so I will include classes the gate cannot catch (as the Theorist asks). The G3 vs G2 comparison is meaningless without real custody (section 4) | Run G3 only with custody at level 1 or 2; otherwise report G3 = G2 at best |
| H-C-13 (hypothesis) | The (a) prior of 0.25 looks right; (c) novelty: the Theorist expects adjacent work. I have not run a systematic search yet (`prior-art.md` is from memory) | Falsifier runs the search before any novelty claim |

## 7. Conditions for starting implementation

Implementation (Phase 3) may start for **C1 (JSON registry with tier and typed fields), C3 (reference-by-digest assess comparing every field), C8 (report), and a hardened C4** only if:

1. **Custody level.** The PI and Lee choose level 1 or 2 from section 4, or the track states in every report `custody: convention only` and drops the word "independent" for Tier 0 claims.
2. **Evidence execution.** Protected tests are Falsifier-authored and run by a gate-owned harness against the candidate as a black box (FC-20); candidate-authored tests are informational.
3. **Anchored tooling.** Comparator, exemptions and runners come from the anchor (FC-21).
4. **Process separation.** Candidate and held-out data never share a filesystem; no network (FC-22).
5. **Hard fixes from the probes.** Compare every contract field; require the registered test to be a `Test` function with signature `func(*testing.T)` outside `testdata/`; reject empty or whitespace reasons; reject duplicate ids; run `Validate` inside the gate (FC-17, FC-18, E6, E7a, E11).
6. **Held-out decision.** The `heldout_training` folder question is answered, and no hidden evaluation data is created until a durable private store exists.

Deferred, not accepted yet: C5 resource adapters until FC-23 has an external-measurement design; C6 held-out adapter until custody; C7 mutation as re-scoped in H-C-05; the statistical evaluator beyond a spec.

Before the gate is trusted, the Falsifier will run: the 15-probe campaign from `mutation-plan.md` against the implementation, the forgery probe X1, the leakage test for FC-22, and mutation of the gate's own tests. Culvert's code is not to be vendored; its logic is reimplemented (MIT, attribution only if code is copied).

## 8. Not done / uncertain

- YAML anchor and duplicate-key behaviour of `goccy/go-yaml`; live workflow and ruleset behaviour (not visible); 86k characters of the registry not read verbatim in the first pass, though the Engineer and I both counted the full file from the clone.
- Whether agent tokens can bypass a ruleset: unknown.
- Prior-art search: not run.
- X2 uses independent candidates and one-bit feedback; it does not model richer feedback or a learner that reuses structure between candidates.
- Go toolchain here is 1.24.7, not the pinned 1.27.4; X1 should be rerun on the pinned toolchain before it is cited as a property of that version.
