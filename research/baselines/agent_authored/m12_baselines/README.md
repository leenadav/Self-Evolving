# m12_baselines

Independently agent-authored, not human-authored. See BASELINES_M1_M2_PROTOCOL.md.

- `baseline_m1.py`: the deterministic and trivial M1 baselines. Input: an `interface/1` manifest (PREREG in
  PR #136). Output: `report.json` in `m1-report/1`. No LLM, stdlib only, target-free; the only assumption is a
  generic abstention regex in its config. `python3 -B baseline_m1.py --self-test` (set `M1_SCHEMA` to the schema
  path to also validate the output).
- `baseline_m2.py`: deterministic M2 baseline. For one gap of a report it enumerates single-edit candidates (integer literal swapped for another literal of the same file, comparison operator flipped) in the gap's sites, in a fixed order, and writes `spaces/<gap_id>.json` (`m2-space/1`, enumerated; diffs are `-p1` unified diffs). `--self-test`; set `M2_SCHEMA` to validate. A coding agent without an explicit space records its attempts as an enumerated space in its own order (the harness, not this file, produces that). Not yet written: the probe generator and the coding-agent bundle (on hold, no API budget).
- Executor convention (prereg rev 2): argv holds one literal `{input}` replaced by the absolute path, stdin is /dev/null, timeout is `budget.executor_timeout_seconds`.
