# Toy-engine template (M3 task-generator scaffolding)

`toy_engine.instantiate(spec, out_dir)` renders one synthetic task: a byte classifier built from drawn capabilities (kinds: prefix, range, length, relation, table), a full engine D0 (the oracle), a target with some capabilities knocked out, interface inputs, D0's labels as a reference, an `interface/1` manifest, and a generator-held key (`keys/key.json`, not mentioned in the manifest).

    python3 toy_engine.py --spec spec.json --out TASKDIR
    spec: {"seed":3,"n_caps":8,"n_knock":2,"per_cap":12,"background":80,"kinds":[...],"stride":0}

- Everything (names, constants, labels) is drawn from the seed; no content from the engine under study. Same spec, same task hash.
- `stride > 0` makes the first-byte constants a regular progression, a learnable regularity for M3; `stride = 0` draws them independently. The theorist's generator spec decides what regularities and which knobs exist; this file is the scaffold they plug into.
- Rendered engines use only the Python standard library, so they run under the jail's read-only `/usr`. The executor in the manifest has exactly one `{input}` element; the target and inputs sit under the task directory.
- Tests: `python3 -B tests/test_toy_engine.py` (determinism, key kept out of the manifest, stride, and the frozen M1 pipeline in its R-label arm finds a knocked-out capability).

Not done yet: running a task inside the harness v2 jail (needs the integration engineer's adapter), M2-side acceptance (a verifier for toy engines), and the spec's regularity knobs.
