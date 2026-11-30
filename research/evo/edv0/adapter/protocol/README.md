# EDv0 protocol detection adapter

Implements `ProtocolAdapter` of `research/evo/edv0/INTERFACE.md` §2 (the loop thread owns that file). Python 3.9, standard library only, no LLM, no network. It drives an **isolated** copy of the detector; the production repository is only read (`git archive` of the pinned commit) and never written.

| File | What it does |
|---|---|
| `pins.json` | Base `352b00c` (tree `502424a0`, the tree `research/engineering/integration_gate` uses), Go `go1.27.4` with the sha256 of its `go` binary, and the paths a candidate may never touch. |
| `clone.py` | `materialize(dest, repo=None, commit=None)` (the base is a pin parameter: any commit in `pins.json` `bases`, else `EVO_BASE_COMMIT`, else `base_commit`; the clone records it in `.evo_base.json`, outside the tree id): `git archive` of the pinned commit into a plain directory (no history), tree hash checked. `tree_id(root)`: sha256 over every file (path, mode, content). `admit(root, diff)`: applies an accepted diff in place and appends it to `.evo_admitted.jsonl` (parent tree, new tree, diff sha256). |
| `build.py` | Hermetic build of `./cmd/protodetect`: a fresh copy of the tree, the diff applied with `git apply`, then `go build -trimpath -buildvcs=false` with `GOTOOLCHAIN=local GOPROXY=off -mod=vendor CGO_ENABLED=0`, a stripped environment, inside `unshare -rn` (an empty network namespace, only loopback up through `lo_up.py`). The diff guard refuses go.mod/go.sum, vendor, `*_test.go`, testdata, `migration/` (frozen answers), `.github/`, Makefile, shell scripts, `tools/` and binary patches. Output: `artifact` plus the tree's `content.json` beside it. `go_test` runs `go test -short` the same way. CLI = M2's compiled-target `rebuild` entry (`--tree {tree} --out {out} --cache {cache}`). |
| `frames.py` | Input format `evo-input/1` (transport byte, server port, then direction/length/payload records: raw application bytes, so M1's byte features and delta debugging act on protocol bytes). `to_session_case` synthesises Ethernet/IPv4 frames with a TCP handshake (or UDP datagrams), correct checksums and sequence numbers, so the whole analyzer (tracker, both directions, engine, record layer) runs as `protodetect replay` runs a session case. `pcap_to_input` reads a traffic-lab pcap. |
| `corpus.py` | Stages traffic sets into one input set: the loop thread's `dev_gaps/*.jsonl`, an e1_corpus loopback directory, or a traffic-lab directory (only manifests and rows that are not sealed; any path with a forbidden part is refused). Ids are the sha256 of the bytes (no family, source or batch in them; identical flows collapse). Labels in projection form go to `refs/labels.jsonl`; the family map stays in `private/`. |
| `families.py` | SUPPLIED table: corpus family name → detector family; name normalisation (`mqtt/5.0` → `mqtt`). |
| `observe.py` | Replay observer. Projection: `<engine_status>[ <family>]`, `<status> <a>+<b>` when the two directions disagree, `!unsupported`, `!input`, `no_record`. Classes: correct, collision, conflicting, identified, unknown, rejected, abstained. `observe.py exec BIN INPUT` is M1's executor. |
| `perf.py` | The detector's `bench` (per-flow p50/p99, allocations, bytes) over the clone's workloads plus identified dev TCP flows, and the replay CPU/wall/RSS of a fixed flow sample (identified and unidentified flows alike). Reported apart; `compare` gives ratios and decides nothing. |
| `introspect.py` | Families (`version`), stream parser registry, datagram candidates, content pack counts, the Go files naming each family, and PROTOCOLS.md limit sentences with the families they name. |
| `adapter.py` | `ProtocolAdapter(clone_dir, workdir, traffic)`: `tree_id`, `observe` (M1, arm R-label), `evidence` (with `encryption_indicator`: the detector's own encryption layer on more than half of the gap's inputs, never entropy), `observations` (a crashed or missing replay carries `stage_failure`), `encryption_layers`, `acquire` (M2 stages 4 to 6 for one gap, compiled-target rebuild through `build.py`), `candidates` (M2 order; `meta` has site, constants, atoms, edit), `file_text` / `apply_text_edit`, `build`, `dev_verify`, `rerun`, `perf`, `admit`, plus `per_family`, `introspect`, `layout_ok` (returns None: no supplied field layouts exist) and `costs` (CPU and wall per stage). |
| `e2e_dev_knockout.py` | The end-to-end check on the development knockout ko-lifx (run by hand). |

## dev_verify

Projections of every staged input under the candidate against the current clone's build. `gain`: gap inputs now equal to their label. `extra_gain`: other inputs that moved onto their label. `harm`: non-gap inputs whose projection changed and is not their label. `collisions`: inputs newly identified as another family or with disagreeing directions. `regressions`: inputs that matched their label before and no longer do. `go_test`: `go test -short ./internal/...` on the candidate tree. VALID needs gain > 0 and zero harm, collisions, regressions and a passing test run; an observer error or a test run that cannot complete gives UNKNOWN, never VALID. Witnesses (at most 20): the inputs where the candidate was wrong, as evo-input hex with expected and observed projections.

## Measured (30 Nov, this container)

- Clone from git archive 0.6 s; build 13 s; two builds from fresh caches are byte-identical.
- Base `go test -short ./internal/...` passes in 30 s inside the namespace. Without loopback the `serve` tests fail, hence `lo_up.py`.
- Replay of 4,780 open dev flows (e1 loopback set and sealed:false traffic-lab sessions): 4.3 s. Staging them from the network mount took 11 minutes (one-time; cached per work directory).
- On the loop thread's `traffic_dev.jsonl` (799 rows, 711 distinct flows) the base build agrees with 703 labels; the other 8 are encryption-only answers (`!identified`), now left unlabelled.

## Reads outside go/ (for a go/-only D0)

The binary is built from `go/` alone and replays with the content pack it embeds (`go/internal/content/pack.json`, identical to `migration/fixtures/content.json` at both pinned bases). `ProtocolAdapter(..., go_only=True)` reads nothing else of the clone outside `go/`: `evidence` and `acquire` drop the PROTOCOLS.md sentences (`documented_exclusion` is then always false) and `perf` benches dev-flow workloads only. The one remaining learner-side dependency is `go test` in `dev_verify`: the detector's tests read `migration/fixtures/`, `migration/parity/`, `signatures-example.json` and `RISKS.md`, and on a `go/`-only tree more than 100 of them fail. Following the CF's ruling (30 Nov), `ProtocolAdapter(..., go_test_subset="adapter/protocol/go_subset_e5c0f90.json")` makes `dev_verify` run only the go/-closed subset: the 335 top-level tests that pass twice on the untouched e5c0f90 `go/` tree alone (0 unstable; list hash `66222aef…`, from `derive_go_subset.py`), on a copy holding `go/` only. The full suite (451 pass, 16 skip on the full e5c0f90 tree) is the gate's admission check. Measured: the subset does NOT catch ko-lifx (it passes), the full suite does (5 tests fail), so the gate run is the regression guard.

## Base e5c0f90 (smoke test, 30 Nov)

`e5c0f90` differs from `352b00c` in 13 files: none in `go.mod`, `go.sum` or `vendor/`; in `go/`, `tlsx/tls.go` and `fingerprint/fingerprint.go` (ALPN fingerprint copy, PRO-596) and three test files. Families (88), stream parsers (59), datagram candidates (33) and the content pack release are identical. ko-lifx on e5c0f90: build, M1 (one gap, the 19 flipped inputs), M2 (200 candidates), inverse control VALID (gain 19, harm 0, go test pass), admit restores 37/37 correct, perf ratios within 1.0 +/- 0.1; 383 s. On all 711 dev flows the e5c0f90 ko-lifx build answers exactly as the 352b00c one.

## Limits (stated)

- The synthesised session drops real ports and timing (the detector's identification does not use ports; only the App-ID port-usage field does).
- Candidate build and test code must run as the learner uid or a third unprivileged uid, never the gate uid: the adapter does not switch uid itself; the run driver starts it under the right uid.
- `layout_ok` is not available. `evidence()` uses supplied labels and PROTOCOLS.md only (INTERFACE.md rev 2), never the detector's catalogue.
