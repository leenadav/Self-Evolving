# E0-D universe census results

Independently agent-authored (not human-authored). Method `E0D_UNIVERSE_METHOD.md` (commit 5bff7a7, sha256 d0669d877fdeb25da67c4c27af554955842fb7da41f21d5be90fdebaf9335553), registered before the structures and tally; it reuses E0-S method v2 unchanged. Inputs: `e0d_universe_structures.json` (sha256 735aa44ce8ff966fe446b3d293c298f959beb0e24d4b5e33e8103826ee8509dc, 31 protocol families from memory, per-item confidence, no traffic, no held-out data), the 40-heading E0-S structures (merged, PR #35), `e0d_universe_tally.py` (writes `e0d_universe_tally.json`), per-family table `e0d_universe_table.md`.

## Answer
Widening the echo census to 31 families (plus the 3 sample headings from E0-S) raises the count a lot, **at theta 24.3 (R=10, eps=1e-6): 15 capable, 12 outside A by the non-zero constant-run test, 11 by the stricter test** (12 / 9 / 8 from the universe alone). **At theta 17.6 (eps=1e-4): 17 capable, 14 outside A** (13 / 10 / 9 universe alone). With the stricter collision reading (S-impl, below) the numbers are 14 / 12 / 11 and 16 / 13 / 12.

Capable at 24.3 in the primary: STUN/TURN, DTLS, QUIC, IKE (UDP 500), OpenVPN (UDP), PCP, RTMP, TLS 1.3 session-id echo, WebSocket (derived: Accept = SHA-1 of Key plus a public GUID), DHCP (xid), BitTorrent (info hash), WS-Discovery (UUID), plus NTP, DCE/RPC over UDP and SIP from the sample. The last three of the first twelve (DHCP, BitTorrent, WS-Discovery) are inside A by a 7-byte constant run. PTP (24 bits, from the MAC) and NSDP (24) clear 17.6 only. Everything is 32 bits (the cap) except those two.

This changes the picture from E0-S ("3 of 40, on the edge") to "about a dozen outside A", but only under the assumptions below, and the number is a count of what is capable, not of what has been shown to work.

## Counts (capable / outside A by non-zero run / outside A strict)
| scenario, population | R=1 1e-3 (11.0) | R=1 1e-4 (14.3) | R=1 1e-6 (20.9) | R=10 1e-3 (14.3) | **R=10 1e-4 (17.6)** | **R=10 1e-6 (24.3)** | R=90 1e-3 (17.5) | R=90 1e-4 (20.8) | R=90 1e-6 (27.4) | ≥20 | ≥27.4 |
|---|---|---|---|---|---|---|---|---|---|---|---|
| primary, universe only (31 families) | 14 / 11 / 10 | 14 / 11 / 10 | 13 / 10 / 9 | 14 / 11 / 10 | 13 / 10 / 9 | 12 / 9 / 8 | 13 / 10 / 9 | 13 / 10 / 9 | 12 / 9 / 8 | 13 / 10 / 9 | 12 / 9 / 8 |
| **primary, universe + 40 sample** | 18 / 15 / 14 | 18 / 15 / 14 | 17 / 14 / 13 | 18 / 15 / 14 | 17 / 14 / 13 | 15 / 12 / 11 | 17 / 14 / 13 | 17 / 14 / 13 | 15 / 12 / 11 | 17 / 14 / 13 | 15 / 12 / 11 |
| S-impl, universe only | 14 / 11 / 10 | 14 / 11 / 10 | 13 / 10 / 9 | 14 / 11 / 10 | 13 / 10 / 9 | 11 / 9 / 8 | 13 / 10 / 9 | 13 / 10 / 9 | 11 / 9 / 8 | 13 / 10 / 9 | 11 / 9 / 8 |
| **S-impl, universe + sample** | 17 / 14 / 13 | 17 / 14 / 13 | 16 / 13 / 12 | 17 / 14 / 13 | 16 / 13 / 12 | 14 / 12 / 11 | 16 / 13 / 12 | 16 / 13 / 12 | 14 / 12 / 11 | 16 / 13 / 12 | 14 / 12 / 11 |
| S-uni, universe + sample | 20 / 17 / 15 | 20 / 17 / 15 | 18 / 15 / 14 | 20 / 17 / 15 | 19 / 16 / 14 | 16 / 13 / 12 | 19 / 16 / 14 | 18 / 15 / 14 | 16 / 13 / 12 | 19 / 16 / 14 | 16 / 13 / 12 |
| S-D (no screens), universe + sample | 40 / 29 / 26 | 40 / 29 / 26 | 35 / 24 / 21 | 40 / 29 / 26 | 35 / 24 / 21 | 33 / 22 / 19 | 35 / 24 / 21 | 35 / 24 / 21 | 33 / 22 / 19 | 35 / 24 / 21 | 33 / 22 / 19 |
| S-low | 19 / 15 / 14 | 19 / 15 / 14 | 18 / 14 / 13 | 19 / 15 / 14 | 18 / 14 / 13 | 16 / 12 / 11 | 18 / 14 / 13 | 18 / 14 / 13 | 16 / 12 / 11 | 18 / 14 / 13 | 16 / 12 / 11 |
| S-turn | 19 / 15 / 14 | 19 / 15 / 14 | 18 / 14 / 13 | 19 / 15 / 14 | 18 / 14 / 13 | 16 / 12 / 11 | 18 / 14 / 13 | 18 / 14 / 13 | 16 / 12 / 11 | 18 / 14 / 13 | 16 / 12 / 11 |
| S-noderived | 17 / 14 / 13 | 17 / 14 / 13 | 16 / 13 / 12 | 17 / 14 / 13 | 16 / 13 / 12 | 14 / 11 / 10 | 16 / 13 / 12 | 16 / 13 / 12 | 14 / 11 / 10 | 16 / 13 / 12 | 14 / 11 / 10 |
| S-impl + low + turn | 19 / 14 / 13 | 19 / 14 / 13 | 18 / 13 / 12 | 19 / 14 / 13 | 18 / 13 / 12 | 16 / 12 / 11 | 18 / 13 / 12 | 18 / 13 / 12 | 16 / 12 / 11 | 18 / 13 / 12 | 16 / 12 / 11 |

Primary = high and medium confidence, turns 1-4, source high-entropy by spec, no other lineage in the union echoing at the same placement (transport, offsets, width). **S-impl is the safer collision reading** (added while writing the structures, before the tally): a relation of width w is also satisfied by any other lineage echoing at the same offsets with width >= w; it removes DHCP at 24.3 (CoAP tokens echo at the same offsets, up to 8 bytes) and keeps the rest. S-uni collides only inside the universe. S-D removes the entropy and collision screens (an upper bound, not a claim). S-turn adds relations beyond turn 4 (Bitcoin ping/pong, HTTP/2 PING).

## What the screens removed
Collisions (placement shared with another lineage): NBNS and LLMNR with DNS (and DNS itself is only 16 bits), TACACS+ (session_id at tcp 4 to 4 collides with OpenFlow and NFS-over-TCP), WireGuard and BFD with RTCP (udp 4 to 8), IKE NAT-T, Diameter (tcp 16 to 16 collides with iSCSI ITT). Not high-entropy by spec: LDAP messageID, RADIUS Identifier (RADIUS authenticators are not echoed: the response authenticator is keyed), SNMPv3 msgID, CoAP token and message id, BFD, EtherNet/IP sender context, MongoDB requestID, HTTP/2 PING. Kerberos has no observable echo (the nonce returns inside the encrypted part). SCTP (verification tag, 32 random bits) is not TCP/UDP and DHCPv6 is IPv6, so neither is counted. The full per-family table is in `e0d_universe_table.md`.

## Unknowns and what this does not show
- **The enumeration is only my list.** "No other lineage echoes at the same placement" is checked against these 31 families and the 40 sample headings. The falsifier's spec reader should extend it; Good-Turing for unseen echo lineages is not estimated. Each new lineage at the same placement removes a protocol (S-impl shows the effect of one reading change).
- **Both directions must be seen together** and exist in the corpus (not assessed), and the engine needs variant E (direction pairing). TLS 1.3 compat, QUIC, RTMP, DTLS and IKE need one or more reply packets within turns 1 to 3.
- Entropy assumptions are from the specs, not from traffic. TLS: only clients in middlebox-compat mode (most browsers) send a random 32-byte session id; TLS 1.2 servers return their own. QUIC: a client SCID may be zero length. OpenVPN: offsets shift with tls-auth or tls-crypt. RTMP: S0S1S2 spans several TCP segments, so it depends on how much of the stream the engine buffers. DTLS and PTP use relations in turn 3. PTP and NSDP are counted at 24 bits because their ID is a MAC.
- "Outside A" is the 7-byte constant-run test only. Several of these (QUIC, STUN, TLS, IKE) may already be matched by other structure the first-message detector has; I did not test that.
- Spec recall is from memory: medium confidence for most offsets (PCP nonce at 24, OpenVPN remote session id at 14, DTLS cookie offsets 28 and 61, PTP requestingPortIdentity at 44), high for DNS, DHCP, STUN, TACACS+, IKE. Low-confidence items (IPMI offsets) are only in S-low.
- The QUIC Initial AEAD tag (an E0-I path-a item with k=128) is not counted here; that census is separate.
- Modelled bits under A_d, not measured false-positive rates; benign traffic only; anyone can craft an echo.
- Disclosure: I wrote the protocol list and had expectations for STUN, IKE and TLS before the tally; S-impl and the CoAP token width (fixed at the 8-byte maximum) were fixed after registration and before the tally.
