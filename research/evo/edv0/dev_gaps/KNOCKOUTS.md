# EDv0 development knockouts (dev set, public by design)

The key holder chose these three families as the development set. The PI relayed them on 30 Nov at 18:43Z. The key holder attests that they are disjoint from E2E-1, but cannot rule out that their sites overlap the private G-KO v3 inventory; the attestation covers only that these are new edits. Base: protocol-detector `352b00c`, tree `502424a0`, extracted with `git archive`. Build and tests use go1.27.4 (`golang.org/toolchain@v0.0.1-go1.27.4`, fetched through the module proxy and checksum-verified), `GOTOOLCHAIN=local GOPROXY=off GOFLAGS=-mod=vendor`.

| Id | Family | Gap type | Edit (`knockouts.py`, one exact replacement) |
|---|---|---|---|
| ko-tplink | tplink-smarthome (UDP) | missing family | `kasa.go`: delete `func init() { datagramValidators["tplink-smarthome"] = kasaDatagram }`. The catalogue and the validator function are untouched. |
| ko-lifx | lifx-lan (UDP) | over-strict bound | `datagram_wire.go` lifxDatagram: `len(data) < 36` becomes `< 37`. Header-only messages (36 bytes) are rejected, so the gap appears only at the boundary length. |
| ko-tacacs | tacacs-plus (TCP) | dispatch/version drop | `sessions.go` NewTACACS: `h[0] != 0xc0 && h[0] != 0xc1` becomes `h[0] != 0xc0`. Minor version 1 now falls through as malformed. |

## Verification (30 Nov, ~19:05Z)
- **Base:** `go test ./...` exits 0.
- **Tests under each knockout:** `go test ./...` fails only in `internal/replay`, which holds the recorded requirement and parity suites. The failing case ids name only the knocked-out family.
- **Full parity replay** (`protodetect replay`, all 7,474 cases), base vs knockout:

  | Knockout | Cases changed | Cases changed outside the family |
  |---|---|---|
  | ko-tplink | 112 | 0 |
  | ko-lifx | 7 | 0 |
  | ko-tacacs | 36 | 0 (the case ids say `tacacs-…`) |

  Parity is clean everywhere else.
- **Symptom of ko-tplink:** the engine still picks the tplink-smarthome datagram candidate, then finds no validator. `replay` reports this as "unsupported: not ported in the Go backend: datagram candidate tplink-smarthome". The adapter has to project that answer as its own projection; it must not read it as a crash.

## Development traffic (`traffic_dev.jsonl`, `traffic_holdout.jsonl`)
The files are not in the repository: the hidden-data guard refuses raw byte strings in data files. They live in the project folder at `edv0/dev_traffic/`, and they regenerate byte for byte with `make_traffic.py` followed by `spec_gen.py cases`, `protodetect replay` on the base build, and `spec_gen.py keep`. Check them against the hashes below.

- **Sources:** `make_traffic.py` takes the stream and datagram parity cases that name a dev family, plus a control sample of about 1/4 of the other cases (sha256 of the case id starting 0 to 3). `spec_gen.py` adds positives generated from the public header layouts; it keeps only the inputs the base detector identifies as the family (100 of 102). All rows are `provenance: supplied`. The split (`dev` or `holdout`) is set by the parity of sha256(id).
- **Size:** dev 799 rows, holdout 733 rows.
- **Positives per family:**

  | Family | Dev | Holdout |
  |---|---|---|
  | lifx-lan | 37 | 20 |
  | tplink-smarthome | 27 | 25 |
  | tacacs-plus | 18 | 29 |

- **Inputs each knockout flips** (base identified, knockout not):

  | Knockout | Dev | Holdout |
  |---|---|---|
  | ko-tplink | 27 | 25 |
  | ko-lifx | 19 | 10 |
  | ko-tacacs | 12 | 15 |

  ko-tacacs also turns 5 dev negatives (`!incomplete`, `!unknown`) into malformed.
- **Hashes:** cases.json sha256 `a8e34746…3bdd7`. traffic_dev sha256 `a2e48364…5351f`. traffic_holdout sha256 `53efc521…b3ddf`.

## Which operators can close each gap (expected, not yet run)
- **ko-tplink:** `library_register`. The tree's most frequent registration construct (`datagramValidators[...] = fn`) is instantiated with the supplied label and the one orphan validator with the same signature. On the knocked-out tree it builds exactly one candidate.
- **ko-lifx:** an M2 `bound`, or `one_atom_replace` with a length value from knowledge (36).
- **ko-tacacs:** an M2 `disjunct` (`h[0] != 0xc0 && h[0] != 0xc1`) with the traffic value 0xc1. Plain one-atom replacement cannot close it: swapping 0xc0 for 0xc1 breaks minor version 0.
