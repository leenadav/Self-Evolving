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
