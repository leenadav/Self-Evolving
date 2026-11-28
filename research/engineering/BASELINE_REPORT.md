# Baseline report: Culvert protocol detection engine (Phase A)

Author: Sonnet 3 (Experimental Engineer). Date: 2026-11-28.
Target: `leenadav/protocol-detector` `main` @ `352b00cce317ec513494ce4ce0e93fc25643ba63` (read-only; nothing in that repository was modified, `git status` clean before and after).
Machine: 4 vCPU Intel Xeon @ 2.1 GHz, 16 GB RAM, Linux 6.18, Go 1.27.4 (the pinned toolchain), Python 3.13. A shared cloud VM, so timings are noisy and are **not** production numbers.

## 1. What the engine is

- A **passive, IPv4-only, initial-message classifier**. Go is the only engine (`go/`, module `github.com/leenadav/protocol-detector/go`); the Python reference was removed in PRO-403 and survives as frozen answers (`migration/fixtures/`).
- About 21 kLOC of protocol parsers (`go/internal/protocols/*`) and 4.5 kLOC of engine and dispatch. 85 families declared (`protodetect version`).
- **Pipeline:** `capture` (pcap/pcapng) → `transport` (Ethernet/VLAN/cooked/raw → TCP segment or UDP datagram) → `session` (TCP lifecycle) → `reassembly` (bounded initial window per direction) → `engine.Inspector` (per direction) → `analyzer` (session verdict) → `appid`/`policy`/`signatures`.
- **Dispatch is a hand-written decision table**, not learned: `engine.Select` (`go/internal/engine/dispatch.go`) looks at the first 24 bytes (`Lookahead`) with a first-byte table plus per-family probes, then exactly one parser is selected. Shared text framing (HTTP, SMTP, FTP, IMAP, SIP…) goes through one `text` route.
- **Parsers are strict structural validators.** A parser either completes with *structural* evidence (field checks passed), or ends `malformed`, `unknown`, `incomplete`, or `budget_exhausted`. There is **no score or probability**: "confidence" is a categorical `evidence strength` (`structural`, `context`, `heuristic`) plus the `scope` (`initial_message`, `datagram`, …). Nothing is calibrated.
- **Open-set behaviour exists already**: a prefix that routes to no family yields `unknown` with a structured reason code (`docs/UNKNOWN-REASONS.md`: `no-dispatch`, `ambiguous`, `profile-unsupported`, `malformed`, `budget`, …), and an optional `heuristics` package reports entropy/printable/zero ratios of the first bytes (never an identification).
- **Extension points that matter for this research:** (a) custom signatures over `unknown-req-tcp-payload` / `unknown-req-udp-payload` contexts (SIGNATURES.md; JSON, regex with literal-run requirement, transaction scope only); (b) a `hint` that restricts validation to one family; (c) the embeddable `go/detector` facade, which today admits only `http, tls, ssh, smtp` in its profile.
- Resource model: bounded bytes/updates/lines/headers per inspection, bounded retained memory, no goroutines inside the library, panics quarantined at the facade.

## 2. Test suite and gates (as run)

| Check | Command | Result |
|---|---|---|
| Go build | `go build ./...` (GOFLAGS=-mod=vendor, GOPROXY=off, GOTOOLCHAIN=go1.27.4) | ok, 13.5 s wall |
| Go tests | `go test -count=1 ./...` | **all 41 packages that report `ok` (7 have no test files)**, 0 failures, 45 s wall (120 s CPU) |
| Frozen-answer parity | `protodetect replay` + `migration/parity/compare.py` over `cases.json` | **7474 compared, 7474 matched, 0 mismatched, 0 missing, 0 unsupported**; 144 exempted by documented, pinned deltas |
| Python tooling tests | `tools/run_tests_strict.py` | 18 run, 0 skipped, ok **after `go/bin/protodetect` exists**. On a fresh checkout 4 corpus tests fail with `engine binary … not found (run make go-build)`; this is a missing-prerequisite error, not a defect (reproduced by removing the binary) |
| `make check`, `make go-check`, `make requirements-run`, fuzz smoke | not run | out of scope for a baseline; the Go suite above is the relevant subset |

Note: `go.mod` needs Go 1.27.4. This VM has 1.24/1.25, but `GOTOOLCHAIN=go1.27.4` downloads it through the module proxy. Anyone reproducing needs that.

## 3. Accuracy: what can and cannot be said

The repository's own documents (`docs/CORPUS-EVALUATION.md`) state that **no independent labelled corpus has ever been evaluated**; that acceptance is "blocked". All labels come from the engine's authors or from the Python reference they wrote. I therefore report two things and nothing more:

1. **Regression accuracy against frozen fixtures: 7474/7474 (100%)** by construction (the fixtures *are* the reference's answers). Composition: 5297 stream, 1122 datagram, 1055 session cases. Among stream cases: 2184 identified, 1437 malformed, 1095 incomplete, 489 unknown, 92 budget_exhausted. Cases cover 163 distinct (kind, family) groups. Per-group counts: `data/parity_report.json`.
2. **Clean positive accuracy**: 1828 stream fixtures (no hint, default config) expected `identified`; the engine reproduces the family on 1828 (100%). The ground truth is again the reference.

**No precision/recall on real traffic can be given.** There are no real captures in the repository: only 6 tiny synthetic pcaps (`sample*.pcap`, 138 B to 9 kB, plus `serve/demo.pcap`) and the fixtures. Do not quote 100% as accuracy. It certifies determinism and a faithful port, not generalisation.

The fixtures also have **low diversity**: e.g. LDAP has 219 identified stream fixtures but only 64 distinct byte strings; PostgreSQL 50 vs 14; MQTT 16 vs 5. They are mutations of a few seed messages, one initial message per flow, usually under 200 bytes.

## 4. Performance baseline

All numbers: this VM, single process, synthetic input, no CPU pinning. Raw JSON: `feasibility/data/bench_run{1,2,3}.json`.

**Feed loop (`protodetect bench --iterations 1000 --rounds 5`, three repeats; median of per-flow p50 across runs, range in brackets):**

| Workload | input bytes | p50 µs/flow | p99 µs/flow | allocs/flow |
|---|---:|---:|---:|---:|
| http_small | 37 | 2.6 [2.6–4.2] | 28–49 | 26 |
| http_after_identification | 65573 | 2.9 [2.8–4.1] | 30–38 | 26 |
| tls_whole (ClientHello) | 517 | 3.0 [2.9–3.1] | 47–54 | 34 |
| tls_fragmented | 517 | 3.5 [3.5–3.6] | 51–61 | 38 |
| http_fragmented (6050 B, 32-byte chunks) | 6050 | 20.0 [19.7–22.0] | 271–306 | 38 |

After identification only 37 of 65573 bytes are inspected, so cost does not scale with payload size.

**Facade, `go test -bench` in `go/detector` (3 repeats, `-benchmem`):**

| Benchmark (whole flow, both directions) | ns/op | MB/s | B/op | allocs/op |
|---|---:|---:|---:|---:|
| tls | 19.0–20.4 k | 163–175 | 14.5 k | 93 |
| http | 14.3–15.9 k | 9.1–10.2 | 8.4 k | 73 |
| ssh | 9.0–9.6 k | 4.4–4.7 | 6.8 k | 51 |
| unknown | 2.4–3.4 k | 20–28 | 2.5 k | 11 |
| tls, one byte per Feed | 254–313 k | | 23 k | 114 |
| http, one byte per Feed | 26–34 k | | 8.5 k | 82 |

So roughly **50–100k flows/s/core for whole-message classification**, and 3–4k flows/s/core in the byte-at-a-time worst case (TLS). The bench measures the feed loop only (no capture, no reassembly, no TLS).

**Batch replay (full engine path):** 7474 cases in 0.99 s wall (0.94 s user, 0.32 s sys), max RSS about 154 MB (dominated by loading and holding the fixtures and results, not by the engine). `analyze sample-expanded.pcap`: 58 ms wall including process start.

**Caveats.** Prior published measurements in the repo (`docs/PERF-PROFILE-V066.md`, `lab/culvert/`) are for the Python reference or the Culvert lab and are different measurements; I did not rerun them. CPU is not pinned; run 1–3 vary by up to 1.6x on the smallest workloads. No production hardware, SWG or real traffic distribution is available (ARCHITECTURE.md says so too). Throughput under concurrency, memory per million flows and soak behaviour are covered in `lab/` and `docs/SOAK-V065.md`, not re-measured here.

## 5. Observations relevant to the research programme

1. **The engine is conservative by design.** It prefers `unknown`/`malformed` to a guess. That is good for false positives and is what makes an "unknown-traffic" queue clean, but there is no graded notion of "almost matches a known family".
2. **No numeric confidence or distance exists**, so any open-set score, conformal threshold or MDL comparison must be built outside the engine on bytes or on the structured `unknown` output.
3. **Closed vocabulary and frozen answers**: reference answers must not be edited to match Go (CLAUDE.md). Any synthesised module must land as additive content and cannot shift an existing answer.
4. **Governance**: this lane may not push to `main`, merge, or touch `.github/` or locks; an experiment must stay in this repository.

## 6. Reproducing

```
cd protocol-detector/go
export GOTOOLCHAIN=go1.27.4 GOFLAGS=-mod=vendor GOPROXY=off
go build ./... && go test -count=1 ./...
go build -o /tmp/pd ./cmd/protodetect
/tmp/pd replay --cases ../migration/fixtures/cases.json --out /tmp/go-results.json
python3 -B ../migration/parity/compare.py --cases ../migration/fixtures/cases.json --results /tmp/go-results.json --families "$(sed -n 's/^GO_FAMILIES := //p' ../Makefile)"
/tmp/pd bench --iterations 1000 --rounds 5
(cd detector && go test -run xxx -bench . -benchmem -count=3 .)
```
Leave-one-out probe: see `FEASIBILITY_ASSESSMENT.md` §3 and `feasibility/`.
