# M3 synthetic task generator (PR 1 of 3: core)

Builds tasks from `research/theory/M3_TASK_GENERATOR_SPEC.md` (Theorist, PR #154). Python 3.9, standard library only, no network, no protocol-detector content. Development seeds, family part D and **development tables only**: the real tables P_k, the HMAC secret and the sealed seeds belong to the protocol falsifier and are not used or looked for here.

    python3 generate.py --condition E1 --stage 1 --index 17 --seed 5 --out DIR [--part D] [--with-labels] [--with-spec]
    python3 -B tests/test_core.py

Writes the bundle (`engine.py` = T, `tests/`, `docs/`, `inputs/`, `space.json`, `TASK.md`, optional `labels.json` and `SPEC.md`) and, beside it, `DIR.hidden/` (`key.json`, `engine_oracle.py`): the oracle and the key never enter the bundle.

| File | Role |
| --- | --- |
| `m3_common.py` | constants, admissibility table, family and vocabulary split (96/64/32), development tables |
| `m3_engine.py` | engine models, rendering (4 layouts x 4 dispatch x 3 naming), encoders, constructive samplers |
| `m3_task.py` | planting by inverse, the six value rules, the edit semantics, space sites |
| `m3_bundle.py` | a built task: D, gap mass, visible symptom, hidden companion, `space()`, gate `check` and `submit` |
| `m3_analyser.py` | generic structural analyser: first-failure tracing on T and the symptom inputs only |
| `generate.py` | conditions E1 to E5, bundle writer, CLI |

## Decisions I made where the spec is open (for the Theorist to review and hash-freeze)

1. **Admissibility** (spec 4.2): `m3_common.KIND_SETS`. Set-like keys (1, 2, 4, 6, 9, 10, 11) admit 6 kinds x the 4 value rules that can differ from the truth (v-mode and v-extreme would always equal the removed value, since the gap cluster holds one value): 24 recipes. Threshold-like keys (3, 5, 7, 8, 12) admit all 6 value rules x 3 or 4 kinds: 18 to 24. Key 4 (mask) is set-like for that reason.
2. **Dispatch binds three keys to families**: key 1 needs D1 with multi-type arms, key 2 D1 (single arm) or D4, key 6 D2 or D3. Tasks for those keys draw their family from the compatible subset.
3. **Kind = form of the removal.** A candidate fixes the gap only if its kind equals the recipe's kind at the planted site and its value is right; any other kind lands in dead code. Acceptance is still by running the patched engine against the companion, so extra candidates can be accepted when they are behaviourally equivalent (a harmless extra set element, a threshold anywhere in the acceptable interval). Those are the "alternative accepted candidates" of V3.
4. **Value rules.** v-next: largest existing +1 (set), parameter +1 (threshold, -1 for the version guard), the highest mask bit. v-sibling: the neighbouring kind's primary constant. v-spec and v-doc: the spec and doc tables, which equal the truth only when they are the recipe's value rule and are a decoy otherwise (a stale table). v-mode and v-extreme: statistics of the visible symptom cluster; the task is built so the truth rule's statistic equals the removed value. Degenerate coincidences are not avoidable: v-next on a threshold has one gap value, so mode and extreme coincide with it; a v-mode truth makes v-extreme equal it.
5. **D** (spec leaves it open): per kind weights Zipf(0.7) shuffled by seed; 70 % of draws satisfy the kind's guards, 30 % are random fields. The gap kind's weight is scaled so the mass is a log-uniform target in [1e-3, 5e-2]; the realised mass on the labels sample is recorded in `key.json` (`beta_est`).
6. **Cost counted after the local gates** (Theorist's ruling): `check` is the secondary cost, `submit` (budget Q = 100) the primary.
7. **v-doc and v-spec leak the truth by design** when they are the recipe: the doc table is a separate file (`docs/constants.md`) and the spec table is `SPEC.md` (off by default), so V4's trace scan should exclude those two reference files and cover tests, ENGINE.md, comments and engine.py.

## Not in this PR
`selftest.py` (V1 to V10 with numbers), the gate adapter to `arm_harness`, the pilot script and the manifest writer (PR 2 and PR 3). The O arm (second implementation) is deferred, as agreed. No claim is made yet that V1 to V10 pass: only the tests in `tests/test_core.py` have run.
