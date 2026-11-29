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

**Validity.** `summary.json` has `valid`: the steering chain is intact with no intervention, the trace exists, and no researcher-authored file was read. Its `invalid_reasons` give the cause. Cost comes from the harness logs only: CPU from the child's rusage (strace overhead included, the same for every arm), wall time, the LLM meter and the broker counts.

**Commands**

```
python3 -I -B harness_v2.py run --config RUN.json --arm NAME [--seed-index N] [--harness-root DIR]
python3 -I -B harness_v2.py steer --logdir DIR --message TEXT
python3 -I -B harness_v2.py interface --engine ENGINE.json --reference-arm R-label --out manifest.json
python3 -I -B harness_v2.py --self-test        # as root, and as an unprivileged uid
python3 -I -B llm_gateway.py --self-test
```

**What I ran** (this container, 2026-11-29):
- Both self-tests pass as root and as uid 65534.
- A smoke run built the full target (`go build ./cmd/protodetect`) inside the jail. It used the pinned Go 1.27.4 (GOTOOLCHAIN=local, GOPROXY=off, vendored) on the writable target copy, under strace, and took 25 s wall. The result was `valid: true` with 0 researcher-authored files. bash, git, rg and the grep / sed / diff / patch / find tools all resolve.
- No hosted or local model was called. There is no LLM spend: Lee's budget is exhausted, so the pilot is deterministic only.

**Limits.**
- The provenance class of a mounted root is the operator's declaration (interface, platform, or neither), so the audit is only as good as the engine descriptor and `system_ro` / `tools_ro`.
- File hashes are taken at the end of the run. That is exact for read-only roots; for workspace files it reflects the final content.
- strace sees file opens and execs, not reads through file descriptors the arm inherited (the jail passes none but stdio).
- The relay accepts any loopback connection inside the arm's own network namespace, which holds only the arm.
