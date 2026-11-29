# m12_baselines

Independently agent-authored, not human-authored. See BASELINES_M1_M2_PROTOCOL.md.

- `baseline_m1.py`: the deterministic and trivial M1 baselines. Input: an `interface/1` manifest (PREREG in
  PR #136). Output: `report.json` in `m1-report/1`. No LLM, stdlib only, target-free; the only assumption is a
  generic abstention regex in its config. `python3 -B baseline_m1.py --self-test` (set `M1_SCHEMA` to the schema
  path to also validate the output).
- Not yet written: the M2 baselines (need `m2-space/1` semantics for a no-explicit-space arm) and the probe generator.
- Executor convention: if an argv element contains `{input}` it is replaced by the input path, else the input is
  fed on stdin. If the harness uses another convention, only `run_inputs` changes.
