# A1 M2: A0 plus the fixed repair-template spaces (option E)

Arm A1 of prereg rev 7 section 8.1, the comparator of H-A2-2 (A2 reaches A1's coverage with a smaller space). Python 3.9, standard library only, LLM-off, no host graph, no declaration routing, no field typing.

`a1.py` imports the frozen A0 M2 (`../m2_pipeline/m2.py`, `62abaf5f…`) unchanged and runs it with hooks. A0 already builds disjunct, case_add, set_add, bound, clone_arm and clone_dispatch candidates. Plan option E (M2, generate-and-validate repair after GenProg, PAR, SPR): "per localised site, enumerate edits from a template grammar (add an arm, relax a guard, extend an enum, add a version branch)". A1 enumerates all four per localised site (the M1 gap sites):

| plan template | A1 template | A0's own or new in A1 |
|---|---|---|
| add an arm | `clone_arm`, `clone_dispatch` (copy an arm or handler with a new test or table entry) | A0's own |
| relax a guard | `disjunct` (`x == c` becomes `x == c or x == v`), `bound` (move a `<`, `<=`, `>`, `>=` limit to cover v) | A0's own |
| extend an enum | `case_add`, `set_add` (add v to a case list or a literal set) | A0's own |
| add a version branch | `version_branch`: copy an arm guarded by an ordered test as the next arm (`elif` or `} else if`) with the threshold set to a gap value | **new in A1** |

Additions beyond the four plan templates, from the M3 recipe kinds (`research/theory/M3_TASK_GENERATOR_SPEC.md` section 4.2): `mask_clear` (clear one bit of a `& MASK` literal, only a bit that some gap value carries; clear-mask-bit) and `rule_swap` (swap an if/elif or case arm with the next arm of its block; reorder-rules). All three new templates are fixed syntax, take values only from what A0 acquires, and read no host graph.

Output is `m2-space/1` with an extra `a1` record. A1's M1 is A0's: it consumes the A0 M1 report, so M1 decisive runs go ahead with `--omit A1` (deferred, same as A0).

Hash: `pipeline_sha256()` = own top-level `*.py` and `LOCK.txt` plus the A0 M2 hash. `SYSTEM.json` (`system_id` A1-M2, `program_include` `["*.py","LOCK.txt"]`) holds both; `tests/test_a1.py` checks them and that A0 is still `62abaf5f…`. Tests: `python3 -B -m unittest research/engineering/m2_a1/tests/test_a1.py` (10 tests, about 3 s).

Limits: `version_branch`, `mask_clear` and `rule_swap` are the only additions, so A1's space is A0's plus these three; a stronger fixed baseline (more templates) would make H-A2-2 harder for A2, which is the conservative direction. raise-limit on a declared limit is not identified without the host's declarations, which is the A2 knowledge under test. See `FROZEN_A1.md`.
