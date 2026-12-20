# RESULT - few-group protocol learning without supplied protocol knowledge (fable_dev)

**These are DEVELOPMENT numbers on 22 families that were already studied, by earlier project runs and by this one. They are
NOT COUNTED numbers.** No unseen family was touched, and nothing here says how the method does on one.

Method, hyperparameters, pick procedure and predicted numbers were written down in `RULE.md` and committed (`e610b42`,
code frozen at `010742b`) before the outer leave-one-family-out evaluation, which was then run once
(19 Dec 2026, 08:35:45 to 08:41:17 UTC, 332 s on 4 cores). No code, hyperparameter or table of the registered pipeline was
changed afterwards and the outer pass was not repeated, so there is no "selected-on" run; section 10 lists what was added
to this report after the outer numbers were known. Data: `traffic_dev.jsonl`, 799 rows, sha256 `a2e4836492fd...`; 22 target families with 266 positives in 198 groups;
451 "!" rows. Families appear as opaque tokens (first 8 hex digits of sha256(label)).

Every count below is pooled over the 22 families unless a token is named: TP of n = 266 positives (198 groups); "!" FP of
9,922 "!" row evaluations (22 x 451 rows; the 451 rows lie in 308 groups, 50 of which also hold a target positive); other
FP of 7,390 evaluations of rows of other labels (22 x 348 - 266: for one family, the positives of the other 21 families
and the 82 rows, in 69 groups, of the 45 labels that are neither a target nor "!").

## 1. Verdict

**The breakthrough threshold was not met.** `RULE.md` predicted this before the outer pass.

- **Criterion A** (at least 5 of the 22 families with held-out recall >= 0.90, 0 "!" FP and 0 other FP): **0 families** at
  every one of the 12 points of the registered series on the primary menu. The closest family has recall 32 / 37 = 0.865
  (35 groups) with no false positive (at the `loose` point 37 / 37, with 3 false positives). In the fold-clean
  sensitivity series the same family reaches the bar at one point (`loose`: 36 / 37, no false positive): 1 family where
  5 are needed.
- **Criterion B** (pooled TP >= 120 of 266 with "!" FP <= 5 and other FP <= 1): **not met**. 120 TP come with 20 "!" FP;
  with at most 5 "!" FP the best point has 56 TP (71 TP at 5 "!" FP in the fold-clean sensitivity series). It is met at
  none of the 12 points of either menu, in the registered or in the fold-clean series.

What the frozen learner does reach on the primary (conservative) menu, next to the earlier results:

| | TP / 266 (198 groups) | recall | "!" FP | other FP |
|---|---|---|---|---|
| ASTRA-Q1 (as published) | 60 | 0.226 | 23 | 1 |
| this work, `strict` point (rules for 6 of 22 families) | 56 | 0.211 | 3 | 0 |
| this work, `balanced` point (rules for all 22 families) | 120 | 0.451 | 20 | 1 |
| this work, `loose` point | 136 | 0.511 | 41 | 3 |
| COVERAGE-1 stack C (as published) | 171 | 0.643 | 163 | 46 |

- At ASTRA-Q1's false-positive level the recall is twice ASTRA-Q1's (120 against 60, with 20 "!" FP against 23).
- At about ASTRA-Q1's recall (56 TP against 60) the "!" FP are 3 instead of 23, but only because the learner emits no
  rule for the 16 families that have 8 or fewer groups (the gate picked on inner folds is 10 training groups in 21 of the 22 splits and 8 in one). It does
  not learn better rules for them.
- Against stack C the loose point keeps 80% of the recall (136 against 171) at a quarter of the "!" FP (41 against 163).
- **Data efficiency is not solved.** With 1, 2, 3 and 5 training groups per family the balanced point finds 32, 60, 80 and
  92 positives with 17, 21, 31 and 29 "!" FP: false positives do not fall as groups are added until a family has more
  than five. The `tight`, `strict` and `mid` points say nothing at these sizes: they abstain. `wide` abstains at 1 and 2
  groups and gives 19 / 15 / 0 at 3 groups and 71 / 25 / 0 at 5 (section 4).

The outer numbers equal the registered predictions to within 1 TP and 1 "!" FP at every primary point. That was expected: a
prediction is the same family scored inside the other 21 splits, so the outer pass confirms the bookkeeping and is not an
independent test of the design (section 10).

A post-hoc anatomy of the outer errors (section 12, added after the outer pass, nothing selected) locates the gap for half
of the families: among the invariants the learner had already mined there is, in hindsight, a rule without any false
positive at full recall for 11 of the 22 development families (the other 11 keep 59 false positives between them, 41 of
them in two families), and at the registered rule's own recall a perfect choice would leave 3 false positives instead of
21. For those 11 families what is missing is knowing which of the mined invariants are real, trusted ones included: in 9
of the 11 the trusted part of the rule alone already rejects held-out positives, and with the trusted part kept the best
choice in hindsight gives 206 / 24 / 0 over all 22 families (section 12.2). These are hindsight bounds on families the
design was developed on, not evidence about unseen ones.

## 2. Headline numbers

### 2.1 Primary: the conservative menu

The six points in bold are the registered primary series (two-stage pick: one base configuration at the balanced budget,
then only an abstention gate at the tighter budgets). The starred points are the registered ablation: one-stage pick,
without the own-table prior and without abstention. "Families with a rule" counts the families that get a rule in at least
one fold that tests one of their positives and, in brackets, the positives of all folds with a rule: the most the point
can find. Both follow from the picked gates and the fold sizes alone and were registered in `RULE.md` 6.3 (at `mid` and
`wide` one and five further families, on the extended menu two and five, get a rule only in folds that test none of
their positives). The fold-clean series repeats the outer evaluation with the cross-family prior fitted on the training folds only
(section 5). For stack C the published summary reports its own per-family bar (at least 28 of 30 detections with no
false positive), which no family met; that is not the statistic of the column it stands in.

| operating point | TP / n (groups) | recall | "!" FP / row evaluations | other FP / row evaluations | families with a rule in a fold that tests one of their positives (positives in folds with a rule) | families at recall >= 0.90 with 0 FP | predicted in RULE.md: TP / "!" FP / other FP | fold-clean series: TP / "!" FP / other FP |
|---|---|---|---|---|---|---|---|---|
| **tight** (inner budget 2 / 1) | 41 / 266 (198) | 0.154 | 2 / 9922 | 0 / 7390 | 5 of 22 (93 of 266) | 0 of 22 | 41.48 / 2.05 / 0.00 | 41 / 2 / 0 |
| **strict** (inner budget 4 / 1) | 56 / 266 (198) | 0.211 | 3 / 9922 | 0 / 7390 | 6 of 22 (117 of 266) | 0 of 22 | 56.48 / 3.14 / 0.00 | 56 / 3 / 0 |
| **mid** (inner budget 9 / 1) | 71 / 266 (198) | 0.267 | 7 / 9922 | 0 / 7390 | 7 of 22 (144 of 266) | 0 of 22 | 71.48 / 7.14 / 0.00 | 71 / 5 / 0 |
| **wide** (inner budget 15 / 1) | 99 / 266 (198) | 0.372 | 16 / 9922 | 0 / 7390 | 12 of 22 (205 of 266) | 0 of 22 | 99.48 / 16.14 / 0.00 | 99 / 14 / 0 |
| **balanced** (inner budget 21 / 1) | 120 / 266 (198) | 0.451 | 20 / 9922 | 1 / 7390 | 22 of 22 (266 of 266) | 0 of 22 | 120.14 / 19.52 / 0.90 | 119 / 22 / 1 |
| **loose** (inner budget 40 / 1) | 136 / 266 (198) | 0.511 | 41 / 9922 | 3 / 7390 | 22 of 22 (266 of 266) | 0 of 22 | 135.52 / 40.00 / 2.81 | 132 / 42 / 2 |
| tight* (ablation, budget 2 / 1) | 24 / 266 (198) | 0.090 | 5 / 9922 | 0 / 7390 | 22 of 22 (266 of 266) | 0 of 22 | 24.05 / 4.86 / 0.00 | 24 / 4 / 0 |
| strict* (ablation, budget 4 / 1) | 52 / 266 (198) | 0.195 | 10 / 9922 | 0 / 7390 | 22 of 22 (266 of 266) | 0 of 22 | 51.71 / 10.14 / 0.00 | 55 / 10 / 0 |
| mid* (ablation, budget 9 / 1) | 70 / 266 (198) | 0.263 | 11 / 9922 | 1 / 7390 | 22 of 22 (266 of 266) | 0 of 22 | 70.62 / 11.33 / 0.76 | 77 / 12 / 0 |
| wide* (ablation, budget 15 / 1) | 79 / 266 (198) | 0.297 | 19 / 9922 | 1 / 7390 | 22 of 22 (266 of 266) | 0 of 22 | 78.29 / 17.48 / 0.86 | 82 / 21 / 1 |
| balanced* (ablation, budget 21 / 1) | 111 / 266 (198) | 0.417 | 26 / 9922 | 0 / 7390 | 22 of 22 (266 of 266) | 0 of 22 | 109.38 / 25.57 / 0.33 | 107 / 33 / 1 |
| loose* (ablation, budget 40 / 1) | 124 / 266 (198) | 0.466 | 41 / 9922 | 1 / 7390 | 22 of 22 (266 of 266) | 0 of 22 | 123.38 / 41.48 / 1.05 | 127 / 48 / 3 |
| ASTRA-Q1 (earlier result, as published) | 60 / 266 | 0.226 | 23 | 1 | | | | |
| COVERAGE-1 stack C (earlier result, as published) | 171 / 266 | 0.643 | 163 | 46 | | (its own bar: 0 of 22 at 28/30 with 0 FP) | | |
| control: memorise-exact | 0 / 266 (198) | 0.000 | 0 / 9922 | 0 / 7390 | | | | |
| control: shuffled labels, each of the 12 points | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | | 0 of 22 | | |

Reading:
- The primary series lies on a better frontier of TP against "!" FP than the ablation at every budget (strict: 56 TP at
  3 "!" FP against 52 at 10; balanced: 120 at 20 against 111 at 26). It has more other FP at
  `balanced` (1 against 0) and `loose` (3 against 1) and fewer at `mid` and `wide` (0 against 1).
- From `tight` to `wide` the gain comes from letting more families have a rule (5, 6, 7 and 12 of 22; 93, 117, 144 and
  205 of the 266 positives lie in folds with a rule), not from a different rule: engine, cover and threshold are those of the balanced point.
- One family (37 positives, 35 groups) carries 32 of the 41 TP at `tight` and 32 of the 56 at `strict`.
- Half of the "!" FP of the balanced point (10 of 20) are near-miss rows in a group of the family's own positives.

**How much the pooled numbers depend on which families are in the set (added after the outer pass).** Resampling the 22
families with replacement (20,000 resamples, seed 20261219, 95% percentile intervals; `devscripts/family_bootstrap.py`,
from `result.json`): `strict` recall 0.211 [0.028, 0.405] with 3 [0, 8] "!" FP; `balanced` 0.451 [0.280, 0.606] with
20 [10, 31]; `loose` 0.511 [0.311, 0.692] with 41 [23, 63]. Without the one family that contributes most, the recall is
24 / 229 = 0.105 at `strict`, 88 / 229 = 0.384 at `balanced` and 99 / 229 = 0.432 at `loose`. Twenty-two families are a
small sample: every pooled number here is uncertain by this much before any question of unseen families arises, and the
recall of the abstaining points rests largely on one family.

Picked configurations (identical to those listed in `RULE.md`; a pick uses inner folds only):

| operating point | picked configuration (engine, cover, tau, gate): number of the 22 outer splits |
|---|---|
| tight | own-plain, 2, 0.05, 12: 19; own-plain, 2, 0.03, 12: 1; own-plain, 2, 0.05, 10: 1; own-plain, 2, 0.05, 16: 1 |
| strict | own-plain, 2, 0.05, 10: 20; own-plain, 2, 0.03, 10: 1; own-plain, 2, 0.05, 8: 1 |
| mid | own-plain, 2, 0.05, 8: 19; own-plain, 2, 0.05, 6: 2; own-plain, 2, 0.03, 8: 1 |
| wide | own-plain, 2, 0.05, 5: 14; own-plain, 2, 0.05, 3: 7; own-plain, 2, 0.03, 5: 1 |
| balanced | own-plain, 2, 0.05, 0: 21; own-plain, 2, 0.03, 0: 1 |
| loose | own-plain, 2, 0.01, 0: 16; own-plain, 2, 0.005, 0: 3; gt-plain, 2, 0.02, 0: 1; own-plain, 2, 0.02, 0: 1; own-plain, 2, 0.03, 0: 1 |

### 2.2 Secondary: the extended menu (not claimed to be free of format knowledge)

The extended menu adds three items that the knowledge-leak audit classes as debatable or borderline (section 9): a
variable-length length code, fitted byte views for text atoms, and the transport flag as a key. It is shown only to say
how much these items would change the result. Nothing on it counts for the verdict.

| operating point | TP / n (groups) | recall | "!" FP / row evaluations | other FP / row evaluations | families with a rule in a fold that tests one of their positives (positives in folds with a rule) | families at recall >= 0.90 with 0 FP | predicted in RULE.md: TP / "!" FP / other FP | fold-clean series: TP / "!" FP / other FP |
|---|---|---|---|---|---|---|---|---|
| **tight** (inner budget 2 / 1) | 45 / 266 (198) | 0.169 | 4 / 9922 | 0 / 7390 | 3 of 22 (65 of 266) | 0 of 22 | 45.48 / 4.00 / 0.00 | 47 / 4 / 0 |
| **strict** (inner budget 4 / 1) | 54 / 266 (198) | 0.203 | 5 / 9922 | 0 / 7390 | 6 of 22 (94 of 266) | 0 of 22 | 54.38 / 5.00 / 0.00 | 56 / 5 / 0 |
| **mid** (inner budget 9 / 1) | 71 / 266 (198) | 0.267 | 7 / 9922 | 0 / 7390 | 6 of 22 (138 of 266) | 0 of 22 | 71.38 / 7.00 / 0.00 | 73 / 7 / 0 |
| **wide** (inner budget 15 / 1) | 109 / 266 (198) | 0.410 | 14 / 9922 | 0 / 7390 | 16 of 22 (209 of 266) | 0 of 22 | 109.57 / 14.14 / 0.00 | 112 / 12 / 0 |
| **balanced** (inner budget 21 / 1) | 122 / 266 (198) | 0.459 | 22 / 9922 | 1 / 7390 | 22 of 22 (266 of 266) | 0 of 22 | 122.67 / 21.38 / 0.90 | 125 / 24 / 0 |
| **loose** (inner budget 40 / 1) | 151 / 266 (198) | 0.568 | 40 / 9922 | 1 / 7390 | 22 of 22 (266 of 266) | 1 of 22 | 151.05 / 39.29 / 1.05 | 151 / 42 / 2 |
| tight* (ablation, budget 2 / 1) | 24 / 266 (198) | 0.090 | 4 / 9922 | 0 / 7390 | 22 of 22 (266 of 266) | 0 of 22 | 24.00 / 3.95 / 0.00 | 24 / 3 / 0 |
| strict* (ablation, budget 4 / 1) | 54 / 266 (198) | 0.203 | 8 / 9922 | 0 / 7390 | 22 of 22 (266 of 266) | 0 of 22 | 53.95 / 8.48 / 0.57 | 54 / 7 / 0 |
| mid* (ablation, budget 9 / 1) | 71 / 266 (198) | 0.267 | 10 / 9922 | 0 / 7390 | 22 of 22 (266 of 266) | 0 of 22 | 71.38 / 10.57 / 0.00 | 76 / 11 / 0 |
| wide* (ablation, budget 15 / 1) | 82 / 266 (198) | 0.308 | 14 / 9922 | 1 / 7390 | 22 of 22 (266 of 266) | 0 of 22 | 81.52 / 13.62 / 0.76 | 85 / 20 / 1 |
| balanced* (ablation, budget 21 / 1) | 105 / 266 (198) | 0.395 | 24 / 9922 | 1 / 7390 | 22 of 22 (266 of 266) | 0 of 22 | 105.14 / 22.86 / 0.81 | 107 / 28 / 2 |
| loose* (ablation, budget 40 / 1) | 131 / 266 (198) | 0.492 | 41 / 9922 | 3 / 7390 | 22 of 22 (266 of 266) | 0 of 22 | 132.24 / 40.57 / 2.67 | 138 / 48 / 4 |
| ASTRA-Q1 (earlier result, as published) | 60 / 266 | 0.226 | 23 | 1 | | | | |
| COVERAGE-1 stack C (earlier result, as published) | 171 / 266 | 0.643 | 163 | 46 | | (its own bar: 0 of 22 at 28/30 with 0 FP) | | |
| control: memorise-exact | 0 / 266 (198) | 0.000 | 0 / 9922 | 0 / 7390 | | | | |
| control: shuffled labels, each of the 12 points | 0 / 266 (259) | 0.000 | 2 / 9922 | 4 / 7390 | | 0 of 22 | | |

With the three items the balanced point moves from 120 / 20 / 1 to 122 / 22 / 1 and the loose point from 136 / 41 / 3 to
151 / 40 / 1; one family reaches recall 36 / 37 with no false positive at `loose` (1 where criterion A needs 5). Criteria A and B are
not met here either.

| operating point | picked configuration (engine, cover, tau, gate): number of the 22 outer splits |
|---|---|
| tight | own-all, 2, 0.05, 16: 13; own-all, 2, 0.075, 16: 7; own-all, 2, 0.05, 12: 2 |
| strict | own-all, 2, 0.05, 12: 12; own-all, 2, 0.075, 12: 7; own-all, 2, 0.05, 10: 3 |
| mid | own-all, 2, 0.05, 8: 15; own-all, 2, 0.075, 8: 7 |
| wide | own-all, 2, 0.05, 5: 14; own-all, 2, 0.075, 3: 6; own-all, 2, 0.05, 3: 1; own-all, 2, 0.075, 4: 1 |
| balanced | own-all, 2, 0.05, 0: 15; own-all, 2, 0.075, 0: 7 |
| loose | own-all, 2, 0.01, 0: 18; own-all, 2, 0.005, 0: 2; gt-all, 2, 0.02, 0: 1; own-all, 2, 0.02, 0: 1 |

## 3. Per-family tables (opaque tokens)

Cell: TP / "!" FP / other FP of the family's 5-fold outer evaluation; `[k]` = k of the 5 folds emitted no rule (abstention
or no training positive). n = positives of the family, groups = its independent payload groups.

**Conservative menu (primary)**

| token | n | groups | tight | strict | mid | wide | balanced | loose |
|---|---|---|---|---|---|---|---|---|
| 0a12656f | 37 | 35 | 32 / 0 / 0 | 32 / 0 / 0 | 32 / 0 / 0 | 32 / 0 / 0 | 32 / 0 / 0 | 37 / 1 / 2 |
| 0fb4af4a | 27 | 25 | 1 / 0 / 0 | 1 / 0 / 0 | 1 / 0 / 0 | 1 / 0 / 0 | 1 / 0 / 0 | 1 / 0 / 0 |
| 14df4932 | 27 | 11 | 0 / 0 / 0 [5] | 1 / 1 / 0 [3] | 4 / 2 / 0 [1] | 17 / 3 / 0 | 17 / 3 / 0 | 22 / 6 / 0 |
| 1f744acf | 4 | 4 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 1 | 0 / 0 / 1 |
| 27db8e2f | 18 | 13 | 4 / 2 / 0 [2] | 10 / 2 / 0 | 10 / 2 / 0 | 10 / 2 / 0 | 10 / 2 / 0 | 10 / 3 / 0 |
| 30bc3e44 | 6 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 1 / 1 / 0 [1] | 1 / 1 / 0 | 1 / 1 / 0 |
| 31e14d41 | 12 | 8 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 6 / 2 / 0 [1] | 9 / 2 / 0 | 9 / 2 / 0 | 9 / 9 / 0 |
| 5804d612 | 21 | 17 | 3 / 0 / 0 | 3 / 0 / 0 | 3 / 0 / 0 | 3 / 0 / 0 | 3 / 0 / 0 | 3 / 2 / 0 |
| 5a7b3d41 | 5 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [3] | 1 / 0 / 0 | 2 / 1 / 0 |
| 6609654b | 8 | 6 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 4 / 3 / 0 | 4 / 3 / 0 | 4 / 3 / 0 |
| 878b041a | 4 | 3 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 2 / 0 / 0 | 2 / 0 / 0 |
| 9a881b9b | 10 | 8 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 1 / 0 [4] | 4 / 2 / 0 | 4 / 2 / 0 | 7 / 4 / 0 |
| a0680e7d | 8 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [3] | 0 / 1 / 0 | 0 / 1 / 0 |
| a478b456 | 9 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 2 / 0 | 0 / 2 / 0 | 0 / 2 / 0 |
| ba7bfb15 | 8 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [3] | 4 / 0 / 0 | 4 / 0 / 0 |
| cbe2275d | 5 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [3] | 3 / 0 / 0 | 3 / 0 / 0 |
| d3793acf | 6 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 2 / 0 / 0 | 2 / 0 / 0 |
| d6f84577 | 21 | 13 | 1 / 0 / 0 [4] | 9 / 0 / 0 [1] | 15 / 0 / 0 | 15 / 0 / 0 | 15 / 0 / 0 | 15 / 1 / 0 |
| dcc94faf | 4 | 4 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 2 / 0 / 0 | 2 / 0 / 0 |
| f07ca109 | 6 | 3 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 2 / 3 / 0 | 2 / 3 / 0 |
| f718933d | 13 | 8 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 3 / 1 / 0 | 3 / 1 / 0 | 3 / 2 / 0 |
| fa10610a | 7 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [4] | 5 / 0 / 0 | 7 / 2 / 0 |
| pooled | 266 | 198 | 41 / 2 / 0 [91] | 56 / 3 / 0 [84] | 71 / 7 / 0 [76] | 99 / 16 / 0 [42] | 120 / 20 / 1 [0] | 136 / 41 / 3 [0] |

In the registered series no family reaches recall 0.90 without a false positive at any of the 12 points of this menu.
Three families with many groups stay low: `0a12656f` (35 groups) reaches 32 / 37 without a false positive at `balanced`,
and 37 / 37 with 1 "!" FP and 2 other FP at `loose`; `0fb4af4a` (25 groups) gets 1 / 27 and `5804d612` (17 groups) 3 / 21
at `balanced` (on the extended menu, at `loose`, 15 / 27 with 2 "!" FP and 5 / 21).

**Against bars of the counted-test form (orientation only; these are DEV numbers; added after the outer pass).** Applying
one-sided 95% Clopper-Pearson bounds per family (recall LCB >= 0.80, precision LCB >= 0.85, "!" FP UCB <= 0.02, no
other-label false positive; `devscripts/cp_bars.py` prints all 12 points of both menus in both series): **0 of 22
families pass at any of the six primary points of the conservative menu in the registered series.** The best family there
has 32 / 37, a recall LCB of 0.737, with precision LCB 0.911 and "!" FP UCB 0.007; at `loose` its 37 / 37 gives a recall
LCB of 0.922 but comes with 2 other-label false positives. Over all 48 settings (2 menus x 12 points x 2 series) the same
single family passes in 4, each time with 36 / 37 and a recall LCB of 0.878: conservative `loose*` in the registered
series (with 1 "!" FP), conservative `loose` in the fold-clean series, and extended `loose` in both series (no false
positive in these three). No other family passes in any setting. Two facts about the bars on this data: a family needs at least 14 positives for even a perfect
score to clear the recall bar, which 6 of the 22 families have; and the "!" bar allows at most 3 "!" false positives per
family (of 451 rows).

**Extended menu (secondary)**

| token | n | groups | tight | strict | mid | wide | balanced | loose |
|---|---|---|---|---|---|---|---|---|
| 0a12656f | 37 | 35 | 32 / 0 / 0 | 32 / 0 / 0 | 32 / 0 / 0 | 32 / 0 / 0 | 32 / 0 / 0 | 36 / 0 / 0 |
| 0fb4af4a | 27 | 25 | 12 / 2 / 0 | 12 / 2 / 0 | 12 / 2 / 0 | 12 / 2 / 0 | 12 / 2 / 0 | 15 / 2 / 0 |
| 14df4932 | 27 | 11 | 0 / 0 / 0 [5] | 1 / 1 / 0 [3] | 4 / 2 / 0 [1] | 17 / 3 / 0 | 17 / 3 / 0 | 22 / 6 / 0 |
| 1f744acf | 4 | 4 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [1] | 0 / 0 / 1 | 0 / 0 / 1 |
| 27db8e2f | 18 | 13 | 1 / 2 / 0 [3] | 4 / 2 / 0 [2] | 10 / 2 / 0 | 10 / 2 / 0 | 10 / 2 / 0 | 10 / 3 / 0 |
| 30bc3e44 | 6 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [3] | 1 / 1 / 0 | 1 / 1 / 0 |
| 31e14d41 | 12 | 8 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [3] | 6 / 2 / 0 [1] | 9 / 2 / 0 | 9 / 9 / 0 |
| 5804d612 | 21 | 17 | 0 / 0 / 0 [5] | 5 / 0 / 0 | 5 / 0 / 0 | 5 / 0 / 0 | 5 / 0 / 0 | 5 / 0 / 0 |
| 5a7b3d41 | 5 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [3] | 1 / 0 / 0 | 2 / 1 / 0 |
| 6609654b | 8 | 6 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 2 / 1 / 0 [2] | 4 / 3 / 0 | 4 / 3 / 0 |
| 878b041a | 4 | 3 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [3] | 2 / 0 / 0 | 2 / 0 / 0 |
| 9a881b9b | 10 | 8 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 1 / 0 [4] | 4 / 2 / 0 | 4 / 2 / 0 | 7 / 4 / 0 |
| a0680e7d | 8 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [3] | 0 / 1 / 0 | 0 / 1 / 0 |
| a478b456 | 9 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 1 / 0 [3] | 0 / 2 / 0 | 0 / 2 / 0 |
| ba7bfb15 | 8 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 4 / 0 / 0 | 4 / 0 / 0 | 4 / 0 / 0 |
| cbe2275d | 5 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 1 / 0 / 0 [1] | 3 / 0 / 0 | 3 / 0 / 0 |
| d3793acf | 6 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 2 / 0 / 0 | 2 / 0 / 0 | 2 / 0 / 0 |
| d6f84577 | 21 | 13 | 0 / 0 / 0 [5] | 0 / 0 / 0 [4] | 8 / 0 / 0 | 8 / 0 / 0 | 8 / 0 / 0 | 15 / 1 / 0 |
| dcc94faf | 4 | 4 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 2 / 0 / 0 [1] | 2 / 0 / 0 | 2 / 0 / 0 |
| f07ca109 | 6 | 3 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 2 / 3 / 0 | 2 / 3 / 0 |
| f718933d | 13 | 8 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 3 / 1 / 0 | 3 / 1 / 0 | 3 / 2 / 0 |
| fa10610a | 7 | 5 | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 0 / 0 / 0 [5] | 1 / 0 / 0 | 1 / 0 / 0 | 7 / 2 / 0 |
| pooled | 266 | 198 | 45 / 4 / 0 [98] | 54 / 5 / 0 [89] | 71 / 7 / 0 [78] | 109 / 14 / 0 [26] | 122 / 22 / 1 [0] | 151 / 40 / 1 [0] |

## 4. Data-efficiency curve

The same picked configurations, with the training groups of the family cut to at most 1, 2, 3 or 5 in every fold (a
dropped group leaves training entirely, with its "!" siblings; test folds unchanged). Cell: TP / "!" FP / other FP of
266 positives (198 groups), and the pooled recall.

**Conservative menu (primary and ablation series)**

| operating point | 1 group | 2 groups | 3 groups | 5 groups | all groups |
|---|---|---|---|---|---|
| tight | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 41 / 2 / 0 (recall 0.154) |
| strict | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 56 / 3 / 0 (recall 0.211) |
| mid | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 71 / 7 / 0 (recall 0.267) |
| wide | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 19 / 15 / 0 (recall 0.071) | 71 / 25 / 0 (recall 0.267) | 99 / 16 / 0 (recall 0.372) |
| balanced | 32 / 17 / 4 (recall 0.120) | 60 / 21 / 1 (recall 0.226) | 80 / 31 / 3 (recall 0.301) | 92 / 29 / 1 (recall 0.346) | 120 / 20 / 1 (recall 0.451) |
| loose | 32 / 17 / 4 (recall 0.120) | 60 / 21 / 1 (recall 0.226) | 84 / 34 / 3 (recall 0.316) | 103 / 41 / 3 (recall 0.387) | 136 / 41 / 3 (recall 0.511) |
| tight* | 12 / 1 / 0 (recall 0.045) | 18 / 1 / 0 (recall 0.068) | 24 / 3 / 0 (recall 0.090) | 20 / 3 / 0 (recall 0.075) | 24 / 5 / 0 (recall 0.090) |
| strict* | 24 / 13 / 2 (recall 0.090) | 26 / 5 / 0 (recall 0.098) | 27 / 9 / 0 (recall 0.102) | 28 / 7 / 0 (recall 0.105) | 52 / 10 / 0 (recall 0.195) |
| mid* | 41 / 25 / 5 (recall 0.154) | 41 / 14 / 0 (recall 0.154) | 49 / 19 / 1 (recall 0.184) | 44 / 13 / 1 (recall 0.165) | 70 / 11 / 1 (recall 0.263) |
| wide* | 32 / 19 / 4 (recall 0.120) | 45 / 18 / 1 (recall 0.169) | 70 / 29 / 1 (recall 0.263) | 60 / 21 / 1 (recall 0.226) | 79 / 19 / 1 (recall 0.297) |
| balanced* | 36 / 21 / 4 (recall 0.135) | 53 / 25 / 2 (recall 0.199) | 71 / 36 / 2 (recall 0.267) | 90 / 30 / 0 (recall 0.338) | 111 / 26 / 0 (recall 0.417) |
| loose* | 36 / 22 / 4 (recall 0.135) | 56 / 25 / 2 (recall 0.211) | 79 / 40 / 3 (recall 0.297) | 97 / 43 / 3 (recall 0.365) | 124 / 41 / 1 (recall 0.466) |

**Extended menu (primary series)**

| operating point | 1 group | 2 groups | 3 groups | 5 groups | all groups |
|---|---|---|---|---|---|
| tight | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 45 / 4 / 0 (recall 0.169) |
| strict | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 54 / 5 / 0 (recall 0.203) |
| mid | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 71 / 7 / 0 (recall 0.267) |
| wide | 0 / 0 / 0 (recall 0.000) | 0 / 0 / 0 (recall 0.000) | 29 / 6 / 0 (recall 0.109) | 76 / 21 / 0 (recall 0.286) | 109 / 14 / 0 (recall 0.410) |
| balanced | 31 / 18 / 4 (recall 0.117) | 58 / 22 / 1 (recall 0.218) | 82 / 37 / 6 (recall 0.308) | 89 / 29 / 1 (recall 0.335) | 122 / 22 / 1 (recall 0.459) |
| loose | 31 / 18 / 4 (recall 0.117) | 58 / 24 / 1 (recall 0.218) | 92 / 41 / 6 (recall 0.346) | 107 / 41 / 5 (recall 0.402) | 151 / 40 / 1 (recall 0.568) |

Reading:
- `tight`, `strict` and `mid` are zero at every size, and `wide` at 1 and 2 groups, **by construction**: their gates
  (6 to 16 training groups; 3 to 5 for `wide`) emit no rule for a family with fewer training groups. These zeros are not
  measurements of a learner.
- The curve is a measurement at `balanced`, `loose` and the starred points. There, one group already gives about a
  quarter of the full recall (32 of 120 TP), but with as many "!" FP as all groups (17 against 20), and at 3 and 5 groups
  the "!" FP are higher than with all groups (31 and 29). Nothing was picked on capped sizes, and the inner budgets were
  enforced with all groups only.
- On these 22 development families, with training cut to 1 to 5 groups, this learner either abstains, or runs at 17 to
  31 "!" FP per 9,922 "!" row evaluations (summed over the 22 families) while finding between an eighth (32 of 266, 1
  group) and a third (92 of 266, 5 groups) of the positives. The curve does not measure unseen families.

**By the number of groups the families happen to have (added after the outer pass; a split of the registered numbers,
`devscripts/family_bootstrap.py`).** Six families have more than 8 groups, sixteen have 3 to 8. Conservative menu; cell:
TP / "!" FP / other FP and recall.

| operating point | 6 families with more than 8 groups: n = 151 (114 groups), 2,706 "!" row evaluations | 16 families with at most 8 groups: n = 115 (84 groups), 7,216 "!" row evaluations |
|---|---|---|
| strict | 56 / 3 / 0 (recall 0.371) | 0 / 0 / 0 (no rule is emitted) |
| wide | 78 / 5 / 0 (recall 0.517) | 21 / 11 / 0 (recall 0.183) |
| balanced | 78 / 5 / 0 (recall 0.517) | 42 / 15 / 1 (recall 0.365) |
| loose | 88 / 13 / 2 (recall 0.583) | 48 / 28 / 1 (recall 0.417) |

At the balanced point the six larger families give 78 TP at 5 "!" FP, and three quarters of the "!" FP (15 of 20) come from
the sixteen small families, which give a third of the TP (42 of 120). Per family the "!" FP are about the same in both
classes (0.8 and 0.9). The pooled recall is lower in the small families (0.365 against 0.517), but most of that gap is one
family: it supplies 32 of the 78 TP, and without it the five other larger families give 46 of 114 (0.404). The split
follows the sizes the families happen to have, so size is confounded with everything else that differs between them.

## 5. Controls and checks

| control | result |
|---|---|
| Memorise-exact baseline ("payload equals a training positive") | 0 / 266 TP, 0 "!" FP, 0 other FP on both menus. Zero by construction (identical payloads share a group, hence a fold); it confirms the grouping. |
| Shuffled-label control (the whole procedure - inner scores, both pick stages, outer pass - on row-permuted labels, seed 20261218) | 0 / 266 TP at each of the 24 points (2 "!" FP, 4 other FP; under the permuted labels the 266 positives fall into 259 groups). It collapses; the registered bound was 13 TP. |
| Fold-clean series (registered sensitivity: the cross-family prior fitted on the training folds only, so that no row of the held-out fold reaches a rule) | Conservative: 41 / 2 / 0, 56 / 3 / 0, 71 / 5 / 0, 99 / 14 / 0, 119 / 22 / 1, 132 / 42 / 2 against the registered 41 / 2 / 0, 56 / 3 / 0, 71 / 7 / 0, 99 / 16 / 0, 120 / 20 / 1, 136 / 41 / 3. Extended: 47 / 4 / 0, 56 / 5 / 0, 73 / 7 / 0, 112 / 12 / 0, 125 / 24 / 0, 151 / 42 / 2. The held-out rows of other labels that the registered prior reads change a primary point by at most 4 TP, 2 "!" FP and 1 other FP (conservative; 3, 2 and 1 on the extended menu) and a starred point by up to 7 TP and 7 "!" FP. They change one criterion-A count: at `loose` on the conservative menu one family has recall >= 0.90 without a false positive in the fold-clean series (36 / 37) and none in the registered one. |
| Earlier results side by side | ASTRA-Q1 60 / 23 / 1 and COVERAGE-1 stack C 171 / 163 / 46, as published (n = 266; the published summaries state no number of groups); in the tables of sections 1 and 2. |
| Predicted against observed | 24 points: largest difference 1.6 TP (conservative `balanced*`) and 1.5 "!" FP (conservative `wide*`); primary series of both menus within 0.7 TP, 1.0 "!" FP and 0.2 other FP. |
| Determinism | The `--inner-only` JSON of the frozen code is byte-identical under three hash seeds with 3 and 4 processes, and identical to that of the audited commit, for which the reviewer found it identical under two more hash seeds, 1 and 3 processes and a shuffled row order of the file. The full pipeline (picks, outer pass, fold-clean series, curve, control, report) gives identical JSON and printed report under two hash seeds and process counts on the invented data of the tests. The outer pass on the real file was run once and not repeated. |
| Leak tests on the real file (inner universes only, independent review) | With every row related to the outer family overwritten, all 3,780 inner scores of its split and its base pick are unchanged (12 splits). With every held-out row labelled like the scored family or "!" overwritten, 900 of 900 rules are unchanged (with every held-out row overwritten, rules do change: the registered prior reads held-out rows of other labels by design, which is what the fold-clean series measures). A read tracer over 840 tasks found no read of a held-out row by a miner or by the rule builder; the only held-out rows read are those rows of other labels that feed the registered prior (52,900 of 264,500 row uses, 20%). An independent re-implementation of the pick reproduced all 264 picks, inner scores and predictions of the conservative menu. |
| Unit tests | 108 pass (grouping, folds, nesting, read guards, leak tests on invented data, pick ties, report). |

`result.json` (sha256 `db86393737e8...`) holds every outer number of sections 1 to 5 of this file (tokens, configuration names and counts
only);
`result_report.txt` is the printed report of the run and `TABLES.md` the full tables of `report_md.py` for both menus.

## 6. What the method is (short; `RULE.md` is the full statement)

A rule is one conjunction of generic predicates ("atoms") over the payload bytes and the transport flag.

1. **Mining.** From the training positives of the family, four miners list every invariant: an atom that all training
   positives satisfy (fixed-offset bytes and lengths; keyed and relational invariants; nested length-prefixed records;
   text and bracket structure). Every offset, value, width and set is fitted from the rows.
2. **Reliability prior, learned across families.** For every other family the same miners are run on small subsets of
   its groups, and the share of its remaining groups that violate each invariant is counted. Pooled by atom class this
   gives q, the estimated chance that an invariant of that class, seen on u groups, is violated by an unseen group (a
   Good-Turing style estimate with back-off, or pooled count tables). The **own-table** variant adds the same statistic
   computed inside the family's own training groups.
3. **Rule.** All invariants with q <= tau, plus a **cover**: further invariants, most reliable first, until no training
   negative is accepted.
4. **Abstention.** No rule is emitted when the family has fewer training groups than a gate.
5. **Nested pick.** For each outer family every setting is scored on the other 21 families only (the outer family's rows
   and groups removed, priors refitted without it). Stage 1 picks one base configuration at the balanced budget; stage 2
   picks only the gate for each tighter budget.

No LLM is called anywhere. The registered pipeline uses the Python standard library only (two exploration files that it
does not load, `score.py` and `devscripts/metasel.py`, import numpy).

## 7. What worked, in order of weight

Outer numbers where a registered series measures the item, otherwise inner or predicted numbers (marked).

- **A cross-family prior on invariant reliability** is what makes a rule from 3 to 35 groups possible at all: it decides
  which of the roughly 150 invariants mined from a family's training positives to trust (156 per rule on average at the
  balanced point, section 12.1).
- **Structure miners** (predicted; single removal runs from the audit reviewer's work file, rows E, C and D of the table
  in 9.5, of which only row C is also recorded in `RULE.md`): without the keyed / relational miner the balanced point
  falls from 120.1 / 19.5 / 0.9 to 74.0 / 23.9 / 0.9; without the record miner to 110.2 / 21.2 / 0.9; without the text
  miner the "!" FP rise to 24.9. With fixed-offset atoms alone the first learner of this work stood at 97 TP with 27 "!"
  FP or 33 TP with 4 (checkpoint 1, inner).
- **Own-table prior and abstention together** (outer, primary against ablation series): `strict` 56 / 3 / 0 against
  52 / 10 / 0; `balanced` 120 / 20 / 1 against 111 / 26 / 0; `loose` 136 / 41 / 3 against 124 / 41 / 1.
- **Cover ordered by reliability** instead of by rejections per unit of risk (inner): about +10 TP at the balanced point.
- **Two-stage pick** (predicted): a free pick of gate, threshold, cover and prior together looked better on inner numbers
  and fell apart on the left-out family; fixing the base configuration and picking only the gate is stable (conservative
  menu: the same base configuration in 21 of 22 splits; the same gate in 20, 21, 20 and 15 of 22 splits at `tight`,
  `strict`, `mid` and `wide`, the same full configuration in 19, 20, 19 and 14).

## 8. What failed

All tried under the inner protocol; numbers are inner or predicted, n = 266 (198 groups). The percentages, violation rates
and AUC values in this list are development statistics copied from `PROGRESS.md`, which did not record their denominators.

- **Scoring instead of a pure conjunction** (`score.py`: hard invariants and a penalty budget over the less reliable ones):
  held-out positives break as many mid-reliability invariants as near-miss negatives do.
- **Near-miss siblings as evidence that a field is checked**: refuted for value constraints (byte-set invariants that
  reject a sibling break on 47-54% of held-out groups, against 32% for those that reject none); it holds only for length
  and nested-record constraints.
- **Family-level calibration of the prior, isotonic, hierarchical and diversity-keyed priors**: strong as statistics
  (byte atoms at offsets 4-7 break on 3% of held-out groups when the diversity of the training groups is low, on 31-46%
  otherwise), no better predicted numbers.
- **Other estimators of the violation rate** (similarity-weighted pools, jackknife counts, count-table own tables): every
  estimator ranks at AUC 0.80-0.81 against held-out violations. At checkpoint 5, on an earlier version of the
  pipeline and on inner folds, a rule was a conjunction of about 50 invariants with a mean violation rate of about 0.035,
  and the invariants added by the cover were over-trusted by selection (predicted 0.18, observed 0.33). For the
  registered pipeline the outer anatomy gives 35 invariants per rule, 0.021 predicted against 0.023 observed for the
  trusted ones and 0.207 against 0.264 for those of the cover (section 12.3).
- **Per-family rule selectors** from internal hold-out signals (576 to 32,400 candidate rules): results change sign
  between priors and miner sets.
- **Class-level cost/benefit selection** (admit the atom classes that reject other families' negatives cheaply): 104 TP at
  5 FP in hindsight, 63 TP at 48 FP on the left-out family.
- **Cover variants**: redundant cover and risk caps gave the same frontier; abstaining when training negatives survive
  and a total-risk budget were tried without a recorded number. A recurrence-gated cover: +7 TP at one point, nothing elsewhere.
- **More atom language** for the surviving false positives (far byte windows, keyed lengths, weak length bounds, value
  ranges): no gain, two of them harmful. Perfect atoms for every remaining gap would be worth at most about +22 TP / -7 FP.
- **Free picks of the gate** together with threshold, cover and prior: one split gave 59 TP at 104 "!" FP and 65 other FP.
- **Other abstention signals** (internal cross-validation inside the training side, size and risk of the cover, summed
  risk of the rule, number of groups with a near-miss sibling, two-number combinations): none consistently better than
  the group count.
- **Offering the own-table prior at the tight budgets in a one-stage pick**: unstable (strict point 58 TP at 23 "!" FP
  predicted; one family alone gets 15 "!" FP when it is the left-out one); it therefore enters only
  through the base pick at the balanced budget and through `loose`, which picks from the whole grid (the own-table engine
  is picked there in 21 of 22 splits).
- **Two last exploration lines** (recall anatomy and false-positive anatomy of the families with many groups) were
  stopped unfinished for budget reasons on the last morning; they produced no result.

Why the ceiling is where it is: an unseen near-miss differs from a valid unseen message in one constraint, and whether
the rule checks that constraint is decided by the same reliability ranking that decides how many valid unseen messages
are lost. With the ranking at AUC 0.8 and 3 to 35 groups per family, none of the roughly 100 pipeline variants tried made
both errors small together, and more atom language did not move this. That is an account of what was observed on these
22 families, not a proof of a limit.

## 9. Knowledge-leak audit

The audit was done by an independent reviewer on the code of commit `43cd0b9`, with the modules read in full, and its
findings were acted on before the freeze (9.6). Rows marked † describe the state after those fixes. Line numbers refer to
the audited commit. Every number in this section is an inner or predicted number (n = 266, 198 groups). The
reviewer was stopped by the session's usage limit before a final report: what is reproduced below is its written audit
file. The fixes made afterwards were covered by new tests and left the inner numbers identical; they were not audited a
second time.

### 9.1 Verdict of the audit

- **Primary (conservative) menu: no leak found.** No protocol constant, magic number, field layout, vocabulary, or
  branch on a family name or family token exists in any module the registered pipeline loads. The numeric literals of
  the learner are search caps, grids, statistical constants and the ASCII character classes.
- **It is not free of design knowledge.** The hypothesis language is a hand-made menu of generic structure classes
  (fixed-offset bytes, length arithmetic, keyed invariants, record tilings, ASCII text syntax). 19 choices are classed
  "generic but debatable" below. The primary result leans on two of them: keyed zero regions and the record miner (9.5).
- **Extended menu: two items are borderline leaks** (a length code identical to that of one encoding standard; a chained
  XOR view whose first key is fitted through bracket balance). Each is needed by one or two of the 22 families. They
  are kept out of the primary result, and the extended menu is not described as knowledge-free.
- **The menu is development-informed.** The three structure miners were written after the first inner results on these
  same 22 families had shown what the surviving false positives looked like; about 85 constants are hand-set. "Fitted
  from data" is true of atom parameters, priors and picks, not of the menu. The leave-one-family-out split does not
  control for this, which is one more reason these numbers are development numbers.

### 9.2 Legend

Class: **G** generic - any byte format could show it, and what is inside is fitted or exhaustively enumerated over a neutral
range. **D** generic but debatable - the structure class, or the particular list of variants, is itself a convention of
protocol or text-format design that a sceptical reader can call knowledge. **L** leak - specific to one protocol, family or
standard.

How it is set: **[F]** fitted by the learner on the training rows of the task; **[X]** fitted on the other families
(prior); **[P]** picked by the nested protocol on the inner families; **[H]** hand-set in the code.

"k of 22": number of the 22 development families for which the item yields at least one mined invariant in at least one
of the family's 5 inner training folds (110 folds in all, development universes, conservative miner set unless marked ext).

### 9.3 Every design choice of the registered pipeline

In the last column, "claim n" refers to 9.4 and a letter A to G to the rows of the table in 9.5.

Loaded by `run.py` for both menus (import trace): `core`, `fdata`, `harness`, `mine`, `m_rel`, `m_tlv`, `m_text`, `plain`,
`learn`, `xc_prior`, `nested`, and `base` for the memorise-exact control. Not loaded: `score`, `cal`, `xa_miners`, `xa_pool`,
`xb_atoms`, `xd_cover`, `dev`, `devtools`, `report_md`, `devscripts/`.

| where | choice | class | why it carries no protocol knowledge, or what would fix it |
|---|---|---|---|
| **Inputs** | | | |
| `fdata.py:89` | Of each row only `hex`, `transport`, `label`, `source` are read [H] | G | The other four fields of a row are never opened. `label` and `source` stop in the harness (next rows). |
| `fdata.py:15, 28-66, 88-106` | Group = payloads within byte edit distance 2, united with rows whose `source` shares a case-id stem [H, the project's fold rule] | D | Not protocol knowledge, but side information that bytes alone do not give: the data set's authoring decides which rows are one piece of evidence. The learner sees opaque integer ids only, yet every support count u, every single-group count n1 and the gate depend on them. State it; a deployment needs an equivalent grouping. |
| `harness.py`; `learn.py` (Engine.mined) | † A task hands out the label class and the group id for its TRAINING rows only, and a miner's view holds payload, transport and group id of the positives it mines only (read guards; any other read raises). The "!" mask restricted to training rows and a seed derived from the family token remain fields of a task [H] | G | No registered code reads the mask, the class or the seed: blanking them leaves every inner result identical (claims 2 and 3). The seed is read by the curve harness only. As audited, a task carried these fields for all rows; the read guards were added before the freeze. |
| `learn.py` (Engine.__init__) | † Families of the prior = label classes none of whose rows carries the "!" row flag [H] | D | As audited, this was a test of the "!" prefix of the label string inside learner code - the only one. It read the data set's own near-miss flag, not a family name (67 of 72 labels pass), but it is material (last row of the table in 9.5). Fixed before the freeze: the row flag set by the data layer is used (identical numbers), and a static test forbids any look inside a label string in learner modules. |
| `fdata.py:17-19`; `harness.py:41` | 22 family tokens decide which families are SCORED [H] | G | Harness only. The prior treats all 67 labels without "!" alike (22 targets, 45 others). |
| **Atom language** (`core.py`) | | | |
| `core.py:8-10, 49-57` | Byte at offset k from the start or j from the end in a fitted value set; fitted bit mask of a byte; vacuous when the payload is shorter [F] | G | Any byte format can show these. |
| `core.py:11-13, 58-65` | Length minimum, maximum, set, residue [F] | G | |
| `core.py:14-16, 27-33, 66-70` | Integer field (offset, width, byte order) equals or bounds the payload length minus a fitted constant [F] | G | Length arithmetic; every binary width 1-4 and both byte orders are tried. |
| `core.py:23-24, 34-43` | The same field read as ASCII decimal or hexadecimal digits [H] | D | An encoding convention (numbers written as text). |
| `core.py:17, 71-72` | Transport flag equals a fitted value [F] | G | The flag is a declared input. |
| `core.py:19-20`; `nested.py:90` | A rule is one conjunction, or nothing [H] | G | |
| **Base miner** (`mine.py`) | | | |
| `mine.py:10-12` | Windows: 64 offsets from the start, 8 from the end, 24 length-field offsets [H] | G | Search caps; windows of 16, 32 and 256 were compared on inner numbers (development-tuned, not knowledge). |
| `mine.py:13, 15` | Binary length fields of width 1, 2, 3, 4 in both byte orders; adjustment -8 .. 64 [H] | G | Exhaustive over a neutral range. 16 of 22. |
| `mine.py:14` | ASCII-digit length fields: decimal and hexadecimal, widths 1-6 and 8 [H] | D | A non-exhaustive list of a text convention (width 7 is absent). 1 of 22 (hexadecimal; decimal for none). Present since the first commit. Dispensable (9.5, row B). |
| `mine.py:55, 59, 71` | A length field needs 2 distinct values; the bounding form needs 2 values in 2 groups at equality [H] | G | Evidence floors. |
| `mine.py:18-19, 63, 88-90, 101, 104-109` | Strata for the prior: position bucket (0-3, 4-7, 8-15, 16-31, 32+), share of single-group values in thirds, "inside a detected length field", "always zero", number of fixed bits [H] | G | They only partition atoms; the violation rate of a stratum is fitted on the other families. Two flags were added after a diagnosis on the development families. |
| `mine.py:110-114` | Length residue modulo 2, 4, 8 [H] | D | Mild (alignment convention; a neutral menu would try every small modulus). 12 of 22, and without effect: removing it leaves every predicted number unchanged. |
| `mine.py:116-118` | Transport atom when all training positives share the flag [F] | G | 21 of 22. |
| **Keyed and relational miner** (`m_rel.py`) | | | |
| `m_rel.py:46-48, 51, 55, 60` | Caps: 48 key and dependent offsets, 24 field offsets, 32 sum offsets, 300 atoms [H] | G | |
| `m_rel.py:301-342, 65-79` | Key = a byte offset whose values recur across groups (`:309`); a keyed atom accepts every payload whose key value was not seen [F] | G | A decision stump on a categorical byte; nothing says which offset is a message type. 22 of 22. |
| `m_rel.py:313-339` | Key value -> exact length; evidence pooled when every recurring value has one length [F] | G | 8 of 22. |
| `m_rel.py:262-264, 53` | Key value -> constant byte, the 4 most specific per value [F] | G | 21 of 22. |
| `m_rel.py:266-290, 49-50` | Key value -> length field of width 1, 2, 4 [F] | G | 10 of 22. |
| `m_rel.py:219-261, 82-86` | Key value -> ZERO region (zero bytes merged into regions, no cap) [H: the value 0] | D | A special case for one byte value (reserved or padding regions); other constants are capped at 4 single bytes. 18 of 22, and the result leans on it (9.5, row F). Fix: one rule for every constant region, or disclose. |
| `m_rel.py:293-299` | Key = the transport flag | D | Extended menu: 2 of 22. Conservative menu: its atoms are filtered out after the key has pruned byte keys (9.4, claim 1). |
| `m_rel.py:52, 89-93, 190-201, 424-427` | Sum of 2, 3 or 4 consecutive bytes = length minus a constant [H] | D | An unusual relation (adjacent one-byte lengths that add up). 2 of 22, 3 atoms, only as a keyed consequent. Dispensable (B). |
| `m_rel.py:54, 57, 106-110, 428-455` | Count field x record size (2-64) = length minus a constant [H] | D | Mild. 1 of 22. Dispensable (B). |
| `m_rel.py:55-56, 96-103, 388-423` | Field 1 minus field 2 is constant (widths 1, 2) [H] | D | Mild. 2 of 22. Dispensable (B). |
| `m_rel.py:58, 25-32, 377-380` | Evidence floor of 2 bits after a multiple-testing correction [H] | G | Both menus run the miner with the floor off; it only marks a weak tier for the prior. |
| `m_rel.py:59, 343-362` | Single-bit keys: off [H] | G | Switched off after inner measurements. |
| **Record miner** (`m_tlv.py`) | | | |
| `m_tlv.py:4-24, 406-476` | Structure class: the payload tiles exactly into records "tag, length, value", nested where a value tiles again [H] | D | The record idiom is a protocol-design convention; no tag, length or container is written in the code. 15 of 22; worth about 10 TP at the balanced point (C). |
| `m_tlv.py:62` | Enumerated: tag width 0, 1, 2; length width 1, 2, 4 in both byte orders; length counts the value or the whole record; padding to 1, 2, 4 [H] | D | Mild: the list of variants is itself knowledge of common layouts. Padding to 4: 3 of 22; inclusive length: 4 of 22. |
| `m_tlv.py:61, 89-99` | Length code "v": a byte below 128 is the length, otherwise its low 7 bits count 1-4 following big-endian length bytes [H] | D, borderline L | EXTENDED MENU ONLY. Bit for bit the long-form length rule of one widely used encoding standard, and the only variable-length code offered. Needed (no fixed-width reading exists) by 2 of 22. Fix: keep it out of the primary result (done) and call it what it is, or replace it by an enumerated family of variable-length codes. |
| `m_tlv.py:59-60, 427-432` | First record at an offset below 24; up to 3 alternative starts [H / F] | G | |
| `m_tlv.py:433-444, 162-171` | Start offset keyed by the transport flag [H] | D | EXTENDED MENU ONLY. 1 of 22. |
| `m_tlv.py:321-387` | Which records are containers: learned per (parent tag, tag) [F] | G | |
| `m_tlv.py:64, 459-476` | At least 2 distinct record structures; classes ranked by 8 x length width x tiling regions; at most 2 classes [H] | G | A guard against chance tilings, not a format preference. |
| `m_tlv.py:63, 65-70` | Depth 8, 40 addresses, 300 atoms, child positions 0-3 and last, first two value bytes, support levels 1 / 2 / 3 / 5 [H] | G | Caps. |
| **Text miner** (`m_text.py`) | | | |
| `m_text.py:91-97, 100-122` | ASCII: printable = 32-126 plus tab, line feed, carriage return; nine character classes [H] | D | A character-encoding convention, not a protocol; no other text encoding is tried. Text atoms: 5 of 22. Without the text miner the balanced point keeps its TP and gains 5 "!" FP (row D in 9.5). |
| `m_text.py:68, 73, 219-231` | Text view when every training positive is at least 75 % printable [H] | G | Threshold inside the class above. 4 of 22. |
| `m_text.py:87, 689-704` | Otherwise head atoms when every positive starts with 4 or more printable bytes [H] | G | 2 of 22. |
| `m_text.py:69-75, 152-179, 234-286` | Fitted reversible views: XOR with a constant, XOR with the previous byte, difference from the previous byte; accepted when every positive becomes fully printable [H / F] | D | EXTENDED MENU ONLY. Only the previous-byte XOR ever fires, for 1 of 22; the other two for none. |
| `m_text.py:247-253, 389-401` | First key of a chained view fitted so that a discovered bracket pair balances [F] | D, borderline L | EXTENDED MENU ONLY. No constant is written, but the step presumes bracketed text behind a byte chain and serves exactly one development family. |
| `m_text.py:340-431` | Bracket pairs, quote and escape bytes discovered from counts and cancellation [F] | D | The notions are conventions of text formats; every byte is found from the data. Brackets 3 of 22, quote 1 of 22. |
| `m_text.py:494-526, 797-805` | Vocabulary of quoted tokens that precede a separator at nesting depth 1 or 2 [F] | D | The shape "quoted key, separator, value" belongs to one class of text serialisations. 1 of 22 (1 atom). Dispensable (B). |
| `m_text.py:739-748, 82` | Terminator: common non-alphanumeric suffix of up to 4 bytes [F] | D | Mild (line-end convention; the cap is 4). 3 of 22, lengths 1 and 2 only. |
| `m_text.py:750-767, 76-77` | Up to 6 delimiters; first token before each, its shape, a lower-cased variant [F] | D | Mild (keyword-first convention, case folding). First token 4 of 22; the case-folded form for none. |
| `m_text.py:544-574, 807-813, 78-81` | Vocabularies, token shapes, punctuation set and a 2-local symbol grammar read off the training positives; caps 64 / 48 / 12 [F] | G | Nothing is supplied; a set above its cap is not emitted. |
| **Conservative menu** (`plain.py`) | | | |
| `plain.py:16-28` | Fixed-width record length codes only; identity view only; byte keys only | - | Verified on all 17,200 invariants mined in the 110 inner training folds (9.4, claim 1). |
| **Reliability prior** (`learn.py`, `xc_prior.py`) | | | |
| `learn.py:24, 81, 128-151` | Per other family: simulated splits with 1, 2, 3, 4, 5, 6, 8, 10, 13, 16, 20, 25, 30 training groups, 4 hash-ordered repetitions; share of the remaining groups that violate each mined invariant [X] | G | Counts over generic atom descriptions. |
| `learn.py:47-55, 22` | Prior key = (kind, sub-class, support bucket, position / coverage tag); n1 capped at 8, u at 40 [H] | G | No offset, value or label in a key. |
| `learn.py:198-227, 81, 163-165` | Count-table prior: back-off chain with 4 pseudo-observations; a family weighs at most 8 per cell [H] | G | |
| `learn.py:230-304, 81, 169-176` | Good-Turing prior q = (n1 + a) / (u + b); (a, b) fitted by log-loss on a 9 x 6 grid per class, backing off to kind and to all atoms below weight 12; a family weighs at most 40 per class; q clamped to 0.001-0.999 [X + H] | G | |
| `xc_prior.py:248-287`; `nested.py:55-56` | Own table: the same split statistics inside the task's own training groups, pooled with weight 16 when the task has 2 or more groups [F + H] | G | Counts only (claim 5). The weight was fixed before its sensitivity sweep. |
| `learn.py:25, 28-37, 102-106, 113`; `m_tlv.py:508, 520` | Diversity bucket, "rejects a near-miss sibling" count, share of negatives that satisfy a record atom [H] | G | Computed but inert: the three registered priors ignore them and the mining view holds no negatives. Fix: delete, or say so. |
| **Rule builder, grid, pick** (`learn.py`, `nested.py`) | | | |
| `learn.py:483-519` | Rule = all invariants with q <= tau; cover 0 / 1 / 2 adds invariants until no training negative survives (1: most rejections per q + 0.02; 2: lowest q first) [P] | G | Negatives enter as rows to reject, without labels. |
| `nested.py:84-85` | Gate: no rule when the task has fewer training groups than the gate [P] | G | A count (claim 5). |
| `nested.py:39-40, 65` | Grids: 17 thresholds, 3 covers, gates 0, 2, 3, 4, 5, 6, 8, 10, 12, 16 [H] | G | |
| `nested.py:48-61` | Engines = prior kind x miner set; two menus [H] | G | |
| `nested.py:64, 205-228` | Two-stage pick: base configuration at the balanced point, then only the gate at the tighter points [H] | G | A procedure chosen on inner numbers. |
| `nested.py:68, 132-149` | Operating points = budgets on inner "!" false positives (2, 4, 9, 15, 21, 40) and on other-family false positives (1) [H] | G | Evaluation design. This is where the "!" row flag acts: as a selection criterion on inner test rows. |

Constants list. About 85 numbers and enumerations of the learner are hand-set [H] (search caps, grids, statistical
constants, variant lists); none is fitted, and none is a protocol constant. Picked by the nested protocol [P]: prior kind,
threshold, cover, gate. Everything else is fitted [F] / [X].

Provenance. The base miner dates from the first commit. The three structure miners (keyed / relational, records, text)
were written after the first inner results on these same 22 families had shown what the surviving false positives looked
like, and later choices (strata, covers, own table, gate, operating points) were made while looking at pooled inner
numbers. The menu is therefore development-informed even where every item is generic. (A docstring of `core.py` that
overstated this was corrected before the freeze.)

Kept for the record, not loaded by the registered pipeline: `xd_cover.py` (recurrence-gated cover; its variant with
`exempt = 1` reads the "!" row mask, `xd_cover.py:84`), `xa_miners.py` (weakened length bounds, value ranges), `xa_pool.py`
(pooled risk of keyed atoms), `xb_atoms.py` (far byte windows, length-keyed bytes), `score.py` (penalty-budget rule; writes a
mask into the universe cache at `score.py:197`), `cal.py` (family-calibrated prior); inside registered files: `learn.PriorH`,
`learn.PriorIso`, learners 1 and 2, `m_rel.mine_rel_bits`, `m_tlv.mine_tlv_struct`, `m_text.mine_text`, the "strong" engines and
the cover codes 3-9 of `nested.py:42-44`. None contains a protocol constant.

### 9.4 Five claims that were checked

1. **The conservative menu emits no variable-length length code, no transformed text view, no transport-keyed start or
   key: holds, with one caveat.** Of 17,200 invariants mined by the conservative miner set over the 110 inner training
   folds, none has any of these. Caveat: the keyed miner reads the transport flag while pruning redundant keys, and the
   transport-keyed atoms are dropped afterwards; against a transport-blind run 4 to 9 byte-keyed invariants are missing
   in 9 of 110 folds (2 families), nothing is added. The code was left as it is (row A of 9.5 gives the difference).
2. **No learner path branches on a label string, a family token or the `source` text: one counterexample, fixed.** The
   prior chose its families by testing the "!" prefix of label strings. It now uses the row flag set by the data layer
   (identical results), and a static test guards it. Replacing every label by an unrelated name ("!" prefix, tokens and
   order kept) gives identical picks, inner scores and predictions at 12 points x 22 families on both menus.
3. **The "!" flag of a row is not used when a rule is learned: holds.** No registered module reads the task's "!" mask.
   The flag acts in two declared places: which labels are families of the prior, and the pick, whose budgets count "!"
   false positives of inner test rows separately.
4. **Rules depend only on payload bytes and the transport flag: holds.** Every evaluator has the signature (atom, payload,
   transport). 633 (conservative) and 744 (extended) invariants of every kind were re-evaluated on all 799 rows after
   clearing every cache, in reverse row order: 0 mismatches.
5. **The group-count gate and the own-table prior use counts only: holds.** The gate is the number of distinct group ids
   among the training positives; the own table has generic atom descriptions as keys and violation shares as cells.
   Group ids derive from near-duplicate payloads and case-id stems of the `source` field: side information of the data
   set that the bytes alone do not give. A deployment needs an equivalent grouping.

### 9.5 How much the primary result leans on the debatable items

Inner-only runs of the conservative menu through the registered two-stage pick; predicted TP / "!" FP / other FP,
n = 266 (198 groups). Single runs. "Base pick" = in how many of the 22 splits the most frequent base configuration was
picked.

| variant | tight | strict | mid | wide | balanced | loose | base pick |
|---|---|---|---|---|---|---|---|
| registered | 41.5 / 2.0 / 0.0 | 56.5 / 3.1 / 0.0 | 71.5 / 7.1 / 0.0 | 99.5 / 16.1 / 0.0 | 120.1 / 19.5 / 0.9 | 135.5 / 40.0 / 2.8 | 21 |
| labels renamed, unused task fields blanked | identical | identical | identical | identical | identical | identical | 21 |
| A: relation miner run transport-blind (the fix for claim 1) | 41.8 / 2.0 / 0.0 | 56.8 / 4.1 / 0.0 | 65.8 / 6.1 / 0.0 | 97.8 / 14.2 / 0.0 | 120.5 / 20.5 / 0.9 | 135.6 / 40.0 / 2.8 | 20 |
| B: A, and no ASCII-digit length fields, no byte-sum / count / field-difference relations, no quoted keys, no case folding | 41.8 / 2.0 / 0.0 | 67.8 / 5.0 / 0.0 | 86.8 / 8.1 / 0.0 | 102.0 / 14.2 / 0.1 | 116.0 / 21.4 / 1.1 | 124.3 / 28.9 / 1.9 | 13 |
| G: no length residues | 41.5 / 2.0 / 0.0 | 56.5 / 3.1 / 0.0 | 71.5 / 7.1 / 0.0 | 99.5 / 16.1 / 0.0 | 120.1 / 19.5 / 0.9 | 135.5 / 40.0 / 2.8 | 21 |
| F: no keyed zero regions | 23.5 / 3.0 / 0.0 | 45.5 / 5.0 / 0.0 | 51.5 / 6.0 / 0.0 | 95.5 / 17.1 / 0.0 | 104.7 / 21.4 / 0.9 | 120.5 / 41.2 / 1.0 | 11 |
| C: no record miner | 32.0 / 3.0 / 0.0 | 48.0 / 4.1 / 0.0 | 73.0 / 7.1 / 0.0 | 102.4 / 17.3 / 0.0 | 110.2 / 21.2 / 0.9 | 122.9 / 43.6 / 1.1 | 10 |
| D: no text miner | 45.0 / 5.2 / 0.0 | 62.0 / 6.2 / 0.0 | 92.0 / 11.3 / 0.0 | 110.0 / 18.6 / 0.0 | 121.8 / 24.9 / 1.0 | 130.8 / 45.5 / 1.7 | 9 |
| E: no keyed / relational miner at all | 20.0 / 4.4 / 0.0 | 23.0 / 7.3 / 0.0 | 37.9 / 10.4 / 0.0 | 58.1 / 16.4 / 0.0 | 74.0 / 23.9 / 0.9 | 116.2 / 43.7 / 0.9 | 12 |
| "!" classes admitted as families of the prior | 39.9 / 3.0 / 0.0 | 57.9 / 5.0 / 0.0 | 80.9 / 8.0 / 0.0 | 105.8 / 12.1 / 0.1 | 114.8 / 20.3 / 0.2 | 135.7 / 45.0 / 2.3 | - |

Reading (reworded here: two statements of the reviewer's own paragraph were broader than its table). The rare debatable
items (B) and the length residues (G) can go without moving the balanced point by more than about 4 TP and 2 "!" FP. The
keyed invariants carry most of the recall (E), and within them the zero-region consequent is worth 15 TP at the balanced
point and 18, 11, 20 and 4 TP at `tight`, `strict`, `mid` and `wide` (F); the record miner is worth about 10 TP at the
balanced point (C); the text miner about 5 "!" FP (D). Removals B to F make the pick less stable (most frequent base
configuration in 9 to 13 of 22 splits instead of 21; A and G leave it at 20 and 21), so the tighter points of those rows
are noisier than the registered ones. Rows A, C and F are also recorded in `RULE.md` section 8; the other rows exist only
in the reviewer's work file.

How often the items of the extended menu are used (inner training folds, 18,508 invariants): the variable-length code is
present for 7 of 22 families and needed for 2; the transport-keyed record start for 1; the transport key for 2; the
previous-byte XOR view for 1; the constant XOR and difference views for none.

### 9.6 Findings and what was done

| finding | disposition |
|---|---|
| The prior tested the "!" prefix of label strings inside learner code | Fixed before the freeze (row flag; identical numbers; static test). |
| A task carried label class, "!" mask and group ids of all rows | Fixed before the freeze: read guards hand them out for training rows only, a miner sees only the positives it mines; tests added. |
| Conservative menu: the transport key still prunes byte keys | Left as it is and disclosed (`RULE.md` 3.1, row A above): nothing is added, 9 of 110 folds lose 4 to 9 invariants. |
| The keyed zero-region atom is a special case the primary result leans on | Disclosed (row F: balanced 120.1 to 104.7, tight 41.5 to 23.5 predicted). Generic (18 of 22 families), not a leak. |
| Extended menu: variable-length code and chained view are borderline | Extended menu is secondary and labelled as not knowledge-free; nothing on it counts. |
| Rare debatable items of the primary menu (ASCII-digit length fields, byte-sum, count and field-difference relations, quoted-key vocabulary, case-folded first token; each 0 to 2 of 22 families) | Kept, listed here; dispensable (row B). |
| Menu and about 85 constants are hand-set and development-informed | Disclosed here and in `RULE.md` section 8; a misleading docstring was corrected. |
| Inert code in registered files (diversity bucket, sibling count, negative share, cover codes 3 to 9, earlier learners) | Left in place; none is reached by the registered configurations. |

### 9.7 Repository hygiene

The audit's table, for the audited tree:

| check | result |
|---|---|
| (a) label names and their parts (103 words built from the 72 labels, not printed) | 63 hits of 5 distinct words. Four are generic English words used in their ordinary sense; the fifth is a three-letter internal identifier. No family name is written anywhere. |
| (b) hex strings of 16 or more digits | None. The 23 shorter hex literals are the 22 family tokens and the sha256 prefix of the data file; none occurs in a payload. |
| invented test data against the real file | 433 payloads built by the unit tests: none equals a real payload; 2 share a 12-byte run with real payloads, a plain counting sequence. No byte or text literal of the folder reproduces payload content (one dictionary key that is an ordinary English word occurs in a text payload). |
| (c) token-to-label map | None. Tokens appear in `fdata.py:17-19` only, and no line holds a token with its label. |
| (d) protocol or standard names in comments, docstrings, markdown | None. All upper-case terms are statistics, file formats of this project or names of its earlier results; "ASCII" appears three times in `core.py`. |
| (e) secrets, e-mail addresses, absolute paths | None in the files. Commit messages: no label word; author is a no-reply address. |
| output files | `run.py --out` writes tokens, configuration names and counts only (no rule, no payload). `devscripts/` writes to paths given on the command line or reads `./out/`, which was not ignored by version control at the audited commit (it is since the freeze). |

The same scan on the final tree (all files of this folder, including this one, `TABLES.md`, `result.json` and
`result_report.txt`):
- label words: matches of four generic English words in their ordinary sense only, plus two matches in `TABLES.md` where a
  count notation of the report coincides with a label word by chance. No family name is written anywhere.
- hex strings of 16 or more digits: one, the commit id in `RULE.md`; it is not part of any payload. (`SHA256SUMS`, written
  after the scan, holds file digests.)
- family tokens appear in `fdata.py`, `RULE.md`, this file, `TABLES.md`, `result.json`, `result_report.txt` and
  `posthoc_anatomy.txt`; no line holds a token together with its label, and the token-to-label map is written nowhere
  in this repository. A token is the plain sha256 prefix of its label, as the task prescribes: it keeps names out of the
  committed text; it is not secret against someone who guesses a label and hashes it.
- `result.json`, `result_report.txt`, `TABLES.md` and the two post-hoc output files hold tokens, configuration names,
  kind codes of the atom language and counts only: no rule, no atom parameter, no payload byte.

## 10. Deviations, caveats, and what was selected after the outer pass

- **Selected-on: nothing.** No code, hyperparameter or table of the registered pipeline was changed after the outer
  numbers were seen, the outer pass was not repeated, and no registered number of sections 1 to 5 was changed. Written
  after the outer numbers were known, and therefore post-hoc readings of them: this whole file, and in particular the
  pointer paragraph at the end of section 1, the family-resampling paragraph of 2.1, the paragraph on counted-form bars
  in section 3, the split by family size at the end of section 4, the descriptive group counts of the header (counted
  from the data file) and section 12. Files added after
  commit `e610b42`: this file, `TABLES.md`, `result.json`, `result_report.txt`, `SHA256SUMS`, edits to `README.md` and
  `PROGRESS.md`, and the diagnostics `devscripts/cp_bars.py`, `devscripts/family_bootstrap.py`,
  `devscripts/outer_anatomy.py` and `devscripts/posthoc_variants.py` with the outputs `posthoc_anatomy.txt` and
  `posthoc_variants.txt`. The anatomy re-derives the outer-fold rules of the registered configurations to look inside
  them (its totals equal the registered ones); the two variants it led to were tried on inner folds only, did not help,
  and were not run on the outer folds.
- **This file was checked once by an independent reader and then corrected.** About 1,000 values of sections 1 to 5 and
  12 were compared with `result.json` and the post-hoc outputs without a numeric mismatch. 19 statements were found
  broader than their evidence (the scope of "no family passes", coverage counts, hindsight claims, missing denominators)
  and were reworded in this version. The earlier wording is commit `0e2b1fa`, which the repository owner merged into
  `main` on 19 Dec 2026 at 10:00 UTC, shortly before this correction was pushed; the correction is a follow-up to it. The corrected text was not
  checked a second time by an independent reader. Eight more passages (sections 1, 4, 10 and 12: which points abstain with
  1 to 5 training groups, the role of one family in the split by size, the q range of the rejecting invariants, and the
  fact that the hindsight rule without error also drops trusted invariants) were narrowed later the same day, after a
  summary of this file had been checked twice against `result.json` and the post-hoc outputs.
- **The outer pass confirms, it does not test.** Each prediction is the family's score inside the other 21 splits, which
  differs from its outer score only in that one other family is absent. Agreement within 1 TP says the bookkeeping is
  right.
- **The design was iterated on pooled inner numbers of all 22 families**, over roughly 100 pipeline variants. The nested
  procedure protects only the picks (which configuration, which gate). Expect worse numbers on unseen families.
- **Low false positives come from abstaining.** At `strict` 6 of 22 families get a rule. They hold 151 positives in 114
  groups, of which 117 lie in folds where a rule is emitted: the 56 TP are 56 of 117 (0.479) where a rule exists and 56
  of 151 (0.371) of all positives of those six families.
- **The registered prior reads held-out rows of other labels** (never a positive of the scored family, never a "!" row).
  The fold-clean series, registered before the outer pass, differs by at most 4 TP, 2 "!" FP and 1 other FP at a primary
  point of the conservative menu. It differs in one criterion-A count (one family at `loose` against none), which does not
  change the verdict: `RULE.md` section 7 asks for the criterion in both series, and 1 family is not 5.
- **The own-table weight (16) is one value of a band.** In development the weights 8, 32 and 64 gave predicted strict
  points of 50.2 / 4.2, 52.0 / 7.9 and 48.2 / 6.3 TP / "!" FP against 56.5 / 3.1 for the registered weight, which was
  fixed before that sweep: the registered point sits at the favourable edge of the band.
- **The independent review was cut short** by the session's usage limit: the three reviewers were stopped before their
  final reports, and their work files (audit, leak tests, the draft of `RULE.md` checked against the code) were used. The fixes that followed the audit were
  not audited again.
- **`run.py` does not print the single verdict line or the number of folds without a rule**; the verdict above follows
  `RULE.md` section 7 from the printed A / B lines and the fold-clean series, and the fold counts are in `result.json`.
- **The curve's choice of which groups come first** depends on the row order of the file (group numbering); for the
  pinned file it is deterministic.

## 11. What I would do next

1. **Run the frozen pipeline as a counted test only with abstention reported as coverage.** On families with fewer than
   10 training groups the `strict` point abstains and the `balanced` point produces "!" false positives; a counted run
   should report families with a rule, recall on them, and false positives, at both points.
2. **Get more independent groups per family before more modelling.** The points with at most 7 "!" FP here (`tight`, `strict`,
   `mid`) emit a rule only from 6 to 16 training groups on. Where new captures are impossible, the grouping rule itself is worth revisiting: 198 groups for 266
   positives is conservative, and the learner's support counts depend on it.
3. **Replace the hand-picked special cases by enumerated generic families**, so that they can sit in the primary menu: a
   small grammar of variable-length integer codes instead of one code, a small algebra of byte views instead of three,
   one rule for constant regions of any value instead of zero regions.
4. **A reliability signal that is not a count over groups.** All estimators tried stall at AUC 0.80-0.81. Candidates: field roles inferred across families from co-variation
   with length and position (identifier, counter, length, type), predicted variability per role.
5. **Near-miss rows as a design target.** Half of the "!" false positives at the balanced point are siblings of the
   family's own positives; a held-out "one constraint broken" generator fitted on other families could say which
   constraints a rule must check before it is emitted.

## 12. Post-hoc anatomy of the outer errors (added after the outer pass; nothing was selected with it)

Written and run after the outer numbers were known. `devscripts/outer_anatomy.py` rebuilds the outer-fold rules of the
registered run from the picked configurations in `result.json` and counts where the errors come from; in every setting
below its TP / "!" FP / other FP equal the registered ones. It changes no number of sections 1 to 5. Full output:
`posthoc_anatomy.txt`. Unless said otherwise: conservative menu, `balanced` point, all training groups, 110 rules,
n = 266 positives (198 groups).

**Hindsight ceilings are bounds, not results.** They ask what a perfect *choice* among the invariants already mined from
the training positives could reach, and they decide "valid" by looking at the very held-out positives that are scored.

### 12.1 Where the errors come from

A rule holds on average 32.0 invariants that the prior trusts (q <= tau) and 3.2 that the cover added to reject training
negatives; 121 mined invariants are left out.

| missed positives: 146 of 266 | |
|---|---|
| violate only invariants added by the cover | 86 |
| violate only trusted invariants | 34 |
| violate both | 26 |
| rejected by exactly one invariant | 51 (36 of them by a cover invariant) |

| false positives: 21 (20 "!", 1 other label) | a mined invariant left out of the rule rejects the row | no mined invariant rejects it |
|---|---|---|
| "!" row in a group of the family's own positives (10) | 8 | 2 |
| other "!" row (10) | 10 | 0 |
| row of another label (1) | 1 | 0 |

For 17 of those 19 rows, adding the most reliable rejecting invariant would have lost no held-out positive. The 19
invariants have q between 0.06 and 0.52 (median 0.20; 18 of the 19 at most 0.30); the cover invariants, which cost the
recall, have a mean predicted q of 0.207.

### 12.2 Hindsight ceilings

Cell: TP / "!" FP / other FP. "+ valid" adds every mined invariant that holds on all held-out positives which that rule
accepts; the last column keeps every mined invariant that holds on all held-out positives, and names the number of
families that then have recall >= 0.90 and no false positive.

| setting | registered rule | trusted invariants only | registered rule + valid | trusted + valid | every valid invariant (full recall); families |
|---|---|---|---|---|---|
| conservative `balanced`, all groups | 120 / 20 / 1 | 206 / 421 / 279 | 120 / 3 / 0 | 206 / 24 / 0 | 266 / 56 / 3; 11 of 22 |
| at most 5 training groups | 92 / 29 / 1 | 186 / 594 / 403 | 92 / 5 / 0 | 186 / 41 / 0 | 266 / 60 / 3; 11 of 22 |
| at most 3 | 80 / 31 / 3 | 204 / 1502 / 1049 | 80 / 7 / 0 | 204 / 56 / 0 | 266 / 81 / 4; 8 of 22 |
| at most 2 | 60 / 21 / 1 | 209 / 1931 / 1332 | 60 / 4 / 0 | 209 / 72 / 8 | 266 / 96 / 12; 6 of 22 |
| 1 | 32 / 17 / 4 | 253 / 6368 / 4484 | 32 / 2 / 0 | 253 / 260 / 63 | 266 / 477 / 239; 4 of 22 |
| conservative `loose`, all groups | 136 / 41 / 3 | 244 / 2138 / 1550 | 136 / 5 / 0 | 244 / 52 / 1 | 266 / 56 / 3; 11 of 22 |
| extended `balanced`, all groups | 122 / 22 / 1 | 185 / 235 / 154 | 122 / 4 / 0 | 185 / 11 / 0 | 266 / 27 / 3; 11 of 22 |

Of the 59 false positives of the full-recall ceiling (conservative, all groups), 34 belong to `0fb4af4a` and 7 to
`5804d612` (on the extended menu the first has 5).

### 12.3 Calibration of the prior on held-out groups

One observation per invariant of a rule and held-out group of the family: predicted mean q against the observed share of
violations.

| setting | trusted: predicted | trusted: observed | cover: predicted | cover: observed |
|---|---|---|---|---|
| all groups, all families | 0.021 | 0.023 (169 of 7,478) | 0.207 | 0.264 (185 of 701) |
| all groups, the 6 families with more than 8 groups | 0.021 | 0.016 (89 of 5,670) | 0.253 | 0.285 (117 of 410) |
| all groups, the 16 families with at most 8 groups | 0.023 | 0.044 (80 of 1,808) | 0.142 | 0.234 (68 of 291) |
| at most 5 training groups | 0.023 | 0.053 (278 of 5,269) | 0.191 | 0.262 (179 of 682) |
| at most 3 | 0.018 | 0.076 (294 of 3,862) | 0.145 | 0.265 (219 of 827) |
| at most 2 | 0.015 | 0.049 (91 of 1,843) | 0.180 | 0.336 (264 of 785) |
| 1 | 0.042 | 0.047 (11 of 236) | 0.300 | 0.306 (440 of 1,437) |
| ablation `balanced*` (no own table), families with more than 8 groups | 0.041 | 0.017 (106 of 6,131) | 0.225 | 0.246 (70 of 285) |
| ablation `balanced*`, families with at most 8 groups | 0.049 | 0.062 (126 of 2,016) | 0.178 | 0.245 (53 of 216) |

### 12.4 Reading

1. **For half of the development families, from about 5 groups on, the limit is the choice of invariants, not the
   hypothesis language.** For 11 of the 22 families the mined set contains, in hindsight, a rule with full recall and no
   false positive; for the other 11 it does not (at full recall they keep 59 false positives between them, 41 of them in
   two families), so there the language is still short. At the registered rule's own recall a perfect choice leaves 3
   false positives (120 / 3 / 0, the counts criterion B asks for). The learner reaches neither. The full-recall rule is a
   choice among all mined invariants, trusted ones included: in 9 of the 11 families the trusted part alone already
   rejects held-out positives, and with the trusted part kept the ceiling is 206 / 24 / 0 with 3 families at recall
   >= 0.90 and no false positive. With 1 group the information is not in the data (477 "!" FP even in hindsight), with 2
   or 3 groups only partly. All of this is computed with the held-out positives in view, on families the design was
   developed on: it bounds what a better selector could gain here and says nothing about an unseen family.
2. **The cover is where the recall goes.** 86 of 146 missed positives violate only invariants that were added to reject a
   training negative. The prior knows that these are risky (q about 0.2; they break on 26% of held-out groups). At the
   same time 17 of the 21 false positives would have been rejected, at no cost, by an invariant of similar risk that the
   rule left out (q 0.06 to 0.52, median 0.19, against a mean of 0.21 for the cover invariants). The learner cannot tell
   these two kinds of medium-reliability invariants apart; that is the largest part of the gap. The rest is in the
   trusted part: the other 60 missed positives violate a trusted invariant.
3. **With 2 to 8 groups the trusted part of a rule is over-trusted.** Trusted invariants break on 1.6% of held-out groups
   against 2.1% predicted in the 6 large families, on 4.4% against 2.3% in the 16 small ones, and on 5 to 8% against
   about 2% when a family is cut to 2 to 5 groups (with a single group the prediction is close again: 4.2% against 4.7%
   observed). The own-table prior sharpens the estimate for large families and
   over-trusts with few groups: with few groups a rule loses more positives to its trusted part than its threshold
   intends.
4. **Two variants that follow from (3) do not help** (inner folds only, predicted numbers through the registered
   two-stage pick, `posthoc_variants.txt`; at its neutral setting each reproduces the registered predictions exactly):
   - own table only from 4, 8 or 12 training groups: `balanced` 117.0 / 18.8, 107.8 / 20.4, 106.4 / 24.5 against the
     registered 120.1 / 19.5; `strict` 56.5 / 3.1, 58.9 / 4.0, 40.0 / 7.0 against 56.5 / 3.1;
   - threshold multiplied by 0.3, 0.5, 2 or 3 for tasks with fewer than 9 training groups: `balanced` 104.0 / 21.6,
     107.7 / 26.2, 119.2 / 23.8, 118.9 / 21.5; `strict` 41.0 / 4.0, 46.0 / 4.0, 53.7 / 7.5, 44.0 / 3.0. Single points
     move along the same frontier (at factor 3 `wide` improves to 108.0 / 12.9 from 99.5 / 16.1 while `strict` falls to
     44.0 / 3.0 from 56.5 / 3.1); there is no consistent gain.
   Over-trust with few groups is real, but the own table's ranking is worth more than its calibration costs. Neither
   variant was run on the outer folds; both would have been "selected-on".

For the next step this narrows item 4 and 5 of section 11: the first target is a signal that separates real from
accidental invariants above the trust threshold (18 of the 19 rejecting invariants have q between 0.06 and 0.30). In
hindsight it is worth up to 206 / 24 / 0 with the trusted part kept. For 11 of the 22 development families the mined
language is, in hindsight, rich enough for a rule without error, but only if the trusted invariants that break are
recognised as well; for the other 11 it is not.

## 13. Reproduction

    python3 run.py --traffic <path to traffic_dev.jsonl> --out result.json     # both menus, outer pass, curve, controls
    python3 report_md.py result.json                                           # the tables of TABLES.md
    python3 -m unittest discover -s tests                                      # 108 tests on invented data

Deterministic: the only random generator is the label permutation of the control (seed 20261218). About 5.5 minutes on 4
cores. `SHA256SUMS` lists every file of this folder; check with `sha256sum -c SHA256SUMS`. A fresh clone of the pushed
branch at commit `4d33bdb` passed the checksums and the tests and reproduced the registered `--inner-only` JSON byte for byte.

Post-hoc diagnostics (written after the outer pass; not part of the registered pipeline):

    python3 devscripts/outer_anatomy.py --traffic <path> --result result.json [--menu M] [--point P] [--groups g]
    python3 devscripts/posthoc_variants.py --traffic <path> --own-min 2 4 8 12 --tau-scale 9 1 0.3 0.5 2 3
    python3 devscripts/cp_bars.py result.json            # counted-form bars: 12 points, both menus, both series
    python3 devscripts/family_bootstrap.py result.json   # family-resampling intervals (2.1), split by family size (4)
