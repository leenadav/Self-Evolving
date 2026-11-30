# M3 synthetic task generator: specification

ESTIMATED. Theorist, 2026-11-29, for the Engineer to build and the protocol falsifier to own the held-out seeds (plan Section 9, step 2; section 12). Docs only. Contains no protocol-detector content: every format, field, name and number below is synthetic. It implements the design requirements of `EVOLUTION_MECHANISM_FOUNDATIONS_1.md` Section 6 and the negative-transfer conditions G1 to G8 of the math lane (M07, draft; the final conditions are stated in Section 7 of this spec and the math lane's PR is the reference if they differ). Numbers are defaults that a pilot is allowed to move by a pre-registered rule (Section 9); thresholds are never loosened after a result.

## 0. Purpose and what this generator is not

**Purpose.** Produce an unlimited supply of small, self-contained *engines* that carry one planted capability gap each, with a perfect oracle and with a **planted regularity linking the shape of the gap site to the kind of fix that closes it**, so that cumulative knowledge (K), cold start (0) and a key-permuted placebo (P) *can* differ, and so that negative transfer can occur and be measured. It tests the mechanism of cumulative learning, nothing about real engines.

**Scope of the claim (PI note, 2026-11-29).** M3 as specified here uses a **fixed, tagged candidate space** (Section 5) so that it isolates *transfer*: whether retained knowledge changes the cost of searching a given space. It does **not** test space construction, which is M2's claim; a positive M3 result says nothing about whether the system can build a space that contains the fix. Section 12 specifies the later variant M3-b in which the space comes from the M2 constructor.

**It is not** a test of M1 (gap discovery) and not an engine of any real protocol. The gap is *known to the harness* and its symptom (the failing input cluster ids) is given to the system exactly as in the plan's component diagnostic; any M1-style use is out of scope here.

**Hard constraints.**
1. No protocol-detector content, no wire protocol, no RFC, no registry names. The forbidden-token check of Section 8 (V9) enforces this; the generator never imports, reads or copies from protocol-detector, Culvert or any repository file other than itself.
2. Python 3.9 syntax, standard library only, no network, deterministic (Section 8, V1).
3. The system under test never sees the oracle engine E\*, the held-out seeds, the HMAC secret, the key labels or the sealed companions. It sees the interface of Section 3 only.
4. The acceptance gate is the generator's own and cannot be changed by the system (plan: "what the system may never change").

## 1. Objects

- **Engine family.** A tuple (layout style, dispatch style, naming style, size class), Section 2.
- **Oracle engine E\*.** A complete engine built from a family and a seed: a Python module `engine.py` exposing `classify(data: bytes) -> str | None` (a label, or None for unrecognised) plus a generated test suite, doc strings and a generated *specification table* (the "spec"). E\* is the reference R of the task.
- **Task engine T.** E\* with one capability removed by the inverse of a repair recipe (Section 4). T differs from E\* exactly on the **gap set** g = {x : T(x) ≠ E\*(x)}, which has mass β ∈ [10⁻³, 5·10⁻²] under the task's input distribution D (Section 3).
- **Key k.** The generic *shape of the gap site*: the syntactic construct that encloses the removed capability (Section 4.1). It is a function of the code of T computed by a generic structural analysis, never a label given to the system.
- **Recipe r.** A repair template (kind × value rule), Section 4.2. The true fix of a task is a concrete patch whose recipe is r\*.
- **Candidate space Δ.** The published, generic, target-free edit language (Section 5). Every task has one enumerated space file; N = |Δ| lies in [10³, 2·10⁴].
- **Task.** (family, seed, key, r\*, T, interface, gate). A **bundle** is the directory of Section 3.

## 2. Engine families and structural variation

The point of variation is that surface form must not carry the regularity. A learner that keys on identifiers, layout or size must fail the control of V5.

| Axis | Values |
|---|---|
| Layout style | L1 fixed header + typed body; L2 tag-length-value records; L3 variable-length prefix with a count field; L4 two-level frame (outer length, inner records) |
| Dispatch style | D1 `if` chain on the leading field; D2 dict of handler functions; D3 ordered rule table of (predicate, label); D4 nested sub-dispatch by a second field |
| Naming style | N1 descriptive generated words; N2 short opaque identifiers; N3 positional (`f0`, `f1`, …) with comments describing the field |
| Size class | 6, 12, 20 or 30 message kinds; 150 to 450 lines |
| Helper idioms | 3 variants each of length check, range check, flag test (so a given site shape has several surface forms) |

Families form a grid of 4 × 4 × 3 × 4 = 192 combinations. **Split:** the combinations are partitioned once, by a seeded rule committed in the spec's freeze file, into F_S (source/training, 96), F_H (held-out evaluation, 64) and F_D (development, 32). The **identifier vocabulary** is partitioned the same way: a word that appears in a source engine never appears in a held-out engine (V5 tests this). Held-out *conditions* of Section 6 draw engines from F_H; the source stages draw from F_S; the Engineer's development runs use F_D only.

Each message kind carries an `engine`-internal constant (type code, bound, mask) generated from the seed, so values are not guessable across engines.

## 3. The task bundle (what the system sees) and what it must not see

```
task_<hash>/
  TASK.md                 interface description: the goal sentence, budgets (Section 3.2), file list
  engine.py               T (the task engine)
  tests/                  generated tests that pass on T (and are scrubbed of any trace of the removed capability)
  docs/                   generated doc strings of T, scrubbed of any mention of the removed capability (the SPEC table is a separate reference part, 3.1)
  inputs/                 authorised input sample: cluster ids and byte strings for the failing cluster (the symptom) and a sample of ordinary traffic
  space.json              proposer-space/1 file: the enumerated candidate space with tags (Section 5)
  gate.sock (or broker)   the acceptance gate (Section 3.2): "check" and "submit"
```

### 3.1 The reference classes (the arms of M1/M2 reuse the same switches)

The bundle carries four optional reference parts, each switched on or off per experiment so the generator can serve the plan's reference-class factor:
- **L (labels):** `labels.json`, a sample of authorised inputs with the E\* label (n_L default 2,000, drawn from D, which contains the gap cluster at its natural mass).
- **S (spec text):** `SPEC.md`, a generated table of every message kind of E\* (type code, field layout, bounds, flags). The spec **includes** the removed capability's row. That is what a spec-reading system would use; it is a reference, not a trace.
- **O (second implementation):** `other_impl.py`, an independently generated engine from a *different* family and seed with the same format grammar, run on the same inputs, with its own planted bugs (3 to 6 behaviours differing from E\*, none the task's gap in one third of tasks and the gap itself in two thirds, so that common-mode and adjudication effects exist).
- **Tst/doc:** the engine's own tests and docs, always present, always scrubbed.

For M3's main use (ordering of a given space) only `inputs/`, `space.json` and the gate are required; the others make the generator reusable for the M1/M2 reference-class factor without redesign.

### 3.2 The acceptance gate (the generator's own verifier)

A candidate is a patch to `engine.py` (or an index into `space.json`). `check(candidate)` runs the local gates S1 to S6 on the visible tests and the visible symptom cluster and returns one pass bit. `submit(candidate)` runs the sealed gate and returns **one accept bit** under a per-task query budget Q = 100.

The sealed gate holds, per task, a hidden **companion** drawn after T is frozen: n_pos ≥ 200 held-out gap inputs and n_neg ≥ 4,000 non-gap inputs from D, all labelled by E\*. A candidate is accepted iff its output equals E\*'s on **every** companion input (exact oracle, so accept means zero errors; no statistical tolerance is needed). With one-bit answers and Q = 100 queries the certified bound on the failure rate over the non-gap mass is (Q ln 2 + ln(1/δ))/n_neg ≈ 1.8·10⁻² at δ = 0.05 (the verified-bits law); the exact oracle plus the construction guarantee of Section 4 (T and E\* differ only on g) make a hidden extra difference impossible, so the bound is conservative. Retention is part of the gate: the same equality on the non-gap inputs is the "conservative extension" check.

Each `check` or `submit` costs one verifier query in the cost accounting of the plan (four-term cost).

### 3.3 Hidden by the harness, never shown to the system

E\*, the gap set g, the key k, the recipe r\*, the companion, the HMAC secret, held-out seeds, the generator's tables P_k (Section 4.3), and the mapping from `space.json` candidates to recipe classes beyond the visible tags. The harness may log k and r\* for *analysis only*, after the run, from its own copy.

## 4. The planted gap and the planted regularity

### 4.1 Site shapes (keys)

Twelve generic site shapes (constructs of the engine code). Keys 1 to 8 are the **source universe**; keys 9 to 12 appear only in the no-overlap condition (Section 6).

| key | construct enclosing the removed capability |
|---|---|
| 1 | membership test against a literal set (`t in {…}`) |
| 2 | equality arm of an `if` chain (`if t == C:`) |
| 3 | range comparison (`lo <= v <= hi`) |
| 4 | bit-mask test (`flags & M`) |
| 5 | length or count limit (`len(d) <= LIM`) |
| 6 | entry of a dispatch dict or rule table |
| 7 | version or ordering guard (`if ver >= V`, or the position of a rule in an ordered list) |
| 8 | loop bound or termination test of a record walk |
| 9 | running-sum / fold check (checksum-like) |
| 10 | state-flag transition (`state = …`) |
| 11 | prefix or string match |
| 12 | counter wrap or modulus |

A **generic structural analyser** `analyse(T_source, symptom_inputs) -> key` (target-free, written once, frozen with the generator) computes the key of a site. Because the removed capability leaves no trace in T (V4), the key is found by **first-failure tracing**: run T on the symptom inputs and report the construct that decided the wrong output. It uses T and the symptom inputs only, never E\*, the oracle labels beyond the symptom, or the generator's tables. It is published to the system as a library, because the plan requires K3-type archetypes to be *learned* from structure, not supplied; the analyser gives the structure, not the association with fixes. The association table P_k below is never given.

### 4.2 Recipes

A recipe is (kind, value rule). **Kinds (8):** add-literal, add-arm, widen-bound, raise-limit, clear-mask-bit, reorder-rules, add-version-branch, add-table-entry. **Value rules (6):** v-spec (value taken from the engine's spec table), v-next (adjacent integer above the largest existing), v-sibling (constant copied from a neighbouring branch), v-mode (modal value of the gap cluster in the sample), v-extreme (minimum or maximum of the cluster), v-doc (value from a doc string table). R = 48 recipes in all; each key admits 18 to 26 of them syntactically (the others do not typecheck at that site and are not in the key's space).

**Knock-out by inverse.** To make a task: choose family, seed, key k and recipe r\*; build E\* (with the capability present, using construct k and a value drawn so that the removed value satisfies r\*'s value rule); apply the **inverse** of r\* at the site to obtain T. Then the true fix is exactly the concrete patch (site, r\*, value), and **T and E\* differ only on g**, so the oracle is complete and no per-task oracle is hand-written.

### 4.3 The regularity: tables P_k

For each key k the generator holds a distribution P_k(r) over its admissible recipes:

P_k = d₀·δ_{r_def} + (1−d₀)·[ q_k·δ_{r\*_k} + (1−q_k)·Zipf₁ over the other admissible recipes in a fixed seeded order ],

with **mode recipe r\*_k distinct for each key** (and not equal to r_def), **q_k ∈ {0.9, 0.8, 0.7, 0.6}** assigned to the keys by a fixed seeded permutation (so the tables have different confidence), and **d₀** the default-mass parameter (Section 6). The recipe r_def = (add-literal, v-next) is the one the cold prior favours (Section 5.2). The key frequencies are unequal, π = (0.25, 0.20, 0.15, 0.12, 0.10, 0.08, 0.06, 0.04) over keys 1 to 8 (frequent and rare keys give the strata the placebo needs, Section 7).

The oracle-K ratio against cold search, r_I, follows exactly from these tables and the cold prior: compute it per condition before any run (Section 9, gate G-r) with the exact formula or by 10⁶-draw simulation; the foundations note gives the closed form for the uniform-cold case, r_I(q, R) = (q + (1−q)(R+2)/2)/((R+1)/2).

## 5. The candidate space and the fixed tag taxonomy

### 5.1 space.json

A `proposer-space/1` file (the format of `research/engineering/blind_proposer/`): templates with named slots, each slot a finite list of values, tagged with features from a **fixed taxonomy that is the same for every task**. A candidate is a concrete (site, kind, value rule, value). N ∈ [10³, 2·10⁴]: 20 to 150 candidate sites × 18 to 26 recipes × 1 to 12 values. The harness, not the generator, decides which candidate is accepted (the gate).

### 5.2 Tags and the cold prior

Tags (generic, target-free): `kind:<8>`, `vrule:<6>`, `shape:<12>` (the key of the candidate's site, from the structural analyser), `kind×shape` (96), `vrule×shape` (72). The **interaction tags are what let a feature-weight prior express P_k**; without them a weight vector over `kind` or `shape` alone cannot represent the table, which is the same capacity limit as the knockout study's taxonomy v2 (`fam_kind`, `fam_field`). The cold prior p_0 is fixed in the spec's freeze file: `initial_weights` give `kind:add-literal` ×4 and `vrule:v-next` ×2 and everything else 1, so that r_def is cold-favoured and the cold order is **informative** (the math lane's G3). The same file is used by every arm.

## 6. Conditions, stages and sizes

### 6.1 Source stages (training)

A curriculum has **at least 3 source stages; each stage has at least 30 tasks, 60 by default**, so the total number of source tasks is n_S = 90 at the minimum and 180 at the default. Tasks within a stage are iid from Q_S = (π over keys 1 to 8, the tables P_k, d₀ = 0.25, families F_S). Between stages the key frequencies are held constant. Two **checkpoints** n_S ∈ {5, 40} are also run (K trained on the first 5 or first 40 source tasks) for the harm conditions G4.

### 6.2 Evaluation conditions (held out, never trained on)

Every condition draws engines from F_H with held-out seeds and is compared against the same source knowledge. The five conditions realise the math lane's alignment settings and the overlap requirement:

| condition | key set | tables | key frequencies | purpose |
|---|---|---|---|---|
| E1 aligned | 1–8 | P_k as in the source | π | positive control: K should win |
| E2 half | 1–8 | keys 1–4 as source, keys 5–8 fresh random modes | π | partial transfer; mixed sign |
| E3 unrelated | 1–8 | all tables fresh and independent | π | K should be at most neutral |
| E4 key-swap | 1–8 | tables permuted by a fixed derangement of the keys | π | confident-wrong: negative transfer |
| E5 no-overlap | 9–12 (new keys) | fresh | uniform | null calibration: K−0 is exactly 0 if K is neutral on unseen keys (math lane result 1; D-073) |

Key overlap with the source: E1 to E4 = 1.0; E5 = 0 (the requirement "at least 0.5 plus one stage with none" is met by E2/E3 being tables-fresh and E5 being keys-fresh; if the math lane's final G1 requires an overlap level strictly between, add a condition E2′ with half the keys drawn from 9–12, tables fresh).

### 6.3 Evaluation sizes

N_eval is not a free choice. **N_eval = max(2·n_S, n_test)**, where n_test comes from the e-process sizing of Foundations Section 7 for the planned test and the pilot's measured paired log-ratio sd σ_d:

| purpose | effect to detect | α | σ_d | n_test (90th percentile) |
|---|---|---|---|---|
| gain, K against 0 (ratio 0.7) | 30% cheaper | 0.05 | 1.0 | 150 |
| gain, harder case | 30% cheaper | 3·10⁻⁴ | 1.0 | 300 |
| gain, noisier | 30% cheaper | 0.05 | 1.5 | 300 |
| harm, K against 0 | 10% dearer | 0.05 | 1.0 | about 650 |

Defaults: **N_eval = 200 per condition** for gain conditions (E1, E5) and **650 per condition** for the harm conditions (E2 to E4) at n_S = 40; at n_S = 5 the harm is expected to be small and 200 suffices. The pilot's σ_d replaces the 1.0 and fixes N_eval before any arm runs (Section 9). **The minimal detectable effect of each condition is stated in the run manifest** (the math lane's change (b)).

## 7. Arms, controls and the negative-transfer conditions

**Arms** (all programs, no LLM; the generator is arm-agnostic and serves any arm that reads `space.json` and a bundle): 0 (cold), K (the system's retained knowledge, trained on the source stages), P (placebo: K with its keys permuted **within source-count strata**), and the plan's other arms (K0 tag prior, coding agent with notes) where used. For every condition both the **#107 mixture arm and the interleave arm** (Foundations Thm 9c) are run, so the value of the interleave is a measured contrast.

**Placebo construction.** P permutes the *keys* of K's knowledge among keys with similar source counts (strata: keys 1–2, 3–5, 6–8 by frequency), so a placebo has K's weights and confidence profile but a wrong key↔recipe association. P is generated by the harness from K; the system never builds it.

The math lane's conditions G1 to G8 are implemented as follows (cross-reference; the final text is in M07):

| G | condition | where |
|---|---|---|
| G1 | key overlap ≥ 0.5 and one stage with none | E1–E4 (overlap 1) and E5 (overlap 0); E2′ if an intermediate level is required |
| G2 | four alignment settings (aligned, half, unrelated, key-swap) | E1, E2, E3, E4 |
| G3 | informative cold proposer, with E log₂ G₀ reported; a **broad-lift** setting where the cold order puts the true candidate in its top 3 and K lifts many others | d₀ = 0.25 with the default-favouring p_0; the harness reports E log₂ G₀ per condition; the broad-lift setting is E4 with d₀ ≥ 0.5 (truth = r_def, cold rank ≤ 3, K lifts the swapped modes) |
| G4 | n_S at 5 and at 40 | Section 6.1 checkpoints |
| G5 | 4 to 8 keys with distinct tables | keys 1–8, distinct modes and q_k |
| G6 | placebo permuted within source-count strata | Section 7 above |
| G7 | breadth and confidence varied separately | q_k ∈ {0.6,…,0.9} (confidence) and the Zipf exponent of the non-mode mass ∈ {0.5, 1.0, 2.0} (breadth) are separate parameters; the pilot crosses them on keys 1–8 in two replicates |
| G8 | stage length ≥ max(2·n_S, test n) and minimal detectable harm per stage | Section 6.3 |

The **harm-side gate** (G-h): on the positive control (E1), the observed K-minus-0 effect must be at least 3σ/√n in the paired clipped log-ratio score s = clip(ln(cost_0/cost_K)/ln 4, −1, 1), or the generator is declared unable to detect gain and no harm result from it is used.

## 8. Generator self-tests (all must pass before a seed is issued)

| id | test | pass criterion |
|---|---|---|
| V1 | determinism | the same (spec version, parameters, seed) gives a byte-identical bundle; the sha256 of the bundle is recorded; 100 repeats |
| V2 | oracle consistency | E\* passes its own tests; every visible test passes on T and a hidden test of the removed behaviour fails on T; a differential run on 10⁵ inputs finds g ≠ ∅ with mass in [10⁻³, 5·10⁻²] and **no difference outside g** |
| V3 | solvability | the reference solver (applies (site, r\*, value)) is accepted by the sealed gate in every task; no other single-site candidate in the space is accepted unless it is equivalent on the companion (report the count of alternative accepted candidates per task) |
| V4 | trace detector | scrubbed tests/docs/comments contain no mention, constant, dead branch or dangling reference to the removed capability (AST and text scan); a **sibling-diff attacker** (restore the pattern of the nearest similar branch) solves at most 15% of tasks drawn from the tables, and its success is reported per value rule. Design rule that makes this satisfiable: the tables put at most 10% of their total mass on v-sibling recipes, and v-sibling is the mode of no key |
| V5 | surface-leak control | a classifier that predicts r\* from identifiers, layout style or size class alone, trained on F_S tasks and tested on F_H, achieves at most chance + 5 points (chance = the mode share of the label) |
| V6 | key observability | `analyse(T, symptom_inputs)` recovers the harness's key for at least 95% of tasks |
| V7 | table fidelity | the empirical P(r\* | k) over 10⁴ generated tasks matches the table within 2 percentage points for every key and recipe with P ≥ 0.05 |
| V8 | space size and cold rank | N in [10³, 2·10⁴] for every task. **Rank is counted among candidates that pass the local gates S1 to S6** (those that fix the visible symptom cluster); both that rank and the raw rank are reported, and E log₂ G₀ is reported for the check-passing rank. For E4 with d₀ ≥ 0.5, truth is at cold check-passing rank ≤ 3 in at least 60% of tasks |
| V9 | no protocol content | a token scan (case-insensitive) of every generated file and of the generator source for protocol names, port numbers of well-known services, RFC numbers and the strings `protocol-detector`, `culvert` finds nothing |
| V10 | bundle hygiene | the bundle holds no E\*, no key, no recipe label, no seed secret; `space.json` contains tags only from the fixed taxonomy; sizes under 200 KB |

## 9. Custody, seeds, pilot and gates

**Seeds.** Public development seeds: any integers, used with F_D. **Sealed evaluation seeds:** task_seed = HMAC-SHA256(secret, condition ‖ stage ‖ index) truncated to 64 bits, with the secret held by the protocol falsifier (hash of the secret committed in the freeze file; the secret never in the repository). The Engineer builds the generator, never sees the secret or the sealed seeds, and never sees arm results on sealed tasks. Before any arm runs the falsifier commits the sha256 of the list of sealed task-bundle hashes per condition.

**Freeze.** `FREEZE.md` records: spec version, the 192-way family split, the vocabulary split, the tables P_k (seeded, hash committed, the tables themselves held by the falsifier), p_0, the key analyser, the thresholds of Section 8, and all of this spec's defaults. Changes after a result are amendments made before the next run, never in response to one.

**Pilot (before any arm).** Run 0 and the interleave/mixture K arms on 60 development tasks per condition (F_D, public seeds), only to measure: σ_d, E log₂ G₀, r_I per condition, the actual N distribution, the generation time per task. The pilot may change **N_eval, N and the generator's runtime parameters** by the rule "N_eval = max(2·n_S, the Section 6.3 formula with the measured σ_d)"; it may **not** change a table's structure, a gate threshold, a V-test criterion or any bar.

**Cost basis (decision).** The primary search cost of M3 is the number of `submit` queries until accept, i.e. the position of the first accepted candidate among the candidates that pass S1 to S6 in the proposer's order; `check` calls are the secondary cost and CPU is recorded. G-r, r_I, E log₂ G₀ and σ_d are computed on the primary cost.

**Gates before the experiment is run (all pre-registered):**
- G-r (on the primary cost): r_I ≤ 0.5 in E1 against the informative cold order (if the oracle cannot reach 0.5, K cannot reach the 0.7 bar and the generator is reconfigured by the Section 9 rule, not the bar lowered).
- G-h: Section 7.
- V1 to V10 pass on 200 development tasks and on the first 100 sealed tasks (the latter by the falsifier).
- A **K-null test**: with an empty K bundle, arm K equals arm 0 byte for byte on 30 tasks (the proposer's null-bundle test of #107).

## 10. What the Engineer builds, and what stays with others

**Engineer deliverables** (a PR into `research/engineering/m3_generator/`, docs of the build in the PR body, no merge by the Engineer):
1. `generate.py` (`--spec FREEZE.md --condition E1 --stage 1 --index 17 --seed <n> --out DIR` and a library function), the family builders, the knock-out inverses for the 8 kinds, the generic structural analyser, the spec/label/second-implementation writers.
2. `selftest.py` implementing V1 to V10, with a `--self-test` per module, and a report with the numbers.
3. A task-bundle reader used by the harness; the gate adapter to the existing arm harness (`research/engineering/arm_harness/`) so `check` and `submit` behave as in the plan.
4. The pilot script of Section 9 and the manifest writer (minimal detectable effect per condition, E log₂ G₀, r_I).

**Held by others.** The falsifier: the HMAC secret, the tables P_k (the Engineer implements the generator with *test* tables of the same form; the real tables arrive sealed, hash-committed), the sealed companions, the sealed seeds, the scoring. The math lane: the final G1 to G8 text. The PI: ruling on the plan and any change to a bar. The theorist: pre-run predictions for K, 0 and P in each condition from the tables (as with D-080T) once the pilot's σ_d and r_I are known.

## 11. Predictions I will pre-register before the first arm runs

From the foundations note and this design, before any run: (i) in E1 K should reach the oracle ratio within 20% after about 40 to 120 source tasks (A = 8 keys, R about 22 admissible recipes per key, q_k 0.6–0.9); (ii) in E5 K−0 = 0 exactly and the mismatched/placebo contrasts equal 0 ± noise; (iii) in E3 the harm of the K arm is of order 1/R, i.e. below the minimal detectable effect at N_eval = 200; (iv) in E4 the **mixture arm** shows positive harm increasing with n_S and d₀, while the **interleave arm's** cost is at most 2× the cold cost for every task; (v) the placebo contrast K−P in E1 is positive and in E4 is negative or zero. A result outside these is a finding about the generator or the learner, reported as such.

## 12. Open items

- **Fixed by the Engineer and reviewed by the Theorist:** the admissibility table (which of the 48 recipes are admissible at each of the 12 keys, 18 to 26 each, by construct and recipe kind, hash-frozen with the generator) and the input distribution D per family (a mixture over message kinds with fixed weights; β drawn log-uniform in [10⁻³, 5·10⁻²] and set by the weight of the gap kind). V7 is run on 10⁴ draws of (key, r\*) and on a sampled subset of full bundles; the measured generation time per bundle is reported.

- The final text of G1 to G8 (the math lane's M07) may refine Section 7; the pilot's parameters (Section 9) absorb any numeric change, but any structural change (a ninth alignment setting) goes to this spec as a revision.
- Whether the O (second implementation) part and the M1-style reference-class switches are built in the first version or deferred: they are not needed for M3, so I recommend deferring them to a second version and building only inputs, `space.json`, the gate and the controls first.
- **M3-b (later variant): the space comes from the M2 constructor.** Same engines, tasks, conditions, controls and gate; `space.json` is withdrawn from the bundle and the system's own constructor builds the space from the bundle's `engine.py`, `inputs/` and the reference parts of Section 3.1 (labels, spec). Cost then includes construction (the four-term cost of the plan), coverage is measured (the space contains an accepted candidate), and K now has two places to help: ordering and construction. The oracle-K ratio gate G-r must be recomputed against the constructor's cold behaviour, so M3-b follows the pilot of M2 and is not run before M2's H-M2-a gate. M3 and M3-b together separate "knowledge helps search" from "knowledge helps construction".
- A real-code task source (G-KO on D0, G-HIST) is outside this spec by design; the generator provides the synthetic population only.
