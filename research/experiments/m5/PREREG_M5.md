# PREREG_M5: the unfamiliar-engine experiment (draft, before any builder receives the copy)

Draft by the Theorist for the contract falsifier. The key holder holds the sealed engine and sends **counts only**; this file never names or describes the engine beyond those counts, and the Theorist has not read the sealed selection folder. Labels as in the other preregistrations: [P] proved, [G] a guess or a choice stated so it can be checked, [D] a dependency.

## 0. Answer first

One sealed engine nobody on the team designed or has read, with 864 real gaps (failing or erroring scenarios) in 130 root-cause clusters. **The unit is the cluster; the primary denominator is the 73 clusters of 3 or more scenarios, all of them.** Four arms get the same stripped copy (the 432 unit tests, no feature suite), the public specification and one capped exact-match conformance oracle (500 calls, one word per call, at most 1.58 bits per call), with no hints and the same budget: **A0** (the frozen pipeline, on a minimal frozen adapter), **B0** (the no-LLM baseline program), **R** (a random-edit placebo), and **A2** only if its adapter is frozen in time. The score is the number of distinct clusters solved: every scenario in the cluster passes, with no regression on the 432 unit tests or on the scenarios that passed before. **Supported** only if A0 beats both B0 and R, each by an exact one-sided McNemar test at 0.05; **material** if also by at least 8 clusters. At 73 clusters the power table (section 6) says a true gain of about 7 to 12 clusters is detected with probability 0.8. If supply or the infrastructure fails, the result is NOT TESTED. **It is one engine: no generalisation is claimed (section 9).**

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
| **R** | a **random-edit placebo**: random edits from the same edit grammar as A0's, drawn by a committed seed, same budget, same final-tree scoring, **and it uses the oracle exactly as A0 does** (condition 5 of 3.1: same Q, same accept rule, query inputs drawn at random from the spec-example pool). It tests that the verifier, the oracle and the budget alone cannot produce the count |
| **A2** | the host-typed knowledge arm, **only if its adapter is frozen by hash before handoff**; otherwise it is not run and the report says so |

The coding-agent and hybrid arms are **not** part of this study (Lee's Decision 2 (c)). Internal LLM components are off in every arm.

**What every arm sees:** the cleared stripped copy (v4): the engine's source and its **432 passing unit tests** only. **The feature and conformance suite is removed, so no arm has any failing signal of its own**: the observation channel below is the only way an arm learns what fails, and it is the same for every arm. Every arm also gets **the public upstream specification text** (no key, no cluster labels, no gap tags, no note about the gaps). **What no arm sees:** the key, the hidden scenarios, the pristine scoring tree, any other arm's directory.

### 3.2 The adapter (authorship and limits)

The adapter is written **on the stripped tree only, without the key, by someone who has never seen the unstripped copy or the hidden suite**, and is **frozen by hash before any arm runs**. **Any engine-specific logic in it is recorded** (a list in the adapter's header, hashed with it): what it parses, what it hard-codes about the engine's input language, and what it assumes about the specification. Its size in bytes is reported with the result.

### 3.1 The observation channel: a capped exact-match conformance oracle [G: my choice, justified here]

**Chosen:** a loopback conformance oracle run by the key holder. An arm submits **an input** (a document or command in the engine's input language) and **a snapshot request**; the oracle answers with exactly one of three words: **`no reference`** (the input is not byte-identical, after the one normalisation rule frozen in section 10, to the input of any hidden scenario), **`pass`** or **`fail`** (the input matches a hidden scenario and the arm's current tree, run by the harness in the pristine environment, does or does not produce that scenario's expected output). **The oracle never returns an expected output, a scenario or cluster name, a feature file, an error text or a count.** **Calls come from the harness, never the arm:** the arm writes a request file; the harness reads it, runs it, writes the answer; the arm uid has no access to the oracle, the hidden scenarios or the log (the binding test of section 4 checks it). Each call returns after a **fixed delay** so that timing carries nothing. **One cap for every arm: Q = 500 oracle calls** [G]; every call is logged by the harness under HMAC; a call over the cap is refused and logged.

**Five conditions, written here and checked by the key holder before each batch (contract falsifier, bounding the 790 bits).**
1. **Where the arm's tree runs.** The oracle runs the arm's tree in a **container copy that holds no hidden scenario, expected output, log or key**, under the **arm's jailed uid with no network**. **The harness, outside the jail, does the comparison** with the expected output.
2. **Fixed delay and failure mapping.** The answer is returned after **a fixed delay that is strictly longer than the per-call execution timeout**. **A timeout, a crash or a nonzero exit maps to `fail`, never to a fourth answer.**
3. **Fixed answer file.** The answer file has a **fixed size, a fixed name and a fixed mtime pattern**, holds **exactly one of the three words**, and carries **no other metadata**.
4. **Normalisation frozen.** The **input-normalisation rule that decides `no reference`** is a file frozen by hash (section 10) before any builder receives the copy and before any arm runs.
5. **R uses the oracle exactly as A0 does:** the same Q = 500, **the same accept rule on oracle answers (the same code path as A0's)**, and query inputs **drawn at random from the same specification-example pool by a committed seed**.

**Cap and log.** **A call refused over the cap counts toward Q** (so a flood of calls cannot reset it). **Oracle logs are HMACed by the harness and released as counts only** (calls, answers by word, refusals); no input or per-call answer leaves the key holder's custody.

**Why this one.** (a) With no oracle at all, no arm can tell a fix from a non-fix and A0's accept step has nothing to accept; the experiment would measure only whether a random edit passes a final scoring it never saw. (b) Returning the expected output of the closest scenario would hand over the answer. (c) Exact-match with a one-word answer gives the arm what a conformance suite gives a developer, "this input fails on my tree", and nothing else; to use it an arm must **reconstruct a scenario's input from the specification text**, which is the real skill under test. (d) **Q = 500 is below the 953 gap-tagged scenarios**, so no arm can enumerate the hidden suite by brute force even if every guess matched.

**Expected leak per query, for the contract falsifier to bound [P given the rules above].** One answer in {no reference, pass, fail}: **at most log2 3 = 1.58 bits per call**, so **at most 790 bits over the cap**, against a key whose scenario list alone is about 953 inputs. In practice the information is less: a `no reference` answer carries almost none, and the arm already supplied the input, so what it learns is only whether that input is a hidden scenario and, if so, whether its own tree passes it. **No cluster name, no expected output and no other scenario's input crosses the channel.**

**The fallback, if the contract falsifier rejects the oracle:** the public specification text only, no oracle. Then **the expectation is stated now: A0 most likely finds little**, because it cannot tell a fix from a non-fix on any scenario; every arm's count is likely 0 to 3 and the most likely reading is "not distinguished". The oracle version is recommended because the fallback is close to a null experiment by construction. **Budget:** the same for every arm: the oracle cap of 3.1, a CPU-second cap and a cap on unit-test-suite runs per arm, **values set by the key holder from one measured full-suite run before handoff and committed by hash [G: not chosen here]**.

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

**Expectations, stated before the run (guesses, not evidence).** Gaps in an engine the system was never built for are mostly missing declarations and unknown constructs; the earlier results (every learning result so far is at levels 1 and 2, on our own data) give no basis for a large A0 count. **My probabilities [G]:** supported (including material) 0.15; not distinguished 0.50; falsified (B0 beats A0) 0.15; placebo flag 0.05; NOT TESTED 0.15. **A0 and B0 each most likely solve between 0 and 10 of the 73;** the 34 `missing:` clusters, if the engine's declarations can be inferred from error text, are where a no-LLM program is most likely to do well. A result of "not distinguished" with both counts small is the most likely single outcome and is a result.

## 7. Statistics

Primary: the two exact one-sided McNemar tests of section 1 on the 73 paired clusters (alpha 0.05, no further adjustment). Secondary, reported with no multiplicity claim: the same on all 130 clusters; the scenario count (solved scenarios) with a **cluster bootstrap** (resample clusters, committed seed) for the difference; strata (clusters of 5 or more, singletons, `missing:` against section clusters); the adapter's size in bytes; cost (CPU seconds, full-suite runs) per cluster solved; the number of distinct hunks per solved cluster; R's three counts. **Dependence sensitivity (binding for the reading).** Clusters that a single hunk is necessary for (removing that hunk unsolves them, by the ablation of section 5.3) are **collapsed into one unit**, using the union of such links across all arms; a unit counts as solved by an arm if the arm solves at least one of its clusters. **The two McNemar tests of section 1 are repeated on the units, and Supported requires the direction to hold there too** (A0's unit count above B0's and above best-of-three R's); the unit-level p-values are reported. **The five largest clusters (65, 44, 39, 32 and 24 scenarios) are reported separately** for every arm, solved or not.

## 8. Validity and NOT TESTED (decided mechanically by the key holder before any arm runs)

- **Determinism.** **Done by the key holder on the baseline:** 3 repetitions of the gap run gave identical results on all 2,211 scenarios and on 73 of 73 clusters (130 of 130), with 89 passed, 583 failed and 281 errors each time (**one container and the pinned wheelhouse only, not tested across machines**). **The floor of 60 stays** for the arms' final trees (the double scoring of section 4 is where a nondeterministic win would show). The pristine baseline suite is run **3 times**; any scenario whose outcome differs is nondeterministic, its cluster is **excluded and listed**, and **the primary denominator must stay at 60 or more of the 73**, else H-M5 is **NOT TESTED (supply)**, never padded. The 432 + 1 skipped unit-test state must reproduce. **After the determinism check the power table of section 6 is printed at the actual denominator** (`m5_power.py --n <denominator>`) and hashed into the seal before any arm runs; the floor of 60 and the material line of 8 are fixed now and do not move.
- **Signal (the oracle's reach).** The key holder computes the **pool-match count** (one integer: how many inputs of the frozen specification-example pool match a hidden scenario, ORACLE_SPEC_M5 section 6) with the extractor and pool frozen by hash first. **If the count is below the signal floor, committed by hash before the count is computed (suggested 50), H-M5 is NOT TESTED (signal)**, decided before any arm runs; the floor is not changed after the count. Reason: with too few reachable scenarios the oracle cannot tell any arm which gaps exist, and a count of clusters would measure nothing about the arms.
- **Infrastructure.** If the scoring container cannot reproduce the baseline counts (864 gaps, F0, 432 + 1) or the binding test fails, H-M5 is **NOT TESTED (infrastructure)** and is not repaired during the run.
- **Per-arm invalidity.** A run is invalid only for an intervention in the steering log, a provenance violation, a failed integrity check (section 5) that cannot be repaired from the checkpoint, never for an unfavourable outcome.
- **A reading the list calls NOT TESTED is NOT TESTED whatever the arms did.**

## 9. What this study cannot claim

- **One engine, one snapshot.** No generalisation is certified: the total-variation bound (M05 Prop 9) cannot be evaluated from one engine, and **no certificate of the generator (meta-gate, E-CUM, option C) is cited as evidence here** (M05 section 7).
- **Recognition limit.** A public engine's source may be **recognised** by the adapter's author, or by A2's typed knowledge, from outside the team's data; so **"unfamiliar" means unseen, not unknown**, and a result is read with that in view.
- **Isolation, as far as it goes.** The engine was chosen by an isolated selector; the builders have not seen it; the Theorist has not read the selection. The adapter and the arms are written by the same team that wrote the pipeline, so "unfamiliar" means unseen, not independent.
- **LLM-off only;** the coding-agent and hybrid comparison is not tested.
- **A cluster is the engine's root-cause grouping by rule R1,** not a ground-truth causal unit; two clusters can share one fix, and a cluster can need several.
- A result is a count of clusters on this engine under this budget; it does not rank the arms on any other budget.

## 10. Freeze and custody

**Hash-freeze before any builder receives the copy:** this file; rule R1 (verbatim above); the key (draft 51f2d2d1…2db, final hash on main); the cluster map, the F0 set and the stale-tag list (hashes); the pristine scoring tree and the scoring script; the container image and the binding-test output; the four arm trees (A0, B0, R, and A2 if run) and the adapter, each by hash; the **oracle's input-normalisation rule** (condition 4 of 3.1), the oracle harness and its answer-file pattern, `ORACLE_SPEC_M5.md`, **the specification-example extractor and pool, and the signal floor (all by hash, before the pool-match count is computed)**, the published malformed-request rule, the budget values and every seed; `m5_power.py`. A change after the freeze is a new study. **Custody:** the key holder holds the key, the sealed engine and the scoring; only hashes and counts enter the repository; the builders never read the sealed selection or this engine's identity; the Engineer never sees the key.

## 11. Open items for the reviewers

1. **F0** is answered by the key holder (section 2): outside the gap set, in two feature files with none of the 130 clusters.
2. **Budget values** (CPU seconds, full-suite runs per arm) are the key holder's, from one measured suite run.
3. **Whether A2 is applicable** is decided by the freeze; I recommend A2 only if its adapter exists by hash.
4. **The floor of 60** and **the material line of 8** are fixed now (the contract falsifier's ruling) and not moved after any arm result.
5. **My probabilities** are choices, stated so they can be disputed.
6. **The oracle (section 3.1)**: the cap Q = 500 and the one-word answer are my choices; the contract falsifier bounds the leak and may choose the fallback.
7. **Counts from the key holder** are in (sections 2 and 8): dependence 19 of 73, cost about 6 s, determinism identical on all 73. **Still open:** the cross-machine determinism of the scoring container.
