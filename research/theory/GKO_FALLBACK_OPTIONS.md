# G-KO v3 fallback options in case supply ends below 30 distinct clusters

ESTIMATED. Theorist, 2026-11-29, for the PI. Zero LLM spend, no hidden data, no per-site G-KO result seen (counts only: 8 passes at 216 sites tested in the interrupted chunk, as in PREREG_GKO_V3 section 10). Numbers in this memo come from `theory/foundations/gko_supply_power.py` (self-test passes). The math lane's `GKO_V3_SUPPLY_RISK.md` had not landed when I wrote this; where it disagrees with my supply estimate, theirs replaces it. Labels: **[T]** computed or derived here, **[G]** judgement.

## 0. Answer first

1. **Short supply is the likely outcome, not a tail.** [T] The caps allow at most 11 × 30 + 150 = 480 tested sites; at the interrupted run's pass rate (8/216, posterior mean 0.041) that is about 20 passes and, with the v2 ratio of 29 distinct clusters per 34 passes, about **17 distinct clusters**; at the v2 pass rate (34/628) about 23. P(≥ 30 distinct clusters) is about **4%** (interrupted-rate prior) to **10%** (v2-rate prior); P(≥ 12) is 74 to 98%. The new kinds K6 to K11 are not represented in the 216 sites seen, so this is an order-of-magnitude prior, not a forecast.
2. **Even full supply does not power the comparison that matters.** [T] At N = 30 gaps, a paired exact test between two systems whose recall differs by 0.2 has power **0.43**, and by 0.3 has **0.71** (α = 0.05). Hypotheses that compare systems (H-M1-c, the hybrid against the coding agent) need about 60 gaps for 0.76 to 0.96 power. G-KO on D0 cannot supply that however the fallback goes, so the question is not only "what if N < 30" but "where do the comparison gaps come from".
3. **Recommended order** (details in section 6): (i) commit a contingent decision table by hash *now*, before the walk's final count is known, so that nothing about the fallback is chosen after seeing it; (ii) run option C (a synthetic G-KO twin from the M3 generator, separately preregistered) in parallel regardless of the walk's result, because it is the only source that can reach 60+ gaps; (iii) use option A (a v4 kind round) at most once, only if the walk ends between 12 and 29 clusters, with the kinds committed by hash before any measurement; (iv) keep option B (M5) as the planned unfamiliar-engine experiment and do not use it to patch G-KO's N; (v) use option D only on surplus or synthetic tasks, never on sites that could still be keyed.

## 1. What a short supply costs us, in numbers [T]

Registered requirement (PREREG_GKO_V2 and V3): at least 30 distinct flip clusters and at least 15 in each effect stratum (abstain, relabel); a short stratum is INCONCLUSIVE (supply), never padded. What small N can and cannot do, with gaps as the unit:

| N gaps | 95% interval for an observed recall of 0.5 (exact) | one-sided exact test of "recall ≤ 0.4": power at true 0.6 / 0.7 | P(observed recall < 0.4 given true 0.6) | paired power, systems 0.2 / 0.3 apart |
|---|---|---|---|---|
| 8 | [0.16, 0.84] | 0.32 / 0.55 | 0.174 | n/a |
| 12 | [0.21, 0.79] | 0.23 / 0.49 | 0.057 | 0.12 / 0.26 |
| 18 | [0.26, 0.74] | 0.37 / 0.72 | 0.058 | 0.23 / 0.43 |
| 24 | [0.29, 0.71] | 0.49 / 0.85 | 0.022 | 0.33 / 0.59 |
| 30 | [0.31, 0.69] | 0.71 / 0.96 | 0.008 | 0.43 / 0.71 |
| 60 | n/a | n/a | n/a | 0.76 / 0.96 |

**Reading.** (a) The plan's **stop rule is the one direction small N can serve**: if every reference arm's recall truly is at least 0.6, observing recall below 0.4 happens with probability 0.06 at N = 12 to 18 and 0.02 at N = 24. So a *negative* result ("recall is low for every arm") is almost as reliable at N = 12 as at N = 30, while a *positive* result ("recall ≥ 0.6") is not available below N ≈ 24 and is weak even at 30. (b) Strata of 15 each cannot be filled if the total is 17; the relabel stratum was empty in v2 (0 of 34) and nothing about K6 to K11 shows it will fill. (c) System-versus-system comparisons need N of about 60 whatever the supply.

## 2. Rules that keep any fallback out of the forking-paths critique [G]

These apply to every option below; an option that cannot meet them is rejected.

- **F1. Commit the plan before the count exists.** A fallback is chosen from a table committed by hash while the final count is unknown to the decision-makers. The only count seen so far (8 of 216 in one chunk) is disclosed in the table. A choice made after seeing the final N is a post-hoc choice, however reasonable.
- **F2. Change no registered rule.** T0 to T7, the 0.8 mixed threshold, the strata minimum 15 and total 30, the quotas, the caps, the family cap 6, one knockout per tree, the seed construction and the INCONCLUSIVE (supply) rule are untouched. A fallback is a *new* registered study with a new seed string and a new salt, or a *supplementary analysis* labelled as such; it is never a re-reading of the old one.
- **F3. Burned sites.** A site whose key has been revealed to any builder, or that appeared in a descriptive pilot, is never used decisively. Decisive sites stay sealed.
- **F4. Report every round.** All rounds, all kinds, all counts, all rejections, including the unfavourable ones; pooled claims only under a pre-registered heterogeneity check.
- **F5. No weakening of the detector.** Relaxing T1 (observability), T2, T5 or the scrub to get more sites is not an option here: it selects *toward* gaps that are easier to find, which biases recall upwards. This is the sharpest forking path and it is excluded.

## 3. Options

### Option A: a new edit-kind round (v4) under the same tests

- **Claim it supports.** The same claim as v3 (recall of concealed capability removals on D0, by reference class) with a larger pool; nothing new.
- **Registered rules touched.** None of the tests or thresholds. The *pool definition* changes (kinds K12 and up added to the 628 + 1,727 sites), which needs a v4 delta document, a new seed string ("GKO-v4" or similar), a new salt hash and a new walk config with its own caps. The v3 outcome stays INCONCLUSIVE (supply) in the record; a v4 result is a v4 result.
- **Cost.** About 13 h of compute for a walk bounded like v3 (480 tested sites × about 95 s), the falsifier's time for a new inventory program, kinds file, audit and freeze, and one more cycle of the contract falsifier's read. No LLM spend. Calendar: about a day to design and commit, plus the walk.
- **Forking-paths risk: medium to high, and growing.** v3's kinds were designed after v2 fell short (disclosed in PREREG_GKO_V3 section 7); v4 would be the second post-shortfall design. The defensible version: kinds committed by hash *before any measurement*, designed without any per-site v3 result (counts only), at most one further round (a rounds budget committed now), report by round and by kind, and pool v3 and v4 only if a pre-registered heterogeneity check (recall by round) does not reject. The residual bias is that the pool consists of sites that pass the detector, i.e. visible, scrubbable removals; that bias is in every round, so report it as a limit, not a result.
- **Verdict.** Use at most once, only in the middle band of the decision table (section 5).

### Option B: M5, a second unfamiliar engine as an additional task source

- **Claim it supports.** Whether the M1 and M2 components generalise to an engine that no researcher has read (plan section 10); with G-KO-style knockouts of the second engine (its full unmodified version as the oracle) it also supplies concealed gaps. It does **not** support the D0 claim, because it is a different estimand.
- **Registered rules touched.** None, provided it is a separate registration. Pooling its gaps with D0's inflates N but changes the hypothesis from "on D0" to "on engines", and a pooled recall would hide any difference between a familiar and an unfamiliar engine, the very difference M5 exists to measure.
- **Cost.** The highest: engine choice by the fresh isolated agent and Lee's confirmation (decided 2026-11-29), an adapter to the interface I, an inventory program for the new engine's idioms, a detector, a reference class (specification text), possibly a second implementation for R-diff. Weeks, not days; the plan already budgets it.
- **Forking-paths risk: low if used as M5, high if used as a patch.** If the second engine is added *because* D0's supply was short, a critic can say the task source was widened to rescue the sample. As the planned M5, with its engine chosen by the agreed process before any count is known, it is clean.
- **Verdict.** Keep as the planned M5; do not draw it into the G-KO fallback decision. It cannot reach 60 gaps by itself either unless the engine is large.

### Option C: M3 generated tasks as a separately preregistered decisive set

- **Claim it supports.** Two different things, to be kept apart. (1) The M3 curriculum claim (K against cold against placebo, with the harm conditions), already specified in `M3_TASK_GENERATOR_SPEC.md`. (2) A **synthetic G-KO twin for M1**: a discovery variant of the generator in which the symptom cluster is withdrawn and the system receives the engine, ordinary traffic (containing the gap kind at its natural mass β) and the reference class under test (labels L, spec text S; the second implementation O is deferred in the build). The key is the planted gap; scoring is recall at 10 by cluster overlap and site accuracy, as for G-KO. This supports claims about the **instrument and the theory** (Foundations Thm 1 to 3: with no reference the recall should be near chance; with labels it should follow the n ≳ log₂M / h(β) budget; with the spec it should be high) on engines with a perfect oracle, and it can reach any N, so system-versus-system comparisons (N ≈ 60 to 200) become possible. It supports **no claim about real engines**.
- **Registered rules touched.** None of G-KO's. It needs its own preregistration with its own hypothesis identifiers (a synthetic twin of H-M1-ref, H-M1-a, H-M1-c), its own thresholds written before any run, a falsifier-sealed table and seed set, and the generator's freeze file (spec Section 9). The G-KO hypotheses are not re-read from it.
- **Cost.** Low: the generator, self-tests, gate adapter and pilot exist (PRs #158, #167, #175; the last part is in progress). New work: one Engineer PR for the discovery variant (withdraw `symptom.jsonl`, add a `traffic` sample with the gap kind at mass β, keep the optional L and S parts), a preregistration (I can draft it), and the falsifier's sealing. Compute is small; decisive arms are programs and LLM-off, consistent with the standing LLM rule. LLM-on system arms (the hybrid, a coding agent) cost money and would be non-decisive or need Lee's card.
- **Limits on realism, stated.** Engines are 150 to 450 lines, formats are synthetic, the gap is one of 12 construct shapes removed by an inverse recipe, traffic is generated and clean, and the planted regularity (for the M3 reading) is the designers'. A system that does well here has shown the mechanism works when its assumptions hold; it has not shown it works on D0.
- **Forking-paths risk: low to medium.** The generator was specified and built before the G-KO v3 count exists, which is the best protection available. The remaining risk is the discovery variant's parameters (β range, traffic size, reference parts): fix them in the preregistration before any seed is issued, by the generator's own pilot rule (spec Section 9), not after a system has run.
- **Verdict.** Do it, in parallel, regardless of the walk's result.

### Option D: a descriptive-only pilot on N < 30

- **Claim it supports.** None about a hypothesis. It gives counts, per-arm cost (tokens, wall time, queries), failure modes and the first look at the key scoring code. This is what the plan's one-knockout pilot with a hard spending cap already is.
- **Registered rules touched.** None, if it is labelled descriptive and no hypothesis is read from it. The risk is not the rule but the sites: a pilot that runs on sites from the sealed set burns them (F3), and supply is exactly the scarce resource. A pilot on a *surplus* (sites that passed but exceed a kind's quota or the family cap, or sites that passed after the walk's registered set was drawn) costs nothing; a pilot on the drawn set does.
- **Cost.** Hours of falsifier time and a small spend that already needs Lee's card.
- **Forking-paths risk: low if sealed from the decisive set, high if its results shape the pipeline that is later scored on the same sites.** The M1 pipeline hash is frozen before the draw (PREREG_GKO_V2, freeze order), so a pilot after the draw cannot change the pipeline; before the draw it could, and then the builders have seen a key.
- **Verdict.** Use for cost sizing only, on synthetic (M3) or surplus sites.

### Option E: other options I considered

- **E1. A pre-committed supplementary small-N analysis (recommended, folded into the table of section 5).** If the walk ends with 12 to 29 clusters, report (i) the registered outcome, INCONCLUSIVE (supply), unchanged, and (ii) a supplementary analysis committed now: exact Clopper–Pearson intervals for each arm's recall, and **one pre-declared use**: the plan's stop rule ("recall below 0.4 for every reference arm") may be declared only if the one-sided exact 95% upper bound of the recall of *every* arm is below 0.4. Nothing else is read as a hypothesis. By section 1 this keeps the false-stop probability at about 0.06 at N = 12 to 18 when true recall is 0.6 or more. This changes no registered rule (the primary outcome stays as registered), it only commits an analysis that the existing stop rule already implies; because it is committed before the count is known, it is clean.
- **E2. Sequential evidence across rounds (anytime-valid).** Replace the fixed N ≥ 30 with a confidence sequence or e-process over gaps so that rounds can be pooled without a fixed N (the machinery of Foundations Thm 11, applied to Bernoulli recall). It is a better design than a fixed threshold, but it replaces a registered rule (the fixed N), so it would have to enter a **new** study (A or C), not rescue v3.
- **E3. Multi-knockout trees** (several removals per tree to multiply gaps). Rejected: it changes the registered unit (one knockout per tree), makes cluster overlap and site accuracy ambiguous and interacts with the scrub.
- **E4. Relaxing detector tests, lowering 30 or 15, padding with the 34 v2 sites that failed T_ext, or reading stale-docs sensitivity trees as decisive.** Rejected under F2 and F5.
- **E5. G-HIST and G-REAL as decisive supply.** Rejected: G-HIST has two firm pairs, G-REAL is contaminated by every researcher's knowledge (both already labelled secondary).
- **E6. Mixed-engine pooling of C and D0.** Rejected: pooled recall would mix a perfect-oracle synthetic estimand with a real one; report separately.

## 4. Summary comparison

| option | what it lets us claim | registered rule touched | cost | forking risk | N it can reach |
|---|---|---|---|---|---|
| A, v4 kind round | the v3 claim with a bigger pool | none (new pool, new seed and salt) | about 13 h compute plus falsifier design time, no LLM | medium to high, grows with each round | 10 to 20 extra at most |
| B, M5 second engine | generalisation to an unfamiliar engine | none (separate registration) | highest, weeks | low as M5, high as a patch | depends on engine size |
| C, M3 synthetic twin | mechanism and theory on synthetic engines with a perfect oracle; N large enough for comparisons | none (new prereg) | low (generator exists), one PR plus prereg | low to medium | 60 to 200+ |
| D, descriptive pilot | counts, cost, failure modes; no hypothesis | none if labelled | hours; spend card | low if sealed | n/a |
| E1, supplementary small-N analysis | one direction: the stop rule | none (committed before the count) | none | low | the supply as it ends |

## 5. Contingent decision table to commit now (proposal)

Committed by hash before the walk finishes. N = distinct clusters at walk end after all registered rejections; "strata" as registered.

| walk outcome | registered result | supplementary (committed now) | next step |
|---|---|---|---|
| N ≥ 30 and both strata ≥ 15 | as registered | none | score as registered; C still runs for the comparison hypotheses |
| 12 ≤ N < 30, or a stratum < 15 with total ≥ 12 | INCONCLUSIVE (supply), unchanged | exact intervals per arm; stop-rule use E1 only | run C; consider A once (kinds committed blind) if the PI and Lee agree it is worth about a day plus the walk |
| N < 12 | INCONCLUSIVE (supply), unchanged | counts only | run C; A only with a changed idea of kinds; otherwise leave D0 knockouts as an unfilled supply result |

In every row the v3 result stays on the record as it ends, and no later row relabels it.

## 6. Recommended order

1. **Now:** commit section 5 (the table) by hash, with the interim count (8 of 216) disclosed and the caps, quotas and tests unchanged.
2. **In parallel, now:** option C. Ask the Engineer for the discovery variant of the generator and let me draft its preregistration (hypotheses stated as synthetic twins of H-M1-ref and H-M1-c, thresholds written before any seed). It is the only source that can power the system-versus-system comparison, and it tests the theory's predictions directly.
3. **When the walk ends:** apply the table. Option A only in the middle band, once, with kinds hash-committed blind.
4. **Option B stays M5.** Not a G-KO patch.
5. **Option D** only on surplus or synthetic sites, for cost sizing.

## 7. What I did not do

I did not see any per-site result, key, salt or inventory list. The supply estimate uses only the interrupted run's count and the v2 counts. The power numbers assume independent gaps and Bernoulli recall; gaps from one family are correlated, which lowers effective N and makes every power figure above optimistic. The math lane's supply-risk note should replace section 0.1 when it lands.
