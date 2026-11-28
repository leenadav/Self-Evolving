# E0-D universe relations: verification, same-placement collision screen, held-out extension (falsifier)

Scope: the qualifying relations of the widened E0-D census (PR #41) plus the three from E0-S. Sources: Wireshark commit 2cd559ff (dissector tree), RFCs from memory where the registry has no field. No contract check applied; modelled bits are not measured false-positive rates; echo-path claims stay "empirical, null not measured" until the lab null (ECHO_NULL_PROTOCOL_AND_HOLDOUT.md) is measured.

## 1. Relations and offsets

| Family and relation | Verdict | Evidence |
|---|---|---|
| NTP, DCE/RPC-UDP, SIP, RTCP | Verified | ECHO_RELATIONS_VERIFICATION.md |
| STUN/TURN: transaction id 12 B, c2s@8 to s2c@8 | **Verified** | packet-stun.c 1347-1354: type 2, length 2, cookie 4, id 12. TCP framing adds 2 bytes (RFC 4571). Classic RFC 3489 STUN has a 16-byte id at 4. |
| IKE UDP/500: initiator SPI c2s@0 to s2c@0, 8 B | **Verified (field, not offset)** | packet-ike.c defines `ike.ispi` and `ike.rspi`; offset 0 is from RFC 2409/7296. A responder reply copies the initiator SPI. |
| IKE NAT-T (UDP/4500): after the 4-byte non-ESP marker | RFC memory | Same header behind a 4-byte zero marker. |
| OpenVPN UDP: client session id c2s@1 = remote session id in the reply | **Verified, placement conditional** | packet-openvpn.c 206-290: opcode 1 B, session id 8 B, optional tls-auth HMAC and replay ids, ack array length 1 B, 4 B per ack, then the remote session id 8 B. The reply offset is 14 only for one ack and no tls-auth; otherwise it moves. A rule needs the variant offsets. |
| DTLS: HelloVerifyRequest cookie (s2c@28) = second ClientHello cookie (c2s@61 with an empty session id) | **Verified (structure)** | Cookie length handled at packet-tls-utils.c ~10409; offsets from RFC 6347 record 13 + handshake 12 + version 2 (+32 random +1 session-id length for the ClientHello). Moves with the session id length; needs the third message, so turn 3 and only when the server uses cookies. |
| QUIC: client SCID = server DCID | RFC memory, dissector present | Long-header parse (RFC 9000); header-anchored, not a fixed offset. Needs the first server Initial and unprotected header fields, which are in the clear. |
| PCP: MAP nonce 12 B at 24 in request and response | **Unverified in the registry** | Wireshark's `packet-pcp.c` is Performance Co-Pilot, not the Port Control Protocol, and there is no PCP dissector. RFC 6887 layout from memory: 24-byte common header, nonce at 24 in both directions. One source (memory), not two. |
| RTMP: C1 random (c2s@9) = S2 echo (s2c@1545), 1528 B | **Verified** | packet-rtmpt.c 180-185: C0+C1 1537 B, S0+S1+S2 3073 B; S2 starts at data offset 1537, its random echo 8 bytes later. Spans several TCP segments: needs stream reassembly. |
| TLS 1.3 compat session id: c2s@44 = s2c@44, 32 B | RFC memory, structure checked | Record 5 + handshake 4 + version 2 + random 32, length byte at 43. Only for 1.3 clients in compat mode; a 1.2 server returns its own id. |
| WebSocket: Sec-WebSocket-Accept = base64(SHA-1(key + GUID)) | **Verified relation, derived** | packet-http.c knows both headers; the SHA-1 relation is RFC 6455. In my corpus the relation holds in 7 flows (3 files: BLIP, BACnet/SC, CoAP over WebSocket), all genuine WebSocket sessions, none outside. Needs SHA-1 in the engine. |

## 2. Same-placement collision screen

Method: dissector-test captures (660 files, 446 both-direction UDP flows in about 115 files, 732 TCP flows), request paired with its immediately following reply, equality of the relation's width at its placement, values with at most 2 distinct bytes excluded, target families identified by file name and removed. "Unique-valued" means the value occurs in only one flow across the corpus (not a shared constant). Counts only; no values committed. Script sha256 prefix recorded in the run manifest.

| Placement (width) | Non-target flows | Non-target files | Unique-valued flows (files) |
|---|---|---|---|
| NTP (8 B) | 7 | 3 | 7 (3) |
| DCE/RPC-UDP (16 B) | 6 | 6 | 4 (4) |
| STUN (12 B) | 46 | 22 | 42 (20) |
| IKE (8 B) | 56 | 25 | 19 (17) |
| IKE NAT-T (8 B) | 53 | 31 | 38 (24) |
| PCP (12 B) | 221 | 32 | 90 (24) |
| DHCP chaddr (6 B) | 217 | 30 | 88 (23) |
| DHCP xid (4 B) | 49 | 30 | 24 (23) |
| CoAP token (8 B) | 53 | 31 | 38 (24) |
| IPMI (4 B) | 34 | 21 | 21 (17) |
| TACACS+ (4 B) | 76 | 39 | 34 (27) |
| Diameter e2e (4 B) | 42 | 20 | 16 (14) |
| BitTorrent info_hash (20 B) | 36 | 14 | 11 (10) |
| EtherNet/IP (8 B) | 255 | 70 | 24 (19) |
| RTCP (4 B), BFD (4 B), WireGuard (4 B), MongoDB (4 B) | 1 each | 1 each | 1 each |
| TLS 1.3 session id (32 B) | 2 | 2 | 2 (2) |
| DTLS cookie | 0 | 0 | 0 |
| WebSocket SHA-1 | 0 outside | 0 | 0 |

Not screened: QUIC (my parse found no pairs in non-QUIC flows, but few QUIC flows exist) and RTMP (no non-RTMP flow reaches 1545 bytes).

Reading:

1. **A placement echo at widths of 8 to 16 bytes is common in this corpus**: a fifth to a third of the files with both directions carry a non-degenerate equality at a given placement, and for STUN, IKE, PCP, DHCP and CoAP the matching values are mostly unique per flow, not shared constants. They come from crafted flows whose replies mirror request content, plus real header echoes. This corpus is synthetic and its rates are not estimates for deployed traffic; the direction of the finding is what matters: **"high-entropy source" says nothing about the non-target null at a placement**.
2. The shape follows the protocol structure. The relations that need a derived check (WebSocket SHA-1) or a cookie round trip (DTLS) had zero non-target hits; fixed-offset plain equalities did not. A relation with algebraic structure keeps its null; a plain placement equality does not.
3. For the qualifiers outside A, this puts every plain-equality relation (STUN, IKE, OpenVPN, PCP, RTMP, NTP, DCE/RPC-UDP) behind the lab null, not behind a 2^-w. Only the derived or multi-step relations (WebSocket SHA-1, DTLS cookie, TLS 1.3 only with the full ServerHello structure) show a null in this screen, and DTLS and WebSocket are unsupported by supply (3 and 7 flows).
4. A rule would not use the equality alone: it conjoins the whole-message grammar (magic cookie, version, length). The conjunct is what removes these hits, and the lab null should be measured on the full rule.

## 3. Held-out draw extension (the lab has not generated these yet)

Same procedure and sealing as ECHO_NULL_PROTOCOL_AND_HOLDOUT.md. Names are mine, by lineage, both roles.

| Family | Open lab | HELD OUT (sealed path only) |
|---|---|---|
| STUN/TURN | coturn, pjnath (PJSIP), aiortc | pion/stun (Go), libnice |
| DTLS | OpenSSL, GnuTLS | mbedTLS, wolfSSL, pion/dtls |
| QUIC | aioquic, quic-go, ngtcp2 | quiche, lsquic, msquic |
| IKE | strongSwan, Libreswan (Openswan lineage), racoon (ipsec-tools) | OpenIKED (iked) |
| OpenVPN UDP | OpenVPN 2.x (with and without tls-auth and tls-crypt) | OpenVPN 3 core, SoftEther OpenVPN mode |
| PCP | miniupnpd, libpcp | any further lineage found; if only these two exist, nothing is held out and the lab says so |
| RTMP | nginx-rtmp, ffmpeg, librtmp (rtmpdump) | SRS, MediaMTX |
| TLS 1.3 compat id | OpenSSL, GnuTLS, mbedTLS | Go crypto/tls, rustls, wolfSSL |
| WebSocket | Node `ws`, Python `websockets`, Autobahn | gorilla/websocket (Go), Jetty or Tyrus (Java), uWebSockets |

wolfSSL is held out in both DTLS and TLS. The earlier NTP, SIP, RTCP and DCE/RPC-UDP draw stands. Non-target families still follow the seeded rule after the engineer commits the pool. Each family needs at least 40 non-target lineages' worth of supply for its relation (the same lab, shared across families), at least 30 sessions per lineage, both directions, full sessions.

## 4. Audit addendum: "outside A" is not "the engine misses it"

A is the E0 definition (a fixed-offset constant run of 7 or more bytes). It says the constants path does not cover a family; it says nothing about whether the engine already identifies the family by grammar. From the engine's own coverage matrix (PROTOCOLS.md), the families of this list that already have a profile: STUN, DTLS, QUIC (client side), IKEv2, OpenVPN, WebSocket, NTP, SIP, TLS, WireGuard. Without a profile row: PCP, RTMP, DCE/RPC over UDP (dcerpc is listed for TCP only) and IKEv1. So of the 12 qualifiers outside A, roughly 8 are already detected by a grammar profile and 3 or 4 are not; the echo path matters most where the engine has no profile. The detection audit (DETECTION_AUDIT_PREREG.md) therefore reports, for every echo family, the engine's measured recall and selective error on the lab sessions (D, then sealed H) next to the "outside A" flag, in a 2x2: outside A and detected, outside A and missed, in A and detected, in A and missed. A rule justified by an echo relation is credited only on sessions the engine misses or mislabels, and not for families where the engine already answers correctly. The matrix is a reading of the coverage table until the lab sessions are run.
