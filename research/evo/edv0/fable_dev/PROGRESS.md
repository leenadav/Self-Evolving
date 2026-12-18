# fable_dev — progress log (DEV numbers, NOT COUNTED)

All numbers below are INNER numbers: a family is scored by grouped 5-fold CV on the project's NEAR+stem units inside a universe
from which another target family (and every row sharing a unit with it) has been removed, and any cross-family prior is fitted
without the scored family. Families appear only as opaque tokens (first 8 hex of sha256(label)). No outer evaluation has been
run.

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
