# M1 pipeline freeze, deterministic configuration (rev 1)

- pipeline_sha256: `b0516aa0ead996a8447cb0ddb9128e837a643d7fd7e7c1819da883ad06da19d4` (hash of every top-level `.py` file and `LOCK.txt` in this directory, names and contents, sorted; code is `m1_common.pipeline_sha256()`)
- Dependencies: none (standard library only, CPython 3.9 or newer), recorded in `LOCK.txt`
- Prompt bundle: none in this configuration (`--llm off`); no `prompt_bundle_sha256` and no `model_ids` are written
- Schema the output validates against: m1-report/1 (sha256 0ee340d3…), prereg sha256 936bb92a…
- LLM-on configuration: not built. When providers are fixed it follows as a config flag under a new revision recorded in the deviations file; any edit to a hashed file changes the hash, and `tests/test_m1.py::test_frozen_hash` fails until the new revision is recorded here.
- Freeze status: this is a proposal for freeze until the contract falsifier's target-free scan passes (prereg section 6); the protocol falsifier draws G-KO only after that.
