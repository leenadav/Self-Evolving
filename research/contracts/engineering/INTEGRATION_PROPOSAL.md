# Integration proposal (revision 2): the smallest evidence gate

Author: Engineer (Sonnet 5.5). Date: 2026-11-28. Status: **proposal only. Nothing is implemented, and nothing is implemented until the Falsifier's review of this design is complete and the PI approves.**
Companion to `ASSESSMENT.md`. Revision 2 folds in the Falsifier's probe results (PR #8, `research/contracts/falsification/source-assessment.md`) and the Theorist's reading (PR #10, `research/contracts/theory/`), and replaces revision 1's roughly 1,300-line design with a smaller one.

> **Superseded in part by `VERIFICATION_ARCHITECTURE.md` (draft 2), after the Falsifier's design review.** Corrections: protected evidence is black-box and gate-authored, so any use of candidate-supplied `go test -json` results is withdrawn (forgeable, X1); resource counters are measured by the gate, not self-reported; mutation is a one-time measure of the Falsifier's suite, not a per-candidate gate; the error budget is charged per query, accepted or rejected; the 24x leakage factor in section 5 is a worst case, about 2.5x for a proposer who stops at the first acceptance; and every Tier 0 result carries `custody: convention only` until Lee provides enforced custody.

**What I am not deciding.** Acceptance criteria, thresholds, hidden data, the protected invariant list, the feedback budget and who signs an amendment belong to the Falsifier and the custodian. This document specifies mechanism, and in section 5 proposes limits for the Falsifier to accept, change or reject.

## 1. Does any Culvert code need importing? No.

Decision: **import zero lines of Culvert code.** Reasons, each from evidence rather than taste:

1. The Falsifier executed the checker's exported `Assess` and `Validate` on planted inputs and confirmed every gap I had only read: E1 (an `amended` record with an *empty* reason passes, because `Assess` never checks the reason and the gate workflow runs `impact` only, not `validate`; this is worse than I stated in `ASSESSMENT.md`), E2 and E3 (forbidden transitions and `validation` are not compared), E4 and E8 (an emptied or early-returning test passes), E5a/E5b (a helper or an aliased `Skip` evades the skip scan), E6 and E7a (a "test" that `go test` never runs passes), E10 and E12 (the checker, workflow and `protected` list can be edited and only get *recorded*), E11 (a duplicate id lets a weakened copy shadow the base one). FC-19 is the decisive one for a self-evolving engine: a merged edit to the checker lowers the gate for every later change.
2. What is good in the checker is an *idea*, and each idea is smaller than its code: the trusted checker treats the candidate as data and never runs candidate code on the trusted side; the reference is not edited by the change under review; unknown fields fail closed; undecided behaviour has a status that is explicitly not a rule (`open`).
3. The engine already has the pieces Culvert would add, and they are stricter at the point that matters (Theorist finding C-1): `tools/check_security_requirements.py --run` requires each named test to *run and PASS* and pins the id set in a lock with retire-by-flag; `tools/contract_check.py` classifies schema and CLI changes as breaking or reported-only; frozen-answer parity replays 7474 cases; `.claude/hooks/guard.py` stops agent-side actions.
4. Licence: with no code copied there is no MIT notice to carry and no licence question for `Self-Evolving` to settle for this track. (The Theorist wrote that both repositories have one owner; I could not verify that, and nothing depends on it.)
5. The design below avoids the dependency that Culvert's registry would add (`goccy/go-yaml`) and keeps Go offline and vendored.

What is *not* a reason: Culvert being poor. Its threat model is honest humans making explicit changes. This track's proposer may optimise against the gate (Falsifier FC-14), which Culvert does not claim to handle.

## 2. Design principles (unchanged in spirit, now tied to the evidence)

1. **The trust anchor is a set of digests held outside every path the proposer can write** (Theorist Prop. 6.1; Falsifier custody model). Not the merge base, not a file in the repository (FC-05, FC-19).
2. **Protected criteria are compared by digest, whole.** There is no weakening classifier for Tier 0: if the protected file, the runner, the evidence tools or the data manifest differ from the anchored digests the gate does not run. This removes the whole class E1/E2/E3/E10/E11/E12 by construction, with no per-field comparison to get wrong.
3. **Evidence is produced by anchored tools run on the candidate, never by tools or tests the candidate supplies.** A test file in the candidate tree can be emptied (E4, E8). So the protected evidence is black-box: the candidate is *built* and *driven* through its public boundary (`protodetect replay`, the `go/detector` facade), and the cases, comparison scripts and expected answers come from the anchor.
4. **In-package unit tests are Tier 1, advisory.** If an architecture change removes or restructures a package, its tests are incidental (assessment 7.3). They still run and are reported, but cannot pass or fail a protected invariant. This is what keeps contracts off the internal structure (brief section 4; FC-08, FC-09).
5. **Evidence kinds are labelled** CHECKED, STATISTICAL or PROVED (FC-13); default CHECKED. The runner never writes "proved".
6. **Amendment of a protected invariant is a new anchor issued by the custodian**, not a record in any tree the proposer writes. In-tree records may only annotate (FC-01).

## 3. The gate (AG, the anchored gate; it is the Theorist's G3 in H-C-12)

```
 Custodian-held (proposer cannot write; read only by the runner)        Proposer side
 ----------------------------------------------------------------      ----------------
 anchor.json   digests of: protected.json, runner binary,              candidate source tree
               evidence tools, frozen cases, hidden-data manifest         (clone of 352b00c + changes)
 protected.json   implementation-free guarantees (Falsifier text)       public: invariant statements,
 evidence tools   pinned copies of compare.py, replay driver              dev data, dev gate
 hidden data      never in a repo; only hashes committed
```

Runner steps, each fail-closed:

1. Verify the digests in `anchor.json` against the files it names. Mismatch: stop, return `NOT_EVALUATED` (never a pass).
2. Copy the candidate tree into a fresh sandbox: read-only source, no network, no secrets, fresh state per run, CPU and wall limits. Build it with the pinned toolchain (`go1.27.4`, vendored, offline).
3. Run the anchored evidence adapters against the built binary:

| Adapter | Evidence | Protects (assessment 7.1) |
|---|---|---|
| `parity` | replay of anchored frozen cases through the candidate, compared by the anchored `compare.py`, with the Falsifier's essential/incidental split of answers | EG-1, EG-2, EG-7 |
| `safety` | the engine's SR-style behaviours re-expressed as black-box inputs: ambiguity gives unknown, hints never establish, budgets end in `budget_exhausted`, invalidation is sticky | EG-3, EG-4, EG-5, EG-8 |
| `hostile` | fuzz corpus and time-limited fuzzing through the public boundary; crash, hang and budget checks | EG-6 |
| `leak` | the existing no-secrets scan on outputs | EG-9 |
| `differential` | authoritative output byte-identical with the experimental flag off and on | RG-1 |
| `resource` | deterministic counts only: allocations per flow, retained bytes, scaling slope against input size, measured by an anchored benchmark driver; wall time reported to the Falsifier, never gated (Falsifier A8, FC-11) | EG-5 |
| `heldout` | interface only: the Falsifier supplies it; the Engineer never sees the data or the implementation | A2, A6, A7 |
| `mutation` | the Falsifier's own tool and mutant set, run against the Tier 1 tests that cover Tier 0 code; custodian-side | FC-04, FC-07 |

4. Write a **full report** (per case, per mutant, timings) to a custodian-only location, and emit the **limited result** of section 5 to the proposer.

**Size and form.** One Go program, standard library only (so `crypto/ed25519` is available if the custodian wants signed anchors; Python's standard library has no signature primitive), about 400 to 500 lines plus about 100 lines per adapter that wraps an engine command. Estimate, not a measurement. It lives under `research/contracts/`, outside both original repositories, and the engine repository is not modified. If the Falsifier prefers Python 3.9 to match `tools/`, the only loss is signed anchors; the custodian can instead publish anchors from a store the proposer cannot write.

**Deliberately deferred** (each needs a decision or data I do not have): the typed field-wise order for Tier 1 (Theorist extension 2; no Tier 0 need, since Tier 0 is by digest), the detector registry for collision contracts (extension 6, only when variants B to D add routes), the statistical evaluator (it lives on the Falsifier's side), mutation at scale, anything that needs the durable private store.

## 4. How the gate answers the Falsifier's objections (so they can attack it)

| Objection | Answer in AG | Residual |
|---|---|---|
| FC-01 self-serve amendment | Tier 0 has no in-tree amendment path; change means a new anchor | Custodian key or store compromise |
| FC-02 registry unprotected | The protected file is not in any proposer tree; digest-pinned | Custody (open item) |
| FC-03 required check set outside the tree | The gate is the only route by which a candidate is *accepted* in the research clone; a ruleset monitor is a custodian task if the work ever moves to GitHub | Not solvable from the Engineer lane |
| FC-04, FC-06, FC-07 hollow or evaded tests | Protected evidence does not use candidate tests; Tier 1 tests are judged by the Falsifier's mutants and by execution (run and PASS by name), not by AST | Mutant coverage; equivalent mutants |
| FC-05, FC-19 self-hosting trust chain | Runner, tools and data are anchored and never built from the candidate; a change to the runner is a new anchor | Same custody |
| FC-08 unmapped code | Contracts bind the I/O boundary, so no code-glob mapping exists to evade | A candidate that detects the harness; canary inputs and hidden data mitigate |
| FC-09 contracts freeze the implementation | Only implementation-free guarantees in Tier 0; incidental items are listed in `protected.json` as `open`, not enforced | The essential/incidental split is a judgement the Falsifier and Lee make |
| FC-10 adaptive reuse of held-out data | Query ledger and error-spending schedule held by the runner (section 5) | Hidden-data volume is a binding resource |
| FC-11 noisy resources | Deterministic counts only | Counts may not capture all cost |
| FC-12 licence | No Culvert code | none |
| FC-13 proof versus validation | Evidence label per invariant; runner cannot emit PROVED | none |
| FC-14 feedback optimisation | Section 5 | Residual leakage is bounded, not zero |
| FC-15 intermediate states | The gate is per candidate tree digest, and a candidate is judged against the anchor, not against its predecessor, so a weaken-then-restore pair is not accepted on the strength of the restore | Candidates between gate runs are never accepted |
| FC-16 owner attention | Tier 0 is small and stable; everything else is automated evidence | Size of Tier 0 is the Falsifier's call |
| FC-17, FC-18 uncompared fields, `validate` not in the gate | No field comparison and no separate validate step: one run, one digest set | none |

## 5. Gate-feedback limits: what the proposing agent may see

Reason this section exists: a gate whose answers can be queried is a function the proposer can optimise against. With one bit per query, at most `2^T` distinct candidates can ever be submitted after `T` queries, giving a failure-rate bound of `p <= (T ln 2 + ln(1/delta)) / n` (Theorist Prop. 5.1). The Theorist's illustration: `n = 1e5`, `T = 100`, `delta = 0.05` gives 7.2e-4 against 3.0e-5 for one non-adaptive test, a factor of 24. The Falsifier's simulation (alpha-budget-simulation.md) shows a nominally valid 5% test passing a truly violating change about 40% of the time at K = 100 reuses of one hidden set. Richer feedback is worse: a score, a count or a failing example has more than one bit per query.

**Proposal for the Falsifier to accept, change or reject** (the numbers T, n and delta are theirs):

| Channel | Proposer may see | Proposer may **not** see |
|---|---|---|
| Public (any time) | The text of each Tier 0 invariant and its evidence label; the dev data and a **dev gate** that mirrors the black-box adapters on dev data with full detail (which case, which family, diffs) | The hidden data, the mutant set, canary inputs, the protected file's thresholds beyond what the invariant text states, runner internals beyond its source if published |
| Dev gate | Everything, because it spends nothing. A pass on dev data **never** counts toward acceptance | n/a |
| Acceptance gate, per submission | One overall result in {`PASS`, `FAIL`, `NOT_EVALUATED`} and, only if the Falsifier allows it, one boolean per Tier 0 invariant | Which case, family or mutant failed; any count, margin, score, p-value or "how close"; timing finer than a coarse bucket; the runner's stderr; any text derived from hidden data or candidate output |
| Budget | A running count of queries left in the current generation | The ability to reset or reorder the count |

Mechanism rules (all in the runner, outside the proposer's reach):

1. **Query ledger and error spending.** Each acceptance-gate evaluation of a hidden set spends from a pre-registered budget (`delta_t = delta / (t(t+1))` or alpha-investing; Falsifier's A6). When the budget is spent the set is retired and replaced, not reused. The ledger lives with the runner.
2. **Duplicates are free, near-duplicates are not.** The same candidate tree digest returns the cached answer without spending budget. A one-line change is a new candidate and spends.
3. **Per-invariant booleans cost bits.** Releasing them raises the bits per query from 1 to the number of invariants; the budget must be charged accordingly. My recommendation is overall result only on the hidden set and booleans only from the dev gate.
4. **Candidate output is never relayed.** The runner reads the candidate's verdicts as structured fields, compares them itself and discards everything else, so a candidate cannot smuggle hidden data into its output. No candidate stdout or stderr from a hidden run is returned.
5. **No channel other than the answer.** Fresh sandbox per run, no network, no shared writable state across runs, runner output padded and bucketed in time. Candidates run on hidden inputs in a sandbox that holds no copy of the hidden data other than the one input being processed at that time.
6. **`NOT_EVALUATED` never leaks.** An infrastructure error or a digest mismatch returns the same shape as any other result, charged to the budget, so it cannot be used as a free oracle.
7. **The Falsifier, not the proposer, sees full reports.** Failures are diagnosed by the Falsifier and described to the proposer only in terms of public data (for example "reproduce on dev case 14").

Open for the Falsifier: the budget T and its charge for booleans, the retirement rule, the time bucket size, and an information-leak experiment (bits per query, an optimiser with a query budget, measured advantage) as the Falsifier already planned. I can supply a simulated gate for that experiment without any real hidden data.

## 6. What the first slice covers

Only what exists today, so it is regression and safety, not accuracy: EG-1 to EG-9 and RG-1 as in section 3, on dev data plus the anchored frozen cases. **Not in the first slice:** statistical guarantees (blocked on the durable private store and the alpha budget), proofs, mutation at scale, wall-clock performance, hidden-data evaluation.

## 7. Phasing

| Phase | Content | Entry condition |
|---|---|---|
| 0 | Re-create the isolated clone from `352b00c` (copy, remote removed, tree hash recorded by the Falsifier). The path named in PR #2 does not exist in this container. No code | can run now |
| 1 | Falsifier reviews this design and the feedback limits; Theorist checks the Tier 0 / Tier 1 split against the theory | in progress |
| 2 | Custodian decisions: where the anchor lives, who may issue a new one, whether anchors are signed | needed before any build; open since the held-out-store item |
| 3 | Build AG (runner plus `parity`, `differential`, `hostile`, `leak`, deterministic `resource`) in the isolated environment | PI approval after 1 and 2 |
| 4 | Falsifier red-teams AG with the E1 to E12 attacks re-aimed at it plus FC-19 and the feedback experiment | AG built |
| 5 | `heldout` and `mutation` hooks; statistical evaluator | durable private store exists; phase 4 clean |

Phase 1 of revision 1 (running Culvert's checker on planted inputs) is **done by the Falsifier** and is dropped here. Rollback at any phase: delete the clone and `research/contracts/`; neither original repository is touched.

## 8. Where I disagree or am unsure

- **Typed contract order.** The Theorist proposes unifying the existing mechanisms under one typed order. For Tier 0 I think digest equality is enough and a typed order is unnecessary; for Tier 1 it may help. I would build Tier 0 first and let the Theorist's hypothesis H-C-06 decide whether Tier 1 needs more.
- **Black-box only for Tier 0** costs some sensitivity (an internal defect that does not change an observed output is invisible). Tier 1 tests plus mutation are the compensation; the Falsifier should say if that is enough.
- **Anchor custody** is a hard dependency I cannot satisfy from the Engineer lane. Until it exists AG would give *procedural* independence only, and the report must say so.
- **Resource counts** depend on the benchmark driver being in the anchor; allocation counts are reproducible on this VM, instruction counts may not be available.

## 9. Does the approach materially improve the research? (Engineer's view, for the PI)

Yes, but through custody, anchoring and bounded feedback, not through Culvert. The gate turns "the learner may not control its judge" into a mechanism and gives the section 6 hypothesis of the brief a testable form: a candidate change either arrives with independent evidence or it does not. If the Falsifier's review finds the existing gates sufficient as evidence producers, AG shrinks to the runner, the anchor and the feedback limiter. I would accept that smaller result. I make no novelty claim; the Theorist owns that assessment.

## 10. Decisions needed

1. Falsifier: accept, change or reject the Tier 0 / Tier 1 split, the digest-anchor design (section 3), and the feedback limits (section 5), including T, n, delta and whether per-invariant booleans are released.
2. Custodian (Lee, via the PI): where the anchor lives and who may issue a new one; signed anchors or not; a durable private store for hidden data.
3. PI: approve phase 0 now and decide whether AG is worth building after phase 1.
