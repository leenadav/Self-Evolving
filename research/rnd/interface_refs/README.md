# E1 interface references (R&D builders)

| File | Builds | Output |
|---|---|---|
| `build_labels.py` | R-label: d0's answers on the pcap inputs | `labels/labels.jsonl` |
| `build_second.py` | R-2nd: python-final's answers on the pcap inputs | `second_implementation/second_implementation.jsonl` |

**R-2nd (`second_implementation`).**
- It holds outputs only, one row per pcap input of the frozen interface index (5,193 rows), with no python-final source
  and no replay case or replay answer.
- Source: protocol-detector tag `python-final` (`5cb35d2`), a read-only copy, run as
  `analyze_pcap.py PATH --sessions --json --events-only`.
- Build sha256 `3f152cf5299f84431c1dbd2e52f2a8035ee2922b7bbd92ac214afcb913a87c1f`, index `10cf81ce…`, with 0 nonzero exits.
  The build is deterministic, so a rebuild on the E1 side checks against that sha.

**Agreement with R-label** (d0, `labels.jsonl` `b61e96a3…`), recomputed by `build_second.py`'s `agreement()`:
- Classification-equal on **5,173 of 5,193** inputs. That counts (status, application_protocol, application,
  encryption) for each event.
- **20 differ**, all of them TLS.
- **0 are byte-equal**: the Go engine added output fields after python-final, `mixed_outcomes`, `datagram_outcomes` and
  `summary.*_limit`.

The meta file's `agreement_with_d0` gives the same counts. A first build read the wrong answer key and is superseded.

Self-test: `python3 -B build_second.py --self-test`.
