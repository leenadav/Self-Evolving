# CI (`.github/workflows/ci.yml`)

Runs on every pull request, on `main` and nightly, on free GitHub-hosted runners. The `ci ok` check is green only
when every job is, so it is the one check to require on `main`.

| Job | Checks | Tool |
|---|---|---|
| `static` | Every tracked `*.sha256` sidecar, the freeze manifests' `*_sha256` fields and `pinned_base`, and hashes pinned in prose (contract verifier v1 and v2, spec registry v2) | `check_pins.py`, `pins.json` |
| `static` | No hidden, held-out or sealed data, raw capture (by name or magic bytes, also inside `.gz`), TLS key log, raw byte strings in data files, or file over 1 MiB | `check_no_hidden_data.py`, `data_guard.json` |
| `static` | Workflow lint: actionlint (syntax, expressions, shellcheck of `run:` scripts) and zizmor (pedantic persona, offline audits: template injection, credential persistence, cache poisoning, permissions); any finding fails. It runs before any repository script | actionlint (sha256-pinned binary), zizmor (`requirements-ci.txt`) |
| `static` | No secret in any commit of the checked-out history (the repository is public, so a removed key is still leaked). gitleaks' default rules; the allow-list matches whole reported values only (sha256 digests, the RFC 6455 sample WebSocket key, two Wireshark field names) | gitleaks (sha256-pinned binary), `gitleaks.toml` |
| `static` | Every Python file compiles; ruff with correctness rules only (no style, no formatter: that would rewrite frozen files) | `ruff.toml` |
| `static` | Workflow policy: actions pinned to full SHAs, read-only token, no persisted credentials, job timeouts, no secrets, no `pull_request_target`, no template injection in `run:` | `check_workflow_policy.py` |
| `static` | R&D isolation (MF10): a change under `research/rnd/` touches no protected file (the decisive code, contracts, falsification, experiments, `research/ci/`, `.github/`, preregs); no `research/rnd/` path can enter any program (`program_dir`/`program_include` in any tracked JSON) or appear in any of its config's fields; every program's tree hash matches `decisive_tree_hashes.json` | `check_rnd_isolation.py` |
| `static` | The registry is valid, the ci.yml matrix lists its shards, and unregistered suites are listed (they still run, with defaults) | `run_suites.py --check-registry`, `suites.json` |
| `suites` | Every registered suite, in five parallel shards (`gate`, `slow-a`, `slow-b`, `mid`, `fast`; balanced by CI run time, `secs` in `suites.json`); a skipped test fails. The nightly run adds the `nightly` tier (the M3 generator's V1 to V10, about 7 minutes) | `run_suites.py`, `run_tests_strict.py` |
| `go` | Applies the committed patches (C gate v2, L1 loop, variant F) to protocol-detector at `352b00c`, checks the 35 frozen files of the result, runs `go test -short` on `exp/l1`, `exp/fprim`, `exp/cnull`; gofmt, vet and build of the knockout classifier and G-KO `kinds_v3` | `clone_check.py` |

Python 3.13 and Go 1.27.4 (protocol-detector's toolchain). Third-party packages are only `jsonschema` (three suites
validate their records), `ruff` and `zizmor`, installed from `requirements-ci.txt` with `--require-hashes`. pip and the Go
build cache are cached between runs.

Run locally from the repository root:

```
actionlint .github/workflows/*.yml && zizmor --no-online-audits --persona pedantic .github/workflows
gitleaks git --config research/ci/gitleaks.toml --ignore-gitleaks-allow --redact .
python3 -B research/ci/check_pins.py
python3 -B research/ci/check_no_hidden_data.py
ruff check --config research/ci/ruff.toml research
python3 -B research/ci/check_workflow_policy.py
python3 -B research/ci/check_rnd_isolation.py            # --base REV to compare with another base
python3 -B research/ci/run_suites.py --check-registry
python3 -B research/ci/run_suites.py --shard fast          # or gate, slow-a, slow-b, mid; --only ID for one suite
git -C ../protocol-detector worktree add /tmp/pd 352b00cce317ec513494ce4ce0e93fc25643ba63
python3 -B research/ci/clone_check.py --pd /tmp/pd --test
```

Rules:
- A hash mismatch is a broken freeze. Report it; never edit a sidecar, manifest or `pins.json` hash to match.
- A new `*.sha256` sidecar is checked automatically. If an entry does not sit next to it (`name`, `name.txt`,
  `src/<name>.txt`), map it in `pins.json` `sidecar_aliases`. A new top-level `*_sha256` field in a listed
  manifest fails until it is mapped.
- A new test suite or `--self-test` runs automatically (unittest and `--self-test` in the `fast` shard,
  `*selftest*.py` nightly, 15-minute timeout). Add it to `suites.json` to give it a shard, tier, timeout or
  `root` (run under sudo), or `python` (an absolute interpreter, for a jail that mounts only /usr). A suite that
  cannot run in CI goes in `not_run` with the reason. `known_issue` records a tracked failure next to the suite;
  the suite still runs and still fails the shard.
- `data_guard.json` exceptions are pinned by sha256 with a reason. Never add one for hidden data: commit its
  hash only.
- Reused from protocol-detector at `352b00c` (read only): the action SHAs and workflow hardening of `ci.yml`,
  `tools/run_tests_strict.py` (copied unchanged) and the key-log rule of `tools/check_no_keylogs.py`.

Known item found by the first run: `research/engineering/variants/C_WINDOW_SWEEP_PREREG.sha256` pins the
pre-registration as of `ddff95f`; `c85bc2c` changed one path reference in it without updating the sidecar.
`FREEZE_MANIFEST.json` pins the current text, so the check proves both (`pins.json` `sidecar_superseded`).
- A deliberate change to a program's code (the decisive template's arms, the E1 run config, the SYSTEM.json
  files, or a new program file) updates `decisive_tree_hashes.json` in the same reviewed change; R&D work under
  `research/rnd/` goes in its own pull request, apart from protected files.
- A pull request runs only the suites its change touches (`affected.py`): a suite runs when a changed file is in
  its package or in a package its sources name. A change to a protected path (PREREG, `research/experiments/`,
  `research/falsification/`, `research/contracts/`, `research/ci/`, `.github/`), to a shared library (a package
  the suites of two or more other packages use) or to a file in no package runs every suite. A push to main, the
  nightly run and a manual run always run every suite. A change of only documents (`*.md`, `*.sha256`, PREREG
  files included) runs just the suites whose sources name a changed file; the static job still checks pins and
  sidecars. `affected.py --base REV` prints the selection.
