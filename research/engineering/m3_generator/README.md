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

## Not built
The O arm (second implementation) is deferred, as agreed. The real tables, the HMAC secret and the sealed seeds are held by the protocol falsifier.

## Self-tests, gate adapter, pilot and manifest (PR 2 and PR 3)

- `python3 selftest.py [--quick|--full] [--only V1,V7] [--out report.json]` runs V1 to V10 and prints the numbers; exit 0 only if all pass. V7 is two checks: V7a draws (key, r*) 10^6 times against the renormalised tables (cells with mass >= 0.05 within 2 pp, chi-square p > 0.01), V7b checks on built tasks that the realised (key, r*) equals the drawn one and max z <= 4. V5 reports three surface classifiers and the Bayes-optimal accuracy of predicting r* from dispatch alone, computed from the tables.
- `python3 gate_cli.py --hidden DIR.hidden check|submit CANDIDATE_FILE` is the sealed gate for the arm harness (`check_cmd` and `submit_cmd`): exit 0 on a pass, last stdout line JSON `{"stage","failure"}`.
- `python3 pilot.py --n 60 --out pilot.json` measures sigma_d, E log2 G0, r_I, the N distribution and the generation time on development tasks. Primary cost = position of the first candidate passing S1 to S6 (check calls); secondary = submits among check-passing candidates. Arm I is an idealised K: the analyser's key maps to a prior file (shape of the key, ks and vs tags of its source table); `--no-key` gives the earlier tag-marginal prior, `--size-max 12` restricts engines to at most 12 message kinds. It is a stand-in until the harness runs the real K arm.
- `python3 manifest.py --pilot pilot.json --n-source 40 --out manifest.json` writes N_eval and the minimal detectable effect per condition. `--self-test` checks it.
- Non-plantable pairs: v-next and v-mode at the threshold keys 3, 5, 7, 8 and 12 (38 pairs); `r_def(k)` is the plantable recipe with the highest cold weight at key k.

## Discovery variant (option C, the synthetic G-KO twin)

`discover.py` writes the same engine, seeds and docs as `generate.py`, with the visible symptom withdrawn (no `inputs/symptom.jsonl`, no `space.json`, a `TASK.md` that states no failure) and an unlabelled `inputs/traffic.jsonl` in which each input is a gap input with probability beta and otherwise an ordinary input of D. `--beta` and `--traffic-n` are required, with no defaults: their range is fixed in `PREREG_M1_SYNTH.md`. `--with-labels` (L) and `--with-spec` (S) are the optional reference switches. Part D only (the CLI refuses other parts); no decisive seed is issued here. `DIR.hidden/key.json` adds the realised gap count and indices. `generate.py` is unchanged, and its bundles are byte-identical (checked by the self-test against `write_bundle`).

    python3 discover.py --condition E1 --stage 1 --index 3 --seed 5 --beta 0.02 --traffic-n 2000 --out DIR [--with-labels] [--with-spec]
    python3 -B -m unittest tests/test_discovery.py      # 6 tests, about 12 s
