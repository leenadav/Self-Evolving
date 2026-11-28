# Preregistration: a knockout curriculum to test "the system gets better at improving itself" (Sonnet 1, rev 4, 2026-11-28)

**Status: PROPOSAL, rev 4 after the falsifier's conditional pass of rev 3 (PR #113) and its review of rev 2 (`contracts/falsification/REVIEW_ARM_HARNESS_104_PROPOSER_107.md` section G). Hash-frozen by this commit before any pool is drawn and before any arm runs. Rev 4 changes four things: K5 is dropped from the knockout bundle, the knockout space carries only family-keyed tags (no global kind or field tags), the result is stated conditional on the clause inventory, and K against P′ is not a SUPPORTED condition (the attribution contrast is K against P). The converter's lift is now the shrunk lift (below), and taxonomy v2 (`620c15d9…44dd`, frozen, knockout study only) is used. The effect bar (0.70), alpha (0.05), lambda (0.5), the kinds that have generators and the full gate are unchanged; nothing is loosened. Rev 1 (sha256 5900e6d6…), rev 2 (D-069) and rev 3 (D-072) stay in git history. Labels: [M] measured by others, [T] derived, [G] guess.**

## 0. Where this stands, in plain words
- **Milestone testability (unchanged from rev 2, section 0 there):** not testable as a claim about new gaps with this lab; 5 real targets with held-out code bases would be needed. This study can only be a **mechanism-and-instrument test**: does an accumulating prior learn a regularity that exists, measured against ideal learners and placebos.
- **New finding that shapes rev 3 [T, toy]:** with lambda = 0.5 and a regularity on **one** three-valued feature (kind), **no learner can reach 0.70**. An oracle that knows the true kind reaches only about **0.65**, and a learner that knows the planted rule exactly (hit rate 0.6, the rev 2 value) reaches **0.92 to 0.95** (the falsifier's toy gave 0.94; mine, 0.93 at m = 3). So rev 2's planted regularity was **too weak to carry any bar**, and a SUPPORTED outcome was impossible by construction. Rev 3 plants the regularity on **two** taxonomy dimensions (kind and field) at hit rate 0.9 each, where the ideal learner reaches about **0.42** and the bar is reachable.
- **Expected result for K as built:** with the converter's **shrunk lift** (rev 4, below) the toy gives K about **0.68 (m = 3)**, short of the ideal 0.42 and **at the 0.70 bar**, so the study can come out either way. (The earlier Laplace lift gave 0.76 and had a bias: an unseen or never-accepted feature could get weight above 1, which the falsifier measured as K ranking worse than arm 0; the shrunk lift makes such a feature exactly neutral or below 1.)

## 1. The five routes, items i to iii and the rev 4 changes
**Rev 4 (falsifier, PR #113):** (1) **K5 is dropped from the knockout bundle** (inert across cycles by construction, and not placebo-controlled; the converter runs with `--items K2,K3`); (2) the **knockout space carries only `tag:fam_kind=` and `tag:fam_field=`** (no global `tag:kind=`, `tag:field=`, site or reason tags), so **every first cycle of a family, and the first cycle of the run, is arm 0 exactly** (no noise from global features); (3) the result is **conditional on the realised clause inventory**, and the report states per-cell counts, fallbacks and the realised preferred maps; (4) **K against P′ is a probe, not a SUPPORTED condition**; the attribution contrast is **K against P**. **Converter lift (fixed in the file before any data):** w = clamp(((a + c·b)/(|A| + c))/b) with b the base rate among evaluated candidates, a the accepted candidates carrying the feature, **c = 2**: with no accepted candidate every weight is exactly 1, a never-accepted feature gets w at most 1, and a feature never seen is absent (neutral); tested in the converter self-test.
| Falsifier point | Rev 3 |
|---|---|
| 1 One pool for all runs (pseudo-replication) | **A pool per run.** The planted preferred-cell map is drawn fresh for every run; the **run is the unit of inference** (section 2) |
| 2 Marginal not uniform | Preferred kind and field are drawn i.i.d. uniform per family and per pool, so the marginal is uniform **in expectation across pools**; the **realised** per-pool marginal is published and the placebos are matched on it |
| 3 P′ ill-defined | **P′ = K with every weight replaced by its reciprocal** (confident and wrong, same keys, a deterministic function of K, no ties); P stays the converter's 5 hash-permuted placebos (median) |
| 4 Discard bias | **Inventory validated once, before any draw**, per (family, kind, field) cell, with counts published by hash; draws use validated clauses only, so there are **no discards at draw time**; preferred cells are drawn only among cells with at least m validated clauses |
| 5 Family-keyed state not representable | **Taxonomy v2 extension** (falsifier freezes it): `tag:fam_kind=<family>:<kind>` (a K3 prefix) and `tag:fam_field=<family>:<field>` (a K2 prefix), assigned by the space's own template definition. No hand filter: the global converter output over all earlier events of the run is the bundle |
| i K-ideal control | **Arm K-I** (section 3), run in the pilot and in the main study |
| ii A2 primary | The primary estimand is **A2: cycles that are not the first of their family** (8 per run); the position slope is secondary |
| iii R from K-ideal | R is sized from K-ideal and the A2 estimand (section 4) |

## 2. The curriculum
**Families.** DNS, HTTP, STUN/TURN, TLS (K-1: n at most 4), each subject to the recall check; fewer than 4 passing means the study is **not run** (INCONCLUSIVE by supply).
**Inventory (route 4).** Before any draw the falsifier validates **every candidate knockout clause** of every family once (steps 1 to 4: byte equality with D0, recall at most 10 % without the clause, recall at least 95 % with it, the K\* oracle candidate passes S1 to S6) and publishes **per-cell counts** of validated clauses by (family, kind, field) with a hash. Kinds are the monotone kinds with a delivered generator; fields are the taxonomy fields. A cell with a validated clause is **feasible**. If fewer than 4 families have a feasible cell structure that allows at least 2 kinds and 2 fields with at least m clauses in some cell, the study is **INCONCLUSIVE (supply)**.
**Pool per run (routes 1, 2).** For each run r the generator draws, by hash, for every family a **preferred kind** and a **preferred field**, uniform among those that have at least one cell with **m = 3** clauses on that preferred kind and field. Each of the family's m = 3 knockouts then has its kind equal to the preferred kind with probability **q = 0.9** (otherwise uniform among the other feasible kinds), and the same for its field, independently; the clause is drawn **without replacement within the pool** from that cell. A cell that would run out is drawn from the nearest feasible cell by hash order and **logged**; the number of such events is reported (above 10 % of draws: INCONCLUSIVE by supply). Runs have **L = 12 cycles** (4 families by 3), in a random order drawn by hash (balanced so each unit appears in each third of positions equally often across runs). **Realised preferred-kind and preferred-field counts per pool and the realised kind marginal are published** with the draw hashes.
**Family-keyed state (route 5).** Taxonomy v2 adds `tag:fam_kind=` and `tag:fam_field=`; every candidate of a knockout cycle carries its family's tags, so **the bundle built by the converter from all earlier events of the run** gives weights on a family's features only after that family has appeared; its first cycle gets **no weight on its own family's features, so arm K equals arm 0 there exactly** (K-null test of the falsifier, re-run on this space). **The knockout space carries no other tag** (rev 4), so every first cycle of a family is exactly arm 0. **Consequence, stated:** across-family transfer is **zero by construction** in this design; only within-family learning (cycles 2 and 3 of a family) can differ, and the study does not measure cross-family transfer.

## 3. Arms (same program, library, taxonomy v2, gate, budgets, seeds; paired by (run, seed))
- **0:** cold start every cycle.
- **K:** the **K2 and K3** bundle (K5 dropped, rev 4) that `theory/prior_export/k_to_prior.py --items K2,K3` (version frozen by hash before the first run) builds from the earlier events of the same run with taxonomy v2; resets each run.
- **P (shuffled placebo):** the converter's 5 placebos P0 to P4 (K2 and K3 weights permuted among keys by hash order); the gate uses the median of the 5 per cycle.
- **P′ (confident wrong, a probe):** K with every feature weight replaced by its **reciprocal** (clamped as the converter does), same keys and size. It tests negative transfer; it is **not a SUPPORTED condition**.
- **K-I (K-ideal):** the planted probabilities themselves as weights on the family-keyed features, **q on the preferred value and (1 − q)/(d − 1) on the others**, converted to the same lift scale and clamped to [1/16, 16]. It is the best a learner of the *planted* rule can do through this mechanism.
- **K\* (oracle):** concentrated on the true cell, used for validation step 4 and as the ceiling control.
Safe accumulation unchanged: pi = (1 − lambda)·uniform + lambda·prior, lambda = 0.5, in the **fixed proposer version** that multiplies the initial prior into pk (falsifier's section B fix); the K-null test (an empty bundle equals arm 0 byte for byte) passes before any arm runs.
**What the contrasts mean, fixed now:** K vs 0 = any accumulation effect; K vs P = **the attribution contrast**: the learned weights matter (wrong family, same evidence); K vs P′ = a negative-transfer probe (is a confident wrong prior worse than arm 0, and is K better than it); it is reported and does not decide SUPPORTED; K vs K-I = how much of the available gain the estimator realises.

## 4. Primary estimand, bar, sizing
**Estimand (A2).** For each run the mean over its 8 A2 cycles of the paired log cost difference (arm − 0); unit of inference = the run (pool); one-sided exact sign-flip over runs, alpha 0.05. **K must pass against 0 and P (median of the 5); P′ is reported.** The A2 cost ratio of an arm is the exponential of that mean. **Position slope** (accumulation over positions) is secondary and reported.
**Bar derived from K-ideal, not guessed.** The required A2 ratio of K to arm 0 stays **B = 0.70** (not lowered). The fraction of the ideal saving it asks for is **f = (1 − B)/(1 − r_I)**, with r_I the K-ideal A2 ratio. **Gate:** if the pilot gives **r_I > 0.60** (so f > 0.75), K-ideal itself would barely pass and **the study is not run as a test of K** (instrument pilot only; SUPPORTED impossible). In the toy (3 kinds by 4 fields, q 0.9, m 3), r_I = **0.42** and f = **0.52**: the bar needs about half of what an ideal learner achieves. The pilot recomputes r_I on the real space and may change **R only**.
**Toy sizing (`theory/knockout_*_sim.py`, C = 300, lambda 0.5, clamp 16, shrunk lift with c = 2) [T, guesses until the pilot]:**

| Planted dimensions, m = 3 | K-ideal ratio | K (converter lift) ratio |
|---|---|---|
| kind only, q 0.6 | 0.93 | 0.98 |
| kind only, q 0.9 | 0.70 | 0.87 |
| kind × field, q 0.8 | 0.57 | 0.78 |
| **kind × field, q 0.9 (rev 3 and 4)** | **0.42** | **0.68** (m 4: 0.64) |
| kind × field × site, q 0.9 | 0.36 | 0.59 |
The oracle on kind only reaches 0.63 to 0.68 in every row, which is why one dimension cannot carry a 0.70 bar.
**Power for A2 (sign-flip over runs, 8 A2 cycles per run, pool heterogeneity sd 0.3 [G], alpha 0.05):**

| True K ratio (toy K is about 0.68) | R | sd 1, rho 0 | sd 1, rho 0.5 | sd 1.5, rho 0 |
|---|---|---|---|---|
| 0.70 (the bar) | 20 | 0.83 | 0.95 | 0.62 |
| 0.70 | 40 | 0.98 | 1.00 | 0.89 |
| 0.60 | 40 | 1.00 | 1.00 | 0.99 |
| 0.85 | 40 | 0.53 | 0.70 | 0.33 |
**Rule for R:** the smallest R in {20, 40, 80, 120} with simulated power at least 0.80 for a true ratio of 0.70, taking the pilot's sd at its 80 % upper limit and rho at its lower limit; none means instrument pilot only. Default **R = 40 pools** (40 × 12 cycles × 10 arms: 0, K, P0 to P4, P′, K-I, K\* = 4,800 cycles; compute is not binding, supply is).

## 5. Outcomes
| Condition | Outcome |
|---|---|
| fewer than 4 families pass, inventory too thin, more than 10 % cell fallbacks, or arm 0 censoring above 30 % | **INCONCLUSIVE (supply / censoring)** |
| pilot r_I above 0.60, or K\*/0 level ratio above 0.60, or either not significant | **INSTRUMENT-INSENSITIVE (INCONCLUSIVE)**: not run as a test of K |
| K-null fails (empty bundle not equal to arm 0), arm 0 slope non-zero, isolation breach, early release of a sealed result | **VOID** |
| K passes against 0 and P on A2 at ratio at most 0.70, and K is not worse on regression risk or generalisation | **SUPPORTED ON KNOCKOUTS, conditional on the reported clause inventory** (a regularity that exists is learned; not evidence on new gaps; the claim is "on this inventory") |
| K beats 0 but not P | **ATTRIBUTION NOT SHOWN** (gain does not depend on the family-keyed weights) |
| P′ not worse than arm 0 (any outcome above) | **P′ NOT CONFIDENT** is added as a note; it does not change the outcome |
| K A2 ratio between 0.70 and 1.0 with p below 0.05 | **BELOW BAR (estimator realises part of the ideal)**: reported with K/K-I; the converter estimator is the finding |
| K not better than arm 0 | **REFUTED: no accumulation effect here** |
| K cheaper on A2 but worse on regression, capability or generalisation, or P′ above arm 0 and K above P | **NEGATIVE TRANSFER** |
Priors [G]: SUPPORTED 0.30 (K as built is near 0.68 in the toy, at the bar), BELOW BAR 0.25, ATTRIBUTION NOT SHOWN 0.10, REFUTED 0.10, INSTRUMENT-INSENSITIVE 0.10, NEGATIVE 0.03, VOID/INCONCLUSIVE 0.22.

## 6. Everything else (unchanged from rev 2 except where stated)
Sealed handling: single non-adaptive evaluation per final candidate, averaged over candidates with multiplicity stated, K4 statistics from the local gate only (K-8); custody: a durable falsifier-controlled store with a hash for every record before the first run (K-7); isolation: the harness (#104 at the passing head) as root. **External validity:** a separate frozen K trained on the three non-STUN families, run on the real targets as a **case series** (a sign test needs 5 real targets with held-out code bases; section 0 of rev 2). A knockout result counts toward Lee's milestone only with that check, and even both do not meet the milestone with the present supply.

## 7. Preconditions and asks
Falsifier: taxonomy v2 (`620c15d9…44dd`, frozen) and a knockout space that assigns only its `fam_kind` and `fam_field` tags; the inventory (per-cell validated-clause counts, hashed) before the first draw; the generators for the monotone kinds; per-pool draw hashes with the realised marginals; K-null test on the real space; the pilot (arm 0, K\*, K-I on 4 first-knockout units by 10 seeds; K-I and K\* measure r_I and the ceiling); the durable store. Engineer: the proposer with the initial prior multiplied into pk. Theorist: the converter hash and the K, P, P′ bundles by script, no hand step. PI: Lee's decision on lab expansion (rev 2, section 0).
