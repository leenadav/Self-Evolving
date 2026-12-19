# fable_dev — progress log (DEV numbers, NOT COUNTED)

All numbers of checkpoints 1 to 6 are INNER numbers: a family is scored by grouped 5-fold CV on the project's NEAR+stem units inside a universe
from which another target family (and every row sharing a unit with it) has been removed, and any cross-family prior is fitted
without the scored family. Families appear only as opaque tokens (first 8 hex of sha256(label)). No outer evaluation had been
run when those entries were written. The single outer pass (19 Dec 2026, after `RULE.md` was committed) is reported in checkpoint 7
and in the entries after it, and in `RESULT.md`.

## Checkpoint 1 — 2026-12-18 18:05 UTC

Built
- `fdata.py` data access; reproduces the COVERAGE-1 units and folds (266 positives / 198 units over the 22 targets).
- `core.py` atom / rule model with cached row bitmasks; `mine.py` baseline invariant miner (bytes from start/end, bit masks,
  length bounds, length fields incl. "frame may be followed by more bytes", transport) with unit-level support statistics.
- `harness.py` grouped-CV harness with reduced universes; `devtools.py` reliability / usefulness tables for atom miners.
- `learn.py` first learner: cross-family reliability prior (count tables with back-off, fitted on other families by
  simulated few-unit splits) -> conjunction of invariants with estimated violation rate <= tau; tau picked per task by
  internal grouped CV on the training rows; abstention when the best candidate still shows internal false positives.

Tried (pooled over the 22 targets; n = 266 positives in 198 units; '!' denominators 9,803, other-family 7,122 in the inner universes)
| method | TP | '!' FP | other FP |
|---|---|---|---|
| memorise-exact | 0 | 0 | 0 |
| conjunction, values seen in >= 2 units only | 180 | 406 | 253 |
| same + frame-prefix length fields | 180 | 363 | 252 |
| conjunction, every mined invariant | 9 | 3 | 0 |
| prior-thresholded conjunction, tau 0.2 | 148 | 386 | 211 |
| tau 0.2 + invariants needed to reject training negatives | 97 | 27 | 0 |
| tau 0.5 + same | 33 | 4 | 0 |
| internal-CV tau + abstention (lam 8) | 15 | 7 | 1 |

Reading: with fixed-offset byte / length atoms alone no operating point is near the target (>= 120 TP at <= 5 '!' FP); the
internal CV correctly reports that it cannot reach zero false positives and abstains almost everywhere. The surviving '!'
rows are structural near-misses (nested record lengths, per-message-type constraints, text grammar), so the hypothesis
language is the bottleneck, not the selection step.

Next
- Three plug-in miners in progress: nested tag-length-value structure induction, keyed (conditional) and relational
  invariants, text / delimiter / bracket structure with generic byte transforms. Each is reviewed for rule compliance.
- Then: integrate into the prior + internal-CV selection, nested leave-one-family-out runner, controls, data-efficiency curve.

## Checkpoint 2 — 2026-12-18 18:40 UTC

Built
- Three plug-in miners, each written and then independently reviewed for rule compliance (no protocol constants, no label
  strings, synthetic tests only): `m_tlv.py` nested tag-length-value structure induction; `m_rel.py` keyed (conditional)
  invariants and field relations; `m_text.py` text / delimiter / bracket structure under generic byte views. 64 unit tests.
- `learn.py`: a Good-Turing style reliability prior (violation rate (n1 + a) / (u + b), a and b fitted per atom class on
  other families) next to the count-table prior; learner 2 = cross-validated, cost-sensitive selection of invariant slots.
- `nested.py`: nested leave-one-family-out protocol (inner scores, configuration pick, outer pass, data-efficiency curve).

Inner numbers (22 targets, 266 positives / 198 units)
| method | TP | '!' FP | other FP |
|---|---|---|---|
| language bound, baseline atoms: every invariant no held-out positive violates (uses held-out positives, diagnostic only) | 266 | 130 | 35 |
| same bound with the three plug-in miners | 266 | 37 | 3 |
| prior-thresholded conjunction, Good-Turing prior, tau 0.10, all miners | 200 | 183 | 107 |
| tau 0.15 + invariants needed to reject training negatives | 119 | 25 | 1 |
| tau 0.20 + same | 101 | 18 | 0 |
| tau 0.30 + same | 58 | 7 | 0 |
| hindsight bound: best tau per family at 0 FP / at <= 1 FP per family | 85 / 119 | 0 / <= 22 | |
| learner 2 without abstention (best of a small sweep) | 126 | 58 | 7 |

Reading
- With the plug-in atoms the hypothesis language is now nearly sufficient: with perfect knowledge of which invariants are
  real, 9-11 of the 22 families would be at full recall with zero false positives. The gap is now the RELIABILITY RANKING:
  a single threshold on the cross-family reliability estimate cannot reach the target even when chosen per family with
  hindsight (85 TP at zero FP).
- Diagnosed over-trusted classes: value sets with a single-unit value at high support, maximum length, value atoms on bytes
  that belong to a detected length field. Under-trusted: keyed zero regions and keyed exact lengths with strong support.

Next
- Sharper reliability model: per-class decay with support, structural exclusions (bytes of a detected length field), evidence
  features for keyed atoms, evidence from minimal pairs inside a unit (label-preserving and label-changing siblings).
- Then abstention calibration on inner folds, the nested runner (`run.py`), controls and the data-efficiency curve.

## Checkpoint 3 - 18:58 UTC Fri 18 Dec (inner numbers only; n = 266 positives / 198 units, pooled over the 22 targets)

Tried since checkpoint 2:

- **Isotonic support prior** (`PriorIso`): hindsight best threshold per family gives 71 TP at 0 FP / 113 TP at <= 1 FP per
  family (Good-Turing prior: 85 / 119). Not better overall.
- **Hindsight bound for the whole threshold path** (best threshold and cover switch per family, perfect abstention, pooled
  budget '!' FP <= 5 and other FP <= 1): **115 TP**. One global setting with perfect family abstention: 83 TP. So no
  selection along the reliability-ordered path can reach 120 TP at <= 5 '!' FP; the atom ordering itself has to improve.
- **Cover oracle** (diagnostic, uses held-out positives): reliable core plus every TRUE invariant that rejects a surviving
  training negative leaves 45-57 held-out FP at full recall (core alone: 421-4096). Covering training negatives works when
  the chosen invariants are real; the open problem is telling real from accidental invariants.
- **Evidence-aggregating rule** (`score.py`, learner 3: hard atoms AND a penalty budget over the less reliable invariants).
  Failed: held-out positives break as many mid-reliability invariants as near-miss negatives do (summed penalties of valid
  messages 0-130 nats, of negatives passing the hard atoms 0-50). Fixed budget: 28-52 TP at 5-12 '!' FP; budget calibrated on
  internal hold-outs: 194 TP / 715 '!' FP without the negative cover, 149 / 46 / 3 with it.
- **Family-calibrated prior** (`cal.py`: observed/expected violations on the family's own internal hold-outs rescale the
  cross-family prior, per atom kind). Smoke test, threshold 0.05 with cover: 133 TP / 31 '!' FP / 1 other, against
  132 / 42 / 5 uncalibrated. Small gain; full sweep running.

Running on CPU: nested inner scores (every outer family removed in turn, never scored) for the threshold path with and
without family calibration under the three priors; these fix what the nested selection would pick and give predicted numbers.

Next: better evidence for real-vs-accidental invariants (near-miss siblings as evidence that a field is checked, per-kind
family effects), then `run.py`, RULE.md, the single outer pass, RESULT.md.

### Addendum 19:02 UTC (still inner numbers only)

- **Near-miss siblings as evidence** (does an invariant that rejects a training message's own '!' siblings hold up better?):
  refuted for value atoms. Byte-set atoms supported by >= 4 units break on 32% of held-out units when they reject no
  sibling, 47-54% when they reject one or more: mutated fields are also the fields whose valid values vary. It does hold
  for structural atoms (length fields: 0.8% vs 3.5%; nested-record atoms: 6.5% vs 11%).
- **What the surviving false positives are** (threshold 0.15-0.30 with cover): more than half sit in units with no labelled
  row. Read by hand they are near-misses of the family kept under other case ids: syntax errors in a text encoding, records
  cut at a record boundary with consistent outer length, one changed value byte past offset 32, an extra nested element.
- **Nested pick emulated from inner scores** (every outer family removed in turn; the outer family is never scored; the
  prediction for a family is its inner score in the other 21 splits under the picked setting). One global threshold:
  inner budget '!' <= 4: predicted about 31-42 TP at 6-10 '!' FP; budget <= 9: about 57-76 TP at 11-17; budget <= 19:
  about 87-100 TP at 17-24 '!' FP and 0-3 other. Family calibration brings no consistent gain here.
  For reference ASTRA-Q1 is 60 TP at 23 '!' FP and 1 other.
- Reading: per-family hindsight choice reaches 115 TP at <= 5 '!' FP while one global setting reaches about 35, so the next
  step is a per-family selector / abstention rule learned across the inner families (meta-learning on fold-level features).

## Checkpoint 4 - 23:00 UTC Fri 18 Dec (inner numbers only; no outer pass has been run)

All numbers are pooled over the 22 targets (n = 266 positives / 198 units). "Predicted" means: the setting is picked for a
family without any of its rows, and the family is then scored as an INNER family of the other 21 leave-one-family-out splits.

Tried since checkpoint 3:

- **Per-family frontier along the reliability threshold** (hindsight, diagnostic): summed TP at 0 FP is 70-78; at <= 1 FP per
  family 105-107; at <= 2: 135-140. No family reaches recall >= 0.90 at 0 FP even with its best threshold in hindsight.
  The three families with nested records lose most positives to nested-record atoms that the prior trusts too much.
- **Diversity of the training positives as a reliability key** (share of prefix offsets on which they disagree) and a
  **hierarchical Good-Turing prior** (all -> kind -> class -> class x diversity, or class x "rejects a near-miss sibling", with
  pseudo-family shrinkage 0-4): as a statistic it is strong (byte atoms at offsets 4-7 break on 3% of held-out units when
  diversity is low, 31-46% otherwise), but no variant improves the predicted numbers (strict 27-40 TP against 53).
- **Per-family selectors** (576 to 32,400 rules over internal hold-out signals of the family): results change sign between
  priors and miner tiers (48 TP at 5.9 FP in one setting, 37 at 4.5 in the next). Dropped in favour of one global setting.
- **Class-level cost/benefit selection** (new): between two thresholds, admit only the atom classes that reject surviving
  negatives of the other families cheaply (greedy by false positives removed per positive lost). In hindsight this reaches
  104 TP at 5 FP and 121 TP at 8 FP. Under nested selection it collapses: fitted on the 21 inner families 75 TP at 4 FP, on the
  left-out family 63 TP at 48 FP (with the negative cover: 65 TP at 14 FP). Which class rejects a family's near-misses does
  not transfer between families at this granularity; at the coarser "kind" level it transfers but gives 29 TP at 8 FP.
- **Cover variants**: adding the most reliable rejecting invariant first (instead of most rejections per unit of risk) is worth
  about +10 TP at the balanced point; a redundant cover (every invariant that rejects a surviving training negative) and risk
  caps on the cover bring nothing. Dropping single atom kinds moves the predicted numbers by a few TP in both directions.
- **Pipeline** (`nested.py`, `run.py`): configuration = (prior + miner set, cover, threshold); for each outer family every
  configuration is scored on the 21 inner families and one is picked per budget; `run.py --inner-only` prints the picks and
  the predicted numbers and never touches the outer family. `run.py` refuses the outer pass while RULE.md does not exist.

Predicted numbers of the current pipeline (two priors x all miner tiers, cover on/off, 17 thresholds):

| operating point (inner budget) | predicted TP | '!' FP | other FP |
|---|---|---|---|
| strict ('!' FP <= 4, other <= 1) | 53-54 | 6.5-8.5 | 0.6 |
| mid ('!' FP <= 9, other <= 1) | 71 | 10.6 | 0.0 |
| balanced ('!' FP <= 21, other <= 1) | 95-105 | 22-23 | 0.4-0.8 |
| reference: ASTRA-Q1 (as published) | 60 | 23 | 1 |
| reference: COVERAGE-1 stack C (as published) | 171 | 163 | 46 |

Reading: against ASTRA-Q1 the balanced point predicts about 1.6-1.75x the recall at the same '!' false positives, and the
strict point about the same recall at a quarter to a third of the false positives. Neither breakthrough criterion is in
reach: criterion B needs 120 TP at <= 5 '!' FP (predicted: about 53 at 6.5), criterion A needs five families at recall
>= 0.90 with zero FP (hindsight best: none).

Caveat on these predictions: each family is scored here as an inner family of the other splits, which is nearly the outer
condition. Design decisions were taken looking at such pooled inner numbers, so the final outer pass confirms the numbers
rather than testing them independently; RESULT.md will say so.

Next: freeze the grid, tests for the protocol code, an independent review of nesting/leak/knowledge rules, RULE.md, the
single outer pass, RESULT.md and the draft PR. Exploration continues in parallel while budget remains.

## Checkpoint 5 - 00:20 UTC Sat 19 Dec

All numbers are inner / predicted numbers (no outer pass has been run). n = 266 positives in 198 groups, 22 target families.

Done since checkpoint 4:

- **Protocol tests on invented data** (`tests/test_protocol.py`, 16 tests): grouping, a group never spans train and test,
  removed rows reach no task, the prior never reads an excluded family, pick rule and tie-breaks, the outer family is
  invisible to its own pick (its payloads are replaced: same pick), determinism, a positive control (the pipeline learns the
  invented families without false positives), shuffled labels collapse, `run.py` refuses the outer pass without RULE.md.
- **Two registered menus of miners.** The knowledge-leak audit singled out three generic but debatable choices: a length code
  whose top bit announces a longer form, transformed text views (running XOR / XOR with a constant / byte differences) and
  transport-keyed starts and keys. The CONSERVATIVE menu (`plain.py`) drops all three and is the primary result; the EXTENDED
  menu keeps them and is a secondary analysis. Their predicted numbers are practically the same.
- **Second exploration round, four independent lines** (each with its own inner-only evaluation):
  - weaker and pooled atoms (weak length bounds, value ranges, pooled risk of keyed atoms): no gain; value ranges harmful.
    Diagnosis: the prior is calibrated in aggregate; recall is lost because a rule is a conjunction of about 50 invariants
    with mean violation rate about 0.035, and the invariants chosen by the cover are over-trusted by selection (predicted
    0.18, observed 0.33).
  - more atom language for the surviving false positives (far byte windows, keyed lengths): no gain; far windows harmful
    (70 TP at 35 '!' FP and 9 other FP at the balanced point). Perfect atoms for every remaining gap would be worth at most
    about +22 TP / -7 FP there: the language is not the limit, the trust ranking is.
  - **own-table prior** (`xc_prior.py`): the task's own training groups are split into few-group subsets exactly as another
    family's are, and that table enters the Good-Turing pool with weight 16. Balanced point: 109.4 / 25.6 / 0.3 ->
    120.1 / 19.5 / 0.9 (conservative), 105.1 / 22.9 / 0.8 -> 122.7 / 21.4 / 0.9 (extended); weights 8 to 64 give the same
    picture. No gain below budgets of about 15 '!' FP, and at the strict point of the conservative menu the pick becomes
    unstable (58 TP at 23 '!' FP: one family gets 15 '!' FP when it is the left-out one). Adopted for the balanced point
    only (`nested.LATE_POINTS`). Similarity-weighted pools, a jackknife count and a count-table variant: no gain. Every
    estimator of the violation rate tested so far ranks at AUC 0.80-0.81 against held-out violations.
  - **recurrence-gated cover** (`xd_cover.py`): a risky invariant may be taken by the cover only if it removes several
    surviving negative groups. About +7 TP at the mid point on both menus (78 / 12 against 71 / 11), nothing at the other
    points, and the grid grows from 102 to 238 configurations. Not adopted; kept with its tests for the record.

Predicted numbers of the pipeline as it stands (`python3 run.py --traffic <path> --inner-only`, 82 s on 4 cores):

| operating point (inner budget) | conservative menu TP / '!' FP / other FP | extended menu |
|---|---|---|
| tight ('!' FP <= 2, other <= 1) | 24.1 / 4.9 / 0.0 | 24.0 / 4.0 / 0.0 |
| strict ('!' FP <= 4, other <= 1) | 51.7 / 10.1 / 0.0 | 54.0 / 8.5 / 0.6 |
| mid ('!' FP <= 9, other <= 1) | 70.6 / 11.3 / 0.8 | 71.4 / 10.6 / 0.0 |
| balanced ('!' FP <= 21, other <= 1) | 120.1 / 19.5 / 0.9 | 122.7 / 21.4 / 0.9 |
| reference: ASTRA-Q1 (as published) | 60 / 23 / 1 | |
| reference: COVERAGE-1 stack C (as published) | 171 / 163 / 46 | |

Reading: at ASTRA-Q1's false-positive level the balanced point predicts twice its recall; at about ASTRA-Q1's recall the
strict point predicts less than half of its '!' false positives. The breakthrough criteria stay out of reach: criterion B
needs 120 TP at <= 5 '!' FP (predicted at that level: 24), criterion A needs five families at recall >= 0.90 with zero FP
(predicted: none; the best family is at 0.88 with zero FP).

Next: an independent review of nesting, leak and knowledge rules over the frozen code; one more exploration round in
parallel; then RULE.md, the single outer pass, RESULT.md and the draft PR.

## Checkpoint 5b - 00:40 UTC Sat 19 Dec

Inner / predicted numbers only (no outer pass has been run). n = 266 positives in 198 groups, 22 target families.

- **Calibrated abstention by number of training groups** (new): a rule is emitted only when the task has at least `gate`
  training groups. Tried three ways of picking it on the inner families:
  - gate, threshold, cover and prior all picked freely per budget (1,224 configurations): unstable. Inner numbers improve
    (tight point 38 TP at 2 '!' FP against 23), predicted numbers do not (one split: 59 TP at 104 '!' FP and 65 other FP;
    others 33-65 TP at 9-14 '!' FP). With the gate the pick is fitted on the few large families and does not transfer.
  - gate and threshold picked on top of the balanced point's prior and cover: also unstable (strict 42 / 4 predicted against
    57 / 4 inner).
  - **two-stage pick** (adopted, `nested.run`): stage 1 picks one base configuration at the balanced point exactly as
    before; stage 2 picks, for every tighter point, ONLY the gate (10 values, 0 to 16 groups) on top of that base
    configuration. Inner and predicted numbers agree, and the picks agree across the 22 splits (19-21 of 22 identical).
- The earlier one-stage picks without abstention stay in the output as reference points (marked `*`).
- Alternatives to the group count as the abstention signal, each as the only number picked in stage 2 (offline, on per-fold
  features of the base configuration): false positives or recall of an internal grouped cross-validation inside the
  training side, the number of invariants the cover had to add, the risk of the riskiest of them, the summed risk of the
  rule, the number of training groups with a near-miss sibling, and four two-number combinations. None is consistently
  better than the group count; only "risk of the riskiest cover invariant" ties it (68 TP at 4 '!' FP at budget 6 on the
  conservative menu against 66 at 5; 68 at 7 against 66 at 7 on the extended menu). The two-number gates are less stable.
- Picking the base configuration at budgets from 18 to 25 '!' FP instead of 21 moves the gated points along the same
  frontier; without the own-table engine the gated frontier is clearly worse (strict about 42 TP at 8 '!' FP).

Predicted numbers (`python3 run.py --traffic <path> --inner-only`, 82 s on 4 cores), TP / '!' FP / other FP:

| operating point (inner budget) | conservative menu | extended menu | usual gate |
|---|---|---|---|
| tight ('!' FP <= 2) | 41.5 / 2.0 / 0.0 | 45.5 / 4.0 / 0.0 | 12-16 groups |
| strict ('!' FP <= 4) | 56.5 / 3.1 / 0.0 | 54.4 / 5.0 / 0.0 | 10-12 |
| mid ('!' FP <= 9) | 71.5 / 7.1 / 0.0 | 71.4 / 7.0 / 0.0 | 8 |
| wide ('!' FP <= 15) | 99.5 / 16.1 / 0.0 | 109.6 / 14.1 / 0.0 | 3-5 |
| balanced ('!' FP <= 21), base, no gate | 120.1 / 19.5 / 0.9 | 122.7 / 21.4 / 0.9 | none |
| tight* (one stage, no abstention) | 24.1 / 4.9 / 0.0 | 24.0 / 4.0 / 0.0 | |
| strict* | 51.7 / 10.1 / 0.0 | 54.0 / 8.5 / 0.6 | |
| mid* | 70.6 / 11.3 / 0.8 | 71.4 / 10.6 / 0.0 | |
| wide* | 78.3 / 17.5 / 0.9 | 81.5 / 13.6 / 0.8 | |
| reference: ASTRA-Q1 (as published) | 60 / 23 / 1 | | |

Added after the table: a sixth point `loose` (inner budget 40 '!' FP, picked in one stage over the whole grid, no gate):
135.5 / 40.0 / 2.8 (conservative), 151.0 / 39.3 / 1.0 (extended). The starred series is now a complete ablation (one-stage
pick, the menu's engines without the own-table engine, no abstention) at all six budgets: balanced* 109.4 / 25.6 / 0.3 and
105.1 / 22.9 / 0.8, loose* 123.4 / 41.5 / 1.0 and 132.2 / 40.6 / 2.7. For comparison COVERAGE-1 stack C (as published):
171 / 163 / 46.

Reading: the low-false-positive end of the frontier is reached by NOT emitting rules for families with few groups, not by
better rules for them. At about ASTRA-Q1's recall the strict point predicts 3 '!' false positives instead of 23, but every
family with fewer than about 10 training groups gets no rule there, so the data-efficiency curve of the gated points is
zero at 1, 2, 3 and 5 groups by construction. Criterion B (120 TP at <= 5 '!' FP) is still far (predicted at that level:
about 57-65 TP); criterion A unchanged (no family).

Next: independent review of nesting / leak / knowledge rules over this code, one more exploration round in parallel, then
RULE.md, the single outer pass, RESULT.md and the draft PR.

## Checkpoint 5c - 01:10 UTC Sat 19 Dec

Inner-only checks of the pipeline as committed (no outer pass has been run):

- **Determinism**: `run.py --inner-only` gives byte-identical JSON with PYTHONHASHSEED=1 / 2 processes and
  PYTHONHASHSEED=987654 / 3 processes.
- **Permuted-label control, inner version** (the whole pick procedure on row-permuted labels, three seeds, both menus):
  predicted TP 0.0, 0.9 and 0.1 of 266 at every operating point (with 2-9 '!' FP and 0-5 other FP). It collapses.
- **Sensitivity to the weight of the own table** (registered value 16), predicted TP / '!' FP, conservative | extended menu:

  | weight | strict | mid | balanced | strict | mid | balanced |
  |---|---|---|---|---|---|---|
  | 4 | 59.3 / 9.2 | 81.3 / 15.2 | 111.1 / 27.7 | 45.0 / 7.0 | 56.0 / 9.2 | 106.2 / 23.1 |
  | 8 | 50.2 / 4.2 | 85.2 / 8.4 | 111.4 / 19.4 | 59.9 / 6.0 | 83.9 / 9.1 | 118.9 / 22.0 |
  | 16 | 56.5 / 3.1 | 71.5 / 7.1 | 120.1 / 19.5 | 54.4 / 5.0 | 71.4 / 7.0 | 122.7 / 21.4 |
  | 32 | 52.0 / 7.9 | 79.7 / 12.9 | 116.9 / 24.0 | 50.8 / 5.8 | 88.7 / 10.8 | 122.1 / 20.1 |
  | 64 | 48.2 / 6.3 | 72.0 / 11.2 | 119.8 / 24.6 | 51.5 / 6.0 | 72.5 / 8.3 | 118.5 / 21.5 |

  Weights from 8 to 64 lie on the same frontier; weight 4 loses most of the gain. The registered weight was fixed before
  this sweep and is kept. Its strict point on the conservative menu (56.5 / 3.1) is at the favourable edge of the band its
  neighbours span (48-60 TP at 4-8 '!' FP): that band, not the single number, is what the outer pass should be read against.
- `report_md.py`: markdown tables from the JSON of `run.py --out` (tested on invented data).

Prepared for the next session window: an independent review (nesting and leaks; knowledge rule and hygiene; RULE.md checked
against the code) and two exploration lines (recall anatomy and false-positive anatomy of the families with many groups).

## Checkpoint 6 - 03:35 UTC Sat 19 Dec

Still inner-only; no outer pass has been run. The code is unchanged since checkpoint 5c.

- **Spread of the predicted numbers.** A predicted number is a sum over 22 families, each scored under the configuration
  picked without it. Per family the 21 splits that hold it as an inner family give 21 draws; the standard deviation of the
  pooled sum over one draw per family (conservative menu): gated points (tight, strict, mid, wide) TP sd 0.6, '!' FP sd
  0.2-0.5 (strict '!' FP between 3 and 6 over the extreme draws); balanced TP 120.1 sd 1.4 (116-123), '!' FP 19.5 sd 1.2
  (18-26); loose TP sd 2.1 (127-139), '!' FP sd 1.5 (35-48). Extended menu: balanced TP 122.7 sd 0.9 (120-127), '!' FP
  21.4 sd 1.1 (20-25). This is the spread from the pick alone; it does not include the sampling noise of 266 positives.
  The outer universes also hold about 1/22 more negatives than the inner ones, so slightly more false positives than
  predicted are expected.
- **Predicted data-efficiency curve** (the rule learnt from the first 1, 2, 3, 5 training groups of each fold, scored as an
  inner family; TP / '!' FP / other FP of 266, conservative menu):

  | point | 1 group | 2 groups | 3 groups | 5 groups | all groups |
  |---|---|---|---|---|---|
  | balanced | 32.1 / 17.0 / 3.8 | 59.5 / 20.8 / 1.0 | 79.5 / 30.7 / 3.0 | 91.9 / 28.4 / 0.9 | 120.1 / 19.5 / 0.9 |
  | loose | 32.1 / 17.0 / 3.8 | 59.5 / 20.9 / 1.0 | 83.5 / 33.6 / 3.0 | 103.1 / 40.6 / 2.9 | 135.5 / 40.0 / 2.8 |
  | wide (gate 3-5) | 0 | 0 | 19.0 / 15.0 / 0.0 | 71.2 / 25.0 / 0.0 | 99.5 / 16.1 / 0.0 |
  | tight, strict, mid (gate >= 8) | 0 | 0 | 0 | 0 | 41.5-71.5 / 2.0-7.1 / 0.0 |
  | balanced* (ablation) | 35.0 / 21.4 / 3.8 | 54.1 / 22.6 / 2.0 | 71.0 / 34.2 / 2.0 | 89.3 / 28.9 / 0.5 | 109.4 / 25.6 / 0.3 |

  With one group the learner already finds about a quarter of the held-out positives of the balanced point, but with as
  many '!' false positives as with all groups; the false positives do not fall as groups are added until the family has
  more than five. The abstaining points say nothing at these sizes by construction.
- Running now: the independent review (nesting and leaks, knowledge rule and hygiene, RULE.md checked against the code)
  and two exploration lines. Their findings decide what is fixed before the freeze.

Next: fixes from the review, freeze, RULE.md committed, then the single outer pass, RESULT.md, SHA256SUMS and the draft PR.

## Checkpoint 7 (final) - 08:55 UTC Sat 19 Dec

- **Independent review** (three reviewers: nesting and leaks, knowledge rule and hygiene, RULE.md against the code). It was
  cut short by the session's usage limit, and the two exploration lines were stopped without a result; the reviewers' work
  files were used. Findings and what was done before the freeze:
  - the prior chose its families by the "!" prefix of label strings inside learner code: now the row flag set by the data
    layer (identical numbers), with a static test;
  - a task carried label class, "!" mask and group ids of all rows: read guards now hand them out for training rows only,
    and a miner sees only the positives it mines;
  - the registered prior reads held-out rows of other labels (by design): a **fold-clean sensitivity series** was added to
    the outer pass and registered (prior fitted on the training folds only);
  - `run.py` now refuses an outer pass on the registered file unless asked for explicitly; a docstring that overstated
    "nothing is chosen by a person" was corrected.
  The `--inner-only` JSON stayed byte-identical through all of this (three hash seeds, 3 and 4 processes). 108 tests pass.
- **Freeze** at `010742b`; **RULE.md** committed and pushed at `e610b42` (method, constants, pick procedure, predicted
  numbers, decision rule) before any outer number existed.
- **The outer pass was run once**, 08:35:45 to 08:41:17 UTC (332 s, 4 processes). Nothing was changed afterwards.

  | conservative menu (primary) | TP / 266 (198 groups) | "!" FP / 9,922 | other FP / 7,390 | families with a rule | fold-clean series |
  |---|---|---|---|---|---|
  | tight | 41 | 2 | 0 | 5 | 41 / 2 / 0 |
  | strict | 56 | 3 | 0 | 6 | 56 / 3 / 0 |
  | mid | 71 | 7 | 0 | 8 | 71 / 5 / 0 |
  | wide | 99 | 16 | 0 | 17 | 99 / 14 / 0 |
  | balanced | 120 | 20 | 1 | 22 | 119 / 22 / 1 |
  | loose | 136 | 41 | 3 | 22 | 132 / 42 / 2 |
  | ASTRA-Q1 (as published) | 60 | 23 | 1 | | |
  | COVERAGE-1 stack C (as published) | 171 | 163 | 46 | | |

  Extended menu (secondary): 45 / 4 / 0, 54 / 5 / 0, 71 / 7 / 0, 109 / 14 / 0, 122 / 22 / 1, 151 / 40 / 1. Controls:
  memorise-exact 0 TP; shuffled labels 0 TP at every point (2 "!" FP, 4 other FP). Families at recall >= 0.90 with no
  false positive: 0 at every primary point (best: 32 / 37 with none). The outer numbers equal the predictions of RULE.md
  to within 1 TP and 1 "!" FP at the primary points.
- **Data-efficiency curve** (balanced point, 1 / 2 / 3 / 5 / all training groups): 32 / 17 / 4, 60 / 21 / 1, 80 / 31 / 3,
  92 / 29 / 1, 120 / 20 / 1 (TP / "!" FP / other FP). The gated points abstain at these sizes.
- **Verdict: the breakthrough threshold was not met** (criterion A: 0 families; criterion B: 120 TP come with 20 "!" FP, and
  at 5 or fewer "!" FP the best point has 56 TP). Twice ASTRA-Q1's recall at its false-positive level; its recall at 3 "!"
  FP only by abstaining on 16 of 22 families; data efficiency not solved. These are development numbers on families that
  were already studied, not counted numbers.

Written up in `RESULT.md`; `result.json`, `result_report.txt` and `TABLES.md` are the output of the run.

## Post-hoc - 09:25 UTC Sat 19 Dec (after the outer pass; nothing selected)

- A fresh clone of the pushed branch passes `sha256sum -c SHA256SUMS` and the 108 tests and reproduces the registered
  `--inner-only` JSON byte for byte (a fourth hash seed).
- **Anatomy of the outer errors** (`devscripts/outer_anatomy.py`, output in `posthoc_anatomy.txt`; its totals equal the
  registered ones in all nine settings). Balanced point, conservative menu: of 146 missed positives 86 violate only
  invariants added by the cover, 34 only trusted ones, 26 both; 19 of 21 false positives are rejected by a mined invariant
  that the rule left out, 17 of them at no cost in held-out positives. Hindsight ceilings (bounds, they look at the
  held-out positives): the registered rule plus every valid left-out invariant 120 / 3 / 0; every valid mined invariant
  266 / 56 / 3 with 11 of 22 families at full recall and no false positive; with at most 5 / 3 / 2 / 1 training groups
  266 TP at 60 / 81 / 96 / 477 "!" FP. Calibration: trusted invariants break on 1.6% of held-out groups against 2.1%
  predicted in the 6 families with more than 8 groups, on 4.4% against 2.3% in the other 16, and on 5 to 8% against about
  2% when a family is cut to 2 to 5 groups.
- **Two variants that follow from the calibration finding, inner folds only** (`devscripts/posthoc_variants.py`,
  `posthoc_variants.txt`): own table only from 4 / 8 / 12 training groups (balanced 117.0 / 18.8, 107.8 / 20.4,
  106.4 / 24.5 against 120.1 / 19.5 predicted) and a threshold scaled by 0.3 / 0.5 / 2 / 3 below 9 training groups
  (balanced 104.0 / 21.6, 107.7 / 26.2, 119.2 / 23.8, 118.9 / 21.5). No consistent gain; not run on the outer folds.
- Reading: from about 5 groups on the mined invariants would suffice; the learner cannot tell real from accidental
  invariants in the q range of 0.05 to 0.3. Written up as section 12 of `RESULT.md`. The verdict is unchanged.

## Independent check of RESULT.md - 10:00 UTC Sat 19 Dec (after the outer pass; nothing selected)

- One independent reader compared about 1,000 values of `RESULT.md` (sections 1 to 5 and 12) with `result.json` and the
  post-hoc outputs: no numeric mismatch; `RULE.md` 6.1 to 6.3 equal `result.json`; the verdict follows `RULE.md` section 7.
- It listed 19 statements that were broader than their evidence. Corrected in `RESULT.md`:
  - counted-form bars: "0 of 22 families pass" holds for the six primary points of the conservative menu in the registered
    series; one family passes in 4 of the 48 settings (conservative `loose*` registered, conservative `loose` fold-clean,
    extended `loose` in both series). `devscripts/cp_bars.py` now prints all of them.
  - criterion A: 0 families at all 12 registered points of the primary menu; 1 family at `loose` in the fold-clean series.
  - coverage: families with a rule in a fold that tests one of their positives 5 / 6 / 7 / 12 of 22 at tight / strict /
    mid / wide, and 93 / 117 / 144 / 205 of 266 positives in folds with a rule (as registered in `RULE.md` 6.3; recounted
    from the fold sizes and the picked gates).
  - hindsight ceilings scoped to 11 of the 22 development families; the other 11 keep 59 false positives at full recall.
  - missing denominators and the provenance of development statistics stated; cross-references and wording fixed.
- Added `devscripts/family_bootstrap.py` (reads `result.json` only): resampling the 22 families, 95% percentile intervals:
  strict recall 0.211 [0.028, 0.405] with 3 [0, 8] "!" FP; balanced 0.451 [0.280, 0.606] with 20 [10, 31]; loose 0.511
  [0.311, 0.692] with 41 [23, 63]. Without the family that contributes most: 0.105, 0.384, 0.432.
- No registered number changed and the outer pass was not repeated. The verdict is unchanged: threshold not met.
- The draft pull request was merged into `main` by the repository owner at commit `0e2b1fa` (10:00 UTC), shortly before
  this correction was pushed. The correction therefore sits on the branch restarted from `main`, as a follow-up.
- Also added to `RESULT.md` section 4 (post-hoc split of the registered numbers by the number of groups a family has): at
  the balanced point the 6 families with more than 8 groups give 78 / 151 with 5 "!" FP and no other FP; the 16 families
  with 3 to 8 groups give 42 / 115 with 15 "!" FP and 1 other FP.

## One more wording correction - 14:35 UTC Sat 19 Dec (after the outer pass; nothing selected)

- A summary of this work for the project's research mailbox was checked by two independent readers against `result.json`,
  `posthoc_anatomy.txt` and the output of the two post-hoc scripts: no number differed from its source; 15 remarks on scope
  and wording were applied to the summary.
- The same check showed one sentence of `RESULT.md` section 1 to be too broad, and it was narrowed: with 1 to 5 training
  groups the `tight`, `strict` and `mid` points abstain; `wide` abstains at 1 and 2 groups only and gives 19 / 15 / 0 at 3
  groups and 71 / 25 / 0 at 5 (TP / "!" FP / other FP, as in the table of section 4). The two sentences above in this
  file, "The abstaining points say nothing at these sizes" and "The gated points abstain at these sizes", have the same
  exception.
- 15:03 UTC: a third independent reader checked the revised summary (again no number differed from its source) and found
  that its conclusion, and with it four passages of `RESULT.md`, read the hindsight ceilings too broadly. Narrowed:
  - the rule without error that exists in hindsight for 11 of the 22 development families is a choice among all mined
    invariants, trusted ones included: in 9 of the 11 the trusted part alone already rejects held-out positives. With the
    trusted part kept the ceiling is 206 / 24 / 0 with 3 families at recall >= 0.90 and no false positive (sections 1 and
    12.4). The reading "from about 5 groups on the mined invariants would suffice" in the entry above has this limit too;
  - the 19 rejecting invariants have q between 0.06 and 0.52 (18 of them at most 0.30); for the cover invariants only the
    mean predicted q (0.207) is recorded, so "the same range" and "the q range of 0.05 to 0.3" were replaced (12.1, 12.4);
  - split by size (section 4): the lower pooled recall of the small families is mostly one family, which supplies 32 of
    the 78 TP of the six larger ones; without it they give 46 / 114 = 0.404 against 0.365 for the sixteen small families;
  - "expect lower numbers on unseen families" now reads "worse" (section 10).
- No registered number changed and the outer pass was not repeated. The verdict is unchanged: threshold not met.
