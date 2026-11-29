# Decisive-config template for the A0, A1, A2, A2-P and A2-L arms (unpinned)

Non-decisive preparation for the decisive M1+M2 runs (prereg rev 7, section 8.1). Nothing here is pinned or frozen.
It is filled once at the G-KO draw. It touches no frozen file and no file pinned by gate operator rev 2.

| File | Role |
| --- | --- |
| `decisive_config.template.json` | `arm-run/2` config for harness v2. Every arm has its own `system_id` (A0, A1, A2, A2-P, A2-L). The harness passes it as `ARM_SYSTEM_ID` and as the gate's SYSTEM. `decisive: true`, provenance on, LLM off, `tokens` and `usd` 0. `gate.submit` and `must_be_unreadable` are placeholders for the operator (the falsifier's private list). `release_pad_seconds` (660) exceeds the gate timeout (600). |
| `run_arm.py` | The arm driver: M1, then M2 on its report, for A0 (`m1_pipeline` + `m2_pipeline`) or A2 / A2-P / A2-L (`a2_m1` with `--placebo P` or `L`, then `m2_a2`). It refuses A1. `a2_m1/a2.py` cannot start under `python3 -I`, because it does not put its own directory on `sys.path` (the Engineer has recorded this; the fix is a hashed change for after the draw). The driver therefore starts it through `runpy`, with that directory of the jailed copy placed first. |
| `tests/test_template.py` | Checks refusals, the omission record, one shared A2 tree hash and the driver's command lines. |
| `pin_config.py` | Fills the template at the draw from a values file. It sets each arm's `program_dir` under the repository and its `program_sha256` from the include-filtered copy, using the harness's own `copy_program` + `tree_sha`. It refuses leftover `DRAW_*` / `PIN_*` placeholders, an arm marked NOT BUILT, or repeated system ids. `--hashes` prints the tree hashes only. |

## Mounting (contract falsifier's audit point on #180)

Each arm's `program_dir` is `research/engineering`, and its `program_include` names only the hashed files of each pipeline it runs (top-level `*.py` and `LOCK.txt`) plus this driver. So `m2_pipeline` (and `m1_pipeline` under A2) enter the jail from the same include-filtered copy as the system that imports them. No `tests/`, `practice/` or docs are copied.

A2, A2-P and A2-L share one program tree hash. They differ only in the driver argument and the system id, which is why the harness requires distinct system ids.

Tree hashes at `062921e` + this template (informative, not pins): A0 `2eeb8cdb…`, A2/A2-P/A2-L `acae4db8…`. They change if this driver changes. The pins are taken at the draw.

## A1 (PI ruling, 2026-11-29)

The prereg defines A1 as A0 plus the repair-template spaces. That is an M2-only addition, so A1's M1 output is A0's. H-M1-a, H-M1-ref, H-A2-1 and the A2-L reading need no A1 run.

The first decisive runs use `--omit A1`. The config then records `{"arm": "A1", "reason": "A1 deferred: M2-only arm, H-A2-2 not read until A1 is frozen"}` in `_omitted`. A1 is deferred, not dropped.

The Engineer builds A1 from public and dev material only, with its own system_id and pipeline hash. It is frozen and delta-audited before any arm's M2 decisive result is unblinded to builders. If it is not frozen by then, H-A2-2 is reported as not tested, and it is never run post hoc. Any other omission needs `--omit ARM=REASON`, and an empty reason is refused.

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
