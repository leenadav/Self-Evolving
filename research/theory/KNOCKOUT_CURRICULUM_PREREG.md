# Preregistration: a knockout curriculum to test "the system gets better at improving itself" (Sonnet 1, rev 2, 2026-11-28)

**Status: PROPOSAL, rev 2 after the contract falsifier review (`contracts/falsification/REVIEW_KNOCKOUT_CURRICULUM_AND_ARM_SANDBOX.md`, K-1 to K-10), preregistered by the hash of this commit before any capability is chosen and before any arm runs. No acceptance bar is lowered; the effect bar (0.70), alpha (0.05), lambda (0.5) and the full gate (Layer A, build, B, Layer C, Path B S1 to S6) are unchanged. Rev 1 (sha256 5900e6d6…) stays in git history. Labels: [M] measured by others, [T] derived, [G] guess.**

## 0. Plain answer: is the milestone testable with this lab?
**The milestone "the system becomes better at improving itself as it accumulates knowledge" is not testable as a claim about new gaps with the lab as it is. A mechanism-and-instrument version of it is testable, with the design below.** [T]
- **Real gaps (the claim Lee means).** The real backlog gives three to four cycles (NTP, IKEv2 parser, classic STUN, maybe one more). Held-out supply is one lineage for IKE and for OpenVPN, and for classic STUN requests k = 2 (sealed only), replies k = 1 [M, falsifier]. A sign test across real cycles needs at least **5 targets all in the same direction** for p = 1/32 = 0.031 (4 of 4 gives 0.0625, 3 of 3 gives 0.125, both above 0.05). Seeds inside one target do not help: they test the proposer's luck on one gap, not that the gain carries to another. So with 3 to 4 cycles the real-target result is **a case series (existence and effect size), not a test**, whatever it shows.
- **Knockouts (what can be tested).** Only 4 families qualify (DNS, HTTP, STUN/TURN, TLS; K-1), so the design is 4 families, two knockouts each, 8 cycles per curriculum, pilot-sized R (section 4). It can show **whether the accumulation mechanism learns a regularity that exists and whether the instrument can tell content from habit**. It cannot show transfer to unknown gaps (answer in the library; planted regularity).
- **Minimum lab expansion that makes the milestone testable [G, falsifier to cost]:**
  1. **Real-gap test:** **5 real targets**, each with at least **2 held-out code bases per side the rule fires on, never seen by the proposer** (3 or more for a significance-grade CAP). Today about 1 of the 4 candidate targets meets that. Each missing target needs about 2 to 3 additional independent implementations of its protocol (for IKEv2: independent responder and initiator code bases, not the same binary twice; for OpenVPN: server code bases other than 2.6.19 and SoftEther, if they exist, otherwise drop it).
  2. **Knockout instrument at the first design size:** 8 eligible families instead of 4, giving 16 to 24 cycles per curriculum and a position effect that does not rely on within-family pairs. Each of the 4 missing families (QUIC, DTLS, WireGuard, SNMP in K-1) needs about **3 open and 2 sealed-unseen code bases**, today 0 to 2 missing on each side, roughly **10 to 14 new lineages** in total.
  3. **Cheapest honest step with no expansion:** run the n = 4 knockout study (this document), then a **case-series real check** (frozen K on 3 real cycles), and state that the milestone stays **unattained** after both. Do not describe either as close to the milestone.
- Which expansion first: (2) is cheaper and lets the instrument carry weight; (1) is the one that makes the claim real. Both are Lee's cost decision.

## 1. What this design can and cannot establish (K-10 adopted, stronger)
**Can [T]:** (a) whether the K mechanism lowers cost over 8 cycles on known answers, with R large enough for the stated power; (b) whether the instrument is valid (oracle K\* shows a saving, placebos show none); (c) effect size and power for the real cases; (d) separately, **habit** (the generator's kind marginal) from **family-specific content** (planted regularity).
**Cannot [T]:** transfer to new gaps; discovery; domain independence; that the planted regularity matches the real distribution of gaps. With n at most 4 and one-lineage real targets this is **a mechanism-and-instrument result; the milestone may stay unattainable with this lab** (falsifier K-10, agreed).
**Structural fact that shapes P and P′ (K-4) [T].** If knockouts are drawn **independently of family** and the evaluation order is random, the state K carries at position p is a random sample of other units from the same distribution as the state of a placebo built from another order of the same pool, so **K against that placebo is zero in expectation by construction**. A meaningful placebo must differ in *what* is learnable, so the generator carries a **planted family-conditional regularity** (section 2) and the placebos remove it in two different ways.

## 2. The curriculum (changes: K-1, K-2, K-5, K-6)
**Eligible families (n ≤ 4, K-1):** DNS, HTTP, STUN/TURN, TLS, each still subject to the recall check (at least 95 % on open and sealed claim sets) by the falsifier. Fewer than 4 passing the check means the study is **not run** (INCONCLUSIVE by supply), not shrunk further.
**Units.** A **unit** is one (family, knockout clause) pair. **m = 2 distinct knockouts per family**, so **L = 8 cycles per curriculum**; the two clauses of a family are different clauses (byte-different, disjoint recognised sets). Within-family relatedness is therefore part of the design, and is **recorded, not hidden** (section 5, analysis A3).
**Knockout kinds (K-6, K-5 e).** Only the kinds that have the **monotone `old || added` form** and a falsifier-owned generator with S1 byte equality (whole-tree hash) and S2 disjointness: **accept arm, enum add, range relax**. **Constants and dispatch entries are removed from the kind distribution** (stated change to rev 1). **Each kind has its own generator**; a kind without a delivered and validated generator is not drawn, and the falsifier does not claim a generator exists until it does.
**Planted regularity (frozen by hash before the draw).** Kind given family: each family has a preferred kind with probability **0.6** and the other two kinds 0.2 each; the **family-to-preferred-kind map** is drawn by hash order and fixed. The marginal over kinds is uniform (1/3 each) across families.
**Validation per knockout (K-5): four steps, all required.** (1) D0−X differs from D0 only by the clause; (2) recall of X in D0−X at most 10 % on the open sessions; (3) restoring the clause restores at least 95 %; (4) **K\* oracle run once: its candidate, built from S_learn alone with the prior concentrated on the true kind, passes S1 to S6.** Otherwise the unit is discarded and redrawn by hash order. The **discard rate** is reported; above 50 % the library does not cover the generator and the study is **INCONCLUSIVE (library mismatch)**, because a cap-hitting arm 0 would then look like a learning effect.
**Task per cycle, library, proposer, sealed isolation** as in rev 1: D0−X binary, S_learn, the generic taxonomy (values from S_learn, never D0's constants), the full gate; the proposer never sees D0 source, sealed lineages or the true clause.

## 3. Arms (K-3, K-4 adopted)
All arms run the same program, library, taxonomy, gate, budgets and seeds; they differ only in carried state. Safe accumulation π = (1 − λ)·uniform + λ·prior, λ = 0.5.
- **K:** accumulates K2 to K5 over the 8 cycles of a curriculum (state **keyed by family and kind**; if the K design does not key by family it cannot use the planted regularity, and K = P is then the expected, informative result); resets at the start of each curriculum.
- **0:** cold start every cycle.
- **P (habit-only placebo, same generator, disjoint pool):** state accumulated by K's program on a **second pool of 8 units** U′ (fresh clauses of the same four families, fresh seed) whose **kind is drawn independently of family with the same marginal**. It carries the generator's habit (kind marginal) and none of the family-specific content. Fed position-matched (the state after p − 1 cycles of a U′ run at position p).
- **P′ (mismatched-content placebo, fresh generator seed, capabilities permuted):** state from a pool U″ drawn with the **same planted strength 0.6 but the family-to-preferred-kind map permuted** (a derangement of the true map). Same size and format as K's state, **wrong content**. A good K should beat P′ clearly; P′ worse than 0 (higher cost) is a **negative-transfer** signal.
- **K\* (positive control):** oracle prior concentrated on the true kind of each knockout, same π rule (so its saving is the **maximum the mechanism can deliver**, not an infinite one).
What the contrasts mean, **fixed now**: **K vs 0** = any accumulation effect; **K vs P** = **family-specific content beyond habit**; **K vs P′** = **content, not just any carried prior**; if K beats 0 but not P the gain is habit, and is reported as **habit, not capability knowledge**.

## 4. Design, power, sample size (K-2, K-9 adopted; pilot-based)
**Units of analysis:** a **run** = one curriculum order (a random permutation of the 8 units, drawn by hash) with its own proposer seed; orders are balanced so each unit appears in each position-half equally often. Runs are independent given the pool; arms are paired on (order, seed) with the same capability fixed effects.
**Pilot (arm 0 and K\* only, S_learn, no sealed queries, so no sealed budget spent, K-8b):** the 4 first-knockout units × 10 seeds. It estimates: **σ** (log-cost sd per cycle), **ρ** (paired correlation between arms on the same unit and seed), per-unit difficulty sd, **censoring rate** at the 2,000 cap, and the K\* level ratio. **The pilot may change R only; it cannot change the bar, alpha, kinds or arms.**
**Rule for R:** the smallest R in {40, 80, 120, 160} such that simulated power ≥ 0.80 at the 0.70 effect with **σ̂ at its 80 % upper confidence limit** and ρ̂ at its lower limit; if none, the study is **run as an instrument pilot only and its ceiling is INCONCLUSIVE**.
**Simulation already run with the real structure** (`theory/knockout_power_sim.py`: L cycles, capability fixed effects sd 0.7, cap 2,000 with median 300, paired arms, slope of the paired difference on position, sign-flip test, alpha 0.05, a 0.70 first-half to last-half ratio) [T, parameters guessed until the pilot]:

| L | R | σ=1.0, ρ=0 | σ=1.0, ρ=0.5 | σ=1.5, ρ=0 | σ=1.5, ρ=0.5 |
|---|---|---|---|---|---|
| 4 (rev 1 shape, n=4 only) | 80 | 0.81 | 0.96 | 0.53 | 0.71 |
| 8 (this design) | 20 | 0.48 | 0.78 | 0.28 | 0.43 |
| 8 | 40 | 0.78 | 0.96 | 0.53 | 0.74 |
| 8 | 80 | 0.96 | 1.00 | 0.77 | 0.92 |
| 12 (needs 6 families) | 40 | 0.92 | 1.00 | 0.67 | 0.89 |

Reading: rev 1's R = 20, sd 1 figure (0.77) did **not** survive: with L = 8 it is 0.48 to 0.78 depending on ρ. Default plan **R = 80 runs** (3,200 cycles over five arms; compute is cheap, supply and generators are binding). L = 4 would need R ≥ 80 for 0.81 and fails at σ = 1.5: **m = 2 is what makes the design workable, at the price of within-family pairs.**

## 5. Measures, tests, outcomes
**Primary cost:** candidates evaluated to the first passing S1 to S6 on S_learn (cap 2,000, censored). Secondary: gate calls, CPU, sealed queries; also held-out generalisation (Layer C CAP, **averaged over candidates, multiplicity stated, K-8a**), capability gain, regression risk (A11, A1(d), earlier capabilities retained, SAFE audit) and the overhead of carrying K. **K4 statistics come from the local gate only; if any Layer C result feeds K4 the sealed evaluation is adaptive and the charge applies (K-8b).**
**Primary estimand (K, P, P′ against 0):** per run the slope of the paired log-cost difference on position (capability fixed effects), then a one-sided exact sign-flip permutation over runs, alpha 0.05. **K must pass against 0, P and P′**; required effect unchanged: K's fitted cost over the last four positions at most **0.70** of its first four **and** the median K to arm 0 ratio on the last four at most 0.70.
**K\* is compared on level, not slope (K-3).** Level = mean log cost over all 8 positions, paired with arm 0; required **K\*/0 ratio ≤ 0.60** [G, fixed before the pilot; it must be at least as strong as the 0.70 late ratio K is asked to reach, because K cannot be better than the oracle under the same π]. One-sided permutation over runs, alpha 0.05. Slope is reported for K, P and P′ only. Position 1 of K\* is expected to be already cheap (oracle); that is the check that it is an oracle, not that it learned.
**Analyses A1 to A3 (reported, not gating):** A1 first-in-family cycles only (cross-family transfer; 4 per run); A2 second-in-family cycles only (within-family transfer); A3 slope against pairwise family overlap. A1 is the closest thing to "learning across capabilities" this design contains.
**Sanity (VOID if violated):** arm 0 slope ≈ 0, position-1 K equal to arm 0 in distribution, no isolation breach, hashes of capability list, kinds, planted map, generators, orders, seeds, K\* definition published before the first run.

| Condition | Outcome |
|---|---|
| fewer than 4 families pass the recall check, or discard rate above 50 %, or arm 0 censoring above 30 % | **INCONCLUSIVE (supply / library mismatch / censoring)** |
| K\*/0 level ratio above 0.60 or p ≥ 0.05 | **INSTRUMENT-INSENSITIVE (INCONCLUSIVE)** |
| arm 0 slope non-zero, position-1 leak, isolation breach, early release of a sealed result | **VOID** |
| K passes against 0, P and P′ at effect ≥ 0.70, and is not worse on regression risk or generalisation | **SUPPORTED ON KNOCKOUTS** (mechanism and instrument, not evidence on new gaps) |
| K passes against 0, not against P | **HABIT ONLY** (the generator's marginal, not family content) |
| K passes against 0 and P, not against P′ | **NOT ATTRIBUTABLE** (an arbitrary carried prior does as well) |
| K slope not below arm 0's | **REFUTED: no accumulation effect here** |
| K cheaper but worse on regression, capability or generalisation, or P′ above arm 0 late and K worse than P | **NEGATIVE TRANSFER** |
| ratio between 0.70 and 1.0 or p ≥ 0.05 | **INCONCLUSIVE (effect below the bar or power)** |
Priors [G]: SUPPORTED 0.25 (lower than rev 1: m = 2 allows only within-family benefit by design and one extra placebo), HABIT ONLY 0.15, NOT ATTRIBUTABLE 0.05, REFUTED 0.15, INSTRUMENT-INSENSITIVE 0.10, NEGATIVE 0.05, INCONCLUSIVE 0.25.

## 6. External validity (K-10)
After the curriculum, **K frozen** and a cold arm 0 run the real targets under their own preregistered criteria. **STUN/TURN is one of the four knockout families and classic STUN is the cycle-3 target and its sealed lineages may overlap, so the real-target check uses a separate frozen K trained on the three non-STUN families only (L = 6, same R rule)**; the real check is **a case series (section 0)**. A knockout result counts toward Lee's milestone only together with that check, and **even both together do not meet the milestone** with the present supply.

## 7. Threats (what the falsifier should attack)
| Threat | Mitigation |
|---|---|
| Planted regularity is the answer by construction | stated limit; this tests whether the mechanism learns a regularity that exists, not whether one exists in the real gaps |
| K design not keyed by family | then K = P expected; reported as "no family content learnable by this K", not a failure of the instrument |
| Library cannot build the clause | validation step 4 per unit; discard rate reported; above 50 % INCONCLUSIVE |
| Within-family pairs confound cross-family transfer | A1 and A2 separated; A3 overlap regression |
| Same sealed code bases across hundreds of candidates | single non-adaptive evaluation per final candidate, averaged over candidates with multiplicity stated; results withheld until all arms finish |
| Custody (K-7) | **precondition:** a durable falsifier-controlled private store with a recorded hash per knockout record, oracle and sealed key before the first run; today none exists, so **no cycle runs until it does** |
| Isolation | the harness and sandbox changes accepted in the review (mount allowlist, PID namespace, `/proc/net/dev` check) before any arm runs |
| Generators | each kind owns one generator with S1 and S2; none claimed before delivered |

## 8. Preconditions and asks
Falsifier: recall check for the four families; the three kind generators (accept arm, enum add, range relax) with S1 byte equality and S2 disjointness; the four validation steps per unit; the planted-map draw, pool U, U′ and U″, orders and seeds published as hashes; the durable store; the pilot (arm 0 and K\* on 4 first-knockout units × 10 seeds). Engineer: the programmatic proposer keyed by family and kind. PI: Lee's decision on the lab expansion in section 0 and on the supply cost.
