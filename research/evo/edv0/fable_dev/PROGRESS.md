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
