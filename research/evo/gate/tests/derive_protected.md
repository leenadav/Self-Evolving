# Deriving the protected set of `backend/diff_scope.py` (CF ruling e, 1 Dec 2026)

The protected set is taken from a trace of the repository files that `go test ./...` opens on D0. It is not a hand-picked list.

**Tree.** D0 = protocol-detector e5c0f90 plus the three dev knockouts of `research/evo/edv0/dev_gaps/knockouts.py` at freeze
31c11c1 (sha256 c77ed23c…).

**Method.**
1. Every package with tests was compiled with `go test -c`: 41 test binaries, go1.27.4, `-mod=vendor`, offline.
2. fanotify was started: the loop lane's `fan_watch.py`, sha256 ae74636a…, FAN_MARK_FILESYSTEM, FAN_OPEN|FAN_OPEN_EXEC, with the
   tree as the prefix.
3. Each binary was run in its package directory with `-test.count=1`, as `go test` does.

Compiling first keeps the compiler's reads of the sources out of the trace, so it records only what the tests open while they run.
One binary failed: internal/replay, the knocked-out cases. That is expected on D0.

**Result.** 472 distinct paths.
- Raw trace: `/mnt/project-files/edv0/gate_checks/protected_trace_d0_raw.tsv` (sha256 c6e37978…).
- Path list: `/mnt/project-files/edv0/gate_checks/protected_trace_d0_paths.txt` (sha256 e2172692…).

| Traced | Treatment in `diff_scope.py` |
|---|---|
| Outside go/: RISKS.md, LICENSE, NOTICE, main.py, protodetect.py, migration/ (7), presentation/ (7), schemas/ (3), the sample pcaps, policy-example.json, signatures-example.json | protected (everything outside go/) |
| go/go.mod, go/vendor/ (modules.txt, .s, .c, .go) | protected (already listed) |
| go/detector/app-verdict.schema.json, go/internal/content/lock.json | protected (already listed) |
| go/LICENSE, go/NOTICE | **added by the trace** |
| `*_test.go`, `testdata/` | restored from D_k by `cand_job.py`; files the candidate adds there are deleted |
| non-test `.go` sources read by source-scanning tests (framed, cmd/protodetect, serve, …) | editable: they are the code under test |

The four go:embed runtime files (content pack.json and history.json, childapps.json, catalog.json) are compiled into the binary and
never opened at run time. They are not in the trace and stay editable.

Every traced path outside the editable sources is either protected or restored.
