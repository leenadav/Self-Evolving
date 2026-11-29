# M2 pipeline, stages 4 to 6 (deterministic configuration)

The M2 pipeline acquires knowledge about a gap, builds a candidate space from it and searches that space locally. It emits one `m2-space/1` record per gap from the M1 report. It is written in Python 3.9 with the standard library only. It is target-free: the code names no target, protocol, port, constant or site, and all target knowledge arrives at run time through the interface manifest and the M1 report.

    python3 m2.py --interface interface.json --m1-report report.json --out OUTDIR --run-id ID --system-id ID --arm R-label --seed 0

It writes the following files to OUTDIR:

- `spaces/<gap_id>.json`, the `m2-space/1` record;
- `spaces/<gap_id>/candidates.jsonl`, one `{candidate_id, diff}` per line, where diff is a unified diff against the target tree;
- `spaces/<gap_id>/ordering.txt`, the best candidate first;
- `spaces/<gap_id>/knowledge.json` and `search_log.jsonl`;
- `provenance_read.jsonl`, the hash of every file read.

## Stages

| Stage | What it does |
| --- | --- |
| 4 Acquire | **code:** decision literals at and around the M1 sites (comparison operands, case labels, members of literal sets).<br>**traffic:** the values the gap inputs carry at the field where correctly handled inputs carry those literals. Offsets 0 to 63 are searched, with widths 1, 2 and 4 in both byte orders.<br>**labels** (R-label, R-all): the expected projection, but only when labels agree with the projections of handled inputs.<br>**spec** (R-spec, R-all): numbers near the site's literals in the spec corpus. |
| 5 Construct | Text-level edit templates on the site lines: `disjunct` (X == L becomes X == L or X == V, spelled in the file's language), `case_add`, `set_add`, `bound` (move a < <= > >= bound just enough to admit V) and `clone_arm` (labels only: a copy of the arm testing V and printing the expected projection). |
| 6 Search | Each candidate is applied to a scratch copy and judged on interface inputs only. **Gain** counts gap inputs that move off the bad projection (to the label when labels are usable). **Harm** counts changed projections among up to 200 sampled non-gap inputs. Candidates are ordered by harm ascending, then gain descending, then edit size, then id. If `ARM_BROKER` is set, the top 20 are also sent to the broker's `check` verb (S1 to S6). Nothing is ever submitted. |

The search runs candidates in one of two ways:

- **Interpreted targets.** The search rewrites any executor element that points into `target_source` so that it points to the scratch copy.
- **Compiled targets.** These need an optional interface entry, `"rebuild": {"argv": [..., "{artifact}", ...], "cwd": "<rel>", "artifact": "<the executor's binary path>"}`. The pipeline runs that command in the copy and swaps the built artifact into the executor.

## Not done yet (stated, not hidden)

- `rebuild` is not part of the frozen interface/1 (prereg section 3). Without it, a compiled target gets a space ordered by edit size only, with gain and harm unmeasured. Adding the entry needs the adapter (`arm_harness/lab_engine_adapter.py`, which knows the build command) and a note in the prereg. I am raising this with the PI and the contract falsifier.
- The search applies diffs with its own writer, not with `patch`. The gate's own diff checks (prereg 5.2) are the authority. Sites in tests, vendored code and fixtures are skipped so that no such diff is built.
- The templates are single-line, single-site edits. Fixes that need a new function, a new parser or edits at two sites are out of reach.
- The traffic acquisition reads fixed offsets. A field behind a variable-length header will not be found.
- LLM roles (`--llm on`) are not wired, because no spend is allowed before Lee's pilot card. The local model could later propose values or name templates, but never act as acceptance.
- Only toy targets built in the tests have been run. Nothing has run on the real engine.

## Tests

`python3 -B tests/test_m2.py` runs three tests:

1. End to end with the frozen M1 pipeline on an interpreted toy with a knocked-out branch. The planted fix ranks first, with gain 10 and harm 0. The record validates against `m2_space.schema.json` when `jsonschema` is installed, and applying the diff with `patch` gives the right answer.
2. A compiled Go toy rebuilt through `rebuild`. The lost case value comes back as `case_add` at rank 1.
3. Without usable labels, no `clone_arm` is built, and the fix still forms from code and traffic.
