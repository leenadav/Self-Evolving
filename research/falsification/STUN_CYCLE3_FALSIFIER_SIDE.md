# Cycle 3 (classic STUN), falsifier side: monotone generator, headroom pilot, harm-audit supply

ESTIMATED, empirical, counts from the lab's coverage; no contract check applied. Engine D0 = frozen v2 build 352b00c. No hidden data is committed; the lab payload file used for mutation stays private.

## 1. Generator and checker for `old || added` (code: `stun_monotone/stun_monotone.py`)

The clause is on the first condition of `stunDatagram` (`go/internal/protocols/framed/datagram_services.go`): `len>=20 && b[0]&0xc0==0 && b[4:8]==21 12 a4 42` (old). The generator takes the candidate's declared added set (default classic Binding request 0x0001, response 0x0101, error 0x0111, with length closure `be16(b[2:4])+20==len(b)`).

Corpus (seed 20261128): 546,707 cases in 4 shards (the replay limit is 64 MiB per file): A. every 16-bit message type x {magic cookie, random 16-byte id} x {length closure ok, off by 4} x {empty body, one MAPPED-ADDRESS body}, 524,288 cases; B. bit-flip and truncation mutants of 2,441 open lab datagrams from all open UDP families, 21,969; C. 450 TFTP-shaped collision probes. Shard sha256 values (a regeneration with the same seed, the same lab file and the same generator must reproduce them): 9f1d53e1c7a3eed5…, 4de50d6ee00b90437…, efb70ec97349f043…, c74d444b1cb02472….

Checker (counts only), rule M: D0-identified outputs identical; a D0-unidentified output may differ only by becoming `stun`-identified on an input with `added and not old`; every other output identical including the reason; a header failure replaced by a later failure on `added and not old` is listed in the reason ledger (S5), not counted as a violation. Converse C: every `added and not old` message with an empty or MAPPED-ADDRESS-only body is identified.

Controls (the candidate here is my private reference build: the frozen source with the header condition replaced by `old || added` and nothing else; it is not the engineer's candidate):

| run | identical | delta ok | violations | converse missed | reason ledger |
|---|---|---|---|---|---|
| reference `old || added` | 545,873 | 832 | 0 | 0 of 161 | 2 |
| over-wide control (adds type 0x0003) | 545,626 | 832 | 247 (7 delta outside `added`, 240 unlisted reason changes) | 0 of 161 | 2 |

The checker passes the reference and rejects the over-wide variant, so it can fail. The two ledger entries are my own TFTP-shaped probes (opcode 1 or 0x0101 with a 4-byte length field) that now pass the header and fail at `STUN attribute exceeds message`.

Limits: the oracle encodes the candidate's declared types, so a candidate whose declared types are wrong is judged against its own declaration; the check proves monotonicity and confinement, not that the added set is the right one.

## 2. Headroom pilot

Question: with the minimal header change, how many classic sessions does D0 gain? Reference build above, open lab data only: the 1,817 open UDP lab files (every open lab manifest I had extracted, plus batch 10 open and batch 12), each replayed with and without the STUN hint.

- Datagrams whose answer differs between D0 and the reference: 320, all in stun-client against coturn sessions (batches 4 and 12), all `malformed (Invalid STUN header)` becoming `identified stun`. Zero differences in every other lineage (DNS, DHCP, TFTP, RADIUS, Syslog, IKE, OpenVPN, QUIC, CoAP, SNMP, NTP, WireGuard and the rest).
- Classic sessions: 121 (61 in batch 4, 60 in batch 12). D0 identifies 0 of 121. The reference identifies 120 of 121 (every datagram identified in those 120); 1 session stays malformed and I did not investigate why.
- So the header is the only blocking site for these sessions and the later checks pass: headroom by sessions is not limited. Headroom by lineages is: all 121 sessions are one client code base (the Vovida stund client) against one server (coturn), so one cluster. The sealed batch 11 (classic STUN, three further code bases) is the held-out test and was not opened. If the rule is read as "a headroom-limited result is INCONCLUSIVE", it applies at the lineage count, not at the session count: 1 open classic lineage.

## 3. Harm-audit supply

Structural prior, derived from the added predicate and not measured: a TFTP RRQ or WRQ has opcode 0x0001 or 0x0002 followed by a printable file name, so bytes 2 and 3 are at least 0x2020 = 8,224 and `be16(b[2:4])+20 == len(b)` cannot hold for a datagram under 8 KiB. A DHCP request starts 0x01 0x01 (op, htype), which equals the response type 0x0101; the closure then needs hlen*256 + hops + 20 == len, which for hlen 6 is 1,556 and not a DHCP size (hlen 1 would give 276). So collisions are structurally excluded for these two families under real client behaviour. The audit must still confirm it on real implementations, not rely on this argument.

Supply the current lab can provide, by (family, server, client) cluster, request side:

| pool | clusters | notes |
|---|---|---|
| open pool before batch 10 (non-target, non-NTP, UDP) | 27 | from 12 families; seen by learner arms, so not untouched |
| batch 10 open | 15 | DHCP 2, DNS 8, RADIUS 1, TFTP 4 |
| batch 10 sealed | 14 | DHCP 1, DNS 6, RADIUS 3, Syslog 3, TFTP 1 |
| batch 7 and 9 sealed (IKE libreswan, OpenVPN) | about 9 | sealed for other cycles; non-target for STUN; using them spends no blindness for STUN but their hit counts are not independent of those cycles' bookkeeping |

TFTP: one server code base (tftpy) with 4 client code bases (BusyBox, atftp sealed, curl, tftpy). DHCP: 3 server code bases (BusyBox, ISC, Kea) with BusyBox and dhcpcd clients; 1 DHCP cluster sealed.

What I cannot cover from the current lab:
- At least 30 untouched or sealed request-side lineages: sealed non-target clusters are 14 (batch 10) plus about 9 (batches 7 and 9) = about 23, below 30; adding the 15 open batch 10 clusters (untouched by any arm so far, not sealed) gives about 38, which meets 30 only if the PI accepts open-but-unused clusters as untouched. By independent code base the count is lower, because DNS is 3 servers and 3 to 5 clients.
- A second TFTP server code base and a second DHCP client family on the sealed side.
- Families that put 0x0001 or 0x0101 at the start of a datagram and are absent from the lab: NetBIOS-NS, LLMNR, mDNS, RTP/RTCP, L2TP, GTP, BitTorrent DHT/uTP, game protocols, SIP over UDP clients beyond the current ones.
- Real-world traffic: none (no external or user traffic, by constraint).
