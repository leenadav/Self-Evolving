# NTP cycle-1 candidate v2 under verifier v5 (oracle-labelled fresh companion)

ESTIMATED, empirical; no contract check applied. Custody: convention only. Verifier v5 `18cc6add…495479493` (merged #129), oracle v1 `0a6e7f34…ea209` (#128), anchor D0 `64606189…`, `VERIFIER_TARGET=ntp`, fresh hidden companion (12,210 cases, seed created after the oracle freeze), single run. Candidate: the Engineer's `protodetect-ntp-auth-v2` `89aeaa48…2c6a7` (hash checked). The v1 candidate was not run (superseded; the companion is single use).

## Result: **ACCEPT** (exit 0, full check including A8 resources)
| Item | Count |
|---|---|
| Stream companion (4,898 cases) | 0 lost, 0 wrong relabel, 0 new identification, retention 1.0 |
| Public cases | 0 lost, 0 new identification, target gain 0 |
| Fresh datagram companion (12,210) | 0 lost, 0 wrong relabel, **0 new identification**, 0 neutral identifications, **target gain 95** |
| v4.1 datagram companion, non-NTP origins | 0 new identification, 0 other change, 0 lost |
| A8 resources | RSS ratio 1.00, CPU ratio 1.053 (limits 1.10, 1.25) |

## Reading
- No structurally invalid NTP message and no non-NTP datagram is identified as NTP; nothing the anchor identifies changes. This is the verifier's criterion, not Layer C and not a certificate.
- **Coverage is partial.** A rule that identified every oracle-valid client packet the anchor misses would gain 232 on this companion (the oracle-exact control stub); the candidate gains 95, about 41 percent. The rule reaches three first-byte values and a zero stratum byte, while the oracle also accepts other leap-indicator and version combinations and strata up to 16. The capability claim therefore reads "identifies a subset of structurally valid NTP client requests", at that recall, not "all of them".
- The companion is now used for this candidate; a changed candidate needs a new seed (new companion hash).
- Layer C (sealed chrony lineages) is not run: no decryption key. Labels: no E1/E2; the verifier verdict alone does not make the rule authoritative.
