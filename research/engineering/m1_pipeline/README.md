# M1 pipeline, stages 1 to 3 (deterministic configuration)

One pipeline; `--llm off` (default) is the deterministic-only system. Python 3.9, standard library only. Target-free: the code names no target, port, constant or site; all target knowledge comes from the interface manifest (`interface/1`, prereg section 3).

    python3 m1.py --interface interface.json --out OUTDIR --run-id ID --system-id ID --arm R-label --seed 0

Reads the interface and the paths it lists; writes `OUTDIR/report.json` (`m1-report/1`), `artifacts/behaviour_summary.json` and `provenance_read.jsonl` (hash of every file read). `pipeline_sha256` in the report hashes this directory's `.py` files.

| Stage | File | What it does |
| --- | --- | --- |
| 1 Extract | `extract.py` | Runs the executor per input; abstention-like values from the value text; numeric-literal inventory of the source |
| 2 Discover | `discover.py` | Abstention clusters and disagreement with the allowed references (labels, second implementation), split by generic byte features, ranked by mass |
| 3 Localise | `localise.py` | Nearest differently-projected input, delta debugging down to the decisive bytes, source windows ranked by those values and their neighbours (a missing branch shows as the neighbours without the value) |

## Assumptions to confirm with the interface owner
- `executor` gets the input path as its last argument, or in place of `{input}`; a non-zero exit is projected as `!exit:N`.
- A `labels` or `second_implementation` file is JSONL `{input_id, label|value}`; vocabularies may differ (alignment by modal projection, share at least 0.5).
- `spec`, `tests_docs` and `active_query` are not used yet.

## Known limits (stated, not hidden)
- No coverage data: localisation is by decisive bytes and literals, not SBFL; a gap decided by a computed property (checksum, length relation) will not localise.
- Without a reference (R-none) the pipeline cannot tell a missing capability from a genuinely unknown input; it reports both as abstention clusters (a test pins this).
- The only test target is a toy classifier built in the test; nothing here has been run on the real engine.
- LLM naming is not wired: `llm_name(enabled=True)` refuses, since no spend is authorised before the pilot card.

Tests: `python3 -B tests/test_m1.py` (5 tests; the schema check needs `jsonschema` and is skipped without it).
