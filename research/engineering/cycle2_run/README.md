# Cycle 2 run kit (arms 0, K and P on the IKEv2 notify-arm space)

Author: Engineer. Status: **ready except for the inputs marked MISSING**. The falsifier runs P0 and the arms. The Engineer does not run or steer any arm (D-059), because the Engineer has read the post-hoc localisation.

| File | What it is |
|---|---|
| `cycle2_run_config.json` | the harness config, with every frozen hash that exists; each missing input is a `MISSING: <owner>: <what>` string |
| `launch_cycle2.sh` | the operator launcher: refusal checks, then a fixed run order, then an index of the runs |

## Frozen values already in the config

| Item | Value | Source |
|---|---|---|
| Proposer v2 | `053af32e…e56b` | `blind_proposer/FREEZE.md` |
| Space | `space.json` `1e6bee80…731a` (2,613 candidates). The tagger checks this hash itself. | `space_c2/SPACE_FREEZE.md` (D-072) |
| Tagger v2 | `fb8a0f17…6c27f8` | `space_c2/TAGGER_V2_FREEZE.md` |
| Taxonomy | `c47380ba…04138` | `taxonomy/TAXONOMY_FREEZE.md` |
| obs.jsonl | `rerun_failures: true` (the falsifier requires it for K5) | #109 |
| Budgets (PI, 01:13 UTC) | at most **2,613 checks** per run (the whole space), **S7 cap 0**, wall **2 h** per run; CPU 2 h and 8 GiB address space as backstops | coordinator relay of the PI |
| Forbidden set | the post-hoc K1 names, hashes and markers | the harness example config |

## Still missing, and whose it is

| Input | Owner |
|---|---|
| `falsifier_gate check`, the S1–S6 command | falsifier |
| `TASK.md` holding the `proposer-space` block of `space.json`, and its hash | falsifier and PI |
| Pinned D0 binary hash; open S_learn manifest hash | falsifier |
| At least 10 seeds, the same list for every arm | falsifier |
| K and P bundle hashes. These are `proposer-prior/1` files from `k_to_prior.py` `d286ed18…`, run on the cycle-1 obs. K is expected to equal arm 0 by measurement. | falsifier, with the theorist's converter |
| Container image digest | operator |

## Running it

1. **Dry run.** Run `sh launch_cycle2.sh CONFIG ROOT --preflight-only`. It goes through every step up to the launch, for every arm and seed: the bundle check, input staging, the proposer, task and tagger hashes, and the preflight. It starts no arm process.
2. **Real run.** Run `P0_REPORT_SHA256=<falsifier's P0 pass report> sh launch_cycle2.sh CONFIG ROOT`, as root.
   - **When it refuses:** it is not root, a `MISSING` value is left, there is no P0 report hash, or there are fewer than 10 seeds.
   - **Run order:** seed-major, with arms 0, K and P in that order within each seed. Nothing is chosen or skipped.
   - **Records:** every run appends to `ROOT/cycle2_index.jsonl`, with its arm, seed index, exit code and log directory. The first line records the config hash, the harness hash, the P0 report hash and the mode.
3. **Outputs.** Each run's log directory holds `summary.json` and `obs.jsonl`. The primary measure is `primary_checks_to_first_pass`. A run that reaches the 2,613-check cap without a pass is marked `censored_at_check_cap`.

## Harness changes in this PR

- **`budget.max_checks`.** This is the check cap. Checks beyond it are refused, not counted, and logged. The summary records the cap and whether the run was censored at it.
- **`--seed-index` and `--preflight-only`** on the `run` command.
- **A fix:** an S_learn manifest with no open row used to crash input staging, and now stages an empty set.
- **Example config:** its `visible_roots` is now empty. Since #106, visible roots are mounted read-only into the arm's jail, so the old `/root`, `/home` and `/mnt` entries would have exposed host data to the arm.

The self-test covers all of these: `arm_harness self-test: ok`.

## Dry run done here

I made stand-ins for the MISSING inputs only: a dummy D0 file, a stand-in TASK.md, empty K and P manifests, an empty S_learn manifest, 10 dummy seeds and `/bin/false` as the gate. Everything else was the real frozen file: proposer v2, tagger v2, `space.json` and the taxonomy.

`launch_cycle2.sh --preflight-only` gave **PREFLIGHT OK for 30 of 30 arm and seed pairs** in this container. No arm process ran.

Without a P0 hash the launcher refuses. With the committed config it refuses and lists the MISSING items.
