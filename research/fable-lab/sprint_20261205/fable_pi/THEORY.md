# The evolution operator as a reordering of a fixed search: what can be acquired, and what cannot

PI note, sprint of 5 December 2026. Development-only research. Base commit `6df787b`. Nothing here touches the
detector, the frozen experiments, the admission criteria or the real gate.
Executable checks: `evo_model.py` in this folder (results in `results.json`). Worker evidence is cited by folder.

Status tags: PROVED, EXPERIMENTALLY SUPPORTED, CONJECTURED, FALSIFIED, OPEN.

## 1. Objects

- **Candidate universe.** A task has a context `c` (the program, the evidence, the probe readings) and a finite set
  `U_c` of candidates (edits, programs, concepts), `|U_c| = N`. Testing one candidate against the supplied evidence
  costs one unit. This is the unit EDv0 charges as a check.
- **Target and channel.** The task has a hidden exact target `u*`. `E` is the supplied finite evidence. `Q` is the
  lawful channel: the experiments whose expected outcome has a named trusted source. `V_E` (consistent with `E`)
  contains `V_Q` (consistent with every lawful experiment), which contains `u*`.
- **Generator.** A deterministic map from a context to a sequence of candidates. Everything the project calls an
  operator, a schema, a concept or a relaxation is a generator. `rank_g(task)` is the position of the first valid
  candidate in `g`'s sequence (infinite if none). The generic generator enumerates all of `U_c`.
- **State.** A set of generators with weights, plus a ledger. A state induces one test order per context.
  `cost(state, task)` is the number of tests until the first valid candidate.
- **Evolution operator.** A deterministic map `(state, task) -> (verdict, state')`.

## 2. Conservation: a concept can only move reach

**T1 (conservation of reach). PROVED.** For every state, context and budget `B`, at most `B` distinct candidates are
tested within `B` tests. So if two states both use their budget, every candidate that the second brings within reach
pushes another one out.

**T2 (zero sum). PROVED.** If a state tests each candidate of `U_c` at most once, `cost` is a bijection from single
targets to `{1..N}`. So for every function `f`, the sum over all targets of `f(cost)` is the same for every state; with
`f = log2` it equals `log2 N!`. Averaged over all targets no state beats any other.
*Check:* the three engines in `evo_model.py` (generic, schema library, memorizer) each reach exactly 64 of 1,440
targets within 64 tests and have the same sum of `log2 cost`, 13037.359358 = `log2 1440!`.

T1 and T2 are elementary. Their use is that they fix the meaning of two words the project uses loosely:

- **Expansion of the hypothesis language** inside a substrate that the generic generator already covers adds no
  candidate. It changes the order. (Opus 1, T7 and Opus 4, item 10 reach the same conclusion from the coding side.)
- **Knowledge acquired** between two states, relative to a set `F` of tasks that arrive after the change:
  `K(F) = sum over F of [log2 cost_before - log2 cost_after]` bits. By T2 this is zero on the uniform family, so a
  positive `K` is a statement about the environment and nothing else. In a deterministic engine `cost_before` is not
  an estimate: it is obtained exactly by replaying the task with the concept removed. The price is one replay per
  ablation, charged to its own meter.
- **Arbitrary expansion** is a state change with `K(F) <= 0`.

This answers the sprint question "what distinguishes genuine knowledge acquisition from arbitrary expansion of the
search space": nothing internal to the concept does. Only later tasks do. The engine therefore needs two things it
can have without knowing the future: protection against a bad concept (T5) and an exact ledger of what each concept
saved and wasted (the replay above).

### 2b. The one resource that is not zero-sum: information per check

**T1' (instrument form). PROVED (decision-tree counting; Opus 11 result A states the same escape clause).** A
deterministic engine that makes `B` adaptive observations with outcome alphabets of sizes `k_1..k_B` ends in at most
`k_1 * ... * k_B` distinct states, so it can single out a target among at most that many candidates. A pass/fail
test of one candidate is the degenerate case: `B` tests reach `B` candidates. An observation that returns a reading
(which site rejects, with what value) reaches a number of candidates exponential in `B`.

*Check (`instrument_model.py`):* 8 guard sites, 256 constants, 2,048 single-edit candidates per gap, 960 tightened
bound knockouts of which 658 are visible on the positives.
- Verification only: a dev-passing candidate is found within 64 checks on 615 of 658 gaps (mean 20.1 checks), and
  it is the exact inverse on 5 of 658.
- One probe (1 check; 320 recorded values per gap): the site is decoded on 658 of 658 and the class [S, G] contains
  the true constant on 658 of 658. The candidate space falls from 11.0 bits to 6.9 bits. The remaining bits are
  exactly the band between `S` and `G`: at most 8 further lawful queries if the band is lawful, CLASS otherwise.

*Real data (Opus 7, from the repository's records).* The hand-written EDv0 operators add no expressive power over
one generic typed single-edit grammar. Their measured gain splits into (a) the probe, a generic experiment worth
9.55 bits of site and up to 9.41 bits of value for an equality guard but 0.52 bits of value for a one-sided bound;
(b) a suspect-site filter; (c) an order prior, tightest value first. The bits come from (a). The two false
admissions come from (c). Before `threshold.py` existed the ledger held no admitted repair of that shape, so the
operator could not have been abstracted from earlier repairs: FALSIFIED that it was derivable from the ledger.

So the sprint's central concern is restated. What the researchers added by hand each time was not an operator. It
was an **instrument** (a new observation of the program's internal state) plus a hand-written **decoder** for one
guard shape. Operators are orderings and are zero-sum (T2). Instruments are information and are [redacted-dk3] An engine
that is to extend itself has to construct instruments and decoders; wave 3 (`w3_instrument`) tests [redacted-dk3] one
generic instrument with one generic decoder replaces the per-mechanism operators inside the 64-check budget.

**Unification.** Every step of the engine is a split of a version space by an observation with some alphabet and
some cost: a candidate test (1 against the rest), a probe (many-way), a lawful distinguishing query (among the
survivors), a gate bit (binary, no detail). Synthesis by enumeration, counterexample-guided synthesis,
abstraction refinement and experiment design are this one move with different observations. The single evolution
step is: choose the lawful observation with the best guaranteed split per unit of real cost; when no lawful
observation splits the survivors, type the class and stop. A library is a prior over where to look. It never adds
information, so by T2 it cannot substitute for an instrument.

## 3. When progress is impossible and when it is guaranteed

**T3 (unrestricted environment). PROVED.** If the environment may pick any target of `U_c`, an adversary that knows
the deterministic engine picks the candidate it tests last. Every task costs `N`, for every engine and every update
rule. *Check:* 40 adversarial rounds, cost 1,440 on each for both engines.

**T4a (halving over mechanisms). PROVED, given exact revelation of the target after each task.** Let `S` be a finite
class of schemas, each giving at most `r` candidates per context, and let every target lie in `D*(c)` for one fixed
union `D*` of at most `K` schemas. Keep the version space `VS` of unions of at most `K` schemas that cover all
revealed targets. First test `W(c)`, the candidates covered by at least half of `VS`; if the target is not there,
fall back to the generic generator and filter `VS`.
1. `|W(c)| <= 2Kr`. The sum over candidates of the number of covering unions is at most `|VS| * K * r`, and each
   member of `W(c)` contributes at least `|VS|/2`.
2. Each fallback at least halves `VS`, and `D*` is never removed. So there are at most
   `log2 |C_K| <= K * log2(|S|+1)` fallbacks.
*Check:* all 681 distinct unions over a 39-schema class: worst case 4 fallbacks (bound 9), largest cheap set 8
(bound 12). The engine is information-theoretic: `VS` is exponential in `K`.

**T4b (conservative generalisation). PROVED under distinct signatures.** If the `K` mechanisms have distinct
observable signatures and schemas form a generalisation lattice of height `h`, keep one schema per signature, the
least general generalisation of the revealed targets with that signature. It stays below the true schema, so its
instance set stays within rank `r`. Each uncovered task creates a schema or strictly generalises one, so there are at
most `K(h+1)` uncovered tasks. *Check:* 200 tasks from 4 mechanisms: 8 uncovered under a hash picker and 9 under a
worst-in-class adversary (bound 11); total cost 33,712 against 141,105 for the generic engine, 451 bits acquired.
Without distinct signatures a greedy merge with a rank cap worked on the one instance tried (4 schemas, 8 uncovered),
and without the rank cap it over-generalised to a rank-288 schema (cost 49,198). No general bound: OPEN.

**T4c (wrong admissions poison learning). PROVED (one-line argument).** T4a and T4b keep the invariant that the true
union is consistent with everything revealed. If the engine "reveals" to itself an admitted candidate that is not the
target, the true union can be eliminated and the bound is void. With class-valued evidence (a sound class of at most
`a` candidates that contains the target), halving with threshold `1/(2a)` keeps the invariant: cheap set at most
`2aKr`, the same number of fallbacks. So typed admission (T6) is a precondition of sound concept formation, not only
a reporting convention.

**Dichotomy.** The same engine has both guarantees at once (T5 supplies the first):
- on any task sequence, `cost <= ceil(cost_generic / (1 - eps))` per task;
- on a `K`-mechanism sequence with distinct signatures, total cost over `T` tasks is at most
  `K(h+1) * ceil(N/(1-eps)) + T * ceil(Kr/eps)`.
Outside a restriction of this kind nothing can be gained (T3). [redacted-dk3] the environment satisfies the restriction is
not decidable from inside (section 6).

## 4. Growth control: the price of a concept is a share of the budget

**T5 (earliest-virtual-deadline dovetailing). PROVED.** Give generator `g` a weight `w_g > 0`, total at most 1, and
give its `k`-th candidate the deadline `k / w_g`. Always test the pending candidate with the earliest deadline and
never re-test. Then the `k`-th candidate of `g` is tested by step `ceil(k / w_g)`, so
`cost <= min over g of ceil(rank_g / w_g)`.
*Proof.* All tests are unit jobs available from the start. Earliest-deadline order finishes a job with deadline `d`
no later than the number of jobs with deadline at most `d`, which is at most `sum_g floor(w_g d) <= d`.
*Check:* 400 generated instances, 0 violations.

Consequences:
- **Bounded regret of reuse.** If all acquired concepts together hold a share `eps`, a task they do not help costs at
  most `1/(1-eps)` times the generic cost, whatever the concepts are: wrong, overfitted, or huge.
- **Why "schemas first" failed (Opus 2; Opus 4 items 12 and 21).** A hard first tier is weight 1 for the library and
  0 for the generic generator until the library is exhausted: the overhead on a miss is the whole instance count of
  the library, unbounded. Opus 2 measured it: 262,311 candidates against 11,973 and fewer exact repairs (29 against
  35). T5 predicts the fix; wave 2 (`w2a_dovetail_rsynth`) tests it on that prototype.
- **The budget form.** With 64 checks, a task is solved only if `rank_generic <= 64(1-eps)` or
  `rank_library <= 64 eps`. A library with share 1/2 costs exactly 32 candidates of generic reach. This is T1 with
  numbers, and it is the rule for how many concepts EDv0 can afford.
- **Two budgets are unavoidable.** Opus 2 measured at least about 100 candidates per gap for generic repair; the
  repository records rank 88 of 881 for one true fix. By T1 no scheduler fits that in 64 online checks. Generic
  search therefore has to run as a separately metered consolidation job, and only its products (schemas) can be
  online. Its cost must be reported next to the 64-check ledger, never inside one nominal check.

## 5. Identification: admission must be typed

**T6 (channel-limited identification). PROVED (Opus 3 T1 and T2; Opus 1 T1(iii); Opus [redacted-dk3-const] item [redacted-dk3-const]).** [redacted-dk3] an
experiment is lawful must not depend on the target. If two hypotheses agree on every lawful experiment, every
deterministic learner produces the same transcript and output in both worlds, so it returns the exact target in at
most one. If the target's class is separated, a max-min split identifies it in at most `m-1` queries for `m` classes
and at least `ceil(log_k m)`.

For an ordered class (a bound) the version space has a tightest member `S` and a loosest member `G`. The admission
is **EXACT** only if lawful experiments collapse `S = G`. Otherwise the sound outputs are **CLASS[S, G]** or
abstention. *Check:* with positives up to 249 in a domain ending at 255: no lawful input in the band gives
CLASS[249, 255] with 0 queries; lawful inputs up to 252 give CLASS[252, 255] with 1 query; a fully lawful band gives
the exact constant in 3 queries.

**Reading of the two false admissions.** For S3-B the repository records positives reaching the guard with values in
[18, 249], no labelled negative, and three unlabelled fixtures between 256 and 512. So `S = 249`, `G` is unbounded,
and the true constant 512 lies inside. Admitting 249 as EXACT is the error; CLASS[249, unbounded) is sound and is
all the labelled channel supports. Criterion v2 asks for a constant the permitted channel does not carry.
EXPERIMENTALLY SUPPORTED by Opus 3: over 200 generated instances a labels-only learner that admits the tightest
bound is wrong 138 times; one that types its claim is never wrong, and never exact where a real band exists.
The repository also says a separating experiment exists: the tight bounds fail reference boundary tests that already
fail on the parent, and the parent-relative gate bit discards that. Reading those tests absolutely is a channel
decision for Lee and the gate lane, not an inference problem. CONJECTURED: it separates tight from true in about one
check. Not tested here: the detector source is not in this container.

## 6. Limits of self-certification

**T7 (one gap certifies nothing beyond itself). PROVED (Opus 1 T3; Opus 4 items 8 and 11).** A concept and a lookup
table of the gap's residual agree on the gap's evidence, so no rule that reads only that evidence is right in both
worlds. A fresh lawful query where they differ refutes one of them.

**T8 (the family assumption fails silently). EXPERIMENTALLY SUPPORTED, exact (Opus 1).** A unique survivor after
elimination was wrong for all 662 sampled targets outside the assumed family, and insufficiency was never signalled;
detecting every such case needs a label on every input. A class closed under point patches needs `|X|` queries.
So neither "the concept is right" nor "the environment has `K` mechanisms" can be certified from inside.

**T9 (which assumption failed). PROVED in the negative; the positive part is under test in wave 2.** An empty
version space refutes the conjunction of localisation, language, labels and laws; for each conjunct there is a world
in which it alone is false and the transcript is the same (Opus 4 item 19; repo instance dk4). The constructive
answer is not a diagnosis before the fact. Each relaxation is a generator; T5 bounds the cost by the best
relaxation's `ceil(rank/weight)`; the capability that was missing is named afterwards by the relaxation that
produced the verified solution. A label relaxation never admits: it reports a suspect label.

**T10 (self-knockout). FALSIFIED as a retention gate; survives as a reach census (Opus 10; Opus 9 M-b).** Planting
the inverse of a schema in the engine's own program and checking that the schema recovers it is circular in an exact
sense. For a planted tightening by `d`, the consistent interval at the site does not depend on `d`; with `d = 1`
the fault is visible iff an input sits on the bound iff the tight rule is exact, so the census reads 91 of 91 exact
by construction while the site-wise truth is 15%. A census over other sites licensed 9 false exact claims at the
gap site. Point-rule calibration gained 6 in a world whose constants favour it and lost 3 in the flat control.
What works is the site-local rule of T6: claim exact only when the consistent set at the repaired site is a single
value. It gave 0 false exact admissions in 171 and 162 gaps, against 39 for first-pass admission. With two
simultaneous faults whole-program exactness is not certifiable from the dev inputs at all.

**T11 (insufficiency is exponentially expensive to certify). PROVED for the bit model (Opus 6); EXPERIMENTALLY
SUPPORTED elsewhere (Opus 8).** If the language sees `k` bits and the target also depends on one hidden bit,
exhibiting a conflict needs `2^(k+1)` adaptive lawful queries in the worst case (`2^k (1 + ceil(log2 m))` for a
hidden parity of two of `m` bits). Within a fixed budget "the language lacks the concept" and "the budget is too
small" are therefore not separable in the worst case. Opus 8's engine never produced an insufficiency verdict in 50
runs: every failure was budget-limited. A conflict pair, when one is found, is a sound certificate (Opus 1 T1).

**T12 (retention has a competitive bound, not a regret bound). PROVED (Opus 11 D1, D2).** Any deterministic
keep-or-evict rule has regret linear in the sequence length against the best fixed library in hindsight. A
ski-rental rule (evict when the idle rent since last use reaches the miss premium) is within a constant factor of
optimal per concept. A cap on library size is a paging problem and can thrash (126,226 tests against 104,600 for no
library on 13 cyclic classes with cap 12).

Together: the engine cannot prove that an acquired concept is knowledge. It can (a) bound what a wrong one costs,
(b) measure exactly what each one saved, (c) refuse to learn from admissions it cannot type as exact.

## 7. The operator

```
evolve(state, task):
  0. OBSERVE    run the instruments (probes over every expression site: observed values, forced-flip bits).
                Decode: per site, the set of single edits consistent with all readings, with its S and G.
                One charged check; the real cost (builds, replays, values recorded) goes on its own meter.
  1. SEARCH     earliest-deadline dovetail over: decoded candidates, generic generator (share 1-eps), acquired
                schemas (total share eps), relaxation tiers. Collect every candidate that passes the supplied
                evidence within budget.
  2. IDENTIFY   partition the survivors by lawful experiments; query by max-min split while a lawful separating
                experiment exists and budget remains. Every experiment record names its expected-result source.
  3. TYPE       one class, semantically one program (S = G): ADMIT EXACT.
                one class, several programs: ADMIT CLASS[S,G] or ABSTAIN unidentifiable_on_channel (policy).
                no survivor: ABSTAIN; the conjunction of assumptions is refuted (T9), suspect label if applicable.
  4. ATTRIBUTE  the generator that produced the admitted candidate. If it is the generic generator or a
                relaxation, the library was insufficient for this task within budget: a consolidation item.
  5. ABSTRACT   offline, separately metered: generalise EXACT items (least general generalisation within a
                signature; a version space over unions when the class is small). CLASS items enter as sets (T4c).
  6. WEIGH      a new schema starts at weight 0 online until it has produced an admitted fix on a later task;
                the ledger records, by exact replay, candidates saved and candidates wasted, never crediting the
                task that created the schema; eviction is ski-rental (T12). Total library share stays at eps.
  7. return (verdict, state')
```

What is supplied: the substrate (the generic edit grammar and its semantics), the instrumentation grammar (which
program points can be observed), the evidence and its sources, the schema lattice and signature, `eps`, the
budgets. What is acquired: readings, decoded version spaces, typed admissions, schemas, their weights, the ledger.
No step uses the original program or an untyped oracle.

What the operator does not do, and no result of this sprint supports: construct an instrument outside the supplied
instrumentation grammar, certify insufficiency within a fixed budget (T11), or certify that a retained concept will
be useful (T7, T8, T10).

## 8. Claims withdrawn or downgraded during the sprint

- "Schema-first reuse lowers cost": FALSIFIED on Opus 2's suite (see T5 for the diagnosis).
- "The engine identifies which capability is missing": FALSIFIED as an a-priori diagnosis (T9); it survives only as
  attribution after a verified solution.
- "A unique survivor is the missing concept": FALSIFIED outside the assumed family (T8).
- "Self-knockout verifies a concept beyond its gap": FALSIFIED as stated (T10).
- "Conflict guidance beats blind enumeration of the feature grammar": FALSIFIED on the small substrates tested
  (Opus 6: blind size-ordered enumeration gets 17 of 24 first-fit correct with 0 queries; guidance saves a factor of
  about 2.6 in fit checks and costs about 19 queries per task). Untested at large grammar sizes.
- "Library learning needs no supplied order": FALSIFIED (Opus 8: hard-first curricula give 0 gain on every seed; a
  planted concept whose instances are out of reach of base search was never formed).
- "The memorizer shows growth harm" in `evo_model.py`: not shown. Memorized single-candidate generators are
  exhausted at once and release their share. Growth harm needs generators with large instance sets that miss, which
  is Opus 2's measured case and Opus 4's item 12.
- "2/8 to 6/8 correct repairs is progress of the engine": it is a construction-set fit; each new operator was written
  after the failure it fixes (Opus 4 items 4 and 13).

## 9. Closest prior art

Levin search and Solomonoff's conceptual jump size (cost as rank over weight); no-free-lunch theorems for search
(T2); Liu and Layland / earliest-deadline-first feasibility (the proof of T5); hybrid algorithms and
learning-augmented algorithms with consistency and robustness (the dichotomy); Littlestone's halving algorithm (T4a);
Plotkin's least general generalisation and Mitchell's version spaces with S and G boundaries (T4b, T6); Wright's
finite elasticity for unions (the open case of T4b); Minton's utility problem (growth harm); Reiter's diagnosis from
conflicts and the Duhem-Quine thesis (T9); oracle-guided synthesis with distinguishing inputs and patch overfitting in
program repair (T6); Getafix, Refazer and Genesis for learning fix patterns by anti-unification; DreamCoder and
Stitch for library learning. No single theorem here is claimed as new mathematics. What the sprint contributes is
the combination under a deterministic, charged accounting, and the specific negative results. Opus 9's check of
these attributions is in `opus9_prior_art/`.

## 10. Corrections after the second and third wave

This section overrides the text above wherever they differ. Sources: `w2a_dovetail_rsynth`, `w2b_lab_learner`,
`w2c_falsifier2`, `w2d_math_attack`, `w2e_relaxation`, `w2f_edv0_map`, `w3_instrument`.

**T2, corrected (W2-C, attack M1).** T2 holds on the quotient: one candidate per behaviour class. When a target is
a class of equivalent candidates, the cost is the rank of its first member and the sum depends on the order. Two
classes {a1, a2} and {b}: order a1, a2, b gives log2 1 + log2 3 = 1.585 bits, order a1, b, a2 gives 1.0. With
1,440 candidates in 180 classes, three orders give 1093.9, 1189.5 and 1624.5 bits and reach 64, 53 and 8 classes
within 64 tests. So "operators are zero-sum" is true among duplicate-free orders only. Skipping duplicates is a
real gain, and it needs the equivalence relation, which pass/fail tests do not supply: it is information and comes
from readings (W2-E: with dev output vectors as class keys, the ranks of mislocalised fixes fall from 28–91 to
12–40). T1 restated: within B tests at most B classes are reached. T1 counts verified candidates; in EDv0 a build
failure is not charged, so more than B candidates can be built within B checks (W2-F).

**The knowledge measure K(F) is withdrawn as stated (W2-C, attack F1). FALSIFIED.** On 60 later tasks from the
same generator a 102-entry lookup table scores 201.8 bits and the four true schemas 142.6. On the 14 later targets
never seen before, the table scores -3.5 and the schemas +31.6. Replacement: K_unseen, the bits saved on instances
not seen before, drawn from a task generator declared before learning. Summed over all targets of a context the
measure is 0 for every library, which is T2.

**T13 (exhaustion). PROVED by counting; EXPERIMENTALLY SUPPORTED on 87 gaps (W2-A).** A sound admission must know
every dev-consistent candidate in the searched stream, because the type of the claim depends on [redacted-dk3] they
agree. Collecting all survivors of a stream of n candidates by pass/fail tests costs n tests in every order.
Hence a concept that only reorders the stream saves nothing: 0 of 87 verdicts change and the candidate count
moves by at most 3. First-hit admission is cheaper and unsound (7 wrong claims, all typed EXACT). A concept can
pay in two ways only: restriction (removing candidates, which makes every claim relative to the restricted
family) or information (an instrument whose reading decides many candidates without building them).

**T4a, sharpened (W2-D). PROVED.** Mistakes are at most ceil(log2 |C_K|) - 1, and this is tight (reached on 12 of
60 random classes). With threshold theta: |W| <= Kr/theta and mistakes < log_{1/theta} |C_K|. Testing the q most
covered candidates gives M <= log2 |C_K| / log2((q+1)/(Kr)) for q >= Kr. A finite mistake bound exists if and only
if q >= max_c |h(c)|. Lower bound: for S = all maps from m contexts to r-subsets of [q+1], every deterministic
engine with q cheap tests makes at least mKr mistakes. Halving is not minimax-optimal (the optimal engine does
better on 43 of 60 random classes); the exact value is a list-Littlestone dimension and its closed form is OPEN.
The halving engine cannot run at the size of the model world (2,620 schemas, about 10^13.7 unions of four).

**T4b without signatures. FALSIFIED for every single-merge greedy rule (W2-D).** A sequence of N pairs forces 2N
mistakes and leaves N useless library elements; with signatures the same sequence costs 4. Without the signature
guard and the rank cap the library is one entry of precision 0.096 while the count of expensive searches (4) stays
under the bound, so the bound then measures the wrong thing (W2-C, attack M4). The signature guard is the family
assumption written into the code.

**T4c, made exact (W2-C attack F2, W2-D).** T4 assumes the engine learns the revealed target. If it learns its own
admitted fix instead, then at 1 false admission in 8, eleven of the first twelve library entries are junk and cost
rises 75%; the count of expensive searches still satisfies the bound. In the halving engine one wrong admission
typed EXACT removes the true hypothesis for good: 39 mistakes in 40 tasks, against 0 with class-typed admission.
Repair, PROVED: admit the check-equivalence class A and filter the version space by "h(c) meets A". The true
hypothesis survives, halving runs over classes with at most 2Kr tests, and the mistake bound is unchanged. What is
learned is resolved to the class only. A cost bound when class admissions branch is OPEN.

**T5, scope.** The bound is PROVED and survived both falsifier passes. It bounds candidate tests. It does not
bound total work when queries add rounds (factor 2.70, W2-B). On the prototype it changes no verdict and no
charged check (W2-C, attack M3). On EDv0's 61 candidate checks per gap a capped share costs reach: the generic
ranks that fit are 3, 7, 15, 30 for shares 1/16, 1/8, 1/4, 1/2, and a main-list hit at rank 48 no longer fits at
1/4 (W2-F). With weights 1/2, 1/4, 1/8, 1/8 over relaxations, 0 of 12 mislocalised gaps are solved, because their
ranks are 28–91 and a share of 1/8 multiplies them by 8 (W2-E).

**T6 is relative to the family (W2-C, attack M5).** With a fully lawful channel and a false family the engine
returns EXACT 251 and is wrong (truth: accept x <= 251 or x = 254). Claims must name the family: EXACT_H and
CLASS_H. In W3, 2 of 11 class claims do not contain the target; both are deleted guards outside the edit grammar.

**T9, completed (W2-D, W2-E).** (a) PROVED: if two single-assumption violations are possible, the two worlds give
identical transcripts, so no deterministic rule names the culprit. (b) PROVED: dovetailing over relaxations costs
at most min over relaxations of floor(rank/weight). (c) FALSIFIED: single-assumption relaxations are complete; a
double fault is never found, so generators must range over sets of assumptions. (d) PROVED: "the relaxation that
produced the verified solution" is the failed assumption only when verified solutions are unique; otherwise the
answer follows the weights (weights .8/.2 report localisation, .2/.8 report the language). (e) EXPERIMENTALLY
SUPPORTED, small n: attribution matched the planted cause on 17 of 17 and 25 of 25 correct admissions and was
wrong on every false one. The label alarm fired on 12 of 12 flipped labels and on 7 of 24 gaps with correct
labels: usable as an abstention gate, FALSIFIED as a diagnosis.

**T1', tested (W3). EXPERIMENTALLY SUPPORTED on one generated suite.** Instrument: one charged check records every
site's value on the dev and corpus inputs, and for every boolean site the outcome with that site forced to the
other value. Decoder: decides each of about 30,000 single edits per gap from the readings alone; an edit inside
boolean site b passes example j exactly when b's new value lies in the set of values that make j pass. Decoder
exactness is PROVED by that locality argument and checked (0 of 1,565 decoded candidates failed dev when built;
0 of 5,305 sampled non-decoded edits passed). Result on 87 gaps: 79 solved within 64 charged checks (78 exact),
mean 3.63, max 9, against 16 for generic search (mean 275.5) and 0 for templates. One probe yields 12.81 bits on
average (6.81 to 14.97). The work moves off the charged meter: about 3,071 forced re-executions and 182,646 node
evaluations per gap, against 3,466 program runs for generic search. It is a gain only where a build costs much
more than a replay. Two-edit faults need a chain of probes (11 of 11 with two); deleted statements 4 of 12.
Audit by the PI: the run reproduces (0 of 87 per-gap lines differ). The 79 uses charged label lookups on corpus
inputs; without them 70 are solved, 0 wrong repairs are accepted and 2 of 11 class claims are wrong. The suite
generates dev and corpus inputs at the target's constants, so the share of exact claims does not transfer; the
check count does. Tested (`w3_far_inputs.py`): with inputs 6 to 9 away from the constants, mean 3.25 checks, and 9 of
47 EXACT claims wrong (stopped only by a gate that still has boundary inputs). The prototype claims EXACT when its
cheapest consistent edits agree on the corpus; 38 of its 70 successes rest on that prior and only 16 gaps had one
consistent edit in the whole grammar. This is T6 again: agreement on the lawful channel is not identity. The
rule must be S = G over the whole consistent set. With that rule (`w3_sound_typing.py`): 16 EXACT claims and 0 wrong
on the original suite, 11 and 1 wrong with far inputs. Every remaining error is a deleted statement or a two-edit
fault, that is, a failure of the family assumption (T8), which a typed claim cannot see.

**The operator, revised.**

    evolve(state, gap):
      OBSERVE   one generic instrument run (values and forced outcomes at every site)        1 check
      DECODE    version space per site from the readings, in classes of dev-equal candidates  0 checks
      QUERY     lawful experiments that split the surviving classes                           1 check each
      TYPE      one class left and no lawful query splits it: EXACT_H; several: CLASS_H[S,G]; none: go to RELAX
      RELAX     dovetail over sets of relaxed assumptions with capped shares; report the set that produced
                the verified solution, and say [redacted-dk3] that solution was unique
      LEARN     only from typed admissions, as classes (halving over classes); score only by K_unseen
      RETAIN    rent, then buy (ski-rental); nothing acquired may exceed its share

Answer to the sprint's question. A deterministic engine extends its language soundly by one move only: when the
typed version space of the current family H is empty, it passes to a larger family from a declared, weighted
lattice, and it records the pair (H refuted as a conjunction, H' that produced a verified solution). The extension
is knowledge, rather than a larger search space, exactly when it lowers cost on unseen instances of a generator
declared in advance (K_unseen > 0) by more than its share costs; by T2 and T13 that requires information per check
or a justified restriction, never an ordering. What cannot be had: a certificate from one gap (T7), the culprit
before a solution (T9a), a cheap proof of insufficiency (T11), or a family the designer did not put in the lattice.
