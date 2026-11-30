# Results: rule induction with borrowed relational primitives (M12)

Prereg: `PREREG_RULE_INDUCE3.md` (sha 4f0d5f86…), frozen with a copy in the project files before the run. Public demo
pool only. Output: `results/rule_induce3.json`, log `results/rule_induce3_log.txt`.

## Numbers (33 open tasks)

| Mode | Pass training | With a library atom | Covered (train and holdout) |
|---|---|---|---|
| full (primary) | 22 | 11 | **0** |
| norange | 13 | 9 | 0 |

Holdout errors of full, over its 22 training passes: 70 false positives and 77 false negatives.

## Predictions
- P1 (full covers at least 2): **MISSED**, 0.
- P2 (holdout at least 0.3): **MISSED**, 0.0.
- P3 (norange covers at least as many as full): **HELD**, trivially: both 0.
- P4 (at least half of full's training passes use a library atom): **HELD**, at the boundary: 11 of 22.

## What induction found (descriptive)
**These are borrowed-relation results, not autonomous discovery.** Every relational atom below is a library atom,
copied verbatim from another chain's engine. Induction only chose it, because it holds on the positives. The
data-only features of rule_induce2 found the bit-field form (`m[1] & 127 == 9`), not the length relation.

The induced rules rediscover real structure of the rules hidden in later stages. Those stages are readable in the
public pool, and the comparison below uses them for scoring only. Examples:
- jasper: `_u8(m, 1) & 127 == len(m) - 5` (a length field), `0 <= _u8(m, 3) >> 6 <= 2`, and the constants
  `m[0]`, `m[2]`, `m[6]` and `m[7]`. All of these are atoms of the leaked rule.
- eskar: `_u16le(m, 4) & 16383 == len(m)` and `m[6] & 252 == 96`. The second is equivalent to two leaked atoms.
- td73e9e529efc / te253fe94fe1b: `(_u16be(m, 4) & 4095) + 6 == len(m)`, a borrowed length-field primitive.

## Why it still fails: the training probes do not identify the rule (descriptive, three rule-leak tasks)
For each atom of the leaked rule, a near-miss is a negative that violates that atom and no other. Counts:

| Task | Atoms | Near-misses per atom, train | Near-misses per atom, holdout |
|---|---|---|---|
| jasper | 8 | 2 3 2 1 **0** 3 3 **0** | 4 1 3 0 0 3 7 **1** |
| eskar | 7 | 2 7 16 1 **0 0 0** | 3 5 14 0 0 **1** 0 |
| vale | 8 | 5 1 3 2 12 **0** 1 **0** | 6 1 1 0 15 0 2 **1** |

Every task has atoms with **no training near-miss**. No learner can tell from the training negatives that such an
atom is required. A minimal learner drops it. A holdout near-miss on that atom is then a false positive. A specific
learner keeps it, but also keeps the incidental constants of the positives, which gives false negatives. The bias
that would recover the rule is a prior over atom *types*: length fields, bit fields and ranges over named fields.
Training data cannot supply that prior. It has to come from the host or from other tasks.
See M12 §4c for the bound.
