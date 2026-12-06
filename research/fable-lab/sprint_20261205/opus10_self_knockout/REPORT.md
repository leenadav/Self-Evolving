# Opus 10: self-knockout verification as a lawful internal source of ground truth (sprint 2026-12-05)

STATUS: COMPLETE (sprint scope, 11:24 UTC). Both worlds were run. Stdlib Python, deterministic (the world generator uses seeded `random.Random(seed)`; the engine uses no randomness).
Reproduce (about 3 s):
```
cd research/fable-lab/sprint_20261205/opus10_self_knockout && python3 selfko.py 40 > results_40.json && python3 census.py 40 > census_40.json && python3 summarize.py
python3 selfko.py 40 flat > results_40_flat.json && python3 census.py 40 flat > census_40_flat.json && python3 multi.py > multi_40.json
```
Files: `selfko.py` (language, world, fault operators, engine, arms A/B/C), `census.py` (site-wise identifiability and delta selection effect), `summarize.py` (per-class table, derived arm D) -> `results_40.json`, `census_40.json`, `arms_summary.json`, `table_40.txt`.

## Setup (definitions)
- Language: a program is a set of parsers (guard lists over a byte tuple: `len>=n`, `x[o]<=n`, `x[o]==c`, `x[o] in S`) plus a dispatcher (`x[0]` -> ordered list of parsers; the first parser that accepts wins). There are 6 parsers per program, and two of them share a dispatch key, so order matters.
- World: 40 programs (seeds 1000..1039). Dev inputs come from the header layouts: about 5 positives per parser (fields drawn uniformly inside their valid range, so boundary coverage is imperfect), about 5 one-guard-violating negatives, and 10 noise inputs, roughly 70 per program. Labels = the hidden original's outputs (source: **supplied labels**, the frozen labelled corpus). A held-out set of about 600 inputs per program is used only for evaluation and is never shown to the engine.
- Hidden knockouts: one per class per program (200 total): `tighten_le` (c -> c-d, d in 1..40), `tighten_len` (+1..4), `const` (eq constant changed), `set_remove` (one element dropped), `unregister` (parser removed from the dispatcher).
- Engine: observe the gap (dev disagreements) -> localize by trace (first failing guard of the expected parser, or a missing registration) -> site-local **consistent set** from decisive inputs (2 forced-guard evaluations per relevant input; not charged; counted as evaluations) -> propose a point -> **1 charged check = 1 full dev replay of 1 candidate**. For registrations, every insert position is charged.
- Schema acquisition: the first gap of a class with no schema gets a generic repair (every guard of the localized parser x every value 0..255, plus registrations; each try is one charged check). The edit is generalized to a schema (kind + direction), which is inverted into a fault operator.
- Self-knockout: the inverse fault is planted at **every other site** of the engine's current program (deltas 1, 4, 16). The reference is the engine's own pre-mutation outputs on the dev inputs. The engine runs its own repair pipeline and records reach, exact recovery (structurally equal to its pre-mutation program) and behaviour-only recovery (equal on dev inputs only). The census picks the point rule (`tight`/`loose`/`mid`/`nice`), where `nice` snaps to a value in the interval taken from the program's own sibling constants of the same kind or from 2^k-1, nearest the tight end. A schema is retained if it reaches at least one fault and repairs at least one.
- Arms: **A** admits the first passing (tightest) candidate and claims it exact. **B** uses the self-calibrated rule and claims exact if the width is 0, or if the per-program self-census showed 100% exact on at least 3 observed self-faults. **C** uses the tight rule and claims exact only if the site-local consistent set is a singleton. **D** (derived) uses B's rule with C's claim.
- Three outcomes are kept apart: exact inverse (equals the original), held-out behavioural equality (agreement on about 600 unseen inputs; a proxy for behavioural correctness), and dev acceptance.

## Results (40 programs, 200 hidden knockouts; 171 observed, 29 unobserved)
| arm | dev-pass | exact inverse | held-out equal | FALSE exact admissions | interval admissions | charged checks |
|---|---|---|---|---|---|---|
| A first-pass | 171 | 132 (77.2%) | 142 | **39** | 0 | 187 |
| B self-census claim | 171 | 138 (80.7%) | 150 | **9** | 57 | 193 |
| C strict site-local | 171 | 132 | 142 | **0** | 71 | 187 |
| D = B rule + C claim | 171 | **138** | **150** | **0** | 71 | 193 |

Per class (observed/hidden; A exact -> D exact): tighten_le 29/40, **9 -> 16** (held-out 10 -> 18); tighten_len 29/40, 19 -> 18; const 39/40, 39 -> 39; set_remove 35/40, 35 -> 35; unregister 39/40, 30 -> 30 (all 9 non-exact are dispatch-order ambiguities; D/C report them as intervals).
Costs: generic acquisition **3,971 charged checks** in total (const 1,513; set 1,262; tighten_le 1,190; tighten_len 5; unregister 1); 3 of the 5 exceed the 64-check budget. After acquisition: 187-193 checks for 171 gaps (about 1.1 per gap). **Self-experiments, reported separately:** 1,743 planted faults, 3,348 self charged checks (candidate replays), 760,578 program evaluations (47% of all 1,603,451). Wall time 2.3 s.
Census on own programs (`census_40.json`, 596 `le` sites, 240 `len` sites): the consistent set is a singleton at **1/596** and 10/240 sites. Tight rule exact at **91/596 (15.3%)** and 113/240. `nice` exact at 263/596 (44%) and 98/240.
Delta selection effect (`le`, tight rule): d=1 gives 91 observed of 596 planted, tight exact **91/91**; d=4: 91/229; d=16: 28/285; d=40: 16/318.

## Control: a world with NO shared constant structure (`python3 selfko.py 40 flat`, `python3 census.py 40 flat`)
`le` constants were drawn uniformly from 10..240. Hidden knockouts: 200, of which 162 were observed and 37 were [redacted-dk3]
- A: exact 123, held-out 138, false exact **39**.
- B: exact 120, held-out 137, false exact **10**.
- C: exact 123, false exact **0**, 64 intervals.
- D: exact 120, false exact **0**, 64 intervals.

The census on the single motivating program picked `nice` for `le` on 2 versus 0 self-exact cases, which overfits a tiny census. Hidden tighten_le exact went from 2/23 (A) to 3/23 (B), but overall exact fell from 123 to 120 (one class re-calibration hurt). Site-wise, tight is exact at 27/587 `le` sites (4.6%), `nice` at 17/587, and the consistent set is a singleton at **0/587** sites. Delta selection again: d=1 gives tight exact 27/27 observed; d=40 gives 14/412.
=> Calibration gains are world-dependent (+6 exact in the structured world, -3 in the flat world). The site-local strict claim rule gave 0 false exact admissions in both worlds (333 observed gaps). Determinism: re-running `selfko.py 40` reproduces `results_40.json` exactly, apart from `wall_s`.

## Claims
1. **PROVED (Lemma 1).** For one threshold site with every other site fixed, the constants consistent with the labels form an integer interval [lo, hi]: each decisive positive gives n >= v and each decisive negative gives n <= v-1, and the guard is monotone in n. The label-source program's own constant lies inside it. Checked by assertion at 836/836 sites.
2. **PROVED (Lemma 2: delta independence and selection).** For an observable planted tightening, the consistent interval at the site does not depend on d or on the current value at the site. So [redacted-dk3] the tight rule is exact is a property of (site, inputs), not of the fault. c -> c-d is observable iff some decisive positive has a value in (c-d, c]. Hence **with d=1, observable <=> boundary hit <=> tight rule exact**: a d=1 self-census reports 100% exact by construction (91/91 observed). This is the precise circularity: an inverse-planted fault is always inside the schema's repair space, and small deltas select exactly the identifiable sites. The measured exact rate ranges from 100% down to 5% purely with the engine's choice of d. EXPERIMENTALLY confirmed. The bias appears in the actual run: the motivating program's `le` census (deltas 1, [redacted-dk3-const], 16) put tight at 12/15 exact (80%), while the site-wise truth over all programs is 15%. Per-site deduplication, or the direct interval, removes the bias.
3. **PROVED (single-site faults in this language).** For `const` and `set_remove`, observed => identified: the gap is visible only through a decisive positive input that carries the missing value, and the minimal repair restores exactly that value. Results: 39/39 and 35/35 hidden; [redacted-dk3-const]/[redacted-dk3-const] and 23/23 self-planted. Self-knockout adds no identifiability information for these classes; it only confirms that the schema executes.
[redacted-dk3-const]. **EXPERIMENTALLY SUPPORTED.** The tightest-consistent-constant rule rarely recovers the planted constant (15% of `le` sites). The exact constant is unidentifiable from the dev inputs at more than 99% of `le` sites, so the correct admission is an interval or class, not a point. This qualitatively matches the real system (120/464 boundary hits; the tight "249" admissions).
5. **EXPERIMENTALLY SUPPORTED in the structured world; FALSIFIED as a general gain by the flat control (-3 exact).** Self-knockout calibration picked `nice` for `le` from the program's own constants, with no labels or original program involved. Hidden tighten_le exact went from 9/29 to 16/29. Caveat: my generator draws 50% of `le` constants from {7,15,31,63,127}. The census detects that structure but does not create it; on a program without such structure it would select `tight`. For `len` the census picked `tight`, and per-program re-calibration made one hidden case worse (19 -> 18).
6. **FALSIFIED.** "A self-knockout census over other sites licenses an exact claim at the gap site." Arm B made 9 false exact admissions (unregister: the census was 100% exact on other sites, but the gap site had several consistent dispatch positions). Population evidence about other sites cannot override the site-local consistent set, which the engine computes directly.
7. **PROVED (relative to the hypothesis class).** Claim exact iff the site-local consistent set is a singleton (arms C and D). If the true fault is a single-site fault of the localized class, the singleton must be the original (Lemma 1), so there are 0 false exact admissions (EXPERIMENTALLY 0/171). **Tested with two simultaneous hidden faults (`python3 multi.py > multi_40.json`).** 188 fault pairs; 179 observed; 172 gaps closed by iterative repair (305 charged checks). Each accepted edit had to strictly shrink the gap. 88 runs had every accepted edit's consistent set a singleton, so the strict rule claimed exact. Of those 88, **39 are not exact as whole programs**:
- **35** come from a second fault that was never observed: dev inputs never reach it, so the gap closed after one edit (50 runs closed after a single edit). Each edited site was correct, but whole-program exactness is not certifiable from dev inputs.
- **4** are genuine site-level false exact claims. The singleton was computed while another fault was still active, so the other fault distorted the decisive-input constraints.

=> Site-level soundness of the strict rule is **FALSIFIED outside the single-fault class (4/88)**. A claim must be scoped to "this site, assuming no other fault interacts". "Program equals original" can never be claimed from dev inputs (35/88).
8. **EXPERIMENTALLY SUPPORTED.** Retention: all 5 acquired schemas paid for themselves (reach > 0; repair cost about 1 check versus 1-1,513 checks generic). Library growth: 5 schemas, 4 point rules; no growth control was needed at this scale.

## What self-knockout cannot tell (limits)
(a) How often a class will occur in the future: the planting distribution is the engine's own choice, and Claim 2 shows the metric depends on it. (b) Faults at unreached sites: 29/200 hidden knockouts were unobservable (`le` 11, `len` 11, set 5, const 1, unregister 1), and the motivating census had [redacted-dk3-const] unreached `le` sites; for these the engine can only flag "unreached", never verify. (c) Classes whose schema was never acquired: there is no inverse to plant. (d) [redacted-dk3] hidden faults resemble planted ones: no exchangeability or IID assumption is made, so a census is an exact count over the engine's own sites, not an estimate of hidden-fault rates. What remains non-circular: reach under the available inputs, end-to-end executability and rank of the schema pipeline (always rank 1 here when observed, 0 failures), and calibration of point-selection rules against a truth the engine owns. But by Lemma 2 the identifiability part is computable directly without planting anything.

## Supplied versus acquired knowledge
| item | source |
|---|---|
| guard language, fault-operator syntax (inversion of kind+direction) | supplied (designer) |
| dev labels | supplied labels |
| repair schemas (5) | acquired from generic repairs of real gaps (1 per class) |
| point rule per class (`nice` for `le`, `tight` for `len`) | acquired by self-knockout census on own program |
| `nice` candidate pool (sibling constants, 2^k-1) | program-internal evidence plus a supplied 2^k-1 prior (designer choice; flag) |
| exact-versus-interval claim rule | supplied (Lemma 1/7 argument), not learned |
| held-out set, original program | evaluation only; never seen by the engine |

## Prior art (no component novelty claimed)
Mutation testing and the reachability-infection-propagation model (DeMillo-Lipton-Sayward 1978; Offutt/Voas). "Behaviour-only" recoveries are equivalent mutants restricted to the dev inputs. Overfitting-patch analysis in program repair (Smith et al. 2015; patch-correctness work). Self-supervised bug injection: BIFI (Yasunaga and Liang 2021), SelfAPR (Ye et al. 2022), BugLab (Allamanis et al. 2021). Version spaces (Mitchell 1982): the consistent interval is the version space of a 1-D threshold. Boundary-value analysis. The combination (inverse-schema self-planting used as an internal calibration oracle for point selection, plus the delta-selection lemma) is CONJECTURED new as a framing only.

## Failures and unfinished work
- Arm B's census-based claim rule is FALSIFIED (above).
- The `nice` win is tied to my generator. Not tested: a world whose constants have no shared structure.
- Multi-fault: only a two-fault probe (`multi.py`); no fix was developed for the interaction case. Not tested: false-positive (loosened) faults, route faults (wrong target), mask guards.
- The schema-acquisition order is fixed (first program); there is no cross-program acquisition variance study.
- Behavioural correctness is checked on about 600 held-out inputs, not proved over all lawful inputs.
