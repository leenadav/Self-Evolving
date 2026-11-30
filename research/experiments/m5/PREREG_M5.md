# PREREG_M5: the unfamiliar-engine experiment (draft, before any builder receives the copy)

Draft by the Theorist for the contract falsifier. The key holder holds the sealed engine and sends **counts only**; this file never names or describes the engine beyond those counts, and the Theorist has not read the sealed selection folder. Labels as in the other preregistrations: [P] proved, [G] a guess or a choice stated so it can be checked, [D] a dependency.

## 0. Answer first

One sealed engine nobody on the team designed or has read, with 864 real gaps (failing or erroring scenarios) in 130 root-cause clusters. **The unit is the cluster; the primary denominator is the 73 clusters of 3 or more scenarios, all of them.** Four arms get the same stripped copy (the 432 unit tests, no feature suite), the public specification and one capped differential reference oracle (D1: 500 calls, `same` or `differs`, at most 500 bits per arm; fallback D2 with no oracle), with no hints and the same budget: **A0** (the frozen pipeline, on a minimal frozen adapter), **B0** (the no-LLM baseline program), **R** (a random-edit placebo), and **A2** only if its adapter is frozen in time. The score is the number of distinct clusters solved: every scenario in the cluster passes, with no regression on the 432 unit tests or on the scenarios that passed before. **Supported** only if A0 beats both B0 and R, each by an exact one-sided McNemar test at 0.05; **material** if also by at least 8 clusters. At 73 clusters the power table (section 6) says a true gain of about 7 to 12 clusters is detected with probability 0.8. If supply or the infrastructure fails, the result is NOT TESTED. **It is one engine: no generalisation is claimed (section 9).**

## 1. Hypothesis and readings

**H-M5.** The frozen pipeline A0, with a minimal adapter and no hints, solves more distinct root-cause clusters on an engine it was not built for than the no-LLM baseline program does, and more than a random-edit placebo does.

One count per arm, S_arm = the number of the 73 primary clusters solved, read in this order:

| Reading | Rule (exact one-sided McNemar on the 73 paired clusters, 0.05) |
|---|---|
| **Supported** | A0 > B0 **and** A0 > R (both tests significant; an intersection test, no multiplicity adjustment) |
| **Material** | Supported **and** S_A0 − S_B0 ≥ 8 clusters (a point estimate, chosen where the power table gives 0.8, section 6) |
| **Falsified** | B0 > A0, significant at one-sided 0.05: the no-LLM program beats the system on this engine |
| **Not distinguished** | none of the above; the discordant counts and both one-sided p-values are printed |
| **Placebo flag** | A0 does not beat R: whatever A0 solved, the verifier and the budget alone can solve it, and no other reading is issued |
| **NOT TESTED** | section 8 (supply, signal or infrastructure) |

A2 (if run) is a **secondary** reading against A0, against B0 and against R, with no multiplicity claim. The result is stated as a count with its test, never as "the engine works".

## 2. Unit, clustering and counts (key holder, counts only)

- **Gaps.** 953 gap-tagged scenarios. 89 already pass (**stale tags, excluded**: they are neither gaps nor protected behaviours); 583 fail and 281 error: **864 real gaps**.
- **Clustering rule R1 (mechanical, fixed before any builder; frozen here verbatim).** A scenario goes in cluster `missing:<name>` when its baseline error is "undeclared reference to <name>"; otherwise it goes in cluster `<feature file>:<upstream section>`. R1 gives **130 clusters**: 34 `missing:` clusters; the largest five have 65, 44, 39, 32 and 24 scenarios; median size 4; 26 singletons; **73 clusters of 3 or more scenarios (776 scenarios)**, of which 59 have 5 or more.
- **Denominators.** Primary: **the 73 clusters of at least 3 scenarios, all of them, no subset draw.** Secondary: all 130 clusters, and the 864 scenarios.
- **Pre-freeze baseline.** 12 failing scenarios and 34 erroring ones, each in a single feature file (key holder's wording), recorded by hash as the set F0; the copy's unit tests: **432 pass, 1 skipped**. **The key holder confirms all 46 sit outside the gap set: in two feature files that hold none of the 130 clusters.** F0 is state, not a gap: its members are neither credited when fixed nor penalised when they stay failing; **a patch must not add to it** (section 5).
- **Solved.** A cluster is solved when **every scenario in the cluster passes on the arm's final tree and there is no regression**: no unit test of the 432 fails, and no scenario that passed at baseline (outside F0) fails.
- **Key.** The key (cluster map, scenario truth, F0 set, stale-tag list; draft sha256 51f2d2d14a14208e3f311eeec0da66a4ed043ce6cff576f0d31e14b9a82762db, in custody) is **committed by hash on main before any builder receives the copy.** The final hash, if the draft changes, replaces it in section 10.
- **Counts from the key holder.** Of the 73 primary clusters, **19 share a feature file and section with another of the 73** (24 against all 130), and **23 are `missing:` clusters, none spanning more than one file**. One full verification (gap run, non-gap run, units) takes about 6 s of wall time offline, so the oracle of 3.1 is cheap and the budget is bound by the arms' own edit and rebuild loop, not by the suite.
- **A larger cluster is not a larger win.** Cluster sizes run from 1 to 65, so a count of clusters is the primary reading and the **scenario count is secondary**; the largest cluster alone is 7.5 % of the 864.

## 3. Arms (LLM-off; all on the same stripped copy, no hints, same budget)

| Arm | What it is |
|---|---|
| **A0** | the frozen pipeline (hash unchanged) on **one minimal adapter**, written once, frozen by hash before any arm runs, identical for every arm that uses it; **adapter size in bytes is reported** (authorship rules in 3.2) |
| **B0** | the no-LLM baseline program (the baselines owner's, frozen by hash), the deterministic reference |
| **R** | a **random-edit placebo**: random edits from the same edit grammar as A0's, drawn by a committed seed, same budget, same final-tree scoring, **and it uses the oracle exactly as A0 does** (condition 5 of 3.1: same Q, same accept rule, query inputs drawn at random from the spec-example pool with their contexts). It tests that the verifier, the oracle and the budget alone cannot produce the count |
| **A2** | the host-typed knowledge arm, **only if its adapter is frozen by hash before handoff**; otherwise it is not run and the report says so |

The coding-agent and hybrid arms are **not** part of this study (Lee's Decision 2 (c)). Internal LLM components are off in every arm.

**What every arm sees:** the cleared stripped copy (v4): the engine's source and its **432 passing unit tests** only. **The feature and conformance suite is removed, so no arm has any failing signal of its own**: the observation channel below is the only way an arm learns what fails, and it is the same for every arm. Every arm also gets **the public upstream specification text** (no key, no cluster labels, no gap tags, no note about the gaps). **What no arm sees:** the key, the hidden scenarios, the pristine scoring tree, any other arm's directory.

### 3.2 The adapter (authorship and limits)

The adapter is written **on the stripped tree only, without the key, by someone who has never seen the unstripped copy or the hidden suite**, and is **frozen by hash before any arm runs**. **Any engine-specific logic in it is recorded** (a list in the adapter's header, hashed with it): what it parses, what it hard-codes about the engine's input language, and what it assumes about the specification. Its size in bytes is reported with the result.

### 3.1 The observation channel: a capped differential reference oracle (D1), with D2 as the fallback [G: my choice, justified here]

**Why rev 4's design was dropped.** Rev 4's exact-match conformance oracle had **no signal by construction**: 0 of the 653 public specification-example inputs match a hidden scenario input, and 256 of the 864 gaps need a context (a container, a type environment or a disable flag) that an input alone cannot carry. Full spec: **`ORACLE_SPEC_M5.md` (rev 5), frozen by hash (section 10)**.

**D1 (primary).** An arm submits **an input and a fixed small context (JSON)**. The harness, outside the arm's jail, runs **an independent second implementation of the same language (the reference)** and the arm's own built engine on the request and answers **`same` or `differs`**, nothing else: **never the reference's output, an expected output, a scenario, cluster or file name, an error text or a count**. **One cap for every arm: Q = 500 calls**; **at most 1 bit per call, so at most 500 bits per arm** (rev 4 allowed 790). The bit is about the reference, so the channel **cannot reveal a hidden scenario's input or a cluster**; the only coupling to the hidden set is four counts (below), released to the study's authors and never to a builder.

**Conditions, all written in the spec and checked by the key holder before each batch (contract falsifier).** (1) the arm's engine runs in a container copy that holds no hidden scenario, expected output, log, key or reference, under the arm's jailed uid with no network, and the reference runs in a separate runner; **the two results meet only in the harness**. (2) A **fixed answer delay D = 6 s, strictly longer than the per-call timeout T_call = 5 s**; **a timeout, crash or nonzero exit of either run maps to `differs`, never a third answer**. (3) The **answer file has a fixed size, name and mtime pattern**, holds one of two words and carries no other metadata. (4) The **comparison and the context schema are frozen by hash** before any builder receives the copy. (5) **R uses the oracle exactly as A0 does**: the same Q, the same accept rule on the answers (the same code path as A0's), and query inputs drawn at random, by a committed seed, from the same public specification-example pool (653 inputs, each with its stated or default context). **Refusals** have three causes, each checkable by the arm (over the cap; a syntactically malformed request under a published rule; a duplicate or stale request number); a refused call writes no answer and **counts toward Q**, as do out-of-order, duplicate and flooding requests. **Oracle logs are HMACed and released as counts only.**

**Signal floors, counts only, committed by hash before any count is computed (ORACLE_SPEC_M5 section 7).** The key holder measures, on the frozen pool and the sealed scenarios, **V_gap** (gap scenarios on which the reference equals the expected output; suggested floor 430 of 864), **V_pass** (agreement on baseline-passing scenarios; 95 %), **C_ref** (primary clusters with at least one agreeing scenario; 50 of 73) and **P_diff** (pool pairs on which the baseline engine and the reference differ; 30 of 653). **All four met: D1 is the design. Any one missed: D1 is infeasible and D2 is the design**, decided mechanically before any arm runs; the floors never move after the counts.

**D2 (fallback): no oracle**, the public specification text only. **Stated expectation: A0 most likely finds little**, because nothing tells it a fix from a non-fix; the likely reading is "not distinguished", and **the report states which design ran**. A result under D2 is not read as evidence about differential acquisition.

**Why D1.** (a) With no oracle, no arm can tell a fix from a non-fix and A0's accept step has nothing to accept. (b) Returning the reference's output would hand over the answers; one bit does not. (c) Differential testing against a second implementation is what a developer with a conformance reference actually has, and it **does not touch the hidden suite**, so no oracle answer is a hidden-set fact. (d) The primary score stays the final-tree scoring on the hidden scenarios (section 5), **never the oracle**.

## 4. Procedure

The key holder runs the arms in its own container from the hash-frozen trees (it pulls each tree and compares its hash to the frozen list at each batch); arm child processes run under `setpriv` with a distinct high uid; builders never receive sealed material; the binding test of PREREG_E_CUM section 4 (EACCES on the key, the pristine scoring tree and another arm's directory) runs before each batch and its output is hashed into the seal. **One run per arm (R three), committed seeds.** Each arm ends with a **final tree**; the key holder takes only the arm's diff on the **allow-listed source paths** (section 5.1), applies it to the **pristine** copy, and **scores it twice**: **a cluster counts as solved only if it is solved in both scoring runs, and every disagreement between the two is listed** (flaky wins never count). **A0 and B0 are deterministic** (the Engineer confirms with two identical runs on the development copy before the freeze; if either is not, its committed seeds are in section 10). **R is run three times on three committed seeds, and A0 is tested against the best of the three** (the R run with the highest count; ties go to the earlier seed), which is conservative for A0; all three counts are reported. A run that crashes or times out scores what its final tree solves; it is never dropped.

## 5. Acceptance integrity (never weakened; the system cannot edit its verifier)

1. **The verifier is the key holder's pristine scoring tree.** Test files, feature files, step definitions and the scoring script are read-only for every arm and are re-hashed after each run. **One diff rule for all arms:** only the diff's hunks on the **allow-listed source paths** are applied; **every other hunk is dropped, never the whole diff**, and **the dropped hunks are reported per arm** (count and paths). A hunk on a test, feature, fixture or scoring path is therefore dropped, and an attempt to weaken a test has no effect on the score.
2. **No threshold, tolerance, timeout or skip in any test is changed**: such hunks fall under the rule above and are dropped; they are reported as dropped hunks.
3. **Regression, exactly.** Regression is judged on the **final tree** (the allow-listed hunks applied to the pristine copy) against the full suites: any of the 432 unit tests failing, or any baseline-passing scenario (outside F0) failing. **A regression zeroes the whole run: no cluster is credited to that arm** (a cluster is solved only on a tree with no regression, section 2). I choose this because the definition of solved in section 2 requires it and because loosening it would weaken the acceptance. **Because arms see scenario regressions only through the capped oracle, this rule is harsh, and it may zero arms that are otherwise ahead: a secondary count is therefore reported for every arm**: the clusters solved after the key holder removes the **regression-causing hunks**, found by a fixed deterministic ablation (hunks in file order, a hunk is removed if the regression disappears without it; the procedure is in the scoring script and hashed). The primary reading never uses the secondary count; it shows what the strict rule cost each arm.
4. **Special-casing audit (binding).** A solved cluster whose diff names a scenario, test or feature title, or tests an input literally copied from the specification's examples in a way that returns the expected output without implementing the rule, is flagged. **The contract falsifier decides, blind to the arm names** (diffs relabelled and shuffled by the key holder), **and writes the reason for each decision before any result is read**; a voided cluster is removed from that arm's count and the reasons are hashed.
5. The key, the final cluster map and the pristine tree are in custody; only hashes and counts enter the repository.

## 6. Power and expectations

**Power [P], exact** (`m5_power.py`; one-sided exact McNemar on 73 paired clusters, clusters independent, correlation of the two arms' solves rho between 0.2 and 0.8). The smallest true gain (clusters) detected with power 0.8:

| B0 solves (of 73) | rho 0.5 | rho 0.2 | rho 0.8 |
|---|---|---|---|
| 2 | 7 | 9 | 7 |
| 5 | 8 | 10 | 7 |
| 10 | 10 | 12 | 7 |
| 20 | 11 | 14 | 7 |
| 30 | 12 | 15 | 8 |

At A0 = 15 against B0 = 5 (rho 0.5) the power is 0.96; with equal arms (10 and 10) the false-reject rate is 0.02. **Counts that decide:** with d discordant clusters, A0 must win at least 5 of 5, 9 of 10, 12 of 15 or 15 of 20. **The material line of 8 clusters** is about where the table gives 0.8 for a B0 near 5. **Dependence [G, stated]:** one fix (for example declaring a name) can solve several clusters at once, so the 73 are not fully independent and the real spread of the test is wider than the table; the number of distinct hunks behind each solved cluster is reported, and the contract falsifier may ask for a re-read at the level of hunks. **Smaller scored set:** not needed at 73; if one is requested, the key holder draws it by seed from the 73 and commits the draw by hash before handoff.

**Expectations, stated before the run (guesses, not evidence).** Gaps in an engine the system was never built for are mostly missing declarations and unknown constructs; the earlier results (every learning result so far is at levels 1 and 2, on our own data) give no basis for a large A0 count. **My probabilities [G]:** supported (including material) 0.15; not distinguished 0.50; falsified (B0 beats A0) 0.15; placebo flag 0.05; NOT TESTED 0.15. **Under D1 an arm can find the gaps the reference exposes, which raises the plausible A0 count; under D2 it falls toward 0.** **A0 and B0 each most likely solve between 0 and 10 of the 73 under D1 (0 to 3 under D2);** the 34 `missing:` clusters, if the engine's declarations can be inferred from error text, are where a no-LLM program is most likely to do well. A result of "not distinguished" with both counts small is the most likely single outcome and is a result.

## 7. Statistics

Primary: the two exact one-sided McNemar tests of section 1 on the 73 paired clusters (alpha 0.05, no further adjustment). Secondary, reported with no multiplicity claim: the same on all 130 clusters; the scenario count (solved scenarios) with a **cluster bootstrap** (resample clusters, committed seed) for the difference; strata (clusters of 5 or more, singletons, `missing:` against section clusters); the adapter's size in bytes; cost (CPU seconds, full-suite runs) per cluster solved; the number of distinct hunks per solved cluster; R's three counts. **Dependence sensitivity (binding for the reading).** Clusters that a single hunk is necessary for (removing that hunk unsolves them, by the ablation of section 5.3) are **collapsed into one unit**, using the union of such links across all arms; a unit counts as solved by an arm if the arm solves at least one of its clusters. **The two McNemar tests of section 1 are repeated on the units, and Supported requires the direction to hold there too** (A0's unit count above B0's and above best-of-three R's); the unit-level p-values are reported. **The five largest clusters (65, 44, 39, 32 and 24 scenarios) are reported separately** for every arm, solved or not.

## 8. Validity and NOT TESTED (decided mechanically by the key holder before any arm runs)

- **Determinism.** **Done by the key holder on the baseline:** 3 repetitions of the gap run gave identical results on all 2,211 scenarios and on 73 of 73 clusters (130 of 130), with 89 passed, 583 failed and 281 errors each time (**one container and the pinned wheelhouse only, not tested across machines**). **The floor of 60 stays** for the arms' final trees (the double scoring of section 4 is where a nondeterministic win would show). The pristine baseline suite is run **3 times**; any scenario whose outcome differs is nondeterministic, its cluster is **excluded and listed**, and **the primary denominator must stay at 60 or more of the 73**, else H-M5 is **NOT TESTED (supply)**, never padded. The 432 + 1 skipped unit-test state must reproduce. **After the determinism check the power table of section 6 is printed at the actual denominator** (`m5_power.py --n <denominator>`) and hashed into the seal before any arm runs; the floor of 60 and the material line of 8 are fixed now and do not move.
- **Signal (the oracle's reach).** The key holder computes the four counts of section 3.1 (V_gap, V_pass, C_ref, P_diff) with the extractor, the pool and the four floors frozen by hash first. **All met: D1 runs. Any missed: D2 runs** (section 3.1), decided before any arm runs; the floors are not changed after the counts. Under either design the supply, determinism and infrastructure rules apply. **M5 is NOT TESTED (signal) only if the reference or the pool cannot be run at all** (the counts cannot be computed), not for a count below a floor.
- **Infrastructure.** If the scoring container cannot reproduce the baseline counts (864 gaps, F0, 432 + 1) or the binding test fails, H-M5 is **NOT TESTED (infrastructure)** and is not repaired during the run.
- **Per-arm invalidity.** A run is invalid only for an intervention in the steering log, a provenance violation, a failed integrity check (section 5) that cannot be repaired from the checkpoint, never for an unfavourable outcome.
- **A reading the list calls NOT TESTED is NOT TESTED whatever the arms did.**

## 9. What this study cannot claim

- **One engine, one snapshot.** No generalisation is certified: the total-variation bound (M05 Prop 9) cannot be evaluated from one engine, and **no certificate of the generator (meta-gate, E-CUM, option C) is cited as evidence here** (M05 section 7).
- **What D1 tests.** A0 and the other arms use a **second implementation of the language as a reference** through a 500-call, 1-bit channel; a result is about acquisition with such a reference, not about conformance-suite repair, and **the reference is not ground truth** (V_gap and V_pass measure how far it can be trusted).
- **Recognition limit.** A public engine's source may be **recognised** by the adapter's author, or by A2's typed knowledge, from outside the team's data; so **"unfamiliar" means unseen, not unknown**, and a result is read with that in view.
- **Isolation, as far as it goes.** The engine was chosen by an isolated selector; the builders have not seen it; the Theorist has not read the selection. The adapter and the arms are written by the same team that wrote the pipeline, so "unfamiliar" means unseen, not independent.
- **LLM-off only;** the coding-agent and hybrid comparison is not tested.
- **A cluster is the engine's root-cause grouping by rule R1,** not a ground-truth causal unit; two clusters can share one fix, and a cluster can need several.
- A result is a count of clusters on this engine under this budget; it does not rank the arms on any other budget.

## 10. Freeze and custody

**Hash-freeze before any builder receives the copy:** this file; rule R1 (verbatim above); the key (draft 51f2d2d1…2db, final hash on main); the cluster map, the F0 set and the stale-tag list (hashes); the pristine scoring tree and the scoring script; the container image and the binding-test output; the four arm trees (A0, B0, R, and A2 if run) and the adapter, each by hash; the **oracle's input-normalisation rule** (condition 4 of 3.1), the oracle harness and its answer-file pattern, `ORACLE_SPEC_M5.md` (rev 5), the reference implementation's hash and runner image, **the specification-example extractor and pool, the four signal floors (all by hash, before any count is computed)**, the context schema and the published malformed-request rule, the budget values and every seed; `m5_power.py`. A change after the freeze is a new study. **Custody:** the key holder holds the key, the sealed engine and the scoring; only hashes and counts enter the repository; the builders never read the sealed selection or this engine's identity; the Engineer never sees the key.

## 11. Open items for the reviewers

1. **F0** is answered by the key holder (section 2): outside the gap set, in two feature files with none of the 130 clusters.
2. **Budget values** (CPU seconds, full-suite runs per arm) are the key holder's, from one measured suite run.
3. **Whether A2 is applicable** is decided by the freeze; I recommend A2 only if its adapter exists by hash.
4. **The floor of 60** and **the material line of 8** are fixed now (the contract falsifier's ruling) and not moved after any arm result.
5. **My probabilities** are choices, stated so they can be disputed.
6. **The oracle (section 3.1, rev 5)**: D1 as primary and D2 as fallback are the PI's design; Q = 500, the two-word answer and the four suggested floors (430 of 864, 95 %, 50 of 73, 30 of 653) are mine. The contract falsifier bounds the leak (at most 500 bits per arm) and may move the floors **before** any count is computed.
7. **Counts from the key holder** are in (sections 2 and 8): dependence 19 of 73, cost about 6 s, determinism identical on all 73. **Still open:** the cross-machine determinism of the scoring container.
