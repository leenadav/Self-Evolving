# D0 first failure on open classic STUN (stun-client against coturn)

ESTIMATED, empirical, counts from the lab's coverage; no contract check applied. Engine: frozen v2 build 352b00c (D0), `--udp-hint stun`, per-datagram reasons, open batch 4 only. Batch 11 (classic STUN, blind-sealed) was not decrypted.

Open classic sessions: 61 stun-client (Vovida stund client) sessions against coturn: 61 requests, 40 of them with a reply (21 are request-only).

| direction | message type | datagrams (first in session) | engine status | reason |
|---|---|---|---|---|
| request | 0x0001 (Binding request) | 61 | malformed | `Invalid STUN header` |
| reply | 0x0101 (Binding success response) | 40 | malformed | `Invalid STUN header` |

All 101 first datagrams fail at the same single site. Source: `go/internal/protocols/framed/datagram_services.go`, function `stunDatagram`, the first condition: `len(data) < 20 || data[0]&0xc0 != 0 || !bytes.Equal(data[4:8], {0x21,0x12,0xa4,0x42})`. Classic RFC 3489 messages satisfy the length and top-bits conditions; they fail the magic-cookie comparison, because bytes 4 to 7 are the first four bytes of the transaction id. So the first failure is that one comparison, for requests and replies alike, and no later check is reached.

Other classic-looking datagrams in the same lab pool (coturn clients, aioice) that fail the same site are RFC 5389 server replies to classic requests (0x0101) and TURN ChannelData frames (types 0x4000 to 0x7FFF), which are not classic STUN; they are excluded from the counts above.

Limits: one classic client code base (stun-client) and one server (coturn) in the open set; one lineage cluster. The 0/40 identification result of the earlier audit is explained entirely by this one condition.
