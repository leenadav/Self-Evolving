# G-KO v3: contingent decision table, committed before the final count is known

PI, 2026-11-29. This file is committed by hash (`GKO_V3_DECISION_TABLE.sha256`) while the G-KO v3 walk is still running.

**What the decision-makers knew at commit time.** The PI, the theorist and the math lane had seen counts only:
- the interrupted run tested 216 sites and found 8 distinct clusters passing (PREREG_GKO_V3 §10);
- G-KO v2 tested 628 sites, of which 34 passed, giving 29 distinct clusters.

They had seen no site identity, key, salt or per-site result. The restarted walk (06b576e, WALK_CONFIG `dff62d2e…`) had no final count yet.

**What this file changes.** No registered rule. T0 to T7, the mixed threshold, the strata minimum (15) and total (30), the quotas, the caps, the family cap, one knockout per tree, the seed construction, the INCONCLUSIVE (supply) rule and every M1/M2 hypothesis and threshold stay as registered. This file decides only what is done next, and it adds one supplementary analysis (row 2), declared before the count exists.

The source of this table is `research/theory/GKO_FALLBACK_OPTIONS.md`, §5 and option E1.

## Table

N is the number of distinct clusters at the end of the walk, after all registered rejections. "Strata" means the effect strata as registered: abstain and relabel.

| Walk outcome | Registered result | Supplementary analysis (committed now) | Next step |
|---|---|---|---|
| N ≥ 30 and both strata ≥ 15 | as registered | none | Draw, key and score as registered. Option C still runs, for the system-comparison hypotheses. |
| 12 ≤ N < 30, or a stratum < 15 with total ≥ 12 | INCONCLUSIVE (supply), unchanged; nothing is keyed for a hypothesis | E1 only (below) | Run option C. Option A (one v4 kind round) is considered once, only with Lee's decision, with the kinds committed by hash before any measurement and designed from counts only. |
| N < 12 | INCONCLUSIVE (supply), unchanged | counts only | Run option C. Option A only with a changed idea of kinds and Lee's decision. Otherwise D0 knockouts stay an unfilled supply result. |

These rules hold in every row:
- The v3 result stays on the record as it ends.
- No later row, analysis or round relabels it.
- Rounds are never pooled without a heterogeneity check that is preregistered before the round runs.
- Every round and every count is reported, including the unfavourable ones.
- A site whose key has been revealed to any builder, or that appeared in a pilot, is never used decisively.

### E1: the supplementary small-N analysis (row 2 only)

E1 applies only if row 2 applies and the key holder releases the sites for a descriptive scoring. It works as follows:
- Each arm's recall-at-10 is reported with an exact two-sided 95 % Clopper–Pearson interval.
- E1 has exactly one inferential use. The plan's stop rule ("recall below 0.4 for every reference arm") may be declared only if, for every reference arm, the one-sided exact 95 % upper bound of recall-at-10 is below 0.4.
- Nothing else is read as a hypothesis. No arm is called better than another, and no "recall ≥ x" claim is made.

### What is excluded in every row

- Relaxing any detector test (T1, T2, T5 or the scrub).
- Lowering 30 or 15.
- Padding with v2 sites that failed T_ext.
- Using multi-knockout trees.
- Reading G-HIST, G-REAL or stale-docs trees as decisive supply.
- Pooling synthetic (option C) gaps with D0 gaps.

## Option C, started now whatever the walk gives

Option C is a synthetic G-KO twin built from the M3 generator.
- It is a separate study with its own preregistration, hypothesis identifiers, thresholds, falsifier-sealed seeds and generator freeze.
- Its preregistration is written and frozen before any seed is issued, and it is a decisive registration only after Lee approves it.
- It supports claims about the mechanism and the theory on synthetic engines with a perfect oracle. It supports no claim about D0 or real engines.
- No G-KO hypothesis is re-read from it.

## Option B

Option B stays as M5, the planned unfamiliar-engine study. It is not used to patch G-KO's N.
