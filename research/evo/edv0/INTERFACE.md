# EDv0 interface: core ↔ protocol adapter ↔ admission gate (rev 3, 30 Nov 2026)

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
| (evidence rules, rev 2) | `conflicting` is True only when two REFERENCE sources disagree about the same inputs (labels vs a second implementation, or two supplied sources naming different families). The detector disagreeing with a reference is never `conflicting`: that is the gap. `spec_supports` is True when a SUPPLIED reference (the run's supplied reference set: labels, the supplied spec subset) names the family and the traffic shows its structure. It is never read from the detector's own catalogue, which a knockout may change and which would hint the gap to SYSTEM only (CF, 18:51Z; prereg V-E6(d)). PROTOCOLS.md exclusions set `documented_exclusion` instead. So an over-strict validator (labelled F, detector says malformed or unknown) and a dispatch collision (labelled F, detector says G) both triage as missing_capability; only a disagreement between references gives ambiguous. |
| `acquire(gap)` | a list of knowledge records `{kind, payload, provenance: "supplied" or "acquired", source}`. Kinds the loop's operators read (rev 2): any payload with `values` (ints or strings: candidate constants, lengths) feeds one-atom replacement; `field_values` `{offset, width, order, values}` of the inputs that should match feeds host mask refit; `reference_label` `{label}` (the family a SUPPLIED reference gives the gap's inputs) feeds the library registration construct. `supplied` covers what was given before the run (RFC subset, PROTOCOLS.md); `acquired` covers what the adapter derived during this run (traffic fields, code literals, labels). |
| `candidates(gap, knowledge)` | a list of `{candidate_id, diff, template, meta}`. The diff is a unified diff against the current tree. The templates are the M2 ones (`m2-space/1`, compiled-target rebuild). The loop adds the operator candidates of `run/operators.py` through `apply_text_edit` below. |
| `file_text(path)` / `apply_text_edit(path, old, new)` | read a tree file, and turn an exact one-occurrence replacement into a unified diff (None if `old` does not occur exactly once). |
| `library_files()` | `{path: text}` of the tree's non-test, non-vendor `.go` files (paths as in M1 sites); the frequency library is built from it. |
| `build(diff)` | `{"ok": true, "artifact": path, "artifact_sha256": hex}` or `{"ok": false, "error": str}`. Hermetic: GOPROXY=off, GOTOOLCHAIN=local, vendored, `unshare -rn`. |
| `dev_verify(artifact, gap)` | `{"verdict": "VALID" \| "INVALID" \| "UNKNOWN", "trace": {...}, "witnesses": [witness...]}` on development traffic only. The trace holds at least `gain` (gap inputs now labelled as expected), `harm` (other inputs whose label changed), `collisions` (inputs now carrying two labels or another family's label), `go_test` (`pass` or `fail` and the package list), and `regressions`. A test that cannot run gives UNKNOWN, never VALID. |
| `rerun(witness, artifact)` | `"VALID"`, `"INVALID"` or `"UNKNOWN"`: one stored failure witness re-run against a candidate |
| `perf(artifact)` | `{"ns_op", "allocs_op", "bytes_op", "p99_ns"}` from the Go benchmark, or `{"error": str}` |
| `observations(gap)` (optional, rev 3) | the gap's inputs as directional contract observations (`run/contract.py`): `{run_id, witness_id, direction, assertion, actual, traffic_ok, runtime_profile, version: {detector, contract, source}}`. With it, gaps are ORDERED: more than half `contract_disagreement` first, then "no contract" (mostly no applicable assertion), then expected abstention, then agreement. No gap is dropped. |
| `probe(gap, two_sites)` (optional, rev 3) | one intermediate observation that tells two plausible sites in different files apart; returns the gap with its sites re-ranked. The loop calls it only when `needs_probe` says the choice changes the next action, and logs its CPU as discovery cost. |
| `admit(diff)` | applies an admitted diff to the isolated clone. Only the loop calls it, and only after the gate's accept bit. |

Dev traffic (rev 2): project folder `edv0/dev_traffic/traffic_dev.jsonl` and `traffic_holdout.jsonl` (not in git; regenerate with `dev_gaps/`, see KNOCKOUTS.md), rows `{input_id, transport, hex, label, family_case, provenance: "supplied", source, split}`. `label` is the reference answer: the family name when the reference says identified, otherwise `!` + status (`!malformed`, `!unknown`, `!incomplete`). The loop gives only the dev split to the adapter; holdout is for the gate and for scoring.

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
