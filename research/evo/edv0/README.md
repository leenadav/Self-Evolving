# EDv0: the generic core of the evolution engine (Protocol-First pivot)

Target-free core, Python 3.9 syntax, standard library only, no LLM, no network. It knows nothing about protocols: a domain plugs in through adapters (a later PR, `adapter/protocol/`).

- `core/store.py`: append-only JSONL log of knowledge and verification-trace records; `append_artifact` takes the minimum KnowledgeArtifact (id, kind, payload, origin, provenance, applicability, evidence, interface version, costs, benefit vs a named baseline, fallback; nothing more). Every record has a provenance (`supplied` or `acquired`) and is hash-chained (`entry_sha256 = sha256(prev + canonical JSON)`), so a changed, dropped or reordered line is detected by `verify_chain`.
- `core/triage.py`: gap triage into five labels (missing capability, intentional limitation, insufficient evidence, encrypted, ambiguous) with an abstain path. A rule table over evidence features; each rule is checked by one planted test.
- `core/loop.py`: orchestrator with a FIFO gap queue. For each gap it calls triage, then (only for a missing capability) the adapter's acquire and verify stages, and writes every step to the store. `replay(store)` rebuilds the accepted knowledge from the log alone.
- `tests/test_toy_knockout.py`: an end-to-end toy knockout (a classifier with one protocol removed) that runs the loop and replays the log.

Out of scope here: adapters for m1_pipeline, m2_pipeline, traffic_lab and gaterun (second PR), any hidden-gap environment, any change to protocol-detector.
- `core/checker.py`: verdicts VALID, INVALID, UNKNOWN. UNKNOWN never authorizes a change: the loop writes an `unknown` record with the chosen action (fallback, more evidence, abstain) and no knowledge.
- Failure-witness recheck: before a candidate's dev evidence is checked, the stored `failure_witness` artifacts are re-run against it (`rerun`); any INVALID stops it.
- `core/observe.py`: probabilities may order candidates, never eliminate them, and a fixed boundary-aware share (default 25%) of observations is kept beside the uncertainty-driven ones.

## Run driver (`run/`, loop thread)
- `INTERFACE.md`: the contract between the core, the protocol adapter (section 2) and the admission gate (section 3).
- `core/economics.py`: math lane rev 2, copied byte for byte (sha256 `57f2de30…1189c58`). It only logs here; `run/edv0.py` sets `DECIDE = False`.
- `run/edv0.py`: observe → first untried gap → core `Loop.step` (triage, acquire with M2 + operators ordered by conditional frequency, per-candidate build → stored failure witnesses → dev check with a boundary share, gate accept bit) → `admit` → re-observe. Each gap gets an `attempt` record naming the stage where it stopped, and an `econ` record with the four fields kept apart. The run stops after two `missing_capability` gaps in a row are admitted by the isolated gate and `replay` gives back the same admitted set. A stub gate never meets the goal.
- `run/operators.py`: one-atom replacement, host mask refit, and the frequency library (values and a tie-break), all on source text of the site lines.
- `run/gate_client.py`: the spool and learner-view client (paths as the gate thread confirmed them), plus `LocalGateStub` for development.
- `tests/test_edv0_run.py`: a toy Go-like detector with two planted knockouts (an over-strict mask, an off-by-one constant) and two decoys (encrypted, thin). It checks the wiring only; nothing here has touched the real detector yet.
