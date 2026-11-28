# CI (`.github/workflows/ci.yml`)

Runs on every pull request and on `main`, on free GitHub-hosted runners, in about two minutes. Standard library
Python only; the Go job uses protocol-detector's pinned toolchain (Go 1.27.4, offline, vendored).

| Job | Checks | Tool |
|---|---|---|
| `checks` | Every tracked `*.sha256` sidecar, the freeze manifests' `*_sha256` fields and `pinned_base`, and hashes pinned in prose (contract verifier v1 and v2, spec registry v2) | `check_pins.py`, `pins.json` |
| `checks` | No hidden, held-out or sealed data, raw capture (by name or magic bytes, also inside `.gz`), TLS key log, raw byte strings in data files, or file over 1 MiB | `check_no_hidden_data.py`, `data_guard.json` |
| `checks` | Learner L1 and transfer-harness test suites; a skipped test fails | `run_tests_strict.py` |
| `go-clone` | Applies the committed patches (C gate v2, L1 loop, variant F) to protocol-detector at `352b00c`, checks the 35 frozen files of the result, runs `go test -short` on `exp/l1`, `exp/fprim`, `exp/cnull` | `clone_check.py` |

Run locally from the repository root:

```
python3 -B research/ci/check_pins.py
python3 -B research/ci/check_no_hidden_data.py
python3 -B research/ci/run_tests_strict.py --cwd research/experiments/learner_l1 --start .
python3 -B research/ci/run_tests_strict.py --cwd research/experiments/transfer_harness --start tests
git -C ../protocol-detector worktree add /tmp/pd 352b00cce317ec513494ce4ce0e93fc25643ba63
python3 -B research/ci/clone_check.py --pd /tmp/pd --test
```

Rules:
- A hash mismatch is a broken freeze. Report it; never edit a sidecar, manifest or `pins.json` hash to match.
- A new `*.sha256` sidecar is checked automatically. If an entry does not sit next to it (`name`, `name.txt`,
  `src/<name>.txt`), map it in `pins.json` `sidecar_aliases`. A new top-level `*_sha256` field in a listed
  manifest fails until it is mapped.
- `data_guard.json` exceptions are pinned by sha256 with a reason. Never add one for hidden data: commit its
  hash only.
- Reused from protocol-detector at `352b00c` (read only): the action SHAs and workflow hardening of `ci.yml`,
  `tools/run_tests_strict.py` (copied unchanged) and the key-log rule of `tools/check_no_keylogs.py`.

Known item found by the first run: `research/engineering/variants/C_WINDOW_SWEEP_PREREG.sha256` pins the
pre-registration as of `ddff95f`; `c85bc2c` changed one path reference in it without updating the sidecar.
`FREEZE_MANIFEST.json` pins the current text, so the check proves both (`pins.json` `sidecar_superseded`).
