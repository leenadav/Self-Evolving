# Research sprint, 5 December 2026: can the engine construct its own concepts, repairs and experiments?

Development-only research. Base commit `6df787b`, branch `claude/busy-carson-do5gwk`. Nothing here changes the
detector, the frozen experiments, the admission criteria, the sealed environments or the real gate. All experiments
are on generated mini-languages or on open development records; none is generalisation evidence for EDv0.

PI: Fable. Workers: 11 Opus in wave 1 (two batches), 6 Opus in wave 2 (cross-examination and integration), 1 Opus
in wave 3. Every worker wrote only in its own folder. Worker reports are saved verbatim as `FINAL_MESSAGE.txt`.

## 1. Conclusions

1. **The architectural assumption "the engine evolves by acquiring repair operators" is falsified in the form the
   project has been using it.** An operator, a schema or a library concept is an ordering of tests over a
   candidate set that a generic edit grammar already covers. Reordering is zero-sum once equal behaviours are merged (T2). Four independent results
   agree:
   - on the real development knockouts the hand-written operators add no expressive power over one generic typed
     single-edit grammar, and they could not have been abstracted from the earlier ledger, which held no repair of
     their shape (`opus7_real_grounding`);
   - schema-first reuse made later repairs worse: 31 exact against 35 at 4 times the candidates when schemas
     are tried lazily, 29 at 22 times when they are tried first
     (`opus2_repair_synth`);
   - under a sound admission rule the schemas are inert: 0 of 87 verdicts change and the candidate count moves by
     at most 3, because the cost is the work to exhaust the candidate stream, not the rank of the first hit
     (`w2a_dovetail_rsynth`);
   - on the frozen lab no concept was ever retained and none of the 6 transfer tasks was solved by any learner
     (`w2b_lab_learner`).
2. **What the researchers added by hand each time was an instrument, not an operator.** The measured gain of
   threshold search is the probe: one experiment that returns 9.55 bits of site and up to 9.41 bits of value, but
   0.52 bits of value for a one-sided bound. The errors come from the order prior that sits on top (tightest value
   first). Information per check is the one resource that is not zero-sum (T1').
   The direct test (`w3_instrument`): one generic instrument (the value at every site, and the outcome with each
   boolean site forced) with one generic decoder solves 79 of 87 generated gaps within 64 charged checks, at a mean
   of 3.6 checks, against 16 for generic search and 0 for templates. The work does not vanish: it moves to about
   3,000 forced re-executions per probe, which the check meter does not count.
   Two limits found when I audited and re-ran it (0 of 87 per-gap lines differ from the worker's run). First, the
   79 uses charged label lookups on corpus inputs, a channel EDv0 does not have; without them the count is 70,
   with 0 wrong repairs accepted and 2 of 11 class claims wrong. Second, the suite generates its dev and corpus
   inputs at the target's constants (`rsynth.py:116-130`, called with the target), so the share of exact claims
   does not transfer to a detector whose fixtures sit away from the boundary. The check count does not depend on
   that; the share of EXACT claims does. I tested this (`fable_pi/w3_far_inputs.py`): with dev and corpus inputs planted
   6 to 9 away from the constants the mean stays at 3.25 checks, but 9 of 47 EXACT claims are wrong and are stopped
   only by the gate, whose inputs still sit at the constants (3 of 73 in the original suite). Third, the prototype
   types EXACT when its cheapest consistent edits agree on the corpus, not when the whole consistent set is one
   edit. 38 of its 70 successes rest on that cheapest-edit prior, which is right here because every knockout is one
   small edit; only 16 gaps had exactly one consistent edit in the whole grammar. So the result is the check count.
   The exact share is an artefact of the suite, and the EXACT rule must be S = G over the whole consistent set.
   I built that rule on the same instrument (`fable_pi/w3_sound_typing.py`). Wrong EXACT claims fall from 3 to 0 on
   the original suite and from 9 to 1 with inputs away from the constants (11 to 1 with lookups). EXACT claims fall
   too, from 73 to 16 and from 47 to 11: most repairs become class claims. Every remaining error (1 wrong EXACT,
   and 3 to 9 class claims that miss the target) is a deleted statement or a two-edit fault, where the true repair
   is outside the single-edit family. The mean stays between 2.6 and 5.6 checks.
3. **Typed admission removes the false admissions.** Claim EXACT only when the lawful channel collapses the version
   space at the repaired site (tightest member S equals loosest member G); otherwise claim the class or abstain.
   Four independent prototypes: 0 wrong among 965 certified outputs (`opus3_experiments`); 0 false exact claims in
   171 and 162 gaps against 39 for first-pass admission (`opus10_self_knockout`); 58 EXACT claims with 0 wrong
   (`w2a_dovetail_rsynth`); 28 successes with 0 false admissions on the frozen lab against 23 with 3 for the best
   baseline (`w2b_lab_learner`; tuned between two runs on the frozen cases, so it needs fresh cases).
   The two false admissions in the EDv0 scorecard are this case: the labelled channel supports only a class.
   The claim is relative to the assumed family: with a wrong family, a fully lawful channel still returns a wrong
   EXACT (`w2c_falsifier2`), so the type must name the family.
4. **Limits that are proved, not conjectured.** One gap cannot certify a concept beyond itself. An assumed concept
   family fails silently. An empty version space refutes a conjunction of assumptions, not the language.
   Certifying that the language is insufficient costs a number of queries exponential in what the language sees.
   Testing a schema on faults produced by its own inverse is circular. No deterministic keep-or-evict rule has
   sublinear regret. Generic repair does not fit in 64 charged checks.
5. **What is guaranteed.** With recurring mechanisms, signatures that separate them and class-typed
   evidence, the number of expensive searches is bounded (T4). Under
   weighted dovetailing a wrong concept costs at most a factor `1/(1-eps)` in candidates (T5; confirmed on 261
   gap-runs with 0 violations, and tight). Neither result creates information.

The mathematics is in `fable_pi/THEORY.md`. The verdict of the two falsifier passes is in `opus4_falsifier/` and
`w2c_falsifier2/`.

## 2. Claims and status

| # | Claim | Status | Evidence |
|---|---|---|---|
| T1 | Within B candidate tests an engine reaches at most B candidates; concepts only move reach | PROVED | `fable_pi/evo_model.py`, `opus11_growth_control` |
| T1' | B observations with alphabets k_i separate at most the product of the k_i candidates; a probe is exponentially stronger than a candidate test | PROVED | `fable_pi/instrument_model.py`, `opus11_growth_control`, `w3_instrument` |
| T2 | The sum over targets of log cost is the same for every test order | PROVED when each behaviour is one candidate; FALSIFIED when equal candidates count separately (skipping duplicates is a real gain) | `fable_pi/evo_model.py`, `w2c_falsifier2` |
| T3 | An unrestricted environment forces the generic cost on every task | PROVED | `fable_pi/evo_model.py` |
| T4a | Halving over unions of at most K schemas: at most K log2(\|S\|+1) expensive searches, cheap set at most 2Kr | PROVED given exact or class-typed revelation; sharpened to ceil(log2 of the class count) - 1 and tight; halving is not optimal; not runnable at realistic size | `fable_pi/evo_model.py`, `w2d_math_attack` |
| T4b | Conservative generalisation: at most K(h+1) expensive searches under distinct signatures | PROVED under that assumption; FALSIFIED without it (2N mistakes on N pairs for every single-merge greedy rule) | `fable_pi/evo_model.py`, `w2d_math_attack` |
| T4c | A wrong admission treated as exact evidence voids T4 (39 mistakes in 40 tasks after one; 0 with class-typed admission) | PROVED | `fable_pi/THEORY.md`, `w2d_math_attack`, `w2c_falsifier2` |
| T5 | Earliest-virtual-deadline dovetailing: cost at most min over generators of ceil(rank/weight) | PROVED for candidates; FALSIFIED for total work when queries add rounds | `fable_pi/evo_model.py`, `opus11_growth_control`, `w2a_dovetail_rsynth`, `w2b_lab_learner` |
| T6 | Hypotheses that agree on every lawful experiment cannot be separated; admission must be typed, and the type must name the assumed family | PROVED | `opus3_experiments`, `opus1_foundations`, `w2c_falsifier2` |
| T7 | One gap cannot tell a concept from a lookup table | PROVED | `opus1_foundations`, `opus4_falsifier` |
| T8 | A unique survivor is wrong whenever the family assumption is false, and nothing signals it | EXPERIMENTALLY SUPPORTED (exact, 662 of 662) | `opus1_foundations` |
| T9 | An empty version space does not say which assumption failed; attribution is possible only after a verified solution, and is unique only if that solution is | PROVED; "single-assumption relaxations suffice" FALSIFIED (double faults) | `opus4_falsifier`, `w2e_relaxation`, `w2d_math_attack` |
| T10 | Self-knockout verifies a concept beyond its gap | FALSIFIED | `opus10_self_knockout` |
| T11 | Certifying insufficiency needs 2^(k+1) queries in the bit model | PROVED | `opus6_insufficiency` |
| T12 | Deterministic retention has linear regret; ski-rental eviction is constant-competitive | PROVED | `opus11_growth_control` |
| E1 | A template-free generic repair constructor beats an EDv0-like template set | EXPERIMENTALLY SUPPORTED on one generated suite whose examples sit at the target's constants | `opus2_repair_synth`, `opus4_falsifier` item 18 |
| E2 | Library learning solves tasks that enumeration cannot at equal total compute | PARTLY FALSIFIED: easy-first only, and plain reuse of earlier solutions recovers 5 of the 7 gains and wins in the string domain (16 of 21 against 6) | `opus8_engine`, `w2c_falsifier2` |
| E3 | Conflict-guided feature construction recovers a hidden feature | EXPERIMENTALLY SUPPORTED (17 of 20) on small grammars; no advantage over blind enumeration shown | `opus6_insufficiency` |
| E4 | The 2/8 to 6/8 dev gain is progress of the engine | FALSIFIED as stated: a construction-set fit | `opus4_falsifier` items 4, 13; `opus7_real_grounding` |
| T13 | Under sound admission the cost is the work to exhaust the candidate stream, so a concept that only reorders saves nothing | PROVED (counting); EXPERIMENTALLY SUPPORTED (0 of 87 verdicts change) | `w2a_dovetail_rsynth` |
| I1 | One generic instrument and one generic decoder bring generic repair inside 64 charged checks | EXPERIMENTALLY SUPPORTED on one generated suite (70 of 87 without label lookups, 79 with; mean 3.2 to 3.6 checks); the work moves to uncharged replays; inputs sit at the target's constants, and its EXACT rule fails when they do not (9 of 47 claims wrong); untested on the real detector | `w3_instrument` |
| K | Bits saved on later tasks measure acquired knowledge | FALSIFIED as stated (a lookup table scores higher); holds only on unseen instances of a generator declared in advance | `w2c_falsifier2` |

## 3. Experiments, baselines and how to reproduce

Python 3 standard library only, deterministic, no network. Run each command from the folder named.

| Folder | What it is | Command | Headline numbers |
|---|---|---|---|
| `fable_pi` | PI model of T1 to T6; instrument model | `python3 evo_model.py` (about 70 s); `python3 instrument_model.py` | 200 tasks, 4 mechanisms: 33,712 tests against 141,105 generic, 8 uncovered (bound 11); adversary: 1,440 per task for every engine; one probe: 11.0 to 6.9 bits, site decoded 658 of 658 |
| `opus1_foundations` | Definitions, certificates, exact query counts | `python3 verify_queries.py`, `python3 certify_extend.py` | dev-only Occam wrong on 1,440 of 1,696 targets; with 8 queries 1,696 of 1,696 |
| `opus2_repair_synth` | Generic repair constructor, schemas by anti-unification | `python3 rsynth.py && python3 gen2.py && python3 closed_fix.py` | 87 knockouts, 10 classes: generic 71 exact against templates 48; schema-first later sequence 29 to 31 exact against 35 |
| `opus3_experiments` | Lawful experiments, identifiability, abstention | `python3 ident.py all` | 200 tight-bound instances: tightest-first wrong 138; certified outputs wrong 0 |
| `opus4_falsifier` | 24 attacks with scripts | see `ATTACKS.md` | 5 fatal, 8 major |
| `opus5_lab` | Frozen lab: 52 cases, 2 domains, 3 baselines | `mkdir -p cases hidden && python3 gen_cases.py`, then `python3 run_lab.py --learner lab.baselines:b2` | success / false admissions: B1 17/9, B2 23/3, B3 14/9; transfer tasks 0 of 6 for all |
| `opus6_insufficiency` | Conflict certificates, feature construction, exact game trees | `python3 insuff.py --v2`, `python3 gametree.py` | classifier 47 of 48; hidden feature exact 17 of 20 |
| `opus7_real_grounding` | The real dev knockouts as generic edits, in bits | `python3 rank_bits.py`, `python3 classify_edits.py` | true-fix rank 88 of 881 against 1 of 9; site 9.55 bits, one-sided bound value 0.52 bits |
| `opus8_engine` | Independent library-learning engine, 2 non-networking domains | `python3 run.py && python3 decisive.py` | easy-first 24 of 24 against 15; hard-first 15 against 15 |
| `opus9_prior_art` | Prior art, 30 citations verified online | none | no mechanism is new as a principle |
| `opus10_self_knockout` | Self-planted faults as internal ground truth | `python3 selfko.py 40`, `python3 census.py 40`, `python3 multi.py` | false exact 39 first-pass against 0 with the site-local rule; census circular |
| `opus11_growth_control` | Price of a larger library, schedulers, eviction | `python3 growth_sim.py`, `python3 edv0_table.py` | weighted dovetail worst slowdown 1.332 (bound 4/3); round-robin 35 times |
| `w2a_dovetail_rsynth` | T5 scheduler on the prototype that failed | `python3 dove.py`, `python3 dove_first.py` | bound holds on 261 gap-runs and is tight; savings from schemas: none |
| `w2b_lab_learner` | Independent learner on the frozen lab | copy `opus5_lab` to `lab_copy`, then `python3 lab_copy/run_lab.py --learner w2b:solve` | 28 successes, 0 false admissions; criteria 4, 5, 6 fail |
| `w2c_falsifier2` | Second falsifier pass, on the PI theory and the later prototypes | see `ATTACKS2.txt` | 2 fatal, 8 major; T5 survives |
| `w2d_math_attack` | Attack on T4 and T9, exhaustive game trees | `python3 verify_halving.py`, `python3 verify_lgg_poison_dq.py` | halving bound tight on 12 of 60 classes and not optimal on 43; greedy merging without signatures makes 2N mistakes |
| `w2e_relaxation` | Scheduling the relaxations of each assumption | `python3 relax.py` | wrong label flagged 12 of 12; mislocalised fixes exceed 64 checks on 11 of 12 |
| `w2f_edv0_map` | Engineering map onto the real EDv0 code | none | `HANDOFF_ENGINEERING.txt` |
| `w3_instrument` | Generic instrument and decoder under EDv0 accounting | `python3 edv0_baselines.py && python3 instrument.py && python3 analyse_w3.py` | within 64 checks: 70 of 87 without label lookups and 79 with, against 16 (generic search) and 0 (templates) |

The lab's target files are not committed: the repository's data guard refuses a folder named `hidden`. They
regenerate byte for byte with the command above, and `FROZEN_MANIFEST.json` is unchanged by regeneration (checked).

## 4. Supplied and acquired

| Supplied to every prototype | Acquired by a prototype |
|---|---|
| The substrate: a generic edit or term grammar and its interpreter | Probe readings and the version space decoded from them |
| Labelled examples and the lawful channel, each with its source | Typed admissions (EXACT, CLASS with S and G, abstention with a reason) |
| The instrumentation points (which values can be observed) | Schemas by anti-unification (re-derived: threshold, value set, route; new: offset shift, mask, guard insertion) |
| Schema lattice, signatures, retention rule, weights, budgets | Ledger of candidates saved and wasted per schema |
| The feature meta-grammar (Opus 6); the curriculum and its order (Opus 8) | One hidden feature per task (Opus 6); library definitions (Opus 8) |

Nothing acquired lies outside what the supplied grammars can already express. The sprint found no mechanism that
constructs a primitive, an instrument or a feature outside a supplied meta-grammar, and the falsifier's position
that none can is unrefuted.

## 5. Second and third wave: what was attacked and what happened

| Attacked or tested | Folder | Outcome |
|---|---|---|
| The T5 scheduler, on the prototype where schema reuse had lost | `w2a_dovetail_rsynth` | Bound confirmed and tight. Predicted savings refuted: schemas save about nothing. First-hit admission gave 7 wrong EXACT claims; collecting all survivors gave 58 EXACT and 0 wrong. |
| The frozen lab, with a learner built from the surviving mechanisms | `w2b_lab_learner` | 28 successes and 0 false admissions (best baseline 23 and 3). 0 concepts retained, 0 of 6 transfer tasks, criteria 4 to 6 fail. Tuned between two runs on the frozen cases, so not independent evidence. Capped-share bound falsified for total work (factor 2.70). |
| The PI theory | `w2c_falsifier2` | The knowledge measure is falsified as stated: a lookup table scores 201.8 bits against 142.6 for the true schemas; on unseen targets -3.5 against +31.6. T2 fails when equal candidates count separately. Learning from admitted fixes at 1 false admission in 8 fills the library with junk (11 of the first 12 entries). A wrong family gives a wrong EXACT. Opus 8's result is partly explained by plain reuse. T5 survives. |
| T4 and T9 | `w2d_math_attack` | T4a proved, sharpened and shown tight; halving is not optimal. T4b without signatures falsified. One wrong EXACT admission: 39 mistakes in 40 tasks; class-typed admission: 0, with the bound restored by halving over classes. No a-priori attribution (proved). Single-assumption relaxation misses double faults. Attribution follows the weights unless the verified solution is unique. |
| Relaxation scheduling as an experiment | `w2e_relaxation` | Attribution matched the planted cause on every correct admission (17 of 17, 25 of 25) and was wrong on every false one. Flipped labels flagged 12 of 12, but the flag also fired on 7 of 24 gaps with correct labels: an abstention gate, not a diagnosis. Mislocalised fixes: 0 of 12 solved under the PI's weights; 11 of 12 exceed 64 checks. |
| The mapping onto the real code (read-only) | `w2f_edv0_map` | Typed admission, meters and the scheduler each map to a few named lines. New finding from code reading: the probe picks its inputs by the supplied label field in every labels mode, so supplied labels steer the bound even when labels are withheld. Four wave-1 statements corrected. |
| The instrument hypothesis | `w3_instrument` | Supported on the generated suite: 79 of 87 gaps within 64 charged checks (78 exact) with label lookups, 70 without; mean 3.63, max 9. Re-run by the PI with identical per-gap results. Inputs are generated at the target's constants, so the exact share does not transfer. One probe yields 12.8 bits on average. Per gap about 3,071 forced re-executions and 182,646 node evaluations, against 3,466 program runs for generic search. Two-edit faults needed chained probes; deleted statements 4 of 12; 2 of 11 class claims did not contain the target. |
| The instrument prototype's EXACT rule, by the PI | `fable_pi/w3_far_inputs.py` | Dev and corpus inputs moved 6 to [redacted-dk3-const] away from the target's constants; gate unchanged. 73 gaps remain observable. Mean 3.25 checks, max [redacted-dk3-const]. Without lookups: 47 EXACT claims, [redacted-dk3-const] wrong (all stopped by the gate), 19 class claims right and 2 wrong, 5 abstentions. With lookups: 67 EXACT claims, 11 wrong, mean [redacted-dk3-const].93 checks, max 63. The check count holds; the EXACT rule is unsound. |
| The sound EXACT rule on the same instrument, by the PI | `fable_pi/w3_sound_typing.py` | EXACT only when the whole consistent set, after lookups, is one program. Original suite, no lookups: 16 EXACT, 0 wrong; 68 class claims, 64 contain the target; mean 2.59 checks. Inputs away from the constants, no lookups: 11 EXACT, 1 wrong; 57 class claims, 48 contain the target; mean 2.75. With lookups: 29 EXACT (1 wrong) and 28 EXACT (1 wrong). Every error is a deleted statement or a two-edit fault: the true repair is outside the single-edit family and nothing signals it. |
| The withheld-label path in the real dev engine, read-only | `w4_label_path` | Confirmed by a second independent reading. With threshold search on (off by default, `edv0.py:133, 151`) and labels withheld, `positives()` still picks probe inputs by the staged label field (`threshold.py:245-246`), and the withheld filter (`edv0.py:482-483`) passes the resulting candidates because their source is the probe. Not checked: [redacted-dk3] any recorded run used that combination. |
| The report's own numbers | `w4_number_audit` | Partial: 25 claims of section 1 checked; 22 match, 0 mismatch, 3 had no artifact (now `fable_pi/w3_tier_audit.txt` and `fable_pi/w3_sound_typing_near.json`). Sections 2 and 5 were not audited. |
| Reproduction in a scratch copy | `w4_repro` | [redacted-dk3-const] of 11 reproduce commands re-ran with exit code 0 and results identical to the committed ones (wall-time fields ignored). 3 had not finished when the auditor stopped (`growth_sim.py`, `dove.py`, `gametree.py`, all run concurrently) and are unverified. |

Redirections made during the sprint: schema-first reuse was dropped after it lost (wave 1), the scheduler was then
tested on it and its predicted savings failed (wave 2), and the remaining effort went to the instrument (wave 3).

## 6. Proposed next evolution of EDv0 (for decision; nothing is changed by this sprint)

1. **Typed admission.** Every admission carries S, G, the lawful experiments run and the claim EXACT or CLASS.
   No new capability; it turns the two false admissions into sound class admissions and it is the precondition for
   learning anything from admitted repairs (T4c). Predicted effect on the 8 dev gaps, from code reading only
   (CONJECTURED): false admissions 2 to 0, and EXACT claims 6 to 1, because the probe replays positives only and
   cannot bound the loose side. Replaying one batch of negatives on the same probe build would supply that bound.
2. **A unit-honest cost ledger.** Builds, replays, recorded values, gate bits and candidate constructions on
   separate meters. One probe is one check and about ten bits; say both.
3. **One generic instrument and one generic decoder in place of per-mechanism operators.** Observed values and
   forced-flip bits at every expression site, including dispatcher returns; the decoder computes the consistent
   single edits per site with S and G. Threshold search, value-set extension and route search are special cases.
   This is what brought generic repair inside the budget on the generated suite (`w3_instrument`). On the real
   detector it is untested, and it pays only if a replay is much cheaper than a build.
4. **A channel decision, not an inference fix, for exact bounds.** The reference boundary tests fail on the parent
   and the parent-relative gate bit discards them. Reading them absolutely would be a lawful source for the G side.
   This belongs to Lee and the gate lane.
5. **Scheduling.** Weighted dovetailing with a capped share for anything acquired; generic search runs as a
   separately metered consolidation job, because it does not fit the online budget. A capped share is not free on
   61 candidate checks: at a share of 1/4 a main-list hit at rank 48 no longer fits (`w2f_edv0_map/evd_table.py`).
6. **Do not build** a schema library, a self-knockout retention gate or a curriculum of concepts for EDv0 on the
   present evidence.

Details with file and line references: `w2f_edv0_map/HANDOFF_ENGINEERING.txt`, `HANDOFF_OPUS_ENGINEERING.md`.

## 7. Open obstacles, ranked

1. Constructing an instrument that is outside every supplied instrumentation grammar. This is where "the engine
   extends itself" now lives, and nothing in this sprint does it.
2. A lawful source for the loose side of a bound. Without one, exact inverse recovery of a tightened bound is
   impossible on the permitted channel.
3. The bootstrapping barrier. Generic search does not fit the online budget, so no examples accumulate to abstract
   from; a planted concept whose instances base search cannot reach was never formed.
4. Sound admission costs exhaustion of the candidate stream. Decoders that compute a version space from readings,
   without enumerating it, are needed for every edit shape. Wave 3 built one for single edits in a toy language;
   two-edit faults needed chained probes and deleted statements mostly failed (4 of 12 solved).
5. Insufficiency cannot be certified inside a fixed budget; "language too small" and "budget too small" look alike.
6. Learning unions of mechanisms without observable signatures; no efficient algorithm with a mistake bound.
7. Interacting faults: with two simultaneous faults whole-program exactness is not certifiable from dev inputs.
8. Evaluation hygiene: the task generator must be frozen before a concept exists; the lab hides targets by
   convention only; one learner was tuned between two runs on frozen cases.
9. Learning from the engine's own admissions: sound only from class-typed admissions; a cost bound when a class
   admission branches is open, and so is a mistake bound for merging without signatures.

## 8. Files

- `fable_pi/THEORY.md`: the mathematical formulation. `fable_pi/evo_model.py`, `fable_pi/instrument_model.py`:
  executable checks.
- `HANDOFF_OPUS_ENGINEERING.md`, `HANDOFF_ASTRA_MATH.md`: the two handoffs.
- `SHA256SUMS`: hashes of every file in this folder at commit time.
- Not checked against the repository's lint configuration: the worker code would need that before any pull request.
