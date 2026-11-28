# Datagram answers: per-case dump and proposed N/U/I classes (Engineer, for the falsifier)

Requested by the contract falsifier for the NTP-override evidence: for the 1,122 PUBLIC datagram cases of `migration/fixtures/cases.json`,
the case id, engine status, reason code, hint present (y/n) and a proposed N/U/I class. Nothing here reads the hidden companion.

- `datagram_dump.py` writes the dump; `--self-test` passes. `datagram_cases_dump.jsonl` is its output (sha256 `b9f1e22586d8794995620c784fc764fb665694f94c78f8856ae1c4b025cbda30`).
- Source of the engine status: `protodetect replay` of the Go engine at the research clone (engine code identical to `352b00c`: no change under
  `go/internal/appid`); `make parity-go` there: compared 7474, matched 7474, mismatched 0, exempted 144. The dump built from those replay results is
  byte-identical to the dump built from the frozen answers.
- Reason code: as `unknownCode` for unknown answers (`ambiguous`, `no-dispatch`, `profile-unsupported`); `malformed` and `budget-exhausted` keep their status.
- Classes (PROPOSED, same principle as `research/contracts/falsification/baseline/UNKNOWN_CLASSIFICATION.md`): N when the datagram is cut (`half`,
  `truncated`), mutated, zeros, text or a DNS query, or the answer is `malformed` or ambiguous; I when a whole datagram is a valid variant the engine
  documents as outside its profile (any other `unknown` reason, for example "Only 48-byte unauthenticated NTP messages supported"); U for a whole
  datagram with no selected structure (except the Kerberos unknown-tag and trailing labels, N) and for budget exhaustion on whole datagrams.
  A payload under several labels takes the most protective class.

## Counts (datagram cases)

| Status | N | U | I | not classified |
|---|---:|---:|---:|---:|
| identified | | | | 321 |
| malformed | 495 | 0 | 0 | |
| unknown | 229 | 15 | 45 | |
| budget_exhausted | 4 | 13 | 0 | |

NTP (19 cases, all hinted): 7 identified, 1 malformed (N), 10 unknown N (half or garbage variants), 1 unknown I (valid NTP outside the profile).

## Limits

The rules judge by variant name, label and reason sentence, not by decoding each payload; `U` rows and the `medium` rows should be spot-checked.
The 495 `malformed` cases are all N by rule, which is a judgement the falsifier should confirm. Datagram cases are mutations of seeds, so cases are not independent.
