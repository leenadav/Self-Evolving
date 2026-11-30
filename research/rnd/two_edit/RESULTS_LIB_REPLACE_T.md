# Results: templated replacement, a borrowed relational form with offsets re-instantiated (M12)

Prereg: `PREREG_LIB_REPLACE_T.md`, frozen with a copy in the project files before the run. Exploratory, as the prereg
discloses. Public demo pool only. Three disjoint shards ran the frozen script; tasks are independent. Output:
`results/lib_replace_t.json` (merged), log `results/lib_replace_t_log.txt`.

## Numbers (the 25 tasks lib_replace left uncovered)

| Quantity | Value |
|---|---|
| Pass training | 8 |
| Covered (train and holdout) | **7** |
| Holdout pass rate | **0.875** (7 of 8) |
| Capped | 0 |
| Checks, total | 42,951 (median rank of a fix about 1,450) |

All 7 covers use the **same borrowed form**: the nibble relation `_u8(m, X) & 15 == _u8(m, Y) >> 4`, taken from
`_u8(m, 11) & 15 == _u8(m, 9) >> 4` (held by 2 other chains) and re-instantiated, e.g. (13, 11), (6, 5), (14, 13).
The failure (t2e855136c1cc) re-instantiates `_u8(m, 10) == _u8(m, 9)` into the tautology `_u8(m, 12) == _u8(m, 12)`.
In effect it deletes an atom. That passes training and fails the holdout.

## Predictions
- P1 (at least 1 of t0eb1025b8570, t14b2009886e4): **HELD**, both.
- P2 (at least 2 of 25): **HELD**, 7.
- P3 (holdout at least 0.6): **HELD**, 0.875.
- P4 (at most 20 capped): **HELD**, 0.

## Reading
1. **Demo coverage: 135 → 142 of 160**, every step preregistered. The last two steps are exploratory.
2. **This is a single-primitive effect.** One relational form, a nibble copied between two header fields, accounts for
   all 7 covers. The demo generator evidently makes this change in many chains. A fresh pool will show whether
   the effect is a property of the generator's vocabulary or of borrowing in general. The concentration readout of
   Amendment A covers this.
3. **Form, not text, is the unit that transfers.** No other chain held these relations at these offsets. The form
   with its offsets left free did. This is the M12 §4c lesson again: what can be transferred is the type of an atom.
   The task's own host chooses the constants.
4. **Degenerate instances.** Re-instantiation can produce a tautology, which deletes an atom. It should be excluded
   from the operator: an instance whose two sides are syntactically equal. That is a fix for any sealed version, not
   a change to this frozen run.
