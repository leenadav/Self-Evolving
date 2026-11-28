# CONTRACT THEORY: guarantees that survive architectural change (Theorist, draft 1)

Track: Contract-Governed Architecture Evolution. Scope: theory only. Nothing here is implemented, and nothing here
modifies `KidCarmi/Culvert` or `leenadav/protocol-detector`. Grounding: Culvert `internal/contracts/contracts.go`,
`docs/engineering/PRODUCT-CONTRACTS.md` and the gate workflow at `0988e62`; engine facts from `research/engineering/BASELINE_REPORT.md`
(protocol-detector `352b00c`). Status tags: **[T]** a mathematical statement that follows from stated definitions,
**[M]** a modelling choice open to challenge, **[E]** an empirical claim that must be measured.

## 0. The one-paragraph position

A contract worth protecting is a predicate over the *externally observable behaviour* of a detector, never over its internals.
Because it is stated over observables, an architecture can be replaced wholesale and the same contract suite is still
well-posed. What the suite can establish is graded (§7): from "the checker ran" up to "proved for all inputs of a model".
Most contracts here are at the *statistical* rung, so a guarantee is a confidence statement about a named distribution,
and it degrades with every adaptive query the proposing agent makes. Protection against weakening needs more than
an amendment record: it needs a *separation of authority* (§6), because a gate whose inputs the proposer can write
cannot constrain the proposer (Proposition 6.1).

## 1. Observable behaviour

**Definition 1 (detector).** A detector is a deterministic function `D : I -> O` together with a cost map
`c_D : I -> N^k` (work counters: RE2-style instruction counts, allocations, retained bytes, bytes inspected).
`I` is the set of bounded *flow inputs*: a configuration `g` and, per direction, the ordered chunks the engine is
fed (IPv4, first-message oriented, bounded by the engine's byte budget). `O` is the *wire output*: the verdict
class, family id, reason code, evidence strength and scope, as defined by the engine's closed vocabularies.

**Definition 2 (contract-relevant projection).** `pi : O -> O_pi` discards fields declared incidental (free text,
event ordering inside one message, internal counters). A contract is evaluated on `pi(D(x))` only. The
choice of `pi` is itself part of the protected specification (it decides what is allowed to change).

**Definition 3 (harness boundary).** The *contract executor* is a fixed black-box interface `Exec(D, x) -> (pi(D(x)), c_D(x))`
(for the engine: the `protodetect replay` JSON path or the `go/detector` facade, the Engineer chooses). Contracts may mention
only `Exec`. A candidate architecture is admissible iff it implements `Exec`. **[M]** This is where "do not
constrain internals" is made precise: anything not visible through `Exec` is free by construction.

*Consequence [T]:* the contract suite is invariant under any internal change (dispatch, signature format, parser
organisation) that preserves `Exec`. It is not invariant under changes to `pi` or to `Exec`; those are
changes to the specification and fall under §6.

## 2. Classes of contract

| Class | Form | Evidence it can have | Example (candidate, to be confirmed by the Engineer against the engine docs) |
|---|---|---|---|
| **S** safety, universal | `forall x in I_prot: phi(x, D(x))` | counterexample refutes; no finite sample proves | determinism; no panic; closed output vocabulary; no verdict beyond the byte budget |
| **P** preservation | `d(D', D0) = 0` on a protected region `P`, or `D'` refines `D0` on `P` | exact on a finite fixture set; statistical on a generated region | frozen-answer parity (7474 of 7474 at `352b00c`) |
| **E** statistical error | `Pr_{x~Q}[bad(x)] <= alpha` with confidence `1-delta` | upper/lower confidence bound on a *named* `Q` | per-family false-positive rate on an independent negative set |
| **R** resource | `c_D(x) <= B(x)` for all `x` (worst case) or a statistical bound on wall-clock | exact for deterministic counters; stochastic for time | RE2 instruction caps; retained bytes per flow; p99 feed cost |
| **N** non-interference / collision | `claims(d_new) ∩ claims(d_old) = ∅` on a region | decidable for regular languages; sampled otherwise | a new rule never fires on traffic an existing family already identifies |
| **G** progress (benefit) | `lower_bound(utility(D') - utility(D)) > 0` | statistical only; cannot be refuted in finite time | recall gain on an independent set of unseen families |

Alpern and Schneider's safety/liveness split applies in spirit: classes S, P, E, R, N are *safety-like* (a bad outcome is
witnessed by a finite object, a mismatch or an over-budget input), so a single trustworthy counterexample rejects a
candidate. Class G is *progress-like*: acceptance needs positive statistical evidence, and the absence of evidence is
not rejection but "inconclusive". The gate therefore has an asymmetric rule: reject on one valid witness of S, P, N, R-worst-case;
accept only on a lower confidence bound for G and upper bounds for E.

## 3. Refinement, equivalence and the right order on verdicts

**Verdict order [M].** Let `V` be the verdict classes. Write `u` for an `unknown` verdict with reason `no-dispatch`
(the *residual*). Define `v1 ⊑ v2` ("v2 is at least as informative and consistent with v1") when `v1 = v2`, or
`v1 = u` (no-dispatch) and `v2` is any identified verdict. No other pair is ordered. Then:

- **Observational equivalence on `P`:** `D'(x) = D0(x)` for all `x in P` (after `pi`).
- **Conservative extension on `P`:** `D0(x) ⊑ D'(x)` for all `x in P`. The detector may answer where it previously
  declined, never contradict an earlier answer. This is the repository's existing additive-only rule for synthesised content, stated as an order.
- **Region deviation:** `D'(x) ≠ D0(x)` is allowed only for `x in Delta`, an *explicit, owner-approved* set (the engine
  already has such a mechanism: 144 documented, pinned parity deltas, per the Engineer's baseline). Deviation is never silent.

**Proposition 3.1 (transitivity) [T].** Exact equivalence and conservative extension on a fixed `P` are transitive:
`D0 ⊑ D1 ⊑ D2` on `P` implies `D0 ⊑ D2` on `P`. Chains of exact steps cannot drift.

**Proposition 3.2 (approximate agreement accumulates) [T].** For a distribution `Q`, `d_Q(f, g) = Pr_Q[f(x) ≠ g(x)]` is a
pseudometric. If each accepted step satisfies `d_Q(D_{t+1}, D_t) <= eps_t`, then `d_Q(D_T, D_0) <= sum_t eps_t`.
A gate that compares only to the immediate predecessor (a *stepwise* gate) allows total drift `T*eps`, and the bound is
tight (a chain that moves a different `eps`-mass slice each step). A gate that compares to a pinned *anchor* `D_0`
bounds drift by its own threshold regardless of `T`. **Consequence: the reference of every preservation contract
must be the anchor, not the base revision of the latest change.** (Culvert's gate uses the base revision, a stepwise reference; see
CULVERT_ASSESSMENT.md §3, finding G2.)

**Anchoring costs something.** Comparing to `D_0` forbids correcting `D_0`'s mistakes. The fix is not a looser anchor but
an explicit `Delta`: improvements are *declared regions* and each one is contract-checked as a separate claim. That is how
the "do not turn limitations into permanent contracts" requirement is met: an incidental limitation is simply not
in `P`, and a mistaken answer inside `P` is released by an owner-approved entry in `Delta`.

## 4. Essential, incidental and undecided behaviour

Partition the behaviour of `D_0` (this is a *classification task*, and classification is the authority question of §6, not the learner's):

- **E (essential):** a customer or the product owner would defend it. Candidates: determinism; bounded work and memory;
  never panics; "prefers `unknown` to a guess" expressed as a certified false-positive bound (not as the mechanism);
  closed output vocabulary with additions allowed and renames forbidden; non-regression on frozen answers modulo `Delta`.
- **I (incidental):** a consequence of the current implementation. Candidates: the hand-written first-byte dispatch table and the
  24-byte lookahead, parser organisation, the signature DSL's seven-literal floor, the facade's four-family profile, IPv4-only scope as a *design*
  (it is a stated product limit, not a guarantee).
- **U (undecided):** behaviour nobody has decided (for example the boundary between `malformed` and `unknown` on corrupt input).
  U maps onto Culvert's `open` status: recorded, not enforced, never claimed as a rule.

**Principle of the right level [M].** When a mechanism protects a property, protect the property. The seven-literal floor is a mechanism that
implies a specificity floor of about `2^-45` for a rule that matches only a seven-byte literal (H-T-05). The essential contract is
"certified false-positive upper bound `<= alpha` on the uniform null and on an independent negative set". Variant C (bounded matching without the
floor) is then *admissible exactly when it supplies that certificate by another means*. This is the same sentence as the project rule "replace safety
restrictions, do not remove them", now stated as a contract.

## 5. Statistical contracts and what adaptivity does to them

**Zero-event bound [T].** If `n` i.i.d. draws from `Q` show no failure, the one-sided exact (Clopper–Pearson) upper bound at confidence
`1-delta` solves `(1-p)^n = delta`, so `p <= 1 - delta^{1/n} <= ln(1/delta)/n` (rule of three: `3/n` at 95%). To certify
`p <= 1e-9` at 95% needs about `3.0e9` clean draws from `Q`. That is why contracts on rare events need a stated `Q` and a budget, and why an unreachable
`n` makes a claim *inconclusive*, not true.

**Proposition 5.1 (leakage bound by transcript length, corrected in round 3) [T].** Let the proposing agent interact with the held-out set `H` (`|H| = n`)
only through `T` gate queries, each answered with one bit, and let each candidate be a function of the training data, the proposer's own randomness and the earlier answers.

- **(a) Stop-at-first-accept gate (the gate's normal use).** The certificate attaches to the first candidate accepted. Every earlier answer was *reject*, so
  conditional on the proposer's randomness the candidate sequence is fixed in advance: at most `T` distinct candidates can be certified. A union bound gives, for an
  accepted candidate with zero observed failures, `Pr[true failure rate >= p] <= T (1-p)^n <= T e^{-pn}`, hence with probability `>= 1-delta`:
  `p <= (ln T + ln(1/delta)) / n`. This is the same as testing each query at `delta/T` (per-query Bonferroni indexing).
- **(b) Feedback on every candidate, accepted or not, with a later candidate chosen using those bits** (for example a screening set whose pass/fail the proposer sees repeatedly,
  then certification on the same set). The transcript is up to `T` bits, so up to `2^T` candidates: `p <= (T ln 2 + ln(1/delta)) / n`. This is the worst case, and it is the case to avoid by design.

Worked arithmetic (an illustration, not a measurement): `n = 1e5`, `T = 100`, `delta = 0.05`. Case (a): `(4.6 + 3.0)/1e5 = 7.6e-5` against `3.0e-5` for one non-adaptive test, a factor of **2.54**.
Case (b): `7.2e-4`, a factor of 24. **Round 2 of this document stated 24 as the headline; that was the case (b) bound applied where case (a) holds, and it was wrong for the intended gate.** The Falsifier's
per-query indexing (review item X2) is the correct figure for case (a). The *design lesson* is stronger than the number: the gate must be stop-at-first-accept with a one-bit answer, and any additional feedback
(a score, a count, the failing example, a pass on a screening set) moves it towards case (b) or beyond: revealing a failing example can reduce the effective search space to near zero. The standard remedies (reusable holdout via noise,
Dwork et al. 2015; the Ladder mechanism, Blum and Hardt 2015) trade accuracy for budget. A fresh held-out pool per accepted generation is the cleanest and the most expensive.
**[T]** (union bound) **[M]** (the candidate-count argument assumes the proposer cannot observe `H` by any other channel; this is the isolation assumption A-C-04, and that every answer is exactly one bit and independent of anything but accept/reject).

**Proposition 5.2 (error spending) [T].** Index the spending by *query*: with a budget of `T_max` queries on a hidden set and family-wise level `delta`, test query `q` at `delta_q = delta / T_max`
(this is case (a) above). The zero-event sample needed is `ln(T_max/delta)/ln(1/delta)` times that of a single test: **2.54 for `T_max = 100`, `delta = 0.05`**. If the same hidden set is reused over several accepted
generations the query count adds up (`T_max` is the total), and the factor grows as `ln(T_total/delta)/ln(1/delta)`; a fresh set per generation keeps it at 2.54 per set. Round 2 indexed by generation
(`delta_t = delta/(t(t+1))`, 2.57 at `t = 10`); the two numbers are close but the per-query form is the one that matches the gate's actual accounting and is adopted. (Alpha-investing, Foster and Stine 2008, and
"Learn then Test", Angelopoulos et al. 2021, are the multiple-testing frameworks to evaluate; fixed-sequence testing is cheaper when the order of candidates is pre-registered.)


**Statistical contracts are claims about `Q`.** A bound on `Q` says nothing about traffic outside the support of `Q`. Every E-class contract
must name `Q` (generator, source families, implementations, sessions), the stratification, the sample size and the held-out status. Under covariate shift
the claim is void, not weakened. The existing dataset rules (unit of independence = distinct source, not flow, A-03 of the Phase A theory)
carry over unchanged and apply to the gate's data.

## 6. Monotone protection and separation of authority

**Definition 6 (contract order).** For contract sets `C, C'`, write `C' ≽ C` ("`C'` is at least as strong") iff
`Mod(C') ⊆ Mod(C)`, where `Mod(C)` is the set of detectors satisfying `C`. A *monotone evolution* of the protected tier
`Pi` is a sequence with `Pi_{t+1} ≽ Pi_t`. Strengthening is free; weakening is the thing to control.

For typed fields the order is decidable per field **[M]**:

| Field | `C' ≽ C` iff |
|---|---|
| error bound `alpha` | `alpha' <= alpha` |
| confidence `delta` | `delta' <= delta` |
| protected region `P` | `P' ⊇ P` |
| resource bound `B` | `B' <= B` pointwise |
| deviation set `Delta` | `Delta' ⊆ Delta` |
| evidence rung (§7) | `rung' >= rung` |
| required held-out size `n` | `n' >= n` |

Free-text invariants have no decidable order; any edit is *treated as* a weakening (fail-closed), which Culvert's checker already does. This is
conservative: it also flags strengthening. A typed schema removes that false alarm for strengthening, and that is its only role (H-C-06).

**Proposition 6.1 (no self-authorisation) [T].** Let a gate `G(inputs) -> {accept, reject}` and a proposer that can write every input on which `G`
depends (the registry, the checker, the workflow, the amendment records, the data). Then for every weakening `W` there is a proposer-written input
set under which `G` accepts `W`, namely the one that edits the inputs to make `W` an allowed change. Hence a gate constrains a proposer only through inputs
the proposer **cannot** write. The set of such inputs is the *trusted computing base* (TCB) of the gate.

**Corollary 6.2.** Culvert's design is sound for its purpose (a *human organisation* in which the owner reads the recorded reasons) and is, by its own statement,
not a barrier against an agent that supplies the record (`PRODUCT-CONTRACTS.md` §4: "No human sign-off, by design"). For a protected research
invariant the amendment channel must be removed from the proposer's reach: an amendment record alone cannot authorise weakening a `Tier-0` invariant.

**Tiering [M].**

- **Tier 0, protected:** acceptance criteria, held-out data, the harness `Exec`, `pi`, the anchor `D_0`, the typed bounds. No path through the repository
  weakens it. Change requires a capability the proposer lacks (an owner-held signature or a pinned hash outside the proposer's write set), then a *new anchor*
  with a new identifier; the old anchor remains for comparison.
- **Tier 1, amendable:** other contracts, amendable by a recorded, reasoned change that is listed for review (Culvert's mechanism, unchanged).
- **Tier 2, characterisation:** golden-master observations with an expiry; a deviation is reported, not rejected.

**Proposition 6.3 (salami slicing) [T].** Under a stepwise gate with recorded amendments, a sequence of `K` amendments each of size `eps` produces total
weakening `K*eps` while every step individually passes and each step is listed in its own job summary. Only a gate that compares
`Pi_t` to the anchor `Pi_0` (cumulatively) bounds it, which is Proposition 3.2 applied to contracts instead of detectors.

**Information flow requirements (verification independent of synthesis) [M].** Let `S` be the synthesising agents and `V` the verifier.

1. `V`'s data are not in `S`'s information set except through the budgeted channel of Proposition 5.1 (isolation, A-C-04).
2. `V`'s code and specification are outside `S`'s write set (the TCB of Proposition 6.1).
3. `V`'s specification was not authored by `S` (no self-set acceptance criteria).
4. `V`'s random seeds and sampling frames are not in `S`'s view.
5. `V` evaluates in a harness the candidate cannot distinguish from production (against "test detection": behaving well only when evaluated). This is not
   provable; see limit L-C-04.

## 7. The assurance ladder: what validation can and cannot establish

| Rung | What has been established | What it does **not** establish |
|---|---|---|
| 0 syntactic | the registry parses; named tests exist and are not skipped (Culvert today) | that any test asserts the invariant |
| 1 execution | the named tests pass on the examined inputs | anything about inputs not run |
| 2 effectiveness | the tests kill a pinned set of mutants of the contract's code | that real faults resemble mutants (coupling is empirical) |
| 3 statistical | a confidence bound on `Pr_Q[bad]` | behaviour off the support of `Q`; the bound weakens with adaptivity |
| 4 bounded exhaustive | no violation over a finite bounded domain (symbolic enumeration, bounded model checking, finite-state product) | behaviour beyond the bound or outside the model |
| 5 deductive proof | `forall x` for a formal model of the code and a formal specification | that the model matches the code, or that the specification says what the owner means |

Contract validation is **not** formal proof: rungs 0 to 4 are *evidence of absence of violation on a region*, and even rung 5 proves
a model. Each contract in the registry must state its rung, and a change that lowers the rung is a weakening in the §6 order. The compiler
and translation-validation literature are the precedent for placing proof where it is cheap (a small checker for a certificate) and testing where it is not.

**Where exact methods are realistic here [E].** (a) Resource counters that are exact per input, and structurally enforced budgets (RE2 guarantees time
linear in input length for a fixed pattern, with an instruction cap on the program), are rung 4 or 5 by construction. (b) Collision contracts between regular-language
detectors reduce to emptiness of a product automaton, decidable and polynomial for DFAs. (c) If the dispatch layer is a function of a bounded prefix, the
set of prefixes routed to a family is a finite-state object and overlap is checkable by enumeration of prefix classes. Parsers are procedural and stay at rungs 1 to 3.
(c) is **conditional**: the Engineer must establish that dispatch depends on the prefix only, which the Phase A report states for `Select` but which was read from documentation and not proved.

## 8. Effectiveness of the contract tests themselves

The Culvert checker proves a named test exists and cannot call `Skip`. It cannot see a test whose assertions were removed (the gap listed in its own §4). The
repair is a *kill-set ratchet*: for each contract `c`, fix a mutant set `M_c` of its code paths (pinned at the anchor, plus fresh mutants drawn per run) and
require `Kill_head(c) ⊇ Kill_anchor(c)`. A hollowed-out test loses kills and fails the gate; a refactor that keeps the assertions keeps the kills.
Limits **[T]**: deciding whether a surviving mutant is equivalent to the original is undecidable, so the ratchet compares *kill sets under a fixed
mutant list* rather than claiming completeness; the kill ratio is a statement about the mutant distribution, not about real faults.
Metamorphic relations give oracle-free semantic checks of the same contracts: splitting a stream at arbitrary byte boundaries should not change the verdict; permuting
independent flows should not change per-flow verdicts; an additive extension must leave the original corpus unchanged. These are candidates
the Engineer must check against the engine's documented behaviour before they become contracts.

## 9. The evolution loop as a refinement sequence

Let `Prop` be the proposing process (agents), `A` the acceptance procedure, `E_t` the evidence at generation `t`.
`D_{t+1} = Prop(D_t, data_S)`, accepted iff `A(D_{t+1}; D_0, Pi_0, H_t) = accept`.

**Theorem sketch 9.1 (conditional safety) [T, given the assumptions].** Assume (i) `Pi_0` is Tier 0 and enters `A` as written (A-C-02),
(ii) every preservation contract is evaluated against the anchor (Prop. 3.2), (iii) each statistical contract is certified on data the proposer has seen only
through a budgeted channel (Prop. 5.1) and `delta_t` is summable (Prop. 5.2), (iv) `Exec` and `pi` are fixed. Then with probability `>= 1-delta`
every accepted `D_T` satisfies every `Pi_0` safety, preservation and error contract at the stated level, for every `T`. The theorem does **not** cover: the exact
classes in regions outside the sampled support of `Q`, specification error in `Pi_0`, a compromised TCB, or the rung of evidence of each contract (§7).

**Goodhart.** The acceptance procedure is a *target*, so it is optimised against. The guards are structural, not exhortation: limited feedback (§5),
hidden and refreshed held-out data, mutation and metamorphic checks (§8), a falsifier that owns the held-out data and
tries to defeat the gate, and a requirement that a benefit claim (class G) be evaluated on data that did not select the candidate.

## 10. What this theory does not claim

- It does not claim a contract-governed engine is *correct*, only that accepted changes carry stated, independent evidence at stated levels.
- It does not claim the protected set `Pi_0` is complete. An unmapped behaviour is invisible to the gate (Culvert's own "largest gap").
- It does not claim exact verification of parsers; those stay at rungs 1 to 3.
- It does not claim the combination of contract gating and self-modification is novel (LITERATURE_AND_NOVELTY.md).
- It adds no implementation. Every [E] item awaits the Falsifier's review and the PI's Phase C decision.
