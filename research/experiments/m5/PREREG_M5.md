# PREREG_M5: the unfamiliar-engine experiment (draft, before any builder receives the copy)

Draft by the Theorist for the contract falsifier. The key holder holds the sealed engine and sends **counts only**; this file never names or describes the engine beyond those counts, and the Theorist has not read the sealed selection folder. Labels as in the other preregistrations: [P] proved, [G] a guess or a choice stated so it can be checked, [D] a dependency.

## 0. Answer first

One sealed engine nobody on the team designed or has read, with 864 real gaps (failing or erroring scenarios) in 130 root-cause clusters. **The unit is the cluster; the primary denominator is the 73 clusters of 3 or more scenarios, all of them.** Four arms get the same stripped copy (the 432 unit tests, no feature suite), the public specification and one capped differential reference oracle (D1: 2000 calls, `same` or `differs`, at most 2000 bits per arm; fallback D2 with no oracle), with no hints and the same budget: **A0** (the frozen pipeline, on a minimal frozen adapter), **B0** (the no-LLM baseline program), **R** (a random-edit placebo), and **A2** only if its adapter is frozen in time. The score is the number of distinct clusters solved: every scenario in the cluster passes, with no regression on the 432 unit tests or on the scenarios that passed before. **Supported** only if A0 beats both B0 and R, each by an exact one-sided McNemar test at 0.05; **material** if also by at least 8 clusters. At 73 clusters the power table (section 6) says a true gain of about 7 to 12 clusters is detected with probability 0.8. If supply or the infrastructure fails, the result is NOT TESTED. **It is one engine: no generalisation is claimed (section 9).**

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
| **B0** | the no-LLM baseline program (the baselines owner's, frozen by hash), the deterministic reference, **with a fix step on the same edit-grammar interface as A0 and R** (section 3.3) |
| **R** | a **random-edit placebo**: random edits from the same edit grammar as A0's, drawn by a committed seed, same budget, same final-tree scoring, **and it uses the oracle exactly as A0 does** (condition 5 of 3.1: same Q, same accept rule, query inputs drawn at random from the spec-example pool with their contexts). It tests that the verifier, the oracle and the budget alone cannot produce the count |
| **A2** | the host-typed knowledge arm, **only if its adapter is frozen by hash before handoff**; otherwise it is not run and the report says so |

The coding-agent and hybrid arms are **not** part of this study (Lee's Decision 2 (c)). Internal LLM components are off in every arm.

**What every arm sees:** the cleared stripped copy (v4): the engine's source and its **432 passing unit tests** only. **The feature and conformance suite is removed, so no arm has any failing signal of its own**: the observation channel below is the only way an arm learns what fails, and it is the same for every arm. Every arm also gets **the public upstream specification text** (no key, no cluster labels, no gap tags, no note about the gaps). **What no arm sees:** the key, the hidden scenarios, the pristine scoring tree, any other arm's directory.

### 3.3 The budget rule (rev 5c; the only change of this revision)

1. **B0 has a fix step.** The deterministic no-LLM arm B0 does not stop at finding sites: it has a **fix step on the same edit-grammar interface as A0 and R**, so that all arms turn what they find into a final tree by the same kind of edit.
2. **One budget for every arm (A0, B0, R and A2).** **All oracle calls count toward the one Q = 2000, whether made during search or during fix verification**; there is no second allowance for verifying a fix. **Unit-test runs have one common cap, and the wall-clock and CPU budget is the same for every arm.** **The key holder fills in both values (the unit-test-run cap and the wall/CPU budget) before any count**, from one measured run, and commits them by hash. **Rev 5f values (the PI's ruling; every arm the same):** Q = 2000; **B0's search share Q_SEARCH = 1200 (60% of Q)**, the remaining 800 calls verify fixes (A0 and R spend the one Q freely, with no split); **unit-test cap 200 runs per arm** (about 1.3 s each); **wall 4.5 h and CPU 4.5 CPU-h per arm run**. For scale: at D = 6 s, 2000 calls take about 200 minutes (3.3 h) per serial run, so the wall budget leaves about an hour for unit tests and edits; whether the oracle cap or the wall/CPU budget binds first is the key holder's to state, and the values are committed by hash before any count (BUDGET_33 is re-frozen with them, which is allowed because no count exists).
3. **Each arm's fix step is frozen by hash before handoff**, with its tree (the freeze list of section 10 names it).
4. **"Sites found" is a diagnostic only**: it is reported per arm and is never part of the primary or any secondary reading; only the final-tree scoring of section 5 counts.

### 3.2 The adapter (authorship and limits)

The adapter is written **on the stripped tree only, without the key, by someone who has never seen the unstripped copy or the hidden suite**, and is **frozen by hash before any arm runs**. **Any engine-specific logic in it is recorded** (a list in the adapter's header, hashed with it): what it parses, what it hard-codes about the engine's input language, and what it assumes about the specification. Its size in bytes is reported with the result.

### 3.1 The observation channel: a capped differential reference oracle (D1), with D2 as the fallback [G: my choice, justified here]

**Rev 4 outcome: NOT TESTED (signal), 0 of 652 matches at the committed floor of 50.** Rev 4's exact-match conformance oracle had **no signal by construction**: **0 of the 652 inputs of the frozen public specification-example pool matched a hidden scenario input** at a floor of 50 committed first (extractor 9d09764bb2f8dc7a7ac8629894d5f3859dc4d44804cc84985c626e3e014f2278, pool aa9923dde040322ca310ba26e3ac5f20f559466ab4c54c4ad30797596260062e, floor 143902f88541ec420a370172ca025839ea3a08e3f51b3bdd5106bb4beb3f7748; the draft extractor's 653 is not the frozen pool), and 256 of the 864 gaps need a context (a container, a type environment or a disable flag) that an input alone cannot carry. **Rev 5 is a new design, not a repair: it was chosen after a key-derived count**, and the report says so. Full spec: **`ORACLE_SPEC_M5.md` (rev 5), frozen by hash (section 10)**.

**D1 (primary).** An arm submits **an input and a fixed small context (JSON)**. The harness, outside the arm's jail, runs **an independent second implementation of the same language (the reference)** and the arm's own built engine on the request and answers **`same` or `differs`**, nothing else: **never the reference's output, an expected output, a scenario, cluster or file name, an error text or a count**. **One cap for every arm: Q = 2000 calls**; **at most 1 bit per call, so at most 2000 bits per arm** (the rev 4 oracle allowed 790). The bit is about the reference, so the channel **cannot reveal a hidden scenario's input or a cluster**; the only coupling to the hidden set is four counts (below), released to the study's authors and never to a builder.

**Conditions, all written in the spec and checked by the key holder before each batch (contract falsifier).** (1) the arm's engine runs in a container copy that holds no hidden scenario, expected output, log, key or reference, under the arm's jailed uid with no network, and the reference runs in a separate runner; **the two results meet only in the harness**. (2) A **fixed answer delay D = 6 s, strictly longer than the per-call timeout T_call = 5 s**; **a timeout, crash or nonzero exit of either run maps to `differs`, never a third answer**. (3) The **answer file has a fixed size, name and mtime pattern**, holds one of two words and carries no other metadata. (4) The **comparison and the context schema are frozen by hash** before any builder receives the copy; **the context is capped at 512 bytes and checked by a published, purely syntactic schema (types and allowed values)**, and **every field of the schema is justified by a public source** (the specification, or the stripped tree's own options), never by the hidden scenarios, in a justification table hashed with it (L4). (L3) **The reference is built offline from a vendored, pinned source, on the harness side only**: its source, tests and documentation never enter an arm tree. (5) **R uses the oracle exactly as A0 does**: the same Q, the same accept rule on the answers (the same code path as A0's), and query inputs drawn at random, by a committed seed, from the same public specification-example pool (the frozen 652-input pool, each input with its stated or default context). **Refusals** have three causes, each checkable by the arm (over the cap; a syntactically malformed request under a published rule; a duplicate or stale request number); a refused call writes no answer and **counts toward Q**, as do out-of-order, duplicate and flooding requests. **Oracle logs are HMACed and released as counts only.**

**Signal floors, counts only, committed by hash before any count is computed (ORACLE_SPEC_M5 section 7).** The key holder measures, on the frozen pool and the sealed scenarios, **V_gap** (gap scenarios on which the reference equals the expected output; suggested floor 430 of 864), **V_pass** (agreement on baseline-passing scenarios; 95 %), **C_ref** (primary clusters with **at least one agreeing in-schema scenario**; 50 of 73) and **P_diff** (pool pairs on which the baseline engine and the reference differ; 30 of 652). **V_pass and P_diff are computed under the same two-word mapping the arms see: any reference or engine failure counts as `differs`.** **Also reported, with no floor: C_all**, the number of the 73 clusters on which **all** in-schema scenarios agree. **The four floors are computed once, in one hashed run, counts only. All four met: D1 is the design. Any one missed: D1 is infeasible and D2 is the design**, decided mechanically before any arm runs; the floors never move after the counts. **D2 then runs under the same hashed arms and budget, and its report is never cited as D1 evidence.**

**V1 (reference selection).** The reference is picked by a **public-criteria rule** and **frozen by hash before any count**; it is never swapped afterwards. **R (V4)** draws its queries from the pool plus context variants by a committed seed, through A0's accept path.

**D2 (fallback): no oracle**, the public specification text only. **Stated expectation: A0 most likely finds little**, because nothing tells it a fix from a non-fix; the likely reading is "not distinguished", and **the report states which design ran**. A result under D2 is not read as evidence about differential acquisition. **Pre-run disclosure (D1 floors recorded mechanically: all four D1 floors missed, so D2 is the design that runs):** under D2, A0 and B0 are expected to solve 0 to 3 of the 73 clusters (stated before any D2 run), so the material line of 8 is out of reach by design, and a non-supported reading under D2 is expected and is neither evidence for nor against the mechanism; D2 results are descriptive only.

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

### 6.1 Budget model and predictions (rev 5e; additions only, no criterion changes)

**Model [G].** With k clusters attempted, a cluster is exposed by d oracle queries and each candidate edit is verified by c queries, so an arm that spends Q on k clusters tries t = (Q/k - d)/c candidates per cluster and solves S = k·F(t), where F(t) is the probability that the true fix is among the first t candidates the arm ranks. Discovery is saturated (a random draw covers about 77% of the pool), so the comparison of A0 and B0 is a comparison of their rank-hit curves F at t of about 3 to 6.

**(a) Predictions, not a gate.** Before any count, on a **development engine** (never the sealed engine; chosen and named by the PI, not by me), the harness measures for each arm F(1), F(3) and F(6) and prints c and d. These are reported as predictions of the budget model and are **not** a validity gate and do not change any criterion of sections 1 or 8. A material gap of 8 clusters needs F_A0(t) - F_B0(t) of about 0.11 or more at the t the budget allows.

**(b) Power of A0 against B0 by budget** (`m5_arms.py`; Monte Carlo, 1500 simulations, 73 clusters, N = 1000 candidate edits, rho 0.5, seed 20261130; priors: strong = log-uniform rank, 30% strong = a 30% share of strong ranking, weak = near-random). Cells give E[A0-B0] / P(A0-B0 >= 8) / P(McNemar supported):

| Q | A0 / B0 prior | c = 1 | c = 2 | c = 4 |
|---|---|---|---|---|
| 500 | strong / weak | +18.0 / 1.00 / 1.00 | +11.1 / 0.88 / 0.99 | +6.0 / 0.24 / 0.73 |
| 500 | strong / 30% | +12.7 / 0.92 / 0.93 | +7.8 / 0.52 / 0.69 | +4.2 / 0.10 / 0.30 |
| 500 | 30% / weak | +5.4 / 0.17 / 0.54 | +3.3 / 0.02 / 0.24 | +1.7 / 0.00 / 0.03 |
| 1000 | strong / weak | +25.4 / 1.00 / 1.00 | +18.8 / 1.00 / 1.00 | +11.5 / 0.92 / 1.00 |
| 1000 | strong / 30% | +17.8 / 0.99 / 0.99 | +13.3 / 0.94 / 0.95 | +8.1 / 0.58 / 0.71 |
| 1000 | 30% / weak | +7.5 / 0.47 / 0.78 | +5.6 / 0.22 / 0.59 | +3.4 / 0.02 / 0.26 |
| 2000 | strong / weak | +32.4 / 1.00 / 1.00 | +26.1 / 1.00 / 1.00 | +18.9 / 1.00 / 1.00 |
| 2000 | strong / 30% | +22.8 / 1.00 / 1.00 | +18.4 / 0.99 / 0.99 | +13.1 / 0.93 / 0.94 |
| 2000 | 30% / weak | +9.6 / 0.74 / 0.86 | +7.8 / 0.52 / 0.80 | +5.6 / 0.20 / 0.60 |

Equal priors give a difference of 0 and a false-support rate of 0.00 to 0.04 in every cell. **Reading (the Q = 500 rows):** at Q = 500 the material line of 8 is reachable only if A0's ranking is much stronger than B0's, and at c = 4 almost never; Q = 1000 or 2000 lifts the modest-prior case. These are model outputs, not evidence.

**Sensitivity to N (the size of the edit grammar).** The table above assumes N = 1000 candidate edits. At Q = 2000 and c = 2, the modest case (30% strong against weak) gives P(A0-B0 >= 8) of 0.54 / 0.40 / 0.29 at N = 1000 / 3000 / 10000, while strong against 30% strong stays at 0.99 / 0.99 / 0.95 (500 simulations, so about ±0.02 on these P values; reproduce with `python3 research/experiments/m5/m5_arms.py --sensitivity`, `m5_arms.py` sha256 ebf65d0b3957097719328fd9b707cdced7b4baee13d5a9ea50992ccae8dcae45, which imports `m5_budget.py` sha256 d5b6df1191705294f0e578ecf38a2a079f2b281b391018e5c5ce49d8324d5e2e). **N is stated with the grammar freeze, before any arm result**, so it is clear which column applies.

**(c) Q = 2000 (rev 5f; the PI's ruling, made from the table above and before any count).** At c = 2 the strong-against-30% case reaches P(A0-B0 >= 8) = 0.99 and the modest-against-weak case 0.52, against 0.52 and 0.02 at Q = 500; Q = 1000 still leaves the modest case at 0.22. Q is therefore raised to 2000 and every constant that follows from it changes (section 6.2). The material line of 8 and the floor of 60 evaluable clusters are unchanged, and the F(t) values and the power table remain predictions, never gates. **If Q were left at 500, M5 would be expected to be null by design** (a modest A0 ranking could not reach the material line), and the report would have to say so; at Q = 2000 that statement does not apply, but a null result is still possible and is a result.

### 6.2 Constants by Q (everything that changes with Q; the contract falsifier's conditions (a) to (e))

| Constant | Q = 500 (rev 5e) | Q = 1000 | **Q = 2000 (rev 5f, chosen)** |
|---|---|---|---|
| Oracle calls per arm, Q | 500 | 1000 | **2000** |
| Leak bound (1 bit per call) | 500 bits | 1000 bits | **2000 bits** |
| B0's Q_SEARCH (60% of Q) | 300 | 600 | **1200** |
| Unit-test cap per arm (illustrative for the other columns) | 100 | 150 | **200** |
| Serial oracle time at D = 6 s | 50 min | 100 min | **200 min** |
| Wall per arm run (illustrative for the other columns; 1000 fits 100 min under a 3 h wall) | 3 h | 3 h | **4.5 h** |
| CPU per arm run | 3 CPU-h | 3 CPU-h | **4.5 CPU-h** |
| Q against the 652-pair pool | below | exceeds | **exceeds (condition d applies)** |

The Q = 500 and Q = 1000 columns are shown for the record only. **Re-frozen with Q:** BUDGET_33, ORACLE_SPEC_M5 (sections 1, 6 and the bound), sections 3.1 and 3.3, the power references of section 6.1, B0's Q_SEARCH, and the A0 and R settings; all hashes in section 10 are recomputed before any count.

**Condition (d) and fairness (rev 5g): the query sources are specified and frozen.**
- **The query space (R's draw set).** Every pool input (the 652) crossed with a **frozen, finite list of context values**. The values of `container` and `type_env` are regex-defined, so the list takes them **from the public specification examples only** (plus the schema's default and each disable-flag value); it is written to a **hashed file** (`CONTEXT_VALUES`), and one frozen **enumerator** (hash in section 10) builds the space from the pool and that list. **The key holder reports the query-space size from that list before any count.** If the space holds fewer than 2000 pairs, R is limited to its size and the key holder states it.
- **R (the random-query control; rev 5g, the verdict's R).** R is a **frozen, non-adaptive, seeded random generator over the same free input family as the other arms**: seeded random token mutation of pool inputs and context variants, under **the same schema check, caps (input at most 2048 bytes, context at most 512 bytes) and Q = 2000**, sent **through A0's accept path** (the same code, the same delays, the same accept rule), and hashed before any arm runs. **R has the same reach as the other arms and zero adaptivity**: its next query never depends on an answer.
- **Key holder's facts (recorded).** The context schema in force is **CONTEXT_SCHEMA v3 (235c5b15…)**. A pool-only R-enum with the default context alone is **capped at 652** queries; the CONTEXT_VALUES list is what lifts the query space above that, and its size is reported by the key holder before any count.
- **R-enum (optional, descriptive only).** The enumerated-space sampler (uniform, without replacement, by committed seed, from the query space above, through A0's accept path) may be run as a further control, **R-enum. It is never part of the verdict**: it enters none of the Supported, Material or Falsified readings.
- **A0, B0 and A2 generate inputs freely**, not restricted to the pool or the query space, under **the same caps**, **the same published schema check** and **the same Q = 2000** shared between search and fix verification. **Each arm's generator is frozen by hash before any arm runs, B0's and R's included** (the freeze list names them).
- **What "A0 > R" means in this design.** Since R has the same reach and no adaptivity, **A0 beating R tests A0's adaptivity, meaning its use of what it finds, against equal-reach random queries.** A0 beating B0 says the A0 pipeline beats a deterministic no-LLM pipeline with the same freedom, caps and budget. R-enum (if run) measures what random, specification-anchored queries buy, and is descriptive.
- The enumerator, the three generators and the R sampler are self-tested on the synthetic set.

## 7. Statistics

Primary: the two exact one-sided McNemar tests of section 1 on the 73 paired clusters (alpha 0.05, no further adjustment). Secondary, reported with no multiplicity claim: the same on all 130 clusters; the scenario count (solved scenarios) with a **cluster bootstrap** (resample clusters, committed seed) for the difference; strata (clusters of 5 or more, singletons, `missing:` against section clusters); the adapter's size in bytes; cost (CPU seconds, full-suite runs) per cluster solved; the number of distinct hunks per solved cluster; R's three counts. **Dependence sensitivity (binding for the reading).** Clusters that a single hunk is necessary for (removing that hunk unsolves them, by the ablation of section 5.3) are **collapsed into one unit**, using the union of such links across all arms; a unit counts as solved by an arm if the arm solves at least one of its clusters. **The two McNemar tests of section 1 are repeated on the units, and Supported requires the direction to hold there too** (A0's unit count above B0's and above best-of-three R's); the unit-level p-values are reported. **The five largest clusters (65, 44, 39, 32 and 24 scenarios) are reported separately** for every arm, solved or not.

## 8. Validity and NOT TESTED (decided mechanically by the key holder before any arm runs)

- **Determinism.** **Done by the key holder on the baseline:** 3 repetitions of the gap run gave identical results on all 2,211 scenarios and on 73 of 73 clusters (130 of 130), with 89 passed, 583 failed and 281 errors each time (**one container and the pinned wheelhouse only, not tested across machines**). **The floor of 60 stays** for the arms' final trees (the double scoring of section 4 is where a nondeterministic win would show). The pristine baseline suite is run **3 times**; any scenario whose outcome differs is nondeterministic, its cluster is **excluded and listed**, and **the primary denominator must stay at 60 or more of the 73**, else H-M5 is **NOT TESTED (supply)**, never padded. The 432 + 1 skipped unit-test state must reproduce. **After the determinism check the power table of section 6 is printed at the actual denominator** (`m5_power.py --n <denominator>`) and hashed into the seal before any arm runs; the floor of 60 and the material line of 8 are fixed now and do not move.
- **Signal (the oracle's reach).** The key holder computes the four counts of section 3.1 (V_gap, V_pass, C_ref, P_diff) and the reported C_all with the extractor, the pool and the four floors frozen by hash first. **All met: D1 runs. Any missed: D2 runs** (section 3.1), decided before any arm runs; the floors are not changed after the counts. Under either design the supply, determinism and infrastructure rules apply. **M5 is NOT TESTED (signal) only if the reference or the pool cannot be run at all** (the counts cannot be computed), not for a count below a floor.
- **Infrastructure.** If the scoring container cannot reproduce the baseline counts (864 gaps, F0, 432 + 1) or the binding test fails, H-M5 is **NOT TESTED (infrastructure)** and is not repaired during the run.
- **Per-arm invalidity.** A run is invalid only for an intervention in the steering log, a provenance violation, a failed integrity check (section 5) that cannot be repaired from the checkpoint, never for an unfavourable outcome.
- **A reading the list calls NOT TESTED is NOT TESTED whatever the arms did.**

## 9. What this study cannot claim

- **One engine, one snapshot.** No generalisation is certified: the total-variation bound (M05 Prop 9) cannot be evaluated from one engine, and **no certificate of the generator (meta-gate, E-CUM, option C) is cited as evidence here** (M05 section 7).
- **What D1 tests.** A0 and the other arms use a **second implementation of the language as a reference** through a 2000-call, 1-bit channel; a result is about acquisition with such a reference, not about conformance-suite repair, and **the reference is not ground truth** (V_gap and V_pass measure how far it can be trusted). **The D1 reference is the specification authors' own implementation, so it sits close to the source of the hidden suite's expected results; D1 therefore tests differential acquisition against a near-ideal reference, and must never be read as evidence for acquiring from a weaker or independent reference.**
- **Recognition limit.** A public engine's source may be **recognised** by the adapter's author, or by A2's typed knowledge, from outside the team's data; so **"unfamiliar" means unseen, not unknown**, and a result is read with that in view.
- **Isolation, as far as it goes.** The engine was chosen by an isolated selector; the builders have not seen it; the Theorist has not read the selection. The adapter and the arms are written by the same team that wrote the pipeline, so "unfamiliar" means unseen, not independent.
- **LLM-off only;** the coding-agent and hybrid comparison is not tested.
- **A cluster is the engine's root-cause grouping by rule R1,** not a ground-truth causal unit; two clusters can share one fix, and a cluster can need several.
- A result is a count of clusters on this engine under this budget; it does not rank the arms on any other budget.

## 10. Freeze and custody

**Hash-freeze before any builder receives the copy:** this file; rule R1 (verbatim above); the key (draft 51f2d2d1…2db, final hash on main); the cluster map, the F0 set and the stale-tag list (hashes); the pristine scoring tree and the scoring script; the container image and the binding-test output; the four arm trees (A0, B0, R, and A2 if run), **each arm's fix step (B0's included)** and the adapter, each by hash; the **oracle's input-normalisation rule** (condition 4 of 3.1), the oracle harness and its answer-file pattern, `ORACLE_SPEC_M5.md` (rev 5g), the reference implementation's hash and runner image, **the specification-example extractor and pool, the context-values file, the query-space enumerator, the query generators of A0, B0 and A2 and R's generator and R-enum's sampler if run (section 6.2, condition d), the four signal floors (all by hash, before any count is computed)**, the context schema and the published malformed-request rule, the budget values and every seed; `m5_power.py`. A change after the freeze is a new study. **Custody:** the key holder holds the key, the sealed engine and the scoring; only hashes and counts enter the repository; the builders never read the sealed selection or this engine's identity; the Engineer never sees the key.

## 11. Open items for the reviewers

1. **F0** is answered by the key holder (section 2): outside the gap set, in two feature files with none of the 130 clusters.
2. **Budget values** (the unit-test-run cap and the wall-clock and CPU budget, one value for every arm; section 3.3) are the key holder's, from one measured run, committed by hash before any count. **The oracle cap Q = 2000 is shared between search and fix verification in every arm.**
3. **Whether A2 is applicable** is decided by the freeze; I recommend A2 only if its adapter exists by hash.
4. **The floor of 60** and **the material line of 8** are fixed now (the contract falsifier's ruling) and not moved after any arm result.
5. **My probabilities** are choices, stated so they can be disputed.
6. **The oracle (section 3.1, rev 5)**: D1 as primary and D2 as fallback are the PI's design; Q = 2000 (the PI's ruling, from the §6.1 table, rev 5f), the two-word answer and the four suggested floors (430 of 864, 95 %, 50 of 73, 30 of 652) are mine. The contract falsifier bounds the leak (at most 2000 bits per arm) and may move the floors **before** any count is computed.
7. **Counts from the key holder** are in (sections 2 and 8): dependence 19 of 73, cost about 6 s, determinism identical on all 73. **Still open:** the cross-machine determinism of the scoring container.
