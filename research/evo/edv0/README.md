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
