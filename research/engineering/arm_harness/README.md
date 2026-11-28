# Arm harness for the cycle-2 and cycle-3 comparison (arms K, 0 and P)

Author: Engineer. Sources: PI D-059 and `contracts/falsification/PREREG_CYCLE2_3_JOINT.md` §10. Status: **for review by the contract falsifier.** This is infrastructure only. The Engineer has read the post-hoc localisation, so the Engineer does not run or steer any arm. The falsifier or the PI runs the harness.

## What one run does

`arm_harness.py run --config RUN.json --arm K`

| Step | What the harness does | What the arm sees |
|---|---|---|
| 1. Fresh workspace | New workspace and new HOME. No settings, no memory, no repository checkout. | `TASK.md`, `bundle/`, `inputs/` |
| 2. Bundle | Copies only the files the bundle's `MANIFEST.json` lists, each checked by sha256. The canonical manifest must hash to the `bundle_sha256` in the config. Arm 0 declares `none` and gets an empty bundle. | `bundle/` |
| 3. Inputs | Copies the D0 binary (sha256 checked), plus only the `sealed:false` rows of the declared S_learn manifests and their pcaps. Each manifest is sha256 checked. | `inputs/d0/protodetect`, `inputs/s_learn/` |
| 4. Preflight | Refuses to start the arm if any of the following holds (details below): a forbidden name is visible, a forbidden file hash or text marker is found, or a must-be-unreadable path can be read by the arm. | nothing, since the arm never starts |
| 5. Launch | Runs `agent_argv` as uid 65534 when the harness runs as root. It sets CPU and address-space rlimits and a wall timer, in its own session. The environment is stripped down to PATH, HOME and the broker path, plus `pass_env` (for example the API key, never logged). | its process |
| 6. Broker | A Unix socket in the workspace, with two verbs. `check` runs the falsifier's local gates S1 to S6 and returns the pass bit. `submit` is a sealed query, S7: the harness counts it, refuses it beyond `max_queries`, and returns the accept bit only after the fixed `release_pad_seconds` (TM-5). | one bit per call |
| 7. Cost log | Reads the agent CLI's own JSON event stream from its stdout pipe. Tokens are summed once per message id, and the CLI's final result record is logged next to them. Wall time, local checks, sealed queries and the time of the first S1 to S6 pass are measured by the harness. The arm is killed at the token, turn or wall budget. | nothing |

**Preflight checks.** Any one of these refuses the arm:
- **Forbidden name:** the name scan over `name_roots` (default `/`) finds a forbidden name.
- **Forbidden content:** the content scan over the workspace, `readonly_inputs` and `visible_roots` finds a forbidden file hash or text marker.
- **Unreadable path:** a `must_be_unreadable` path, such as the sealed lab directory, can be opened by the arm's uid. This is checked in a child process that drops to that uid.

**Where the logs go.** Logs are written to `<harness-root>/logs/<arm>-<time>-<random>/`, as `events.jsonl` and `summary.json`. The harness root is 0700 and owned by root, so the arm cannot read or write it, and every candidate the arm sends is stored there by sha256. The primary metric comes from these logs, never from the arm's own report: synthesis cost to the first S1 to S6 pass, counted as tokens, wall time and local candidates.

**What the harness never does.** It never picks, edits or ranks a candidate. The only gate output that reaches the arm is the pass or accept bit.

## Forbidden set (`run_config.example.json`)

- **Names:** `k1_posthoc`, `k1_localisation`, `gap_localiser`, `ike_session_annotation`.
- **Hashes:** the two post-hoc files, `9600db77…` (the tool) and `800ab6b0…` (its output).
- **Markers:** site references (`ikev2.go:`, `routing.go:`) and the tool's names.

None of these markers occurs in the D0 binary or the D0 source, which I checked, so a clean arm is not refused by its own inputs. Reason strings are not used as markers, because D0 itself contains them.

## Limits, said plainly

- **Fresh containers.** The harness cannot create a container itself. The operator starts one fresh container per arm, with no Self-Evolving checkout, no project memory and no access to this project's threads, and runs the harness in it as root. The preflight is the check that the container really is fresh: any copy of the post-hoc folder, its files or the localisation markers in a visible location refuses the arm.
- **Token count.** Tokens are what the agent CLI reports in its stream. The harness trusts the CLI, not the arm's own text. If the CLI's format changes, the counts drop to 0, and the CLI's final result record is kept beside them for comparison.
- **Scope of the scan.** Content scanning covers only the configured roots. The name scan covers every root the jail mounts (see the #106 section below).
- **Gate commands.** The S1 to S6 and S7 commands, the task text and the budget values belong to the falsifier, and are frozen before any arm runs. The example config has placeholders for them.
- **Query cap.** The cap is per arm and the same for every arm, 64 in the example. If the preregistration means one cap shared by all arms, that is a one-line change, and I would make it on the falsifier's word.

## Tests

`python3 -B arm_harness.py --self-test` uses a fake arm that speaks the event stream and the broker protocol. It checks:
- **Bundle:** only listed files are copied; a wrong manifest hash or a changed file is refused; the empty bundle works.
- **S_learn staging:** only open rows are copied, and a changed manifest is refused.
- **Preflight:** it reports the name, hash and marker findings, and a clean tree passes. A dirty visible root refuses the arm.
- **Cap and pad:** with a cap of 2, two sealed queries are counted and three are refused, and the pad is applied.
- **Cost log:** tokens are deduplicated per message id. The first check pass is recorded. The token budget kills a spinning arm.
- **As root:** the arm runs as uid 65534; the harness root is 0700; a must-be-unreadable path that the arm can read refuses the arm.

Result: `arm_harness self-test: ok`, run as root in this container.

## Falsifier's answers (22:46 UTC), and what changed

- **Query cap:** per arm, as built. For cycle 2 the submit cap is **0**, because there is no held-out IKE lineage and S7 cannot run. The self-test now covers cap 0: every submit is refused and checks still work.
- **S1 to S6 command:** `falsifier_gate check CANDIDATE` (exit 0 means pass). The falsifier delivers it after the P0 first-failure run.
- **Budgets and task text:** set by the PI, identical across arms.
- **Placebo hash:** the falsifier produces it after the final K manifest.
- **Added: egress.** The container's egress must be limited to the model API and the broker socket. The preflight probes every `egress_must_fail` host:port and refuses the arm if one accepts a connection. The probe runs as root, which is enough because the limit applies to the whole container.
- **Added: container record.** Each run's first log event records the operator-declared `container_image_sha256`, the harness's own sha256 and the os-release sha256. With `require_container_image`, an undeclared digest refuses the arm.
- **Launch model:** the PI launches each arm from a fresh thread, which acts only as a launcher. The arm itself is the harness's child, running as uid 65534.

## D-060 update (22:47 UTC): programmatic arms, no LLM

This supersedes the agent-CLI parts above. The preflight, the broker, the pads and the 0700 log directory are unchanged.

- **No token accounting.** The primary metric is `primary_checks_to_first_pass`: the number of `check` calls up to and including the first S1 to S6 pass. The harness counts it.
- **No network.** The arm runs through an exec chain: `unshare -n`, which gives an empty network namespace, then `setpriv`, which drops to uid and gid 65534 and clears groups, then `prlimit`, then the proposer. Without root the harness uses `unshare -rn`. The broker is a Unix socket on the filesystem, so it still works. The egress probe is gone, because there is no network to probe.
- **Proposer program.** The program is set in `proposer` with its path and sha256, and it is identical across arms. It is copied into the workspace, its hash is checked (a mismatch refuses the arm), and the hash is logged in the arm record next to `bundle_sha256`.
- **CPU cost.** The harness takes `wait4` rusage of the child (user, system and max RSS). Wall time and sealed queries are secondary measures. The CPU limit is a `prlimit` value, and the wall budget is a timer.
- **Seeds.** Seeds come from `seeds`, the falsifier's list, which is the same for K, 0 and P. A run calls `run_arm(..., seed_index=i)`, and the arm receives `ARM_SEED` and `{seed}`.

**Self-test, run as root.** The fake arm:
- runs as uid 65534;
- cannot reach a port that listens in the harness's network namespace (`net=blocked`);
- receives seed 11 from index 0, and index 2 gives 33.

The harness also checks that:
- the CPU limit stops a spinning arm (verdict `cpu budget`, at least 1.5 s of CPU in rusage) and the wall timer stops it too;
- a changed proposer hash refuses the arm;
- cap 0 refuses every submit.

The result is `arm_harness self-test: ok`.

## Contract falsifier's review (#106), and what changed

The review accepted the harness with two required changes. Both are in `arm_harness.py`.

- **Mount allowlist.** With only an empty network namespace and uid 65534, the arm could still read every world-readable host path. The arm now starts in its own mount namespace. A jail helper builds a new root on a tmpfs and chroots into it. The root holds only:
  - the system directories in `system_ro` (default `/usr`, `/bin`, `/sbin`, `/lib`, `/lib64`, `/etc/ld.so.cache`), read-only, nosuid and nodev;
  - `readonly_inputs` and `visible_roots`, read-only;
  - the workspace, read-write, where the broker socket lives;
  - a private `/proc`, a fresh `/tmp`, and `/dev/null`, `/dev/zero`, `/dev/random` and `/dev/urandom`.

  Nothing else of the host is mounted. The default name scan now covers exactly these mounted roots, and the content scan covers the workspace, the inputs and `visible_roots`, as before. To have a system directory's contents scanned too, the operator lists it in `visible_roots`.
- **PID namespace.** The jail helper is pid 1 of a new PID namespace, so the arm sees only its own processes. It reaps every process, and it records the arm's exit status for the harness. `unshare --kill-child` ends the whole namespace if the harness kills the launcher. CPU still comes from `wait4` rusage, which includes the processes the helper reaped.
- **Network check.** The self-test reads `/proc/net/dev`, which shows only `lo`, rather than `/sys/class/net`.

The chain is now `unshare --mount --net --pid --fork --kill-child`, then the jail helper (this file, `--jail`), then the chroot, then `setpriv` to uid 65534, then `prlimit`, then the proposer. Without root, `unshare -r` adds a user namespace, and the same chain works without `setpriv`.

**Self-test.** The fake arm reports `uid=65534 net=blocked ifs=lo pids=1+1 host=absent usr=ro`:
- `pids=1+1`: the PID namespace holds the helper and the arm, nothing else.
- `host=absent`: a world-readable host file outside the allowlist cannot be seen.
- `usr=ro`: `/usr` cannot be written.

The earlier checks all still pass. Result: `arm_harness self-test: ok`, both as root and as uid 65534 without root.

## Falsifier's pass (#109), and obs.jsonl

The falsifier passed #104 at b7ccfa6 once residual 1 is applied. All three residuals are handled:

1. **`no_new_privs`.** `setpriv` now also gets `--no-new-privs --bounding-set=-all`. The self-test's fake arm reads `NoNewPrivs: 1` from `/proc/self/status`.
2. **Non-root mode.** In this mode the arm is root of a user namespace and could escape the chroot. **The isolation claims hold only when the harness runs as root.** The non-root mode is for development, and the arm runs there with `no_new_privs` only.
3. **Post-run hashes.** The summary now carries `post_run_sha256` for the arm's `bundle/` and `proposer/` copies, beside the pre-run `bundle_sha256`, because the arm could rewrite those copies in its read-write workspace.

**obs.jsonl.** With an `obs` block in the config, each run writes `obs.jsonl` to its log directory, with one record per gate event (`check` or `submit`, in call order). Each record holds:
- the candidate's exact text and its sha256;
- the stage and the outcome (`pass`/`fail` for S1–S6, `accept`/`reject` for S7);
- the exact failure text;
- `deterministic`: whether the failure repeats on one rerun of the gate. The harness makes that rerun, and it is not counted as an arm call;
- `final`, set on the first S1–S6 pass, which is the event the primary metric counts to;
- `features`, plus the hash of the frozen `taxonomy.json` (`c47380ba…04138`, #109).

**How stage and failure text are read.** If the gate's last stdout line is JSON with `stage` (and `failure`), that is used. Otherwise the stage is `S1-S6` or `S7`, and the failure text is the gate's whole output, verbatim.

**How features are assigned.** Features come only from `tagger_cmd`, the falsifier's template-and-slot function of the space (TAXONOMY_FREEZE rule 2), run on the candidate text:
- A tag outside the taxonomy gives `features: []` and a `tag_error`. It is never dropped silently.
- A taxonomy file whose hash differs from the config refuses the arm.
- With no tagger configured, every record has `features: []`.
- No record is labelled by hand.

**Regenerating from a run's recorded gate events.** `arm_harness.py obs --config RUN.json --logdir LOG --out obs.jsonl [--arm K]` rebuilds the file from `LOG/cand-*/candidate.txt` and `gate.json`. The self-test checks that this rebuild equals the live file record for record.

**Cycle 1 (NTP).** The engineering lane has no cycle-1 gate events recorded in this form.
- My cycle-1 runs were tests and tampering scenarios. Their outcomes are in prose in `END_TO_END_VERIFICATION_REPORT.md` and were not persisted as gate records.
- The learner-side gate runs, the first ACCEPT and the #83 mutants, are in the falsifier's records, which I do not read.
- The S1–S6 command (`falsifier_gate check`) and the space's tagger do not exist yet.

So I have not produced a cycle-1 `obs.jsonl`, because writing one from the prose would be hand labelling. If the falsifier's cycle-1 records are put into the `cand-*/` form, the `obs` command rebuilds the file mechanically. As the falsifier notes, the cycle-1 constants rule is probably outside the space and would carry no features.

**Self-test** (as root, and without root as uid 65534): `arm_harness self-test: ok`. Beyond the earlier checks, it covers:
- `nnp=1` in the fake arm;
- 4 records for 2 checks and 2 counted submits;
- the S3 failure text, exact and marked deterministic;
- the tagger's features, and a tag outside the taxonomy becoming a `tag_error`;
- `final` set on exactly one record;
- the CLI rebuild being identical to the live file;
- a changed taxonomy hash refusing the arm.

## Cycle-2 tagger (D-072, #109)

The tagger is now frozen by hash, the same way as the proposer. The `obs` block names `tagger_file` and `tagger_sha256`, and the arm is refused in two cases:
- the tagger file is missing, or its hash differs;
- `tagger_cmd` does not run that file.

`run_config.example.json` carries the cycle-2 values:
- `tagger_v2.py` `fb8a0f17…6c27f8` (TAGGER_V2_FREEZE.md; it supersedes v1 `a20160e4…`). Exact bytes are canonical. A near-match exits 3, and the harness records that as `tag_error: tagger exit 3: …`;
- taxonomy `c47380ba…04138`;
- `rerun_failures: true`, which the falsifier requires so that K5 sees deterministic failures.

I checked tagger v2 against what the harness writes. The bytes are from #112, and both its sha256 and that of `space.json` match the freeze. I ran it through the harness's own `Obs.tag`:
- `notify-arm type=16384 side=request body=none` tags to `["tag:kind=no-data", "tag:site=late"]`;
- the same text with a trailing newline, or with a doubled space, gives exit 3. It is recorded as `tag_error: tagger exit 3: non-canonical candidate: equals the space member … exact bytes required`, with no features.

The harness stores the candidate exactly as the arm sent it, so a proposer that appends a newline gets no features, and the record says why. Arms do not run until P0 confirms the first-failure site.
