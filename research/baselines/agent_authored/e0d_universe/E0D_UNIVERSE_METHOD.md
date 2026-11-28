# E0-D universe census, method (registered BEFORE the structure file and the tally)

Independently agent-authored (not human-authored). Specs from memory, no traffic, no held-out data, no rule files. Request from the PI (via the coordinator): widen the E0-D (session echo) census beyond the 40 sample headings to every UDP and TCP request/response protocol I know with a random-valued echoed field; same method as `E0S_COUNT_METHOD_v2.md` (sha256 5258b3fe480ff030964df02e01d83486040eed1511e397d27747374fc0dc9c9e), same null; count how many reach 24.3 and 17.6 bits and how many are outside A.

Disclosure: I chose the protocol list below from memory before writing any structure, and I already have rough expectations for several (STUN, IKE, TLS 1.3 session-id echo). The list is fixed here; a protocol added after the tally is marked as added after.

## Population (fixed now)
In scope (IPv4 UDP or TCP first four turns): DNS, NBNS, LLMNR, Kerberos, LDAP, RADIUS, TACACS+, DHCP, SNMPv3, STUN/TURN, DTLS, QUIC, IKE (v1 and v2, UDP 500), IKE over UDP 4500, OpenVPN (UDP), WireGuard, CoAP, BFD, Diameter, TLS 1.3 compatibility session-id echo, Bitcoin P2P ping/pong, WS-Discovery, RTMP handshake, WebSocket upgrade, BitTorrent handshake, IPMI RMCP+, PCP, PTP, EtherNet/IP, MongoDB wire, HTTP/2 PING. Listed and not counted: DHCPv6 (IPv6 only), SCTP (IP protocol 132), ESP, ICMP (not TCP/UDP). The 40 sample headings keep their v2 results and are added in as enumeration context and in a union count.

## Rules (unchanged from v2 E0-D unless stated)
- Relation bits: min(8w, 32, eff_bits) for width w bytes (eff_bits where the field is partly predictable, e.g. a MAC at its 24 NIC bits); one relation per turn pair and field name; sub-protocol total capped at 32.
- Primary counts a relation only if it is in turns 1-4, confidence is high or medium, the source is high-entropy by spec (counters, small values, and fields the spec lets an implementation set to zero or a counter do not count), and **no other lineage in the union (this universe plus the 40 sample structures) echoes at the same placement** (transport, offset in turn i, offset in turn j, width; variable placements are keyed by the field's name). Different protocols that share one wire format (DNS, NBNS, LLMNR) are different lineages and collide.
- A derived relation (reply field is a public deterministic function of a request field, e.g. WebSocket Accept = SHA-1(Key + public GUID)) is counted as an echo of the source field's width, flagged `derived`; sensitivity S-noderived removes it.
- A flag: **a_nz** = a constant run of at least 7 bytes that are not all zero at a fixed offset in the best turn-1 initiator message (primary "outside A" is not a_nz); **a_zero** = the same with all-zero runs allowed (stricter "outside A" is neither).
- Both directions must be inspected together and exist in the corpus: assumed for capability, not assessed.

## Outputs
Counts capable and outside A for the universe alone and for universe plus the sample, at every theta cell of PR #27 (R in 1, 10, 90 by eps in 1e-3, 1e-4, 1e-6), with the headline cells theta 24.3 (R=10, eps=1e-6) and 17.6 (R=10, eps=1e-4), and the thresholds 20 and 27.4. Sensitivities: S-D (no entropy or collision screen), S-low (low-confidence items), S-turn (turn 5+ relations), S-uni (collisions only inside the universe, not against the sample), S-noderived. Unknowns listed. Modelled bits under assumption A_d, not measured false-positive rates; benign traffic only.
