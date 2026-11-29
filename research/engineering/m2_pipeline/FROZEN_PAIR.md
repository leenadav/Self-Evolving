# M2 freeze: A0 M2 and A2 M2 as one pair (rev 1)

| System | Directory | pipeline_sha256 |
| --- | --- | --- |
| A0 M2 (deterministic, LLM off) | `m2_pipeline/` | `62abaf5f0103e1f6735df526b2be9caf030fc87d2195bc77b32f199b306a2ddc` |
| A2 M2 (host-typed knowledge, prereg rev 7) | `m2_a2/` | `2c8ae3cfe7d1ad9a6e42a0f0d52c0047a5ce0956c5565fe231e14a524a91cd0d` |

- Code commit: `a1a0edd` (2026-11-29 10:08:42 UTC), the end of the single hardening round described in [PRACTICE_M3_BATCH.md](PRACTICE_M3_BATCH.md).
- The A0 hash covers every top-level `.py` file and `LOCK.txt` in `m2_pipeline/` (names and contents, sorted; `m2.pipeline_sha256()`). The A2 hash covers the same in `m2_a2/` and also folds in the A0 hash it imports (`a2.pipeline_sha256()`), so a change to A0 changes both.
- A2 M2 reads the A2 M1 host graph at `a40bdcf` (A2 M1 pipeline `52acf9002469c67034c1e31be641f7fba3dfbe877a3f2379270e0ceebf493517`). This pair consumes that A2 M1 hash (52acf900…). If the Engineer's switch-case lift lands as a new audited A2 M1 hash, that hash replaces it here in a new revision; the M2 code does not change. A0 M2 reads any m1-report/1 or /2.
- Dependencies: none (standard library only, CPython 3.9 or newer); no LLM, no prompt bundle.
- Docs (`*.md`) and `tests/` are outside the hash. `tests/test_frozen.py` in each directory fails if the code moves without a new revision here.
- Rule (PI, 2026-11-29 09:49): after this freeze, M2 changes nothing until the decisive runs are done. M1 stays frozen.
- Freeze status: proposed for freeze until the contract falsifier's one target-free audit of the pair passes.
