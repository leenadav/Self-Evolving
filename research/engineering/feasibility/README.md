# Feasibility artefacts

- `heldout.go.txt`, `loo_test.go.txt`: throw-away leave-one-out probe. They are named `.txt` so nothing compiles them. To reproduce: copy `protocol-detector/go` to a scratch directory (not the repository), rename `func Select` in `internal/engine/dispatch.go` to `selectOrig`, drop the two files into `internal/engine/` (remove `.txt`), place `migration/fixtures/cases.json` at `../../../migration/fixtures/` relative to that package, and run `GOTOOLCHAIN=go1.27.4 GOFLAGS=-mod=vendor GOPROXY=off go test -count=1 -run TestLeaveOneOut -v ./internal/engine/`.
- `data/leave_one_out.csv`: output of that run.
- `data/bench_run{1,2,3}.json`: `protodetect bench --iterations 1000 --rounds 5`.
- `data/parity_report.json`: `compare.py` report for the Go replay of the 7474 frozen cases.

Nothing here modifies `leenadav/protocol-detector`.
