# Arm harness v2 (M1 to M5)

Author: integration engineer. Sources: `research/experiments/m1_discovery/PREREG_M1_M2_OUTPUT_AND_SCOPE.md` (#136) §2,
§3 and §6; the revised plan, section 8. Status: **for review by the contract falsifier** (provenance and steering are
audit inputs). It is infrastructure only. The falsifier or the PI launches runs, never a builder.

`harness_v2.py` runs every system the same way: the hybrid, the deterministic pipeline, the coding-agent baselines and
the trivial baseline get the same jail, caps, tools and logs. It keeps the v1 isolation of `arm_harness.py`
unchanged and imports it:
- fresh mount, network and PID namespaces;
- a chroot holding only an allowlist;
- uid 65534 with no_new_privs and an empty bounding set;
- rlimits;
- the preflight scans.

| Piece | What it does |
|---|---|
| **interface/1 adapter** | Writes `interface/manifest.json` (#136 §3) from an operator-written engine descriptor (`engine/1`, see `engine.example.json`) and the run's reference arm. **Only the allowed references are listed and mounted.** R-none gets `tests_docs`; R-label adds `labels`; R-spec adds `spec`; R-diff adds `second_implementation`; R-all gets all four (`DEFAULT_ARM_REFERENCES`, overridable as `arm_references`). A disallowed reference that lies inside a mounted root refuses the run. The manifest also lists the tools, the LLM base_url, the verifier broker and, for M2 arms (`writable_target`), a writable copy of the target. |
| **Steering log** | `steering.jsonl`: hash-chained JSON lines that only the harness writes. They record the start (hashes of config, engine, manifest, arm program, harness files and every tool), every message delivered to the arm (`harness_v2.py steer --logdir DIR --message TEXT`, which also drops it into the arm's `ARM_INBOX`), every restart of the same run id, and any change to the run config or engine descriptor before the end. Any `message`, `restart` or `config_change` entry makes the run **invalid**. |
| **Provenance manifest** | `provenance.json`: every file the arm's processes open or execute, traced with strace inside the jail, with ops, sha256 and class. **interface** is listed by the manifest (target, inputs, allowed references, the manifest, the target copy). **arm_program** is the frozen system under test. **system_generated** is written during the run, or /proc, /dev, /tmp. **platform** is the OS and the declared toolchains. **researcher_authored** is anything else mounted, which makes the run **invalid**. Failed opens are kept as attempts. |
| **Metered LLM access** (`llm_gateway.py`) | The arm has no network. `LLM_BASE_URL=http://127.0.0.1:PORT` in the jail is relayed byte for byte to the harness's gateway on a Unix socket. The gateway holds every key (`key_env`), so the arm never sees one. Routes are `/<provider>/v1/messages` (Anthropic-style), `/<provider>/v1/chat/completions` (OpenAI-style) and `/<provider>/v1/models`. Streaming and non-streaming both work, and tools pass through. For an OpenAI-style stream, `include_usage` is injected. Any compatible endpoint is a provider, hosted or local (`"local": true`: usd 0, plus wall and CPU seconds of the server process from `pid_file`). Stub providers are for tests. |
| **Metering record** | `llm_calls.jsonl` holds, per call: provider, requested and returned (dated) model id, input / cached-read / cache-write / output tokens, usd from the pinned price table, wall seconds, HTTP status and the sha256 of both bodies. The full bodies go to `llm/NNNNNN.request|response`, in the harness log only. A model without a price is refused (400). Once the run's `tokens` or `usd` cap is reached, the next call gets 429 `budget_exhausted`; at most the one call in flight overshoots, and it is logged. |
| **Verifier** | The v1 broker (`ARM_BROKER`) is used unchanged: `check` returns the S1 to S6 pass bit, and `submit` returns the S7 accept bit under `max_queries`. |
| **Tools** | Every name in `tools` must resolve on the arm's PATH inside a mounted platform root. Path and sha256 go into the start entry, so the tool set is the same, on record, for every arm. |

**Decisive runs** (`"decisive": true`, the default) refuse to start without root, without provenance, or without a
pinned `engine_sha256`. A development run (`"decisive": false`) is never valid. These fixes follow the contract
falsifier's review of #139:

| Review item | Fix |
|---|---|
| B1 | A run without a provenance trace is never valid. |
| B2 | strace runs with `-q`, not `-qq`, so its exit lines are kept. A trace without the root process's `+++ exited` line is incomplete and invalid. |
| B3 | Staged workspace files are hashed at start. A workspace file read without an earlier in-jail write (open for writing, rename, link, symlink or mkdir target) is researcher_authored. So is a staged file whose content changed and which the arm did not write. |
| B4 | Each interface root (target, inputs, allowed references, executor files) is hashed at start (`interface_roots` entry) and again at the end. A change is a `config_change` intervention. A read file whose content differs from the start snapshot is researcher_authored. |
| B5 | Decisive runs need root. Paths through `/proc/<pid>/root`, `cwd` or `map_files`, and opened fds that resolve outside the jail root, are researcher_authored. |
| N1 | The steering log must end with `end`; a missing log is invalid. The summary carries the steering head (seq, entry hash). |
| N2 | `ledger.jsonl` in the harness root gets one line per run start and end, with the steering head. A start already in the ledger for the same run id is a restart, even if its log directory was deleted. |
| N3 | io_uring, the new mount API, open_by_handle_at and mount calls are traced. Any use of them after the chroot invalidates the run. |
| N4 | The tool set is recorded with sha256 in the start entry, for the falsifier to check against the freeze list. |

## interface/1 adapter for the real engine (`lab_engine_adapter.py`)

This is an operator tool and part of the harness. Its output is what `engine/1` points at. It has two steps.

- **`inputs`** copies the lab sessions of the listed manifests, each pinned by sha256.
  - It takes **sealed:false rows only**. Sealed or unmarked rows, and any manifest or path whose name contains sealed, held_out, custody, handoff or baseline, are refused or skipped.
  - Each session goes to `OUT/inputs/<token>`, where the token is a fresh random 128-bit hex string. Ids and paths encode nothing (CF-11).
  - It writes `index.jsonl`, sorted by token. It writes `refs/labels.jsonl` (`{input_id, label}`), with the label rendered from the lab row by `--label-template`; the default is the server and client software with their versions, i.e. "which software produced each flow".
  - The token-to-row mapping goes to a private directory the arm never sees.
- **`target`** prepares one target tree.
  - It exports one commit with `git archive`, so no `.git` and no history reach the arm (history is the G-HIST key).
  - It builds the executor with the pinned Go: `-trimpath`, GOTOOLCHAIN=local, GOPROXY=off, vendored, CGO off. The tree is made read-only.
  - It writes `engine.json`. The executor argv has exactly one `{input}` element (rev 2). `tests_docs` is the tree root.
  - It records the commit, the tree hash, the binary hash and the build command in `BUILD.json`.
  - Each knockout or history commit is a separate `--name` against the same inputs.

The interface manifest gives each reference as its path string; this is what the frozen M1 pipeline (#137) reads.

**Plumbing smoke on the real engine.**
- **Setup:** D0 at 352b00c, built by the adapter in 12 s. 60 open rows from three open manifests. R-label arm, a decisive configuration as root.
- **Run:** the merged M1 pipeline (#137) inside the jail, under strace.
- **Result:** exit 0 and a `report.json` with schema `m1-report/1`, in 4 s wall. Provenance found 0 researcher-authored reads (482 interface, 7 arm_program, 95 platform, 190 system_generated). The only invalid reason was the intended restart of the same run id.
- **What it checks:** plumbing only. I did not look at or share the report's gaps.
- **Program directory:** the M1 freeze hash (`pipeline_sha256`) covers the top-level `.py` files and `LOCK.txt` only. A decisive arm gives `program_include: ["*.py", "LOCK.txt"]`, so `tests/` stays out of the jail (see "What of the arm program enters the jail" below).

**Validity.** `summary.json` has `valid`: the steering chain is intact with no intervention, the trace exists, and no researcher-authored file was read. Its `invalid_reasons` give the cause. Cost comes from the harness logs only: CPU from the child's rusage (strace overhead included, the same for every arm), wall time, the LLM meter and the broker counts.

**Commands**

```
python3 -I -B harness_v2.py run --config RUN.json --arm NAME [--seed-index N] [--harness-root DIR]
python3 -I -B harness_v2.py steer --logdir DIR --message TEXT
python3 -I -B harness_v2.py interface --engine ENGINE.json --reference-arm R-label --out manifest.json
python3 -I -B harness_v2.py --self-test        # as root, and as an unprivileged uid
python3 -I -B llm_gateway.py --self-test
python3 -I -B lab_engine_adapter.py --self-test   # needs go on PATH for the target step
```

**What I ran** (this container, 2026-11-29):
- Both self-tests pass as root and as uid 65534.
- A smoke run built the full target (`go build ./cmd/protodetect`) inside the jail. It used the pinned Go 1.27.4 (GOTOOLCHAIN=local, GOPROXY=off, vendored) on the writable target copy, under strace, and took 25 s wall. The result was `valid: true` with 0 researcher-authored files. bash, git, rg and the grep / sed / diff / patch / find tools all resolve.
- No hosted or local model was called. There is no LLM spend: Lee's budget is exhausted, so the pilot is deterministic only.

**Limits.**
- The provenance class of a mounted root is the operator's declaration (interface, platform, or neither), so the audit is only as good as the engine descriptor and `system_ro` / `tools_ro`.
- Interface roots and staged files are hashed at start and at end. A file swapped and restored before the end is not detected (accepted residual, contract falsifier review of #139).
- A decisive run whose config has an `llm` section is refused until the gateway audit (G1 to G4) is closed and merged; LLM-on runs then need a new audit.

## Gateway fixes from the contract falsifier's audit (G1 to G4)

| Item | Fix in `llm_gateway.py` |
|---|---|
| G1, unmetered streams | When the arm hangs up mid-stream, the gateway stops writing to it but keeps reading upstream to the end, so the provider's final usage is still metered. The record says `upstream drained for usage`. |
| G2, concurrent overshoot | Admission reserves each call's worst case: every request byte counted as a token, plus the output bound, priced. A call that would take used plus reserved past a cap is refused (429). The output bound is `max_tokens`: required for Anthropic-style requests, injected when absent for OpenAI-style ones, and capped at the provider's `max_output_tokens` (default 8192). Concurrency is capped at `max_concurrent` (default 2). |
| G3, network and knowledge bypass | Only allowlisted request fields are forwarded; anything else (`mcp_servers`, `container`, `betas`, ...) is refused. Only client-side custom tools (Anthropic) or `function` tools (OpenAI) are accepted, so server-side web search, code execution or file tools are refused. `n` must be 1. `anthropic-version` is pinned. `anthropic-beta` is sent only from a fixed per-provider `betas` list, never from the arm. The body is re-serialised from the checked object, and its hash is logged as `forwarded_sha256`. |
| G4, dated ids | Every hosted model in a price table must be a dated snapshot id. With `frozen_models` set, it must also be on that list. Aliases are rejected at config load. A local provider must name its `model_file`; the file's sha256 is checked against `model_file_sha256` when declared and recorded on every call and in `model_ids`. |
| G3, content | Message and system content blocks are checked too, including blocks nested in tool results. Only text, tool_use, tool_result, thinking and inline base64 images pass (Anthropic), and only text and `data:` URI images (OpenAI). URL, file_id and document sources are refused, so no provider, hosted or local, fetches for the arm. |
| Smaller | Requests over 4 MiB get 413, and a malformed Content-Length gets 400. |

The decisive-run guard in `harness_v2.py` stays until the falsifier has audited this head.
- strace sees file opens and execs, not reads through file descriptors the arm inherited (the jail passes none but stdio).
- The relay accepts any loopback connection inside the arm's own network namespace, which holds only the arm.

## Local provider (llama.cpp on 127.0.0.1)

`local_llm_server.sh DIR PORT THREADS` builds llama.cpp at tag b12798 (commit
98cc730cc8f8f798cf83d22c23a072c205b0e510), downloads Qwen2.5-Coder-7B-Instruct Q4_K_M, refuses unless its sha256 is
509287f78cb4d4cf6b3843734733b914b2c158e43e22a7f4bf5e963800894d3c (4,683,073,536 bytes), writes its own pid to
`DIR/llama-server.pid` and execs `llama-server` bound to 127.0.0.1 only. No code or data leaves the container.

Its role is narrow: internal helpers such as summarising code regions or proposing candidate value sets. It is never
the evolution engine's acceptance and never a researcher.

The gateway meters it as provider `local`: input, output and cached tokens, wall seconds, the server's CPU seconds
(from the pid file), usd 0, and `model_file_sha256` in every `llm_calls.jsonl` row and in `model_ids`.

Decisive runs with an `llm` section are refused unless every provider is `local` with a declared
`model_file_sha256`; hosted providers still need Lee's pilot card and a fresh gateway audit.

Measured on this 4-core, 15 GB container (CPU only, 4 threads):

| measurement | prompt processing | generation |
|---|---|---|
| llama-bench (pp512 / tg64) | 50.1 tok/s | 5.08 tok/s |
| through the gateway | 44.4 to 44.8 tok/s | 4.4 to 4.7 tok/s |

A 1,536-token prompt with 110 output tokens took 58.9 s wall and 225.7 CPU-s. Generation is above the 3 tok/s
floor, so no fallback to a 1.5B or 3B model is needed.

The gateway socket now lives in a short `/tmp/gw-*` directory (AF_UNIX path limit), and the in-jail relay socket is
bound before pid 1 forks while its thread starts only after the fork, so no thread exists across `os.fork`.
Smoke: a jailed arm got the reply "ready" from the 7B model, and the run was valid with 36 tokens in, 2 out and
2.11 CPU-s metered.

### Loaded-model identity (falsifier residual on #149)

The gateway hashes the model file on disk, which alone does not prove what the running server loaded. For every
local provider, the gateway now writes `local_servers.jsonl` next to `llm_calls.jsonl`, with a snapshot at the
gateway's start and one at its close. Each snapshot holds the server's pid and start time, its full
`/proc/<pid>/cmdline` with the `-m` path, the sha256 of `/proc/<pid>/exe`, and whether `/proc/<pid>/maps` maps the
very inode that was hashed. Every call also records `server_pid` and `server_start_ticks`. A decisive run needs a
`pid_file` for each local provider. The run is invalid if any of these holds:

- the identity is missing or unreadable;
- the `-m` path is not the hashed file;
- the hashed inode is not mapped, or the mapping shows "(deleted)";
- the pid, start time or executable hash changes between the start, any call and the end.

The self-test covers a swapped file, a restart, a server started on another file, and a missing pid file.
Smoke against the real server: start and end snapshots match (exe 3627b982…, the model inode is mapped), and the
run is valid.

Follow-up residuals from the contract falsifier's #150 review are now closed:

- **In-place overwrite.** The end snapshot re-hashes the model file as `model_file_sha256_now`. An overwrite that keeps the same inode makes the run invalid. The re-hash adds about 4 s to a run.
- **Server flags.** llama-server's argv must stay inside an allowlist (`SERVER_FLAGS`, `SERVER_SWITCHES`): the flags of `local_llm_server.sh`, with `--host` equal to 127.0.0.1 and numeric values. Anything else fails closed. That covers `--lora`, `--control-vector`, a draft model and any other model-altering flag.
- **Pinned build.** A decisive run needs `server_exe_sha256`, and `/proc/<pid>/exe` must equal it at every snapshot. The build uses `GGML_NATIVE`, so the pin is this container's build of b12798 (3627b982…). The script writes it to `DIR/llama-server.sha256`. It is not a cross-machine reproducible hash.
- **Environment.** Each snapshot also records the server's `LLAMA_*` and `GGML_*` variables from `/proc/<pid>/environ`. llama-server reads `LLAMA_ARG_*` variables as flags, which the argv check cannot see. So any `LLAMA_ARG_*` outside `SERVER_ENV_ALLOWED` (empty) makes the run invalid, and so does an environment that changes between snapshots.

## M1 interface input list (`interface_inputs.py`)

The protocol falsifier asked for this tool, which G-KO needs. `list` builds the exact set of M1 inputs, and `run` gives one answer per input for any engine build (D0 or a knockout).

The input set has two parts:

- **Lab captures.** Every `sealed:false` row of the lab manifests, as one input per distinct capture. Manifests with "sealed" in their name are never opened.
- **Replay cases.** Every frozen replay case.

On 2026-11-29 the list held 12,667 inputs, with sha256 10cf81ce…:

| part | count |
|---|---|
| distinct lab captures | 5,193 (covering 5,610 open manifest rows) |
| replay cases (protocol-detector 352b00c) | 7,474 |

The D0 answers have sha256 97df05d6…. All 50 single-case replays matched the full replay. The outputs live in `/mnt/project-files/engineering/interface_inputs/`.

That folder is mounted noexec, so `run` executes a local copy of `--engine`. Today M1's executor feeds only the captures; the replay cases reach it only as files in tests_docs.
- **Shared libraries.** Each snapshot hashes every executable file-backed mapping and every `.so` that the server maps, except the server executable itself, which has its own pin, reading through `/proc/<pid>/map_files` so a library replaced on disk is hashed as it was loaded. One digest over the sorted `[path, sha256]` pairs must equal the pinned `server_libs_sha256`, which decisive runs require.
  - A library outside the build directory or the system loader directories makes the run invalid, and so does a deleted library.
  - So does any `LD_PRELOAD` or `LD_AUDIT`. All `LD_*` variables are recorded.
  - `python3 llm_gateway.py --server-identity PID_FILE MODEL_FILE` prints the values to pin. This container's build maps 15 libraries, with digest d635e81b….
  - A static build (`-DBUILD_SHARED_LIBS=OFF`) would still load libc, libstdc++, libgomp and libssl dynamically, so the server is pinned by its mapped libraries instead.

## Rebuild entry for compiled targets (prereg rev 6, #160)

`lab_engine_adapter.py target` writes `rebuild` into engine.json.

- **The command.** `argv` is one command per language, never per target. For Go it is:

      env -i PATH=<GOROOT>/bin:/usr/bin:/bin HOME={cache}/home GOPATH={cache}/gopath GOCACHE={cache}/go-build \
        GOENV=off GOWORK=off CGO_ENABLED=0 "GOFLAGS=-mod=vendor -buildvcs=false" GOPROXY=off GOTOOLCHAIN=local \
        go -C {tree}/<module_dir> build -trimpath -o {out}/engine <package>

- **The received artifact.** The adapter builds the received artifact with this same command, outside the arm's writable area. It records the artifact as `received_artifact` with its `received_artifact_sha256`, and adds `toolchain_paths`, which the harness mounts read-only.
- **The candidate-diff allowlist.** `check-diff --tree T --diff D` (`diff_refusal`) implements the gate's allowlist (rev 6 and §5.2).
  - The diff must follow a strict grammar: only `---`/`+++` header pairs with `a/P` and `b/P` naming the same file, `@@` hunk headers, and body lines starting with space, `+`, `-` or a backslash. Each hunk must be exactly as long as its header says. `Index:` lines, `***` context diffs, ed commands, git extended headers and stray text are all refused.
  - It may only edit existing, non-test `.go` files outside `vendor/` and `testdata/`, and may not add or remove cgo or build directives.
  - `apply_checked` applies the diff with `git apply -p1` to a scratch copy. It then compares every path's hash before and after, and refuses the diff unless the changed set equals the checked paths exactly.
- **Building the received tree.** The adapter builds the received tree as uid 65534 when it runs as root. The tree is read-only during the build, and only `{cache}` and `{out}` are writable. BUILD.json records the command line, the uid, the host and the writable paths. The falsifier rebuilds independently at audit.
- **Harness checks.** At load, the harness refuses a descriptor in any of these cases:
  - `rebuild` is incomplete;
  - the artifact path is absolute or contains `..`;
  - `{tree}`, `{out}` or `{cache}` is missing;
  - the executor does not hold `received_artifact` exactly once;
  - the received artifact's hash does not match.

  The manifest carries `rebuild` without the hash. The run summary records `received_artifact_sha256`.
- **Measured on D0 at 352b00c.** The recorded command reproduces the received binary bit for bit (d832e16c…). A cold build takes 10.7 s and a warm one 0.5 s.

## What of the arm program enters the jail

An arm's `program_dir` is copied into the workspace before the run. A decisive run must also give `program_include`. This is a list of patterns on paths relative to `program_dir`, matched with fnmatch, except that `*` never crosses a `/`. Only matching regular files are copied, and `program_sha256` is the tree hash of exactly that copy.

For the M1 and M2 pipelines the list is `["*.py", "LOCK.txt"]`, the same files their `pipeline_sha256` covers. So `tests/` and its fixtures, which name protocols, never enter the jail. The repository itself is not mounted either. The jail holds only the system directories (`system_ro`), the interface roots, operator `visible_roots` and the workspace. Without `program_include`, a development run copies the whole tree.

The self-test gives the fake arm a `tests/` holding a fixture and a `.py` file. It asserts two things: the arm sees only `arm.py` in its program directory, and reading the fixture at its host path fails.

## Word gate for M2 submissions (prereg rev 7, gate rev 2)

When the run config has `gate.submit`, the broker's submit verb takes `{"verb": "submit", "gap": GAP, "candidate": DIFF_TEXT}`. It answers `{"word": W}`, where W is exactly one of ACCEPT, REJECT, ERROR, CLOSED and CAP. The interface is the contract falsifier's.

- **The call.** The broker runs `ARGV --config GATE_CONFIG SYSTEM GAP DIFF_PATH`. R, T, the companion set, the hidden and public cases and the sealed E0 policy pre-check all come from the operator's GATE_CONFIG. The harness passes nothing else: no inputs file and no received-tree path.
- **The diff.** It is a copy, not a link, in a fresh directory under `drop_dir`. The directory is owned by the gate uid with mode 0500, and the file has mode 0400. Its sha256 goes in the run log.
- **The gate process.** It runs under `gate.submit.uid` and `gid` in a new network namespace with no interfaces. The uid must not be the arm's, and the gate refuses to start if the namespace cannot be made.
- **What the arm sees.** The gate's stdout word is relayed verbatim. Any other output, a crash, a launch failure or a timeout becomes REJECT, never ERROR, because ERROR is reserved for the hidden-free public pre-check. Each such fault is logged as `gate_fault` with `audit: true`, and the summary gives `gate_faults` and `audit`.
- **Timing.** Every word is released at `release_pad_seconds`, which must exceed `gate.submit.timeout_seconds`, so a timeout answers at the pad and not earlier.
- **Process group.** The gate starts in its own session (`Popen`, `start_new_session`). After it returns or times out, the broker sends SIGKILL to the gate's whole process group and reaps the gate, so no gate-side child or grandchild outlives a submission. Self-test: a grandchild that outlives its parent is gone after the timeout. A process that calls `setsid` itself leaves the group; the operator's gate is audited for that.
- **Limits.** The broker keeps `max_queries`. The per-(gap, system) limit of 20 is enforced only by the gate ledger, which answers CLOSED or CAP.
- **Preflight.** It refuses a config whose GATE_CONFIG, `drop_dir` or listed `private` paths lie under a mounted root, or are readable by the arm's uid.
- **Check.** The check verb (S1 to S6) is unchanged.

The self-test uses a fake gate_submit.py. It checks:
- the argv order;
- that all five words are relayed;
- that the gate sees no network, and that the diff is a 0400 copy owned by the gate uid;
- that unknown output, a crash and a timeout each give REJECT at the pad, logged as faults;
- that a bad gap id is refused;
- that check still answers the v1 bit.

## Report stripper and system ids (prereg rev 7, before any decisive A2 run)

**Stripper.** After every run, the harness strips each M1 report under `out/` (any `report.json` whose schema starts with `m1-report/`) into `stripped/`, at the same relative path. The summary records the sha256 of each stripped file in `stripped_reports`.

The stripper is a whitelist. It keeps only each gap's `rank`, its cluster's `input_ids` (sorted, so their order cannot tell the arms apart), and each site's `file`, `start_line` and `end_line`. Sites keep their reported order, because that order is the localisation rank that site accuracy scores (the top 3 sites). Everything else is dropped: `declaration`, `capability_model`, its artifacts with any graph hash, run ids, roles, confidences and free text. Blinded scoring reads only `stripped/`.

The self-test checks that an A0 `m1-report/1` and an A2 `m1-report/2` with the same gaps strip to the identical file.

**System ids.** A decisive run needs a distinct `system_id` on every arm of its config, because A2, A2-P and A2-L share one pipeline hash. The harness passes the id to the arm as `ARM_SYSTEM_ID` and records it in the summary. The word gate gets the arm's own id as SYSTEM. The self-test checks that a decisive config with two arms sharing an id is refused.

**Gate launch.** The word gate now starts through an argv prefix, `unshare --net -- setpriv --reuid --regid --clear-groups --no-new-privs --`, not a `preexec_fn`. The broker is threaded, so this follows the contract falsifier's note on #169.

**Self-test hook.** `selftest_preflight_delay` (seconds) in a run config delays preflight so the self-test can plant a file before staging. It is honoured only when `decisive` is false; a decisive run never reads it.
