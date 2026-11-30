# Results: templated append (M12)

Prereg: `PREREG_LIB_APPEND_T.md`, frozen with a copy in the project files before the run. Exploratory. Public demo
pool only. Three disjoint shards ran the frozen script. Output: `results/lib_append_t.json`, log
`results/lib_append_t_log.txt`.

## Numbers
| Quantity | Value |
|---|---|
| Tasks (left open by lib_replace_t) | 18 |
| Pass training | **0** |
| Covered | 0 |
| Capped | 0 (every task searched to exhaustion) |
| Checks, total | 28,080 |

## Predictions
- P1 (at least 1 covered): **MISSED**, 0.
- P2 (at most 6): **HELD**.
- P3 (holdout, if at least 3 pass): **not applicable**.
- P4 (at most 15 capped): **HELD**, 0.

## Reading
No relational form from the library, appended at host-chosen offsets, fixes any of the 18 tasks still open, and the
search is exhaustive. Together with lib_lift (0 of 33), this means the demo gaps that remain are not "a relation is
missing". Replacement covered 15 tasks: 8 verbatim and 7 templated. Appending covers none of those that are left.
On this generator a stage loosens or re-shapes an existing atom more often than it adds one. The 18 remaining tasks
(142 of 160 covered) are left for the sealed amendment and for host-knowledge work. I stop adding exploratory
operators on demo here, because each one fits the demo more closely.
