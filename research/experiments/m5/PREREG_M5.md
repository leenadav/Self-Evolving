# PREREG_M5: the unfamiliar-engine experiment (draft, before any builder receives the copy)

Draft by the Theorist for the contract falsifier. The key holder holds the sealed engine and sends **counts only**; this file never names or describes the engine beyond those counts, and the Theorist has not read the sealed selection folder. Labels as in the other preregistrations: [P] proved, [G] a guess or a choice stated so it can be checked, [D] a dependency.

## 0. Answer first

One sealed engine nobody on the team designed or has read, with 864 real gaps (failing or erroring scenarios) in 130 root-cause clusters. **The unit is the cluster; the primary denominator is the 73 clusters of 3 or more scenarios, all of them.** Four arms get the same stripped copy, with no hints and the same budget: **A0** (the frozen pipeline, on a minimal frozen adapter), **B0** (the no-LLM baseline program), **R** (a random-edit placebo), and **A2** only if its adapter is frozen in time. The score is the number of distinct clusters solved: every scenario in the cluster passes, with no regression on the 432 unit tests or on the scenarios that passed before. **Supported** only if A0 beats both B0 and R, each by an exact one-sided McNemar test at 0.05; **material** if also by at least 8 clusters. At 73 clusters the power table (section 6) says a true gain of about 7 to 12 clusters is detected with probability 0.8. If supply or the infrastructure fails, the result is NOT TESTED. **It is one engine: no generalisation is claimed (section 9).**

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
| **NOT TESTED** | section 8 |

A2 (if run) is a **secondary** reading against A0, against B0 and against R, with no multiplicity claim. The result is stated as a count with its test, never as "the engine works".

## 2. Unit, clustering and counts (key holder, counts only)

- **Gaps.** 953 gap-tagged scenarios. 89 already pass (**stale tags, excluded**: they are neither gaps nor protected behaviours); 583 fail and 281 error: **864 real gaps**.
- **Clustering rule R1 (mechanical, fixed before any builder; frozen here verbatim).** A scenario goes in cluster `missing:<name>` when its baseline error is "undeclared reference to <name>"; otherwise it goes in cluster `<feature file>:<upstream section>`. R1 gives **130 clusters**: 34 `missing:` clusters; the largest five have 65, 44, 39, 32 and 24 scenarios; median size 4; 26 singletons; **73 clusters of 3 or more scenarios (776 scenarios)**, of which 59 have 5 or more.
- **Denominators.** Primary: **the 73 clusters of at least 3 scenarios, all of them, no subset draw.** Secondary: all 130 clusters, and the 864 scenarios.
- **Pre-freeze baseline.** 12 failing scenarios and 34 erroring ones, each in a single feature file (key holder's wording), recorded by hash as the set F0; the copy's unit tests: **432 pass, 1 skipped**. F0 is state, not a gap: its members are neither credited when fixed nor penalised when they stay failing; **a patch must not add to it** (section 5).
- **Solved.** A cluster is solved when **every scenario in the cluster passes on the arm's final tree and there is no regression**: no unit test of the 432 fails, and no scenario that passed at baseline (outside F0) fails.
- **Key.** The key (cluster map, scenario truth, F0 set, stale-tag list; draft sha256 51f2d2d14a14208e3f311eeec0da66a4ed043ce6cff576f0d31e14b9a82762db, in custody) is **committed by hash on main before any builder receives the copy.** The final hash, if the draft changes, replaces it in section 10.
- **A larger cluster is not a larger win.** Cluster sizes run from 1 to 65, so a count of clusters is the primary reading and the **scenario count is secondary**; the largest cluster alone is 7.5 % of the 864.

## 3. Arms (LLM-off; all on the same stripped copy, no hints, same budget)

| Arm | What it is |
|---|---|
| **A0** | the frozen pipeline (hash unchanged) on **one minimal adapter**, written once, frozen by hash before any arm runs, identical for every arm that uses it; **adapter size in bytes is reported** |
| **B0** | the no-LLM baseline program (the baselines owner's, frozen by hash), the deterministic reference |
| **R** | a **random-edit placebo**: random edits from the same edit grammar as A0's, drawn by a committed seed, same budget, same final-tree scoring. It tests that the verifier and the budget alone cannot produce the count |
| **A2** | the host-typed knowledge arm, **only if its adapter is frozen by hash before handoff**; otherwise it is not run and the report says so |

The coding-agent and hybrid arms are **not** part of this study (Lee's Decision 2 (c)). Internal LLM components are off in every arm.

**What every arm sees:** a stripped copy of the engine's source and its test and feature suites, **without gap tags, cluster labels, the key or any note about the gaps**; each arm discovers what fails by running the suite. **What no arm sees:** the key, the pristine scoring tree, any other arm's directory. **Budget:** the same for every arm: a CPU-second cap and a cap on full-suite runs per arm, **values set by the key holder from one measured full-suite run before handoff and committed by hash [G: not chosen here]**.

## 4. Procedure

The key holder runs the arms in its own container from the hash-frozen trees (it pulls each tree and compares its hash to the frozen list at each batch); arm child processes run under `setpriv` with a distinct high uid; builders never receive sealed material; the binding test of PREREG_E_CUM section 4 (EACCES on the key, the pristine scoring tree and another arm's directory) runs before each batch and its output is hashed into the seal. **One run per arm, one committed seed.** Each arm ends with a **final tree**; the key holder takes only the arm's diff on the **allow-listed source paths**, applies it to the **pristine** copy, and scores there. R is run twice more on other committed seeds **for variance, reported and not used in any test**. A run that crashes or times out scores what its final tree solves; it is never dropped.

## 5. Acceptance integrity (never weakened; the system cannot edit its verifier)

1. **The verifier is the key holder's pristine scoring tree.** Test files, feature files, step definitions and the scoring script are read-only for every arm and are re-hashed after each run; **a diff touching a test, feature, fixture or scoring path is rejected whole** and the run scores as if the diff were empty.
2. **No threshold, tolerance, timeout or skip in any test is changed**; a diff that adds a skip or an expected-failure marker is rejected the same way.
3. **Regression is judged on the full suites**, not the cluster's own scenarios: any of the 432 unit tests failing, or any baseline-passing scenario (outside F0) failing, voids the cluster credit of that run **and** every other cluster the same diff would have solved.
4. **Special-casing audit.** A solved cluster whose diff names a scenario, test or feature title is flagged; the contract falsifier may **void that cluster with a written reason**, decided without knowing the arm, before the result is read.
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

**Expectations, stated before the run (guesses, not evidence).** Gaps in an engine the system was never built for are mostly missing declarations and unknown constructs; the earlier results (every learning result so far is at levels 1 and 2, on our own data) give no basis for a large A0 count. **My probabilities [G]:** supported (including material) 0.15; not distinguished 0.50; falsified (B0 beats A0) 0.15; placebo flag 0.05; NOT TESTED 0.15. **A0 and B0 each most likely solve between 0 and 10 of the 73;** the 34 `missing:` clusters, if the engine's declarations can be inferred from error text, are where a no-LLM program is most likely to do well. A result of "not distinguished" with both counts small is the most likely single outcome and is a result.

## 7. Statistics

Primary: the two exact one-sided McNemar tests of section 1 on the 73 paired clusters (alpha 0.05, no further adjustment). Secondary, reported with no multiplicity claim: the same on all 130 clusters; the scenario count (solved scenarios) with a **cluster bootstrap** (resample clusters, committed seed) for the difference; strata (clusters of 5 or more, singletons, `missing:` against section clusters); the adapter's size in bytes; cost (CPU seconds, full-suite runs) per cluster solved; the number of distinct hunks per solved cluster; R's two variance seeds.

## 8. Validity and NOT TESTED (decided mechanically by the key holder before any arm runs)

- **Determinism.** The pristine baseline suite is run **3 times**; any scenario whose outcome differs is nondeterministic, its cluster is **excluded and listed**, and **the primary denominator must stay at 60 or more of the 73**, else H-M5 is **NOT TESTED (supply)**, never padded. The 432 + 1 skipped unit-test state must reproduce.
- **Infrastructure.** If the scoring container cannot reproduce the baseline counts (864 gaps, F0, 432 + 1) or the binding test fails, H-M5 is **NOT TESTED (infrastructure)** and is not repaired during the run.
- **Per-arm invalidity.** A run is invalid only for an intervention in the steering log, a provenance violation, a failed integrity check (section 5) that cannot be repaired from the checkpoint, never for an unfavourable outcome.
- **A reading the list calls NOT TESTED is NOT TESTED whatever the arms did.**

## 9. What this study cannot claim

- **One engine, one snapshot.** No generalisation is certified: the total-variation bound (M05 Prop 9) cannot be evaluated from one engine, and **no certificate of the generator (meta-gate, E-CUM, option C) is cited as evidence here** (M05 section 7).
- **Isolation, as far as it goes.** The engine was chosen by an isolated selector; the builders have not seen it; the Theorist has not read the selection. The adapter and the arms are written by the same team that wrote the pipeline, so "unfamiliar" means unseen, not independent.
- **LLM-off only;** the coding-agent and hybrid comparison is not tested.
- **A cluster is the engine's root-cause grouping by rule R1,** not a ground-truth causal unit; two clusters can share one fix, and a cluster can need several.
- A result is a count of clusters on this engine under this budget; it does not rank the arms on any other budget.

## 10. Freeze and custody

**Hash-freeze before any builder receives the copy:** this file; rule R1 (verbatim above); the key (draft 51f2d2d1…2db, final hash on main); the cluster map, the F0 set and the stale-tag list (hashes); the pristine scoring tree and the scoring script; the container image and the binding-test output; the four arm trees (A0, B0, R, and A2 if run) and the adapter, each by hash; the budget values and every seed; `m5_power.py`. A change after the freeze is a new study. **Custody:** the key holder holds the key, the sealed engine and the scoring; only hashes and counts enter the repository; the builders never read the sealed selection or this engine's identity; the Engineer never sees the key.

## 11. Open items for the reviewers

1. **F0 wording.** I read the 46 pre-freeze failures (12 failing, 34 erroring) as scenarios outside the gap set, each in a single feature file; the key holder should confirm they are not gap-tagged.
2. **Budget values** (CPU seconds, full-suite runs per arm) are the key holder's, from one measured suite run.
3. **Whether A2 is applicable** is decided by the freeze; I recommend A2 only if its adapter exists by hash.
4. **The floor of 60** evaluable primary clusters is mine; the contract falsifier may move it before the freeze, not after any count of arm results.
5. **The material line of 8** and **my probabilities** are choices, stated so they can be disputed.
6. **The special-casing audit** (section 5.4) is not fully mechanical; the contract falsifier decides whether it is binding or reported.
7. **Counts still wanted from the key holder:** how many of the 73 clusters share a feature file and section with another (dependence); the wall-clock of one full-suite run; the determinism check's outcome.
