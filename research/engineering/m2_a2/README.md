# M2 for arm A2 (prereg rev 7, section 8)

`a2.py` is the M2 of arm A2. It imports the A0 M2 (`../m2_pipeline/m2.py`) unchanged and runs it with hooks. It writes `m2-space/2` records, and its `pipeline_sha256` covers its own files plus the A0 M2 hash. It is target-free: all target knowledge comes from the interface and the M1 output. The host graph is read only from `artifacts/host_graph.json`, which the M1 report lists under `capability_model.artifacts`. Its sha256 is checked and the file is in `provenance_read.jsonl`.

    python3 a2.py --interface interface.json --m1-report report.json --out OUTDIR --arm R-label --seed 0

The graph format is `a2-host-graph/1`, as written by the A2 M1 at main `b5ad2cc` (A2 M1 pipeline `eb13648d05266708201247e0441e5549c2da7da450fa3d05010e326c81fe4d6a`, `host_graph.py` and `go_lift.py`). `args.literal` is a list of literal texts. The loader accepts the artifact kind `host_graph` or `other`.

The lifter's follow-up (Engineer, commit 2c54af3, not yet on main) adds `function_span` and `stmt_span`. For Predicates and Probes that is the enclosing if-block; for Outcomes and Validators it is the emit statement. It also adds Relation `fields`, `predicates`, `state` and `basis`, Field `bounds_from` and Outcome `family`. This M2 uses the Predicate's `stmt_span` for compositions, falling back to the Validator's, and lists correlated relations only for functions near the gap. Until that commit is on main, `compose_validator` and the architecture list stay empty on real output. On a Go host the lifter emits refusal outcomes only (no Identified ones), so there A2 contributes sites, field values and routing, and the A0 templates relax the refusal predicates.

## What A2 adds to A0

| Stage | Addition |
| --- | --- |
| Acquire | **Field-typed values.** The graph's `Field`s with a constant offset and width are read on the gap inputs, but only those that a Const or Range `Predicate` reads near the gap's sites or in the function of the `Outcome` whose reason text is in the gap's projection. A value counts when at least half the gap inputs carry it and at most 5 % of handled inputs do. These values go first, and they place values on the parser's own field boundaries, where A0 uses its fixed offset grid. Predicate sites the graph ties to those fields join the gap's sites when M1 missed them. |
| Construct | **`compose_validator`.** It copies a `Validator` block (its `stmt_span`) with its Const predicate testing the gap value, emits the label's class, and inserts the copy after the original, at the next precedence slot. It is built only when labels are usable and the block holds exactly one string literal.<br>**Correlated `Relation`s** in a function near the gap whose `state` is `absent` are written to `architecture_changes.jsonl` and are never diffs. |
| Route | A candidate whose edit touches a declared site is a policy change. Declared sites are the gap's `declaration.declaration_sites`, a graph `Declaration` site in code, and the statement span of an `Outcome` that a Declaration declares. Policy changes go to `policy_changes.jsonl`, are referenced from the record, and never enter the space. This label is the system's own: the gate's sealed E0 pre-check decides. |

When every candidate of a gap is a policy or architecture change, the gap is listed in `gaps_without_space.json` with the reason `only_policy_or_architecture_changes`.

## Not done yet

- Correlated-tier candidates with `state: present` are not built yet.
- Fields with `dynamic: true` have no echo placement yet. That needs the lifter's `bounds_from` key.
- The A2-P and A2-L placebos come from the lifter (graph `placebo`). This M2 consumes whatever graph it is given.
- Only toy graphs written in the tests have been run. Nothing has run on the Engineer's lifter output.

## Tests

`python3 -B tests/test_a2.py` runs three tests:

1. M1's site is far from every comparison, so A0 finds nothing. The graph brings in the right predicate and its field value, and the composition gives the label at rank 1 with gain 10 and harm 0. The record validates against `m2_space.v2.schema.json`.
2. Edits to declared lines go to `policy_changes` and never into the space. A correlated relation with absent state is listed as an architecture change.
3. Without a graph, A2 is A0 under its own hash.
