# A2 pipeline freeze, M1 side (proposal for freeze, rev 2)

- system_id: `A2`
- pipeline_sha256: `703c685b426303e82d9cfde849c276cfe00d760ebdcb8789f8cd40832e06a8c1` (every top-level `.py` file and `LOCK.txt` of this directory, sorted names and contents, plus the line `a0=<hash of the frozen A0 pipeline>`; code is `a2_common.a2_sha256()`)
- Frozen A0 pipeline it imports unchanged: rev 3, `4d17b18bdc530ab831d34cb318c301962c8fe8c2f5b75a62b12059681ff4585d`
- Placebo seeds (A2-P, A2-L): derived as `sha256(nonce | kind | the tree's sorted file list)`; the nonce is in `a2_common.py` and so is committed by the pipeline hash. sha256 of the nonce: `3e7e96fca66aa1e0d234ec3d319f6b655ea7805535df069e15ef387bfc384d1d`
- Output: `m1-report/2` (`m1_report.v2.schema.json`), graph `a2-host-graph/1`, findings `a2-ledger-findings/1`
- Switches: `--ablate` over ledger, grammar, precedence, tests (16 cells); `--placebo P|L`
- LLM: none (decisive runs LLM-off). Dependencies: none (standard library, CPython 3.9 or newer), recorded in `LOCK.txt`
- Declaration for the harness: `SYSTEM.json` (`program_include` `["*.py","LOCK.txt"]`; `tests/` is outside the hash and the jail).
- Scope: `go_lift.py` encodes D0's conventions (callee suffixes `Unsupported`, `Malformed`, `Budget`, `Ambiguous`; the `nodispatch` variable; the `requires_hint` flag). A2 results hold for hosts that follow them; A2 is not engine-agnostic.
- History: rev 1 first proposal `eb13648d…` (merged as #170, head 28d585a); this revision adds the graph fields the M2 side asked for (spans, Relation state, `bounds_from`, Outcome family) and sets artifact kind `other`, since the report schema's enum has no `host_graph`.
- Rev 2 (this change): `go_lift.py` lifts Go `switch` case clauses (a Const predicate per `case` over the tag's fields and the clause's literals; tagless switches give the clause expressions as conditions; type switches are skipped; top-level clauses are Probes in order; `default` carries no predicate). Generic Go syntax only. Hash before: `52acf900…` (rev 1). Only `go_lift.py` and `tests/test_a2.py` changed; the 209 `Unsupported` sites of the host still match.
- Freeze status: proposal until the contract falsifier's target-free audit (prereg section 6, both parts) passes. Any edit to a hashed file changes the hash and `tests/test_a2.py::test_frozen_hash` fails until a new revision is recorded here.
- Components: `go_lift.py` is the Go adapter; `host_graph.py`, `ledger.py`, `a2.py`, `a2_common.py` are core.
