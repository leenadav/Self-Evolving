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

`discover.py` writes the same engine and seeds as `generate.py` with the symptom withdrawn and an unlabelled `inputs/traffic.jsonl` (each input is a gap input with probability beta, else an ordinary input of D). Built to PREREG_M1_SYNTH section 8:

| Prereg item | Where |
|---|---|
| 1 symptom withdrawn | no `inputs/symptom.jsonl`, no `space.json`; `TASK.md` asks for ranked sites and traffic ids, not a repair |
| 2 traffic, beta realised on it | `--beta` and `--traffic-n` required (no defaults); `beta_est` in the key is the mass realised on the traffic (`beta_est_repair_variant` is the old figure) |
| 3 L | `--with-labels --n-labels N`: a seeded subsample of the traffic, joined by id; N is the harness's (64 in the prereg), required |
| 4 S | `--with-spec`: `SPEC.md` lists every branch of the oracle engine in one uniform list, none marked. Under `--with-spec` only, `docs/constants.md` is also written (it lists every oracle site, so without S it would name the planted one by set difference) |
| 5 strata, decoys | key: `stratum` (abstain, relabel, mixed, from the 200 companion gap inputs), `relabel`, `decoys_supported: false` (no declared-limit decoys exist in M3-D). **Relabel mode** (`--relabel-share`, default 0 = abstain-only as before): with that probability per task (seeded) the engine has a default class and every failed check, unknown type and handler fall-through answers it instead of None, so with the capability knocked out T answers a wrong identified label; default engines and bundle hashes are unchanged |
| (g) | key: `beta_true`, `beta_est` (realised on the traffic), `M` (sites of the oracle's engine), `site_masses` (per site: traffic share of the kind that reaches it), `beta_prime_nongap`, `beta_prime = max(beta, beta_prime_nongap)` |
| 6 scoring | `score_discovery.py`: `score(ranked_sites, cluster_ids, key)` gives cluster overlap (Jaccard, precision, recall) and site top-1, hit@k, precision against `gap_site_lines` and `gap_input_ids`; it reads the key, so it is sealed with it |
| 7 V-tests | `discovery_selftest.py` (V1, V4, V5, V11, V12); V7 is the generator's own, unchanged (same draw). Results: `results/discovery_selftest_dev200.json` |

Gap inputs of the traffic are drawn from D's own sampling process conditioned on reaching the gap (rejection), not by the constructive gap sampler. The key is drawn only among the keys feasible in every dispatch style (`--no-decorrelate` restores the public draw), so the key is independent of dispatch style.

`docs/ENGINE.md` is regenerated without a kind that `engine.py` no longer mentions.

**Held-out custody (`--family-salt`).** `m3_common.py` makes S and D from public constants, as before. The H set as those constants define it is **burned: public**: part H is refused without a salt, a development tool can opt in with `allow_burned_public_h()` (the self-tests do), and what it builds is marked `h_status: "burned: public"` and is never decisive. With a salt (the protocol falsifier's, never committed) H tasks take their words from 400 words generated from the salt, none of them a public word, and their family choice and seeds from the salt; S and D are identical under any salt, and the key records only the salt's sha256.

    python3 discover.py --condition E1 --stage 1 --index 3 --seed 5 --beta 0.02 --traffic-n 2000 --out DIR [--with-labels --n-labels 64] [--with-spec] [--part H --family-salt SALT]
    python3 -B -m unittest tests/test_discovery.py      # 11 tests, about 45 s
    python3 discovery_selftest.py --n 200 --beta 0.02 --traffic-n 2000
