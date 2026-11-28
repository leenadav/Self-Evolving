# Variant F: implementation (Engineer, after the falsifier's sign-off PR #56 and the theorist's D-038 and D-039)

Experimental clone only (pinned 352b00c, new package `go/internal/exp/fprim` and `go/cmd/fladder`, clone commit 16c4260, local only). Additive: nothing authoritative, no
engine file, no gate, tier, threshold or hash is touched. Sources are `src/*.txt` (copy, strip `.txt`), patch `fprim.patch.txt`, hashes `FPRIM_FREEZE.sha256`.
**Freeze before the falsifier runs the plant set and the ladder.** No planted set, seed or held-out data was seen (K-F5).

## What is built
| Piece | File | Notes |
|---|---|---|
| `check` atom | `prim.go` | crc16 (parameters in the rule), crc32, crc32c, inet16, fletcher16/32, sha256d4, sha1; fixed placement, fixed cover or length-field cover, one test per rule; cover cap `MaxCover` 1500 (configurable down only); degenerate screen (cover shorter than ceil(2k/8) bytes, one repeated byte, all-zero or all-0xFF field) makes the unit ineligible; work accounting per design section 2 |
| `echo` atom | `echo.go`, `rule.go` | byte or header placement (case-insensitive name, aliases such as SIP `i`), value capped at `MaxEchoBytes` 64; degenerate and denied (frequent-value) values ineligible; claim capped at 32 |
| `derive` atom | `echo.go`, `rule.go` | closed list `ws_accept`, `b64`, `sha1`, `sha256`, `crc32`; unknown function or over-cap input ineligible; RFC 6455 vector passes |
| **echo∧const in one rule** | `rule.go` | `Rule{Consts, Checks, Echos, Derives, Pair, MinDiff}` is one conjunction. Constants (masked, per side) run first, then checks, then echo and derive atoms, each stage only if all earlier atoms matched (test: a failed cheap constant costs less work than a full evaluation). Source-side constants and checks are evaluated when the source message arrives, so the index keeps only the extracted fields (at most 64 bytes each) plus a 64-byte prefix, never a whole message |
| reflection screen (A_d5) | `echo.go` | the pair must differ in at least `MinDiff` 4 bytes outside the echoed fields (first 64 bytes plus the length difference); a mirror, a byte-identical copy or a one-field copy is ineligible, never a match |
| pairing | `index.go` | `Index.Feed(flow, dir, ts, msg)`; a turn is the maximal same-direction run counted from 1; only the first message of a turn pairs; selectors `RequestResponse` (client turn 1 to server turn 2) and `DTLSCookie` (server turn 2 to client turn 3); limits: 8 pending per flow, 65 536 pending and 65 536 flows globally, `T_pair` 10 s capture time; every eviction and expiry is counted (`Counters`) |
| `fladder` | `cmd/fladder` | the falsifier's evaluator (Q4, Q9): one JSON object per line on stdin, `{"match_bits":m}` out; check lines `{"alg","params","cover","field","endian"}`, echo lines `{"mode":"echo","req","resp","req_at"/"resp_at" or "req_header"/"resp_header"}` |

## Tests (all pass; `-race` ok; coverage 77 %)
K-F1 vectors: CRC-32 `cbf43926`, CRC-32C `e3069283`, CRC-16/DNP `ea82` (and ARC, CCITT-FALSE, MODBUS, XMODEM), the generic CRC engine against the standard library, RFC 1071 `220d`, Fletcher-16 `c8f0` and `2057`, Fletcher-32 `f04fc729`, SHA-256d of the empty payload `5df6e0e2`, SHA-1 `abc`. Plants as in the signed list, built by me from the specs (not the falsifier's): valid Bitcoin-style messages over payload sizes, one-bit flips in cover and field, 20 000 random-checksum negatives (0 pass), wrong magic, checksum over the wrong window, empty payload, all-zero cover, cover above the cap, truncated window; NTP-shaped pairs (valid, mispaired, flipped, reflected, zero and all-0xFF value, denied value, each constant broken in turn); SIP Call-ID with the compact alias, missing and over-cap header; RFC 6455 accept; DTLS cookie across turns including a wrong cookie and a retransmitted ClientHello; expiry, per-flow and global caps.

## Not done, said plainly
- **L1 loop integration.** `Unit.Pair` and `PairCandidate` (design section 13) are not added to the loop: v6 of the loop is under the falsifier's re-verification, and changing it now would void that. The package gives `Rule.EvalWindow`, `Rule.EvalPair` and `Index`; an adapter is the next step after the v6 re-freeze.
- **TCP pairing** ("first 8 KB of the reverse stream") is not implemented; the index pairs datagrams or messages the caller has already framed. SIP over TCP and TLS 1.3 need that.
- **The claim bits are not measured.** `Claim` caps at 32; the Renyi-2 estimate, the frequent-value `Deny` list and the lab null are inputs from the learner and the falsifier, not computed here. Every echo statement stays "empirical, null measured under the lab's coverage".
- **Memory.** A pending entry holds up to 64 bytes per extracted field plus a 64-byte prefix plus overhead, about 200 bytes with one field, so the 65 536-entry cap is about 13 MB, above the 8 MB written in design section 12 (the prefix for the reflection screen was not in that estimate).
- A flow whose first message is from the server is numbered from its first observed direction, so the turn selectors assume the client speaks first; server-first protocols need their own selector.
- The ZMTP inventory figures are overstated (the greeting is only the 10-byte signature); not a code matter, noted for the table.
