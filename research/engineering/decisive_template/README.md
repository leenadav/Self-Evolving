# Decisive-config template for the A0, A1, A2, A2-P and A2-L arms (unpinned)

Non-decisive preparation for the decisive M1+M2 runs (prereg rev 7, section 8.1). Nothing here is pinned or frozen.
It is filled once at the G-KO draw. It touches no frozen file and no file pinned by gate operator rev 2.

| File | Role |
| --- | --- |
| `decisive_config.template.json` | `arm-run/2` config for harness v2. Every arm has its own `system_id` (A0, A1, A2, A2-P, A2-L). The harness passes it as `ARM_SYSTEM_ID` and as the gate's SYSTEM. `decisive: true`, provenance on, LLM off, `tokens` and `usd` 0. `gate.submit` and `must_be_unreadable` are placeholders for the operator (the falsifier's private list). `release_pad_seconds` (660) exceeds the gate timeout (600). |
| `run_arm.py` | The arm driver: M1, then M2 on its report, for A0 (`m1_pipeline` + `m2_pipeline`), A1 (`m1_pipeline` + `m2_a1`) or A2 / A2-P / A2-L (`a2_m1` with `--placebo P` or `L`, then `m2_a2`). `a2_m1/a2.py` cannot start under `python3 -I`, because it does not put its own directory on `sys.path` (the Engineer has recorded this; the fix is a hashed change for after the draw). The driver therefore starts it through `runpy`, with that directory of the jailed copy placed first. |
| fill-time checks | `pin_config.py` refuses a decisive config whose `forbid.sha256`, `forbid.markers` or `PIN_FORBID_NAMES_EXTRA` is empty, or whose values turn `_scan_host` off, and one where the gate's T build hash (`_checks.gate_t_build_sha256` in the values file), the engine's `rebuild.received_artifact_sha256` (read from the engine file, which must match `engine_sha256`) and the E0 file name `e0/<sha256>.json` (`_checks.e0_file`) disagree. `_checks` is not copied into the config. `forbid.names` keeps the fixed generic names plus `companion`. The key holder (protocol falsifier) alone supplies distinctive custody-name fragments as `PIN_FORBID_NAMES_EXTRA` at the draw, spliced into the list. `pin_config` refuses any forbid name that matches a path under `system_ro` or `tools_ro`, and names the first hit. Such a name makes `name_scan` (a substring test) refuse every run: `gko` and `hidden`, from #198, matched `Hongkong_Post_Root_CA_3.crt`, `Asia/Bangkok`, Go's embed testdata `.hidden` and cmake docs on this host, so they are gone. `e0` is not used, because it is too broad. |
| run-time record | After M1 and M2, `run_arm.py` writes `driver_check.json` into the arm's output. It holds the M1 report's `run.pipeline_sha256` and each M2 space's `run.pipeline_sha256` against the frozen values: A0 `4d17b18b…` / `62abaf5f…`, the A2 arms `703c685b…` / `2c8ae3cf…`. It also holds the driver's own sha256. On any mismatch the driver exits 3. The harness itself checks the program tree hash against the pin. On the dev outputs above, the record shows no mismatch for A0, A2-P and A2-L. |
| `tests/test_template.py` | Checks refusals, the omission record, one shared A2 tree hash, the forbid lists, the gate/engine/E0 agreement, the run-time record and the driver's command lines (7 tests). |
| `pin_config.py` | Fills the template at the draw from a values file. It sets each arm's `program_dir` under the repository and its `program_sha256` from the include-filtered copy, using the harness's own `copy_program` + `tree_sha`. It refuses leftover `DRAW_*` / `PIN_*` placeholders, an arm marked NOT BUILT, or repeated system ids. `--hashes` prints the tree hashes only. |

## Mounting (contract falsifier's audit point on #180)

Each arm's `program_dir` is `research/engineering`, and its `program_include` names only the hashed files of each pipeline it runs (top-level `*.py` and `LOCK.txt`) plus this driver. So `m2_pipeline` (and `m1_pipeline` under A2) enter the jail from the same include-filtered copy as the system that imports them. No `tests/`, `practice/` or docs are copied.

A2, A2-P and A2-L share one program tree hash. They differ only in the driver argument and the system id, which is why the harness requires distinct system ids.

Tree hashes with A1 added (informative, not pins): A0 `059b6f9a…`, A1 `3ae268ee…`, A2/A2-P/A2-L `b5554a1e…`. They change if this driver changes. The pins are taken at the draw.

## A1

A1 is A0's M1 (rev 3, `4d17b18b…`) followed by `m2_a1`: A0 M2 plus the fixed repair-template spaces, merged in #197 at `3f82b3a`. Its pipeline is `8246c7f9…`, and the contract falsifier's delta audit passed. Its system id in the config, the records and the gate is `A1`; the driver passes `--system-id` from `ARM_SYSTEM_ID`. `driver_check.json` expects `4d17b18b…` for M1 and `8246c7f9…` for M2.

`--omit A1` still works for M1-only runs, because A1's M1 output is A0's. It records `{"arm": "A1", "reason": "A1 deferred: M2-only arm, H-A2-2 not read until A1 is frozen"}` in `_omitted` (PI ruling). Any other omission needs `--omit ARM=REASON`, and an empty reason is refused.

## Dev check (not decisive, never valid)

The template was pinned by `pin_config.py` with the gate removed, A1 omitted and `decisive: false`. It then ran through `harness_v2.py run` on the M3 dev task E1/s1/i17 (visible part, `/tmp/h2m3`).

| Arm | Wall | M1 | M2 rank 1 |
| --- | --- | --- | --- |
| A0 | 644 s | 1 gap | `bound` 30, gain 40/40, harm 0 |
| A2 | 617 s | A2 M1 `703c685b…`, 1 gap, tag undeclared | the same candidate |
| A2-P | 621 s | the same | the same |
| A2-L | 626 s | the same | the same |

- Each record carries its own `system_id`, for example `A2-P` in report.json and in the m2-space.
- The host is Python with no declared limits, so A2 equals A0 here, as the A2 M1 README expects.
- A0 ran on the driver revision before the `runpy` change. Its command line is byte-identical.
- A1, with the A1 driver (`run_arm.py` sha256 `2d6c62d9…`), took 1279 s. M1 is `4d17b18b…` and M2 is `8246c7f9…`, so `driver_check.json` reports no problems. Rank 1 is `version_branch` 31, gain 40/40, harm 0. Both records carry `system_id` `A1`. This run used the corrected forbid names. With `gko` and `hidden` in the list, the same run was refused at preflight with 18 host-path findings.
