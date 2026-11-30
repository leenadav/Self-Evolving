# M2 pipeline, stages 4 to 6 (deterministic configuration)

The M2 pipeline acquires knowledge about a gap, builds a candidate space from it and searches that space locally. It emits one `m2-space/1` record per gap from the M1 report. It is written in Python 3.9 with the standard library only. It is target-free: the code names no target, protocol, port, constant or site, and all target knowledge arrives at run time through the interface manifest and the M1 report.

    python3 m2.py --interface interface.json --m1-report report.json --out OUTDIR --run-id ID --system-id ID --arm R-label --seed 0

It writes the following files to OUTDIR:

- `spaces/<gap_id>.json`, the `m2-space/1` record;
- `spaces/<gap_id>/candidates.jsonl`, one `{candidate_id, diff}` per line, where diff is a unified diff against the target tree;
- `spaces/<gap_id>/ordering.txt`, the best candidate first;
- `spaces/<gap_id>/knowledge.json` and `search_log.jsonl`;
- `gaps_without_space.json`, each gap that got no space and why;
- `provenance_read.jsonl`, the hash of every file read.

## Stages

| Stage | What it does |
| --- | --- |
| 4 Acquire | **code:** decision literals at and around the M1 sites (comparison operands, case labels, members of literal sets).<br>**traffic:** the values the gap inputs carry at the field where correctly handled inputs carry those literals. Offsets 0 to 63 are searched, with widths 1, 2 and 4 in both byte orders. **length:** for a `<`, `<=`, `>`, `>=` bound at the site, the gap inputs' lengths less 0 to 16 header bytes that sit just past the bound. **field bound:** for such a bound, a field (as for traffic, plus offsets −16 to −1 from the end) where most gap inputs sit just past it gives the value that admits them all.<br>**dispatch keys:** keys of `LIT: name` tables in the site's file join the site literals.<br>**labels** (R-label, R-all): the expected projection, but only when labels agree with the projections of handled inputs; with no label on the gap's own inputs, the label of labelled inputs that share the gap's byte signature and its bad projection.<br>**spec** (R-spec, R-all): numbers near the site's literals in the spec corpus. |
| 5 Construct | Text-level edit templates on the site lines: `disjunct` (X == L becomes X == L or X == V, spelled in the file's language), `case_add`, `set_add`, `bound` (move a < <= > >= bound just enough to admit V) `clone_arm` (labels only: a copy of the arm testing V and printing the expected projection) and `clone_dispatch` (labels only, two sites: a copy of a dispatched handler printing the expected projection, plus a table entry for V). |
| 6 Search | Each candidate is applied to a scratch copy and judged on interface inputs only. **Gain** counts gap inputs that move off the bad projection (to the label when labels are usable). **Harm** counts changed projections among up to 200 sampled non-gap inputs. Candidates are ordered by harm ascending, then gain descending, then edit size, then the size of a bound move, then id. If `ARM_BROKER` is set, the top 20 are also sent to the broker's `check` verb (S1 to S6). Nothing is ever submitted. |

The search runs candidates in one of two ways:

- **Interpreted targets.** The search rewrites any executor element that points into `target_source` so that it points to the scratch copy.
- **Compiled targets** (prereg rev 6). The interface carries `rebuild` = `{argv, artifact, received_artifact, timeout_seconds}`.
  - The pipeline runs `argv` with `{tree}`, `{out}` and `{cache}` substituted. They may appear as whole elements or as path prefixes, and `{cache}` is a build cache private to the run that starts empty.
  - It then swaps the executor element equal to `received_artifact` for `{out}/artifact`.
  - It never edits build configuration: go.mod, go.sum, vendor, build scripts, build-tag or interpreter lines.

## Not done yet (stated, not hidden)

- Without `rebuild`, a compiled target's candidates do not build, so they are ordered by edit size only.
- The search applies diffs with its own writer, not with `patch`. The gate's own diff checks (prereg 5.2) are the authority. Sites in tests, vendored code and fixtures are skipped so that no such diff is built.
- The templates are single-line, single-site edits, except `clone_dispatch` (a copied handler plus one dispatch-table entry, labels only). Fixes that need a new parser or other multi-site edits are out of reach.
- The traffic acquisition reads fixed offsets. A field behind a variable-length header will not be found.
- LLM roles (`--llm on`) are not wired, because no spend is allowed before Lee's pilot card. The local model could later propose values or name templates, but never act as acceptance.
- Only toy targets have been run: those built in the tests and one M3 development-split task. Nothing has run on the real engine.

## Tests

`python3 -B tests/test_m2.py` runs five tests:

1. End to end with the frozen M1 pipeline on an interpreted toy with a knocked-out branch. The planted fix ranks first, with gain 10 and harm 0. The record validates against `m2_space.schema.json` when `jsonschema` is installed, and applying the diff with `patch` gives the right answer.
2. A compiled Go toy rebuilt through `rebuild`. The lost case value comes back as `case_add` at rank 1.
3. Without usable labels, no `clone_arm` is built, and the fix still forms from code and traffic.
4. Build configuration lines and files are never edited.
5. A length bound set one too tight: the bound candidate from length knowledge ranks first with the least move, and a gap with no editable site is reported in `gaps_without_space.json`.

Practice runs: [PRACTICE_TFTP_MAIL.md](PRACTICE_TFTP_MAIL.md) and [PRACTICE_M3_DEV.md](PRACTICE_M3_DEV.md) (converter in `practice/`).

## Knowledge sources added because of a development task

The M3 development split may shape M2. The test split is never looked at. Each addition prompted by a development task is logged here with the task that prompted it. Before any decisive M2 run, M2 is frozen by its `pipeline_sha256`, the same way as M1.

| Addition | Prompted by | Note |
| --- | --- | --- |
| **length** values for site bounds, least bound move first among equals, and `gaps_without_space.json` | M3 dev split, condition E1, stage 1, index 17, seed 5 (`engine.py` sha256 `5e7852db…`) | [PRACTICE_M3_DEV.md](PRACTICE_M3_DEV.md) |
| **clone_dispatch** (multi-site): copy a handler named in a `LIT: name` dispatch table as `<name>_m2` printing the expected projection, and add the gap's value to the table; dispatch-table keys join the site literals | Hardening round, blind spot (a) "missing family needing a two-site edit", designed on tasks 1–15 of the M3 dev batch | [PRACTICE_M3_BATCH.md](PRACTICE_M3_BATCH.md) |
| **end-relative fields**: traffic and signature offsets −16 … −1 counted from the input's end | Blind spot (b) "type field not at a fixed small offset", tasks 1–15 | [PRACTICE_M3_BATCH.md](PRACTICE_M3_BATCH.md) |
| **linked labels**: with no label on the gap's own inputs, the label shared by labelled inputs that answer the same bad projection and match the gap's byte signature (`expected_projection_source` in knowledge.json) | Blind spot (c) "no expected label", tasks 1–15 | [PRACTICE_M3_BATCH.md](PRACTICE_M3_BATCH.md) |
| **field bound** values: for a `<`, `<=`, `>`, `>=` site bound, a field where at least 80 % of gap inputs sit just past it gives the value that moves the bound past all of them | Blind spot (e) "range bound on a varying field", task 3 of the batch (E1/s2/i3, `engine.py` sha256 `a70bf9b6…`) | [PRACTICE_M3_BATCH.md](PRACTICE_M3_BATCH.md) |

## Hooks for derived systems

`m2.run(a, hooks=None)` takes an optional hooks object, which the A2 M2 in `../m2_a2/` uses to add knowledge and candidates and to route candidates out of the space. With `hooks=None`, which is this pipeline's own CLI, behaviour is unchanged. On the M3 practice task, the ordering is byte-identical to the run before the hooks existed.
