# ACQ-1: active acquisition (R&D, not decisive)

This directory is the ACQ-1 track of the revised plan v2, built from M09 section 4. It holds the prereg draft
`PREREG_ACQ1.md`, with the development results in its section 7.

| File | Role |
|---|---|
| `tracer.py` | first-failure tracer for T: (comparison, line, operand value, result) per input |
| `oracle_server.py` | loopback oracle (127.0.0.1) over the public generator's reference engine, development part D; hard `--cap`, every call logged |
| `planner.py` | arms A-pool and A-rand, at cell or site unit |
| `passive_a0.py` | arm P: the frozen A0 M1 (read-only) with R-label at n_L = k |
| `run_dev.py` | development runner: bundles, P0, the planner variants, each against its own capped oracle |
| `score.py` | the custody scorer, a pure function of key.json, the bundle and the reports, run by the key holder. `--self-test` uses synthetic keys only |

Rules:
- No file here is in any `program_include`.
- No frozen arm, `decisive_template` or `decisive_analysis` is touched.
- Nothing reads `*.hidden`.
- M3 development seeds only.

Run the scorer's self-test with:

    python3 -B score.py --self-test
