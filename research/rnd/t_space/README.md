# T-space builder (PREREG_E_CUM section 3)

| File | Role |
|---|---|
| `t_space.py` | The construction of the M3 generator's `space()`, with its three T-native inputs explicit. It emits `proposer-space/1`. Its self-test checks 67 M3 draws byte for byte against `m3_bundle.Task.space()`. |
| `t_adapter.py` | **The T template grammar**: the site enumerator, the admissible (key, kind, value rule) table, the offsets and the materialiser. It reads only a task's `engine.py` and `probes_train.jsonl`, plus `INTERFACE_PUBLIC.md` for the language. |
| `coverage.py` | In-space coverage on the public demo pool, judged against the probes' labels only. |

- Inputs: `/mnt/project-files/t_public/` (MANIFEST.sha256 `1e598536…`), verified before reading.
- Never read: `oracle.py`, `claims.json`, `INDEX.json` and `task_source_sealed_7c3e/`.
- Grammar revisions are tuned on the demo pool only. The revision frozen in E-CUM section 10 is the one whose hash
  the PI records there.
- A0 is unchanged.

## Rev 1 (frozen for E-CUM, tuned on the public demo pool only)

Rev 1 adds relate-field and mask-both and the language's mask list (DEMO_MASKS), all taken from the demo pool.
Coverage on the 160 demo tasks is in `coverage_demo_rev1.json`. It is measured against the probes' oracle labels,
because `oracle.py` and `claims.json` are withheld:
- 61 of 160 (38%): one in-space candidate agrees with every training and holdout probe;
- 62 of 160: one candidate agrees with every training probe;
- 108 of 160: a candidate removes some disagreements and adds none (partial). Many demo gaps need two edits;
- per stage, from 1 to 4: 14, 16, 15 and 16 of 40 fully covered;
- the median space size is 1,300 candidates.

The grammar was tuned on this pool, so this coverage is an in-sample number. Coverage on a sealed pool is a
measurement for the key holder.
