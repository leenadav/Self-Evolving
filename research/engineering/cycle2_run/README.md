# Cycle 2 run kit (arms 0, K and P0 on the IKEv2 notify-arm space)

Author: Engineer. Status: **ready except for the inputs marked MISSING**. The falsifier runs P0 and the arms. The Engineer does not run or steer any arm (D-059), because the Engineer has read the post-hoc localisation.

| File | What it is |
|---|---|
| `cycle2_run_config.json` | the harness config, with every frozen hash that exists; each missing input is a `MISSING: <owner>: <what>` string |
| `launch_cycle2.sh` | the operator launcher: refusal checks, then a fixed run order, then an index of the runs |
| `make_bundles.py`, `bundles/` | the harness-format K and P0–P4 bundle directories, built from the converter's output without changing any file |

## Frozen values already in the config

| Item | Value | Source |
|---|---|---|
| Proposer v2 | `053af32e…e56b` | `blind_proposer/FREEZE.md` |
| Space | `space.json` `1e6bee80…731a` (2,613 candidates). The tagger checks this hash itself. | `space_c2/SPACE_FREEZE.md` (D-072) |
| Tagger v2 | `fb8a0f17…6c27f8` | `space_c2/TAGGER_V2_FREEZE.md` |
| Taxonomy | `c47380ba…04138` | `taxonomy/TAXONOMY_FREEZE.md` |
| obs.jsonl | `rerun_failures: true` (the falsifier requires it for K5) | #109 |
| Budgets (PI, 01:13 UTC) | at most **2,613 checks** per run (the whole space), **S7 cap 0**, wall **2 h** per run; CPU 2 h and 8 GiB address space as backstops | coordinator relay of the PI |
| Bundles | built from `theory/prior_export/cycle2_bundle`, whose MANIFEST is `aab3c462…` (D-079T). Harness bundle hashes: K `f681de31…`, P0 `da006e0c…`, P1 `fba37dd9…`, P2 `6f7c684e…`, P3 `2d3ca2b3…`, P4 `a82240f2…`. All are empty, so K and every placebo equal arm 0 by construction. | `make_bundles.py` |
| Forbidden set | the post-hoc K1 names, hashes and markers | the harness example config |

## Still missing, and whose it is

| Input | Owner |
|---|---|
| `falsifier_gate check`, the S1–S6 command | falsifier |
| `TASK.md` holding the `proposer-space` block of `space.json`, and its hash | falsifier and PI |
| Pinned D0 binary hash; open S_learn manifest hash | falsifier |
| At least 10 seeds, the same list for every arm | falsifier |
| Container image digest | operator |

## Running it

1. **Dry run.** Run `sh launch_cycle2.sh CONFIG ROOT --preflight-only`. It goes through every step up to the launch, for every arm and seed: the bundle check, input staging, the proposer, task and tagger hashes, and the preflight. It starts no arm process.
2. **Real run.** Run `P0_REPORT=<falsifier's P0 pass report file> P0_REPORT_SHA256=<its sha256> sh launch_cycle2.sh CONFIG ROOT`, as root.
   - **When it refuses:** it is not root, a `MISSING` value is left, the P0 report file is missing or does not hash to `P0_REPORT_SHA256`, or there are fewer than 10 seeds.
   - **Run order:** seed-major, with the config's arms in config order within each seed: 0, K, then P0. Nothing is chosen or skipped.
   - **Records:** every run appends to `ROOT/cycle2_index.jsonl`, with its arm, seed index, exit code and log directory. The first line records the config hash, the harness hash, the P0 report hash and the mode.
3. **Outputs.** Each run's log directory holds `summary.json` and `obs.jsonl`. The primary measure is `primary_checks_to_first_pass`. A run that reaches the 2,613-check cap without a pass is marked `censored_at_check_cap`.

## Harness changes in this PR

- **`budget.max_checks`.** This is the check cap. Checks beyond it are refused, not counted, and logged. The summary records the cap and whether the run was censored at it.
- **`--seed-index` and `--preflight-only`** on the `run` command.
- **A fix:** an S_learn manifest with no open row used to crash input staging, and now stages an empty set.
- **Example config:** its `visible_roots` is now empty. Since #106, visible roots are mounted read-only into the arm's jail, so the old `/root`, `/home` and `/mnt` entries would have exposed host data to the arm.

The self-test covers all of these: `arm_harness self-test: ok`.

## Dry run done here

I made stand-ins for the MISSING inputs only: a dummy D0 file, a stand-in TASK.md, an empty S_learn manifest, 10 dummy seeds and `/bin/false` as the gate. Everything else was the real frozen file: proposer v2, tagger v2, `space.json`, the taxonomy, and the real K and P0–P4 bundles from `bundles/`.

`launch_cycle2.sh --preflight-only` gave **PREFLIGHT OK for 70 of 70 arm and seed pairs** with all seven arms, and 30 of 30 with the cycle-2 arms 0, K and P0 in this container. No arm process ran.

Without a P0 hash the launcher refuses. With the committed config it refuses and lists the MISSING items.

## Bundles (D-079T)

**Why the bundles are rebuilt.** The converter's `MANIFEST.json` (`aab3c462…`) lists every file by sha256 and covers K and all five placebos at once. The harness checks a bundle differently:
- it needs one directory per arm;
- that directory's manifest must have the form `{"items": {ITEM: {"files": {...}}}}`;
- the manifest is checked by its canonical hash.

**What `make_bundles.py` does.**
1. It checks the converter manifest's hash.
2. It checks every file against that manifest.
3. It copies the files unchanged: K takes the top-level `k2`, `k3` and `k5` priors, and each Pj takes the files under `Pj/`.
4. It writes one harness manifest per arm, recording the converter manifest hash it came from.

`python3 -B make_bundles.py --self-test` checks that a changed file is refused.

**Placebo arms.** Cycle 2 runs a single placebo, P0, on the falsifier's #119 review. All five placebos are empty, and they are byte-identical in proposal order, so P1 to P4 would only repeat P0. The prereg's median over five placebos applies from cycle 3, when K is non-empty. The P1 to P4 bundles stay in `bundles/` for the record. With 10 seeds, the run is 3 arms × 10 = 30 harness runs, each at most 2 h.

## Operator inputs filled (D-080, PR #120)

| Item | Value |
|---|---|
| Gate | `falsifier_gate.py` `70028862…`, run as `env FGATE_HOME=… FGATE_GOBIN=… python3 -I -B falsifier_gate.py check CANDIDATE` |
| TASK.md | `909b8c36…`. Its `proposer-space` block equals `space.json` `1e6bee80…`, which I checked. |
| D0 binary | `fa75138c…` |
| S_learn manifest | `0d66188a…` |
| P0 report | `a2f26027…`, recorded under `p0_report` and passed to the launcher as `P0_REPORT` and `P0_REPORT_SHA256` |
| Seeds | 12 seeds, the falsifier's list |
| Image slot | `61332de8…`. **This is a disclosed substitute.** It is the operator's environment fingerprint, because no OCI digest is readable. Before every launch, the launcher checks `env_fingerprint.sh` against its hash `93f6e8cd…` (#120), runs it, and refuses on a mismatch. |

**Gate hash.** Before any run, in both modes, the launcher checks every file in `check_cmd_sha256` (`falsifier_gate.py` `70028862…`). It refuses if a file is missing, if its hash differs, or if `check_cmd` does not run that file.

**Preflight dry run (config-only change).** I took `falsifier_gate.py`, TASK.md and the P0 report from #120, and each matched its config hash. The D0 binary and the S_learn manifest are the operator's data files and are not committed, so they were stand-ins. Result: **PREFLIGHT OK on 36 of 36** (arms 0, K and P0 × 12 seeds). No arm process ran.

**Launcher checks, tested.** Each of these is refused before any run: a wrong gate hash, a wrong `env_fingerprint.sh` hash, and a fingerprint that differs from the config.

The script's own fingerprint in this container is `67029191…`, not the operator's `61332de8…`. So the committed config is refused here, which is correct. The dry run above used a copy of the config that carried this container's own fingerprint: the launcher reported the gate pinned and the fingerprint matching, and PREFLIGHT OK on 36 of 36.
