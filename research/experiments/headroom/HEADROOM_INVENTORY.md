# Headroom inventory: structural features that could back an authoritative rule

Author: Sonnet 3 (Experimental Engineer). Docs/data only, no traffic read, no authoritative change. Feeds the E0-I and
E0-D censuses of `AUTHORITATIVE_CERTIFICATION_PATHS.md` (D-036) as a **first-pass list, agent-authored, to be checked by
the falsifier's spec reader**. Data: `headroom.csv` (40 rows), `headroom_summary.json`, generator `build_headroom.py`.

## How it was made, and how far to trust it
- Rows come from public specs (RFCs, vendor specs, as I know them) and from the engine sources in the pinned clone
  (352b00c). The `engine_checked` column names the parser line when the engine **already verifies** the field; I read those
  lines (DNP3 CRC `framed/ics.go:133-183`, STUN FINGERPRINT `datagram_services.go:229-232`, Tuya CRC32
  `datagram_wire.go:500`, MongoDB CRC-32C `database.go:237-273`, BGP marker `routing.go:16`, QUIC Initial AEAD
  `quicx/quic.go:110-140`, IKEv2 length closure `ikev2.go:209`, TNS zero checksums `database.go:498`, DHCP cookie
  `datagram_services.go:251`). Rows marked "-" or "engine parser not inspected" are **from memory of the spec only**;
  widths, offsets and bit counts there are approximate and need the spec reader's check.
- I did **not** read E0's 40-protocol list; I mapped by protocol name. Protocols of the 40-set not in this table are
  not yet censused (gap, not a negative).
- `info_bits` is the check width or constant bits, not a calibrated false-positive figure: a ~1e-6 FP needs k >= ~20
  independent bits that arbitrary traffic would not satisfy, and the real figure also depends on how often the first
  message is long enough (reach).
- `computable_alone`: Y (message alone), Y-pub (needs only public constants, e.g. QUIC salt), S (needs an earlier turn or
  the peer), K (needs a shared secret, not computable).

## Result (40 rows)
Grade A (alone, >= ~20 bits): 12; grade B (10-30 bits or needs session, or optional field): 21; N (key needed): 7.
Computable alone: 24 (23 Y + 1 Y-pub), session context: 9, key: 7.

### Authoritative-grade candidates (computable from the first message alone)
| Family | Check | Bits | Engine already verifies? |
|---|---|---|---|
| QUIC Initial | AEAD tag with keys from public DCID+salt | 128 | yes (client Initial; not server/Retry) |
| DNP3 | CRC-16 per 16-byte block + 0x0564 start | 16 per block, ~80 for 3 blocks | yes |
| Tuya LAN 3.3 | 0x000055AA prefix + CRC-32 + 0xAA55 suffix | ~64 | yes (3.4 HMAC out of profile) |
| STUN | magic cookie 0x2112A442 (32); FINGERPRINT CRC-32 when present (32) | 32 to 64 | yes, optional fingerprint |
| Bitcoin | network magic + dSHA256 checksum over payload | ~64 | no |
| PROXY v2 | 96-bit signature (+ optional CRC32C TLV) | 96 | not confirmed |
| BGP | 128-bit marker + length | 128 | yes |
| ZMTP | greeting signature and mechanism constants | ~64 effective (up to ~400 const bits) | no |
| SMB1/2 | magic + StructureSize + length closure | ~56 | partly |
| MQTT | 'MQTT' + level + remaining-length | ~48 | no |
| AMQP | 'AMQP' 0 0 9 1 | 64 | no |
| WebSocket accept | SHA-1(key+GUID), needs the request key | 160 | session context (S), response only |

### Partial or optional
FIX (BodyLength plus 8-bit sum, ~24 bits), MongoDB OP_MSG CRC-32C (only when the flag is set), TLS/TDS/SSH/IKEv2/SNMP/LDAP/
Kerberos nested length and BER/DER closure (about 24-48 bits each; closure is structural, not a keyed check),
DHCP cookie (32), TNS zero checksums (32), DNS count/body tiling (~20), RTMP (~40).

### Echoed IDs across turns (E0-D)
DNS ID (16), SNMP request-id (32), SMB2 MessageId (64, counter), NTP origin timestamp (64), STUN txid (96), TACACS+ session
id (32), OpenVPN remote session id (64), DTLS cookie (~64-128). All need both directions of one session, so they are
usable only for the session-consistency path, not for a first-message rule. Whether two of the 40 protocols echo at the
same placement (the E0-D question) is not answered here.

### Not computable alone (key needed)
RADIUS authenticator, NTP MAC, SMB2 signature, SNMPv3 auth parameters, STUN MESSAGE-INTEGRITY, OpenVPN tls-auth HMAC,
WireGuard mac1 (computable only if the responder's public key is known per server).

## What this says for the authoritative path
- The keyless checks that already exist in the engine (QUIC, DNP3, Tuya, STUN fingerprint, MongoDB CRC, BGP marker) are
  few; most are protocols with low traffic share, so recall headroom is bounded by how many of the 40 carry one.
- Candidates the engine does **not** check but spec text supports: Bitcoin checksum, PROXY v2 signature, ZMTP, AMQP, MQTT.
  These are constants or hashes over the message; the constant-heavy ones are also reachable by an A-rule, so the
  checksum ones (Bitcoin dSHA256 prefix, FIX sum) are the real structural gain over A.
- Echoed-ID relations need session context and give session-consistency evidence only.
- Not covered: s2c first messages (server banners often carry stronger structure), per-protocol reach, and the exact
  A-expressible flag (a check is never A-expressible, by the paths doc).
