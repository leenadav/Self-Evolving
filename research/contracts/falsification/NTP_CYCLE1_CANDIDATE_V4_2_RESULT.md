# NTP cycle-1 authoritative candidate under verifier v4.2

ESTIMATED, empirical; no contract check applied. Custody: convention only. Verifier v4.2 `3ff07fd9…576d863` (merged, #125), anchor D0 `64606189…`, `VERIFIER_TARGET=ntp`, unmodified hidden companion (11,610 datagram cases; 4,898 stream cases). Candidate `protodetect-ntp-auth` `1be042b4…7d23` from the Engineer's handover (hash checked), rule set `30de211c…aa7b39`: three conjunctions, byte0/byte1 = e3 00, 23 00, 1b 00, length in {48, 68, 72}.

## Result: **REJECT** (exit 1)
| Item | Count |
|---|---|
| Stream companion (4,898 cases) | 0 lost, 0 wrong relabel, 0 new identification |
| Public datagram cases | 0 lost, 0 new identification, target gain 0 |
| Datagram companion, valid target messages newly identified as ntp | 16 (2 identity, 14 splice that left the bytes unchanged) of the 48-case unhinted capability block |
| Datagram companion, **other newly identified cases** | **29**, all transforms of NTP originals that are not valid target messages: 15 bit-flips, 14 alphanumeric overwrites. Each keeps byte 0, byte 1 and the length, so the constants rule cannot tell it from the original. |
| New identification of any non-NTP origin | 0 |
| B(∅) `protodetect-empty-gate` | ACCEPT, gain 0 (answers as D0) |

Reason given by the verifier: `datagram companion new_identification=29 (must be 0 outside the target family)`.

## Reading
- The rule has no cross-family false positive on the companion (0 of 11,610), and the stream and public sets are untouched.
- It does identify damaged NTP messages as NTP (a flipped or overwritten byte elsewhere in a 48-byte client message). Under the frozen v4.1 and v4.2 definition, a gain counts only for a byte-identical valid target message, so these 29 are new identifications and the verdict is REJECT. I did not change the criterion. Whether a flipped timestamp bit in an NTP client packet should count as "a valid NTP message" is a policy question for the PI and Lee (it would need a structural validity oracle and a new freeze); until then the rule fails the criterion as written.
- The rule covers 16 of the 48 capability-block cases: it only reaches client messages with first bytes e3, 23 or 1b and a length in {48, 68, 72}.

## Layer C (CAP and SAFE) not run
The held-out sealed NTP lineages (chronyd as client and server, 316 + 180 sessions) are stored as `*.tar.enc` with `*.key.enc`; I do not hold the decryption key, and the manifests list no systemd-timesyncd lineage, so the prereg's two held-out target lineages are not both available (CAP would be one lineage). Decrypting the sealed set needs Lee's key. Nothing was decrypted or read. Layer C stays NOT RUN, not passed.
