# A1 M2: A0 plus the fixed repair-template spaces (option E)

Arm A1 of prereg rev 7 section 8.1, the comparator of H-A2-2 (A2 reaches A1's coverage with a smaller space). Python 3.9, standard library only, LLM-off, no host graph, no declaration routing, no field typing.

`a1.py` imports the frozen A0 M2 (`../m2_pipeline/m2.py`, `62abaf5f…`) unchanged and runs it with hooks. A0 already builds disjunct, case_add, set_add, bound, clone_arm and clone_dispatch candidates. A1 adds the recipe kinds of the M3 generator (`research/theory/M3_TASK_GENERATOR_SPEC.md` section 4.2) that A0 lacks, as fixed syntactic templates on the same decision lines, with the values A0 acquires:

| M3 recipe kind | A1 template |
|---|---|
| clear-mask-bit | `mask_clear`: clear one bit of a `& MASK` literal, only a bit that some gap value carries |
| reorder-rules | `rule_swap`: swap an if/elif or case arm with the next arm of its block |
| add-literal, add-arm, widen-bound, raise-limit, add-table-entry, add-version-branch | A0's own (disjunct, clone_arm, bound, set_add and case_add, clone_arm); not duplicated |

Output is `m2-space/1` with an extra `a1` record. A1's M1 is A0's: it consumes the A0 M1 report, so M1 decisive runs go ahead with `--omit A1` (deferred, same as A0).

Hash: `pipeline_sha256()` = own top-level `*.py` and `LOCK.txt` plus the A0 M2 hash. `SYSTEM.json` (`system_id` A1-M2, `program_include` `["*.py","LOCK.txt"]`) holds both; `tests/test_a1.py` checks them and that A0 is still `62abaf5f…`. Tests: `python3 -B -m unittest research/engineering/m2_a1/tests/test_a1.py` (7 tests, about 3 s).

Limits: `rule_swap` and `mask_clear` are the only additions, so A1's space is A0's plus these two; a stronger fixed baseline (more templates) would make H-A2-2 harder for A2, which is the conservative direction. raise-limit on a declared limit is not identified without the host's declarations, which is the A2 knowledge under test. See `FROZEN_A1.md`.
