# EDv0 interface: core ↔ protocol adapter ↔ admission gate (rev 1, 30 Nov 2026)

Owner: the loop thread ("Run EDv0 loop on development gaps"). The adapter thread implements section 2, and the gate thread implements section 3. Change requests go to the owner, and each change bumps the rev number. Python 3.9, standard library only, no LLM, no network. Every value is JSON-serialisable.

## 1. Who calls what

```
run/edv0.py (learner uid) ── Loop(core) ── stages ── ProtocolAdapter (learner uid or a third unprivileged uid)
                                              └──── GateClient ── spool (learner-writable) ──▶ gate (uid 62100)
                                                               ◀── learner view (gate-written, read-only)
```

The core (`core/`) knows no protocol. `run/edv0.py` maps the core's stages (`evidence`, `acquire`, `verify`, `rerun`) onto adapter calls and gate calls. Candidate building and testing never run as the gate uid.

## 2. ProtocolAdapter (`research/evo/adapter/protocol/adapter.py`, or wherever the adapter thread puts it, class `ProtocolAdapter`)

`ProtocolAdapter(clone_dir, workdir, traffic)` takes `clone_dir`, the isolated detector clone (pinned base 352b00c plus every admitted diff, in order), and `traffic`, a list of development traffic-set paths.

| Call | Returns |
|---|---|
| `tree_id()` | sha256 of the current isolated tree (the base plus the admitted diffs) |
| `observe()` | a dict `m1-report/1` (`research/engineering/m1_pipeline`): `gaps[]`, each with `gap_id`, `input_cluster.input_ids`, `sites`, `evidence`, `claimed_missing_capability` |
| `evidence(gap)` | triage features for `core/triage.py`: `n_samples`, `has_structure`, `high_entropy_share`, `documented_exclusion` (PROTOCOLS.md exclusion match), `spec_supports`, `conflicting`, plus `family_hint` (a string or null, used for logging only) |
| `acquire(gap)` | a list of knowledge records `{kind, payload, provenance: "supplied" or "acquired", source}`. `supplied` covers what was given before the run (RFC subset, PROTOCOLS.md); `acquired` covers what the adapter derived during this run (traffic fields, code literals, labels). |
| `candidates(gap, knowledge)` | a list of `{candidate_id, diff, template, meta}`. The diff is a unified diff against the current tree. The templates are the M2 ones (`m2-space/1`, compiled-target rebuild). The loop adds the operator candidates of `run/operators.py` through `apply_text_edit` below. |
| `file_text(path)` / `apply_text_edit(path, old, new)` | read a tree file, and turn an exact one-occurrence replacement into a unified diff. The operators need nothing else. |
| `build(diff)` | `{"ok": true, "artifact": path, "artifact_sha256": hex}` or `{"ok": false, "error": str}`. Hermetic: GOPROXY=off, GOTOOLCHAIN=local, vendored, `unshare -rn`. |
| `dev_verify(artifact, gap)` | `{"verdict": "VALID" \| "INVALID" \| "UNKNOWN", "trace": {...}, "witnesses": [witness...]}` on development traffic only. The trace holds at least `gain` (gap inputs now labelled as expected), `harm` (other inputs whose label changed), `collisions` (inputs now carrying two labels or another family's label), `go_test` (`pass` or `fail` and the package list), and `regressions`. A test that cannot run gives UNKNOWN, never VALID. |
| `rerun(witness, artifact)` | `"VALID"`, `"INVALID"` or `"UNKNOWN"`: one stored failure witness re-run against a candidate |
| `perf(artifact)` | `{"ns_op", "allocs_op", "bytes_op", "p99_ns"}` from the Go benchmark, or `{"error": str}` |
| `admit(diff)` | applies an admitted diff to the isolated clone. Only the loop calls it, and only after the gate's accept bit. |

A **witness** is `{"id", "kind": "failure_witness", "input_hex", "transport": "tcp" or "udp", "expected": label, "observed": label, "gap_id", "candidate_id"}`. It is an input on which a candidate was wrong.

## 3. GateClient (`run/gate_client.py` on the learner side; the gate thread owns the server side)

- `submit(request)` writes one JSON file to the spool and returns its `request_id`. The request is `{request_id, gap_id, parent_tree, diff, artifact_sha256, dev_trace_sha256, economics}`. Its keys are exactly these, and anything config-like halts the gate.
- `result(request_id, timeout_s)` reads the learner view and returns `{"accept": bool, "reason_class": str}`, or `None` before release. The view is released at a fixed delay.
- With no gate deployed, `LocalGateStub` runs the same chain in-process and is labelled `gate: stub (not isolated)` in every record. A run with the stub never counts toward the 2-gap goal.

## 4. Economics (`core/economics.py`, math lane rev 2, logging only, decision OFF)

Each admission and each failed attempt logs four separate fields, which are never summed: `acquisition_cpu_s` (one-time), `discovery_cpu_s` (this gap's search, construction and verification), `dataplane_perf` (the result of `perf`), and `capability_value` (`gain`, the FP and collision counts, and the FN on held-out dev inputs).

## 5. Stage records (store) and the stop rule

For each gap, the core writes `triage`, then `acquire`, `recheck`, `verify` (with the gate's reason class), then `knowledge` or `unknown`. `run/edv0.py` adds an `econ` record and an `attempt` record that names the stage where the gap failed: `triage:<label>`, `acquire:none`, `build:all_failed`, `recheck:witness`, `dev:invalid`, `dev:unknown`, `gate:reject:<class>` or `admitted`.

The run stops when two development gaps in a row are admitted by the real gate (not the stub) and `replay(log)` gives back the same admitted set.
