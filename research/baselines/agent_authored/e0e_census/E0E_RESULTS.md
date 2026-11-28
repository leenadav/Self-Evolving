# E0-E headroom census for variant E: result (independently agent-authored, not human-authored)

Method: `E0E_COUNT_METHOD.md`, registered at commit c9201a1 (sha256 97eb22233be59e5ec559ed6a46d0f9945eb48cdbdd52c413d39ba9fc6e704df1) before the tally was run. Code `e0e_tally.py`; structures `e0e_structures.json` (written after registration; spec-only, from memory; first four turns of both directions per protocol); output `e0e_tally.json`; table `e0e_table.md`. Inputs: my descriptions (sha256 f7aae570…262a5c). No B-AGENT rule files, no held-out data, no traffic, `specc` not used. See the disclosure in the method file about the order of thought.

## Verdict against K-E1
**Kill.** The pre-registered primary reading is theta = 27.4, N <= 190, C-only by the E0 definition. At kappa = 0.5, **0 of 40** headings are C-only and verified-capable (the test needs 3); at kappa = 1, **0 of 40** (needs 6). The best C-only sub-protocol reaches m_eff = 1.5 at kappa = 0.5 (Netgear NSDP) and 2.0 at kappa = 1 (NSDP, SIP, SQL Server Browser); the rule needs m_eff of about 4 (N = 186 for exactly 4 at this theta). At theta = 27.4, NSDP at kappa = 1 needs N of about 2.1e4, and at kappa = 0.5 about 5e5.

Not a data-limited result: a spec fixes too few independent rare components in the first four turns, not just in the first message.

## Sensitivities (counts of headings, N <= 190)
| Reading | kappa = 1 | kappa = 0.5 | kappa = 0 |
|---|---|---|---|
| theta 27.4 (primary), any of the variants below | 0 | 0 | 0 |
| theta 17.6 (R = 10, eps = 1e-4) primary | 0 | 0 | 0 |
| theta 17.6 with text-header echoes (SIP Call-ID, SNMP request-id; S2) | 1 (SIP) | 0 | 0 |
| theta 11.0 (R = 1, eps = 1e-3) primary | 3 (NSDP, SIP, SQL Server Browser) | 0 | 0 |
| theta 11.0 with low-confidence components (S3) | 4 (adds iSCSI/FCIP entry) | 0 | 0 |
| theta 11.0 with strict A (no 7-byte run in any of turns 1-4; S4) | 1 (NSDP) | 0 | 0 |

So only the weakest policy (a single loaded rule at eps = 1e-3) and full independence (kappa = 1) reach 3, and then 2 of the 3 have a 7-byte server constant that A could use on the server direction. No setting reaches the proposal's second clause (6 at kappa = 1). The policy sensitivities here are theta values taken from the proposal's table, not a recommendation.

## Where the components come from, and why they do not add up
- The firm components are single relations: a copied call id, xid or request id (DCE/RPC, OpenFlow, NFS, NSPI, DHCP failover), the NTP origin timestamp, the NSDP client MAC. Each counts once per turn pair and once per field name, so a four-turn exchange of one protocol adds one relation, not four.
- Server first-turn constants add 1-2 blocks (SIP/2.0, RTSP/1.0, ServerName;) in protocols that A can already read from the server direction.
- Text protocols (SIP, SNMP) copy values at variable offsets, so the relation is invisible to a fixed-offset primitive unless E gets header-aware atoms (S2).
- Six protocols (Alcatel family, openSAFETY, STANAG 5066, DOF, DECT-MITEL-RFP, Asphodel) have no usable spec structure. They could in principle raise the count; I have no evidence that any would, and each would need m_eff of about 4 with no 7-byte run.
- One-way protocols (ACN, Pro-MPEG FEC, RTP, H.265 RTP, Browser Elections) have no second turn at all.

## Caveats
1. Counts what a spec requires. Real implementations add constants and fixed values the spec does not require; those support same-implementation generalisation only.
2. kappa is not measured (the dependence test H-R2 is the measurement); the merge rules are conservative (one relation per turn pair and per field). A less conservative merge, or independent fields counted separately, would raise m_eff by at most the number of distinct relations; the largest protocol total I recorded is 2 relations (iSCSI) and it would still be below 4 at kappa = 1.
3. Specs are recalled from memory; confidence is per component, and low-confidence ones are only in S3. The structure file under-describes the tail of long dialogues (turn 3-4 payloads for TDS, S7, SMB are mostly negotiated values).
4. Relations with a field under 4 bytes are not counted (accidental equality of a 2-byte field is not rare). The strict rarity rule is the same stand-in as in E0.
5. The 40 are the H4 headings, scored per sub-protocol; the 8 fresh headings are not included.

## Table
| Sub-protocol | m1 | other comps (primary) | m_eff k=1 | k=0.5 | A (turn-1 run >=7) | A (any turn) | first four turns, per spec |
|---|---|---|---|---|---|---|---|
| SAN protocols (iSCSI, ATAoE, FC, SCSI-OSD) / 0 | 0 | 2 | 2 | 1 | yes | yes | 1 c2s Login Request (BHS 48 B) ; 2 s2c Login Response: opcode 0x23, ISID (bytes 8-13) and ITT (16-19) copied from the request, ExpCmdSN equal to the request CmdSN, StatSN, MaxCmdSN, status class/detail 0000 ; 3 c2s next Login Request: ExpStatSN follows the response StatSN ; 4 s2c Login Response |
| SAN protocols (iSCSI, ATAoE, FC, SCSI-OSD) / 1 | 1 | 0 | 1 | 1 | no | no | 1 c2s FCIP Special Frame (encapsulation header) ; 2 s2c FSF reply (same four-byte start) ; 3-4 FC frames (ELS) whose layout I do not recall with confidence |
| OpenFlow / 0 | 0 | 1 | 1 | 0.5 | no | no | 1 c2s HELLO ; 2 s2c HELLO ; 3 c2s FEATURES_REQUEST (type 5) ; 4 s2c FEATURES_REPLY (type 6): xid copied from the request |
| NTP / 0 | 0 | 1 | 1 | 0.5 | no | no | 1 c2s mode 3 request (transmit timestamp at 40-47) ; 2 s2c mode 4 reply: origin timestamp (24-31) equals the request transmit timestamp ; 3 c2s next poll ; 4 s2c reply |
| DHCPFO / 0 | 0 | 1 | 1 | 0.5 | no | no | 1 c2s CONNECT ; 2 s2c CONNECTACK: xid copied ; 3-4 STATE / update messages with options whose order I do not recall |
| DCE/RPC and MSRPC / 0 | 0 | 1 | 1 | 0.5 | no | no | 1 c2s BIND ; 2 s2c BIND_ACK: call_id copied; transfer-syntax result at a variable offset (secondary address length varies) ; 3 c2s REQUEST ; 4 s2c RESPONSE: call_id copied from the request |
| DCE/RPC and MSRPC / 1 | 0 | 1 | 1 | 0.5 | no | no | 1 c2s connectionless REQUEST or PING ; 2 s2c RESPONSE/WORKING/FACK: activity UUID, interface UUID and sequence number copied ; 3-4 further fragments/acks |
| WITNESS interface / 0 | 5 | 1 | 6 | 5.5 | yes | yes | 1 c2s BIND for the interface ; 2 s2c BIND_ACK: call_id copied ; 3 c2s REQUEST (opnum) ; 4 s2c RESPONSE |
| Alcatel-Lucent ua/udp, ua3g, noe / 0 | unknown | - | - | - | - | - | no usable spec structure |
| ACN / 0 | 2 | 0 | 2 | 2 | yes | yes | 1 c2s (multicast) root-layer PDU; sACN is one-way, no reply turn |
| Pro-MPEG FEC over RTP / 0 | 0 | 0 | 0 | 0 | no | no | one-way RTP stream; repetition between datagrams is not counted |
| Nano/RaiBlocks / 0 | 0 | 0 | 0 | 0 | no | no | 1 c2s node_id_handshake (header + query cookie) ; 2 s2c node_id_handshake (same header, own cookie, signature over the client's cookie: no equality) ; 3 c2s signature response ; 4 s2c first request |
| Nano/RaiBlocks / 1 | 0 | 0 | 0 | 0 | no | no | 1 c2s keepalive (header + 8 peer slots) ; 2 s2c keepalive |
| SMB3.1 handshake / 0 | 1 | 0 | 1 | 1 | yes | yes | 1 c2s NEGOTIATE ; 2 s2c NEGOTIATE response (ProtocolId and StructureSize repeat the request's; ServerGuid random) ; 3 c2s SESSION_SETUP (MessageId 1) ; 4 s2c STATUS_MORE_PROCESSING_REQUIRED with a server-assigned SessionId (copied only from turn 5) |
| SIP and RTP / 0 | 0 | 2 | 2 | 1 | no | yes | 1 c2s request ; 2 s2c response starting 'SIP/2.0 ' at offset 0; Call-ID, From tag, Via branch and CSeq copied (variable offsets) ; 3 c2s ACK or the next request, same Call-ID ; 4 s2c |
| SIP and RTP / 1 | 0 | 2 | 2 | 1 | no | yes | TCP: same as UDP; RFC 5626 CRLFCRLF ping/pong are 2-4 byte messages |
| SIP and RTP / 2 | 0 | 0 | 0 | 0 | no | no | RTP is a one-way stream per direction; no reply turn |
| SIP and RTP / 3 | 0 | 1 | 1 | 0.5 | no | no | 1 c2s RTCP sender report (SSRC at 4-7) ; 2 s2c receiver report: the report block's source SSRC (offset 8) equals the sender SSRC |
| SNMP / 0 | 0 | 0 | 0 | 0 | no | no | 1 c2s request ; 2 s2c GetResponse: request-id and community copied (BER, variable offsets) ; UDP: no turns 3-4 in one exchange |
| TDS (MS SQL) / 0 | 0 | 0 | 0 | 0 | no | no | 1 c2s PRELOGIN ; 2 s2c PRELOGIN response (type 0x04, options) ; 3 c2s TLS ClientHello in TDS packets or LOGIN7 ; 4 s2c LOGINACK (0xAD token) or TLS ServerHello |
| TDS (MS SQL) / 1 | 0 | 2 | 2 | 1 | no | yes | 1 c2s CLNT_UCAST_EX / INST ; 2 s2c SVR_RESP: 0x05, 2-byte length, then 'ServerName;' at offset 3 |
| openSAFETY / 0 | unknown | - | - | - | - | - | no usable spec structure |
| Gopher / 0 | 0 | 0 | 0 | 0 | no | no | 1 c2s selector CRLF ; 2 s2c menu lines or document; menu ends '.\r\n' at a variable offset |
| Netgear NSDP / 0 | 1 | 1 | 2 | 1.5 | no | no | 1 c2s read request (header 32 B, signature 'NSDP' at 24) ; 2 s2c read response: client MAC (8-13) copied; 'NSDP' signature repeats |
| NSPI MSRPC interface / 0 | 4 | 1 | 5 | 4.5 | yes | yes | 1 c2s BIND for the interface ; 2 s2c BIND_ACK: call_id copied ; 3 c2s REQUEST ; 4 s2c RESPONSE |
| X11 / 0 | 0 | 0 | 0 | 0 | no | no | 1 c2s setup request ; 2 s2c reply: status 1, protocol 11.0 in the client's byte order (byte order is the only copied value, 1 bit) ; 3 c2s first request ; 4 s2c reply with sequence number 1 (16 bits) |
| Harman Pro HiQnet / 0 | 0 | 1 | 1 | 0.5 | no | no | 1 c2s message ; 2 s2c reply: destination address = request source address (6 bytes); sequence number copied (2 bytes) |
| Harman Pro HiQnet / 1 | 0 | 1 | 1 | 0.5 | no | no | TCP: same as UDP |
| Browser Elections / 0 | 4 | 0 | 4 | 4 | yes | yes | 1 c2s broadcast datagram; one-way |
| NFS family / 0 | 0 | 1 | 1 | 0.5 | yes | yes | 1 c2s RPC CALL ; 2 s2c REPLY: xid copied (offset 0), msg_type 1, reply_stat 0 (zeros) |
| NFS family / 1 | 0 | 1 | 1 | 0.5 | yes | yes | TCP: record mark then the same; xid copied at offset 4 |
| ROP MSRPC interface / 0 | 3 | 1 | 4 | 3.5 | yes | yes | 1 c2s BIND ; 2 s2c BIND_ACK: call_id copied ; 3 c2s REQUEST (EcDoRpcExt2) ; 4 s2c RESPONSE |
| WINREG interface / 0 | 3 | 1 | 4 | 3.5 | yes | yes | 1 c2s BIND ; 2 s2c BIND_ACK: call_id copied ; 3-4 REQUEST/RESPONSE |
| STANAG 5066 DTS / 0 | unknown | - | - | - | - | - | no usable spec structure |
| S7COMM / 0 | 0 | 1 | 1 | 0.5 | no | yes | 1 c2s COTP CR ; 2 s2c COTP CC: destination reference copied from the CR source reference (2 bytes only) ; 3 c2s COTP DT + S7 setup communication: bytes 4-10 are 02 f0 80 32 01 00 00 ; 4 s2c same bytes with ROSCTR 03 at 8 |
| HCrt (Hotline) / 0 | 2 | 0 | 2 | 2 | yes | yes | 1 c2s 'TRTP' 'HOTL' 0001 0002 ; 2 s2c 'TRTP' + 4-byte error code 0 ; 3-4 transactions (not recalled) |
| DOF protocols / 0 | unknown | - | - | - | - | - | no usable spec structure |
| DECT-MITEL-RFP / 0 | unknown | - | - | - | - | - | no usable spec structure |
| legacy SMB / 0 | 1 | 0 | 1 | 1 | yes | yes | 1 c2s SMB1 NEGOTIATE or NBSS session request ; 2 s2c NBSS positive response 82 00 00 00 or NEGOTIATE response (ff534d42 72 repeated) ; 3-4 SESSION_SETUP (PID/MID are 2 bytes) |
| PostgreSQL v3 / 0 | 1 | 0 | 1 | 1 | yes | yes | 1 c2s StartupMessage / SSLRequest ; 2 s2c 'S' or 'N' (SSL) or 'R' authentication request: 52 00 00 00 08 00 00 00 00 ; 3 c2s startup or password ; 4 s2c ParameterStatus 'S' messages |
| Asphodel / 0 | unknown | - | - | - | - | - | no usable spec structure |
| AirTunes / 0 | 4 | 2 | 6 | 5 | yes | yes | 1 c2s OPTIONS * RTSP/1.0 ; 2 s2c 'RTSP/1.0 ' status line at offset 0; CSeq copied (1-2 digits only) ; 3 c2s ANNOUNCE ; 4 s2c response |
| H.265/HEVC / 0 | 0 | 0 | 0 | 0 | no | no | one-way RTP; no reply turn |
| TTEthernet | n/a | - | - | - | - | - | no IPv4 TCP/UDP first message |
| NTLMSSP | n/a | - | - | - | - | - | no IPv4 TCP/UDP first message |
| DJI drone control | n/a | - | - | - | - | - | no IPv4 TCP/UDP first message |
| IuB interface | n/a | - | - | - | - | - | no IPv4 TCP/UDP first message |
| H.223 | n/a | - | - | - | - | - | no IPv4 TCP/UDP first message |
| X.509 certificates | n/a | - | - | - | - | - | no IPv4 TCP/UDP first message |
