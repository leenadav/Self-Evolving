# M1 pipeline freeze, deterministic configuration (rev 3)

Rev 3 (current): pipeline_sha256 `4d17b18bdc530ab831d34cb318c301962c8fe8c2f5b75a62b12059681ff4585d`. Change from rev 2 (PI-approved, last pipeline change before the draw): `discover.py` learns an alignment between the projection and a reference that speaks another format. The projection is split into slots (JSON leaf paths, or word positions); for each slot value carried by at least 5 inputs, the reference tokens that occur in at least 80 % of those inputs' reference values and in at most 50 % of the others' are its characteristic tokens; an input whose reference value contains none of its slot value's characteristic tokens is a reference_disagreement. It is fitted from the interface inputs and references only, with no per-target code. Also: a reference value now needs 3 inputs to map (a value seen once mapped to the target's own answer). Self-tests: a planted relabel is found with labels in free text and the projection in JSON, and nothing is found when the labels agree. Tuned against nothing: the constants are structural.

Rev 2 (superseded): pipeline_sha256 `e46bf6e868da9e38c16044f89558430e090da9dcbdcc2f633a919ab022d7d433`. Change from rev 1: the source-directory skip list in extract.py named a version-control directory, which the contract falsifier's target-free scan flagged (token hit); it is now a generic rule (skip directories whose name starts with a dot). The scan's other two hits (an English word in localise.py and one in an extract.py docstring) were judged benign by the contract falsifier and recorded as reviewed false positives.

Rev 1 (superseded): `b0516aa0ead996a8447cb0ddb9128e837a643d7fd7e7c1819da883ad06da19d4`.

## Rev 1 text (unchanged except where rev 2 above says otherwise)

- pipeline_sha256: `b0516aa0ead996a8447cb0ddb9128e837a643d7fd7e7c1819da883ad06da19d4` (hash of every top-level `.py` file and `LOCK.txt` in this directory, names and contents, sorted; code is `m1_common.pipeline_sha256()`)
- Dependencies: none (standard library only, CPython 3.9 or newer), recorded in `LOCK.txt`
- Prompt bundle: none in this configuration (`--llm off`); no `prompt_bundle_sha256` and no `model_ids` are written
- Schema the output validates against: m1-report/1 (sha256 0ee340d3…), prereg sha256 936bb92a…
- LLM-on configuration: not built. When providers are fixed it follows as a config flag under a new revision recorded in the deviations file; any edit to a hashed file changes the hash, and `tests/test_m1.py::test_frozen_hash` fails until the new revision is recorded here.
- Freeze status: this is a proposal for freeze until the contract falsifier's target-free scan passes (prereg section 6); the protocol falsifier draws G-KO only after that.
