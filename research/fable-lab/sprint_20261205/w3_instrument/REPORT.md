# Opus2 - Autonomous executable repair synthesis (sprint 2026-12-05)
STATUS: COMPLETE (11:19 UTC). Code: rsynth.py (+ gen2.py, closed_fix.py). Reproduce (from this dir): `python3 rsynth.py && python3 gen2.py && python3 closed_fix.py` (~80 s total, deterministic).
Design: typed guard/dispatch mini-language; fault injector (10 mechanism classes incl. two-edit);
generic repair = angelic boolean-hole localization + grammar-derived tree edits (relabel/replace/wrap/unwrap/insert/delete/move)
+ CEGIS version-space disambiguation with charged distinguishing queries; schemas = anti-unification of accepted edit scripts, MDL/re-fire retention.
Baselines: B1 hand templates (const/threshold, value-set disjunct, route swap/label), B2 generic edits without schema learning.

## Definitions (fixed before results)
- Program: ('prog', stmt_1..stmt_n, ('lab', default)); stmt = ('if', cond, ('lab', L)); cond over cmp/and/or/not;
  expr over byte(off k), len, int c, band, add, sub. Typed leaves int/off/op/lab. Interpreter `run`.
- Gap: target T (hidden) knocked out to P; learner gets P, 40 dev examples (labels supplied by T = "supplied label"),
  query(x) = charged oracle (1 check; closed channel returns REFUSED outside a 300-input capture pool), submit(Q) = hidden
  150-input gate accept bit (1 check). Budget 64.
- Verdicts (evaluator side only): exact = AST equal to T; behavioural = agrees with T on held-out set (400 generated +
  boundary mutations around every constant of T and Q; EXPERIMENTALLY SUPPORTED, not proved); wrong_accepted = gate
  accepted but disagrees on held-out; gate_rejected; abstain.
- Generic constructor (GEN/B2): (1) angelic boolean-hole localization: a cond node is feasible iff for every example some
  boolean value at that node yields the supplied label (2 runs/example/node); a single edit is only tried inside the
  minimal enclosing feasible cond (sound for single edits: an edit can only change that cond's value). (2) grammar-level
  tree edits only: relabel typed leaf (int/off/op/lab), relabel same-arity head (add/sub/band, and/or), unwrap, wrap
  cond with and/or + pool cond (spec-filtered), delete stmt, move (swap adjacent) stmt, insert stmt (cond from pool,
  label from label set; spec-filtered). Pool = bottom-up cmp(op, atom, c) with c in observed values(+1), deduped by
  observational equivalence on examples. (3) version space = all consistent edits of minimal cost (cap 64); two-edit =
  greedy partial fixes (keep passing, fix >=1 failing) then single edit. (4) CEGIS disambiguation: probe inputs from
  example mutations at candidate constants/offsets; query the probe minimizing the largest candidate partition; answers
  become examples; re-search if version space empties. (5) submit first survivor.
- Schemas (GEN only): accepted repairs -> concrete edit records (kind, before-context, after-context); joint
  anti-unification (Plotkin lgg) with existing schema of same kind; reject if before-pattern is a bare variable or a
  free (after-only) variable has unbounded sort; keep ('kept', used first on later gaps) iff >=2 independent supports
  (distinct (seed, class)) or MDL gain > 0, where gain = sum(1+size(after_i)) - [size(pb)+size(pa) + uses*(1+#free)].
- B1: hand templates (EDv0-like): any int constant replacement 0..300, value-set widening (or eq-disjunct same atom),
  route label change, adjacent stmt swap. Same CEGIS/query loop as GEN for a fair comparison; also a no-query variant.

## Supplied vs acquired knowledge
| item | status | source |
|---|---|---|
| AST grammar, sorts, interpreter semantics, int domain 0..300, offset domain 0..7 | SUPPLIED (L0) | designer |
| dev examples (input, label) | SUPPLIED | target labels (supplied label) |
| query answers | ACQUIRED, charged | oracle channel (1 check each), may REFUSE |
| gate accept bit | ACQUIRED, charged | hidden gate (1 check) |
| fault localization (feasible cond set) | ACQUIRED | computed from program + examples (program-internal) |
| concrete repair edit | ACQUIRED | search over grammar-level tree edits |
| repair schemas (operators) | ACQUIRED | anti-unification of accepted edits; retention by re-fire/MDL |
| mechanism names (threshold, mask, ...) | NOT available to learner | used by evaluator/injector only |

## Suite (deterministic; seeds fixed)
4 seed detector programs (hidden targets), 87 observable knockouts, 10 mechanism classes: const 12, delstmt 12, label 12,
offset 12, opswap 12, two_edit 11 (const+swap or const+label), mask 7, swap 4, disjunct 3, arith 2.
Construction sequence = seeds 0,1 (44 gaps); later disjoint sequence = seeds 2,3 (43 gaps; different programs).
Classes NOT covered by EDv0-like B1 templates: offset, opswap (only via constant), delstmt (missing guard), arith.

## Results (raw: results.json, results_gen2.json, class_table.txt, run_log.txt)
Verdict counts per method, open query channel, 64-check budget per gap:
| method | seq | exact | behav | wrong_acc | gate_rej | abstain | candidates | prog evals | charged (q+submit) | max charged/gap |
|---|---|---|---|---|---|---|---|---|---|---|
| B1 hand templates | constr 44 | 24 | 3 | 3 | 1 | 13 | 378,737 | 2,141,670 | 33 | 2 |
| B1 hand templates | later 43 | 24 | 3 | 1 | 1 | 14 | 311,487 | 1,652,328 | 37 | 5 |
| B2 generic, no schemas | constr 44 | 36 | 0 | 1 | 0 | 7 | 11,896 | 90,568 | 40 | 2 |
| B2 generic, no schemas | later 43 | 35 | 1 | 1 | 2 | 4 | 11,973 | 210,955 | 56 | 5 |
| GEN eager schemas (all schemas, full tier) | constr | 35 | 1 | 1 | 0 | 7 | 96,460 | 294,571 | 40 | 2 |
| GEN eager schemas | later | 29 | 2 | 3 | 5 | 4 | 262,311 | 1,365,146 | 52 | 4 |
| GEN2 lazy schemas (<=1 free var, by uses) | constr | 36 | 0 | 1 | 0 | 7 | 30,698 | 129,582 | 40 | 2 |
| GEN2 lazy schemas | later | 31 | 2 | 3 | 3 | 4 | 49,202 | 200,366 | 52 | 4 |
| B2 no queries | all 87 | 66 | 1 | 3 | 6 | 11 | 23,869 | 128,829 | 76 | 1 |
| B1 no queries | all 87 | 48 | 3 | 4 | 5 | 27 | 690,224 | 3,726,167 | 60 | 1 |
| GEN2 later, CLOSED channel | later | 30 | 2 | 3 | 4 | 4 | 49,202 | 1,711,786 | 261 (222 q, refused) | 64 |
| B2 later, CLOSED channel | later | 31 | 1 | 3 | 4 | 4 | 11,973 | 3,910,333 | 257 | 64 |
"charged" counts only queries+gate submissions; dev-example evaluation is local/free in this model. Under EDv0 accounting
(every candidate dev check charged) every method here would exceed 64 on every gap (min ~100 candidates/gap): NOT comparable.

Per class (B2 generic, both sequences): const 12/12 exact, label 12/12, offset 12/12, swap 4/4, disjunct 3/3, arith 2/2,
opswap 11 exact+1 behavioural, mask 6/7 (+1 wrong_accepted), two_edit 6/11 (5 abstain), delstmt 3/12 (6 abstain, 2 gate_rej, 1 wrong_acc).
B1: offset 0/12 exact (3 wrong_accepted), opswap 0 exact (6 behavioural via constant, 6 abstain), delstmt 0/12, arith 0/2, but two_edit 11/11 (all two-edits here are const+swap/label = B1's own templates).

### Claims
1. EXPERIMENTALLY SUPPORTED (this suite only): grammar-level tree edits + angelic localization + OE pool, with no
   per-mechanism template, repair 71/87 exact (+1 behavioural) vs 48/87 exact for the EDv0-like template set, at ~30x fewer
   candidates (23,869 vs 690,224), and cover 4 classes B1 cannot (offset 12/12, arith 2/2, delstmt 3/12, opswap 11/12 exact).
2. EXPERIMENTALLY SUPPORTED: the hand-written EDv0 operators are RE-DERIVED as schemas by anti-unification of accepted
   generic repairs (library in results.json): S0 threshold/op move `cmp(op ?0, ?1, int ?2) -> cmp(op ?3, ?1, int ?4)`;
   S3 route-label `if(?0, lab ?1) -> if(?0, lab ?2)`; S6 route swap `pair(s_a, s_b) -> pair(s_b, s_a)`; S2 value-set
   widening `eq(b0, ?0) -> or(eq(b0, ?0), eq(b0, ?1))` (note: specialized to byte 0, an artifact of the seeds).
   NOT in EDv0 and constructed: S5 offset shift `byte(off ?0) -> byte(off ?1)`, S4 mask change, S1 guard insertion
   `insert if(len < ?0) -> short`, S7 arith `sub(byte ?0, ?1) -> add(...)`.
3. EXPERIMENTALLY SUPPORTED: reuse at lower cost on the disjoint later sequence (GEN2 vs B2, same gaps): offset schema S5
   fired on 7 later gaps: 497 vs 2,606 candidates, 23,443 vs 85,370 evals (6 exact, 1 gate_rejected vs B2 7 exact);
   mask schema S4 on 4 gaps: 1,303 vs 2,517 candidates, 15,180 vs 38,875 evals (4/4 exact both).
4. FALSIFIED (as a net win): schema-first search did NOT improve the whole later sequence: GEN2 31 exact vs B2 35, 49,202
   vs 11,973 candidates. Diagnosis: (a) schema tier PREEMPTS the minimal-cost generic tier -> overfitting: value-set
   schema S2 produced 2 wrong_accepted where B2 got exact; guard-insert S1 1 behavioural vs exact; (b) failed schema
   attempts are pure overhead when no schema fits (None/single/double tiers cost more than B2); (c) the eager variant
   (all schemas, 2 free vars) is far worse: 262,311 candidates, 29 exact. A schema prior must be weighed against the
   generic minimal-edit prior (MDL over edit + schema), not used as a hard first tier.
5. EXPERIMENTALLY SUPPORTED: retention rule rejects candidates: 105 anti-unification attempts rejected (bare-variable
   before-pattern, e.g. threshold edit vs label edit -> `?0 -> ?1`; or after-only variable of unbounded sort, e.g.
   threshold vs disjunct-wrap). 2 singleton candidates (S8 eq/ne on arith cmp, S9 insert `byte4<1 -> v2`) never re-fired
   and stay unused. Library growth: 10 items, 8 kept, after 87 gaps. Weakness: S4/S7 kept with MDL gain < 0 via the
   >=2-independent-support clause; the MDL term ignores search cost (instantiation count), which is what made S0 harmful.
6. EXPERIMENTALLY SUPPORTED: distinguishing-query CEGIS matters: B2 with queries 71 exact / 2 wrong_accepted vs no
   queries 66 exact / 3 wrong_accepted / 6 gate_rejected, at 3+17 = 20 queries in total (open channel).
7. FALSIFIED/OPEN failure mode: CLOSED channel (answers only inside a 300-input capture pool): learner keeps paying for
   REFUSED probes until the 64-check budget is exhausted (222 queries, max 64/gap) instead of abstaining with
   unidentifiable_on_channel. FIX TESTED (closed_fix.py, MAX_REFUSALS=3): B2 later closed channel charged 257 -> 63 total,
   max/gap 64 -> 4, identical verdicts (31 exact, 1 behav, 3 wrong_acc, 4 gate_rej, 4 abstain); open-channel run unchanged
   (35 exact, charged 56). The 4 exact lost closed-vs-open are gaps unidentifiable on the closed channel. EXPERIMENTALLY SUPPORTED.
8. Unsolved classes: missing guard (delstmt 3/12 exact): the inserted-statement version space is large and the
   minimal-cost tier is often a wrong smaller edit (2 gate_rejected, 1 wrong_accepted, 6 abstain because the insertion
   needs a cond outside the OE pool / a constant not in observed values+1). two_edit 6/11: greedy partial-fix fails when
   no single edit keeps all passing examples while fixing one failing one.

## Prior art (closest)
Angelic debugging / SemFix / Angelix (angelic values at holes), CEGIS + oracle-guided synthesis with distinguishing inputs
(Jha et al. 2010), observational equivalence in bottom-up enumeration (TRANSIT/Escher), Plotkin/Huet anti-unification,
REFAZER / Getafix (learning fix templates by anti-unifying edits: closest prior art for the schema part), DreamCoder/Stitch
(library learning, MDL compression), version-space bisection (query-by-committee). No novelty claimed beyond the
combination under deterministic charged-check accounting.

## Not done / caveats
- Held-out equivalence is sampled with boundary mutations, not proved. Exact = AST equality to target.
- Edit domains (INT 0..300, OFF 0..7) are supplied; constants outside would be unreachable (language_insufficient).
- solve(task) adapter written (duck-typed: .program .examples .query .submit .budget) for MY guard-language AST only.
  opus5 task_api.py uses a generic Prim-application AST (evaluate(ast, lib, env)); an adapter needs an AST translation
  (my typed leaves/heads -> Prims). NOT done; OPEN for wave 2.
- EDv0 operators.py/threshold.py/route.py not read (time); B1 is a re-implementation from the task description.
- Determinism check: full rerun of rsynth.py (after adding MAX_REFUSALS, default None) in a scratch copy gives
  identical summary counts (all fields except wall time). EXPERIMENTALLY SUPPORTED.
- Wall time: whole rsynth.py ~50 s on this container; per gap 0.05-1 s.
