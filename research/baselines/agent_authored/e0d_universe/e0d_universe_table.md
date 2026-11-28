# E0-D universe: per-family echo scores

Independently agent-authored (not human-authored). Modelled bits under assumption A_d, not measured false-positive rates.

| Family | A nz / zero | primary | S-impl | S-D (no screens) | why screened (primary) |
|---|---|---|---|---|---|
| DNS | no / no | 16 | 16 | 16 |  |
| NBNS | no / no | 0 | 0 | 16 | placement collision |
| LLMNR | no / no | 0 | 0 | 16 | placement collision |
| LDAP | no / no | 0 | 0 | 16 | not high-entropy (messageID (BER INTEG) |
| RADIUS | no / no | 0 | 0 | 8 | not high-entropy (Identifier) |
| TACACS+ | no / no | 0 | 0 | 32 | placement collision |
| DHCP | yes / yes | 32 | 24 | 32 |  |
| SNMPv3 | no / no | 0 | 0 | 32 | not high-entropy (msgID (BER INTEGER)) |
| STUN/TURN | no / no | 32 | 32 | 32 |  |
| DTLS | no / yes | 32 | 32 | 32 |  |
| QUIC | no / no | 32 | 32 | 32 |  |
| IKE (v1/v2, UDP 500) | no / no | 32 | 32 | 32 |  |
| IKE NAT-T (UDP 4500) | no / yes | 0 | 0 | 32 | placement collision |
| OpenVPN (UDP) | no / no | 32 | 32 | 32 |  |
| WireGuard | no / no | 0 | 0 | 32 | placement collision |
| CoAP | no / no | 0 | 0 | 32 | not high-entropy (token (0-8 bytes; wi); not high-entropy (message id (ACK)) |
| BFD | no / no | 0 | 0 | 32 | not high-entropy (my discriminator = y) |
| Diameter | no / yes | 0 | 0 | 32 | placement collision; not high-entropy (Hop-by-Hop id) |
| TLS 1.3 compat | no / no | 32 | 32 | 32 |  |
| Bitcoin P2P | yes / yes | 0 | 0 | 0 |  |
| WS-Discovery | yes / yes | 32 | 32 | 32 |  |
| RTMP | no / no | 32 | 32 | 32 |  |
| WebSocket | no / no | 32 | 32 | 32 |  |
| BitTorrent | yes / yes | 32 | 32 | 32 |  |
| IPMI RMCP+ | yes / yes | 0 | 0 | 0 |  |
| PCP | no / no | 32 | 32 | 32 |  |
| PTP | no / no | 24 | 24 | 24 |  |
| EtherNet/IP | yes / yes | 0 | 0 | 32 | not high-entropy (sender context) |
| MongoDB wire | no / no | 0 | 0 | 32 | not high-entropy (requestID = response) |
| HTTP/2 PING | yes / yes | 0 | 0 | 0 |  |
