# Results: the |C| >= 4 near-miss guard and its random-contrast placebo (M14 §6)

Prereg: `PREREG_HOST_REFIT_GUARD2.md`, frozen and pushed at 13:03:34Z before both runs. Exploratory; the guarded run
is post hoc (rule read off the same tasks). Demo only, no library. Outputs `results/host_refit_guard2*.json`.

| Arm | Accepted | Covered | Wrong refits (train pass, holdout fail) |
|---|---|---|---|
| Unguarded (`host_refit_ext.py`) | 7 | 6 | 1 |
| Near-miss guard, \|C\| >= 4 | 6 | **6** | **0** |
| Random-contrast placebo (same \|C\|, random other-label probes) | 0 | 0 | 0 |

## Predictions
- Guarded: 6 covered, 0 wrong: **HELD** (post hoc, as disclosed).
- Placebo = guarded on this demo: **MISSED**. The placebo rejects all 11 correct refits. On random other-label
  probes the correct atoms hold 2 to 7 times out of 4 to 14 (for example 7 of 14 for te253fe94fe1b).

## Reading
The miss is informative. **The correct refits are framing atoms**: a length relation or a length-field mask is
shared by every label of the protocol, so it holds on random other-label messages about half the time. It excludes
the label's *near-misses* (messages that pass the rest of the rule) completely. So the right contrast is the
near-miss set, not "other labels". A random contrast is not a lenient placebo but a wrong test: it measures how
specific an atom is to the label, while a refit only needs to restore the distinction that the rest of the rule
leaves to this atom. That is the conditional form of M14 §5: p₁ must be measured on the near-miss distribution.
Amendment E keeps this placebo as a control for the conditioning, and its demo behaviour (it rejects everything) is
disclosed there.
