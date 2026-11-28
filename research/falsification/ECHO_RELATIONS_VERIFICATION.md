# Echo relations behind E0-S K-AUTH: independent verification (falsifier)

Request: verify the three relations that put K-AUTH exactly on the line in E0-S (PR #35): NTP origin/transmit, DCE/RPC-over-UDP activity UUID, SIP Call-ID; also RTCP and NSDP; and check whether S6 and the loopback contain both directions of those flows. Scope: spec offsets, registry cross-check, and a screen of the dissector-test corpus. No contract check applied. Modelled bits are not measured false-positive rates.

Sources: Wireshark commit 2cd559ff (dissector tree), RFC 5905, C706 ch.12, RFC 3261, RFC 3550 (from memory of the specs, cross-checked against the dissector code where cited). Screen scripts (not committed with data): scan.py sha256 1aeb09ab..., null2.py 283ac486.... The corpus is my private acquisition of 660 Wireshark test captures (class D, synthetic, untrusted).

## 1. Relations and offsets

| Relation | Verdict | Evidence |
|---|---|---|
| NTP: server origin timestamp = client transmit timestamp, c2s@40 to s2c@24, 8 B | **Verified** | packet-ntp.c lines 1651-1666: reftime 16, origin 24, receive 32, transmit 40, each 8 B. RFC 5905: the server copies the client's transmit timestamp into the origin field. |
| DCE/RPC CL: activity UUID, c2s@40 to s2c@40, 16 B | **Verified** | packet-dcerpc.c ~6570-6600: 8-byte fixed part (version, ptype, flags1, flags2, drep 3, serial_hi), then object UUID 8, interface UUID 24, activity UUID 40, boot time 56, if version 60, seqnum 64, opnum 68, frag_len 74. Wireshark itself pairs call and reply by (conversation, seqnum, act_id) (lines 6334, 6412). |
| SIP: Call-ID (also Via branch, From tag) echoed in the response | **Verified, not placement-fixed** | RFC 3261 8.2.6.2: a response copies Call-ID, From, To (adds a tag), CSeq and Via. Compact form `i:`. Header-anchored text, so the engine needs header-aware extraction, not an offset. |
| RTCP: SR sender SSRC @4 = RR report-block SSRC @8 | **Verified, narrow** | RFC 3550 6.4.1 and 6.4.2; packet-rtcp.c: sender SSRC at 4, source SSRC at the start of each report block. |
| NSDP: client MAC @8 (6 B) and sequence @22 (2 B) | **Unverified** | No NSDP dissector in the registry. The layout is from memory on both sides (E0-S and mine); it agrees, but that is one memory, not two sources. |

Caveats that change what a rule can claim:

- **NTP.** SNTP minimal clients send an all-zero transmit timestamp (two such flows are in the corpus); a zero echo must count 0. The seconds half is near-constant, so at most the 32 fraction bits carry entropy, and only if the client randomises them. Kiss-o'-death replies also echo.
- **DCE/RPC.** Fields are in the sender's drep. If client and server differ in byte order, the first three UUID components are swapped and the raw-byte echo fails (a recall loss only). The activity UUIDs in 17 DCE test captures are DCE v1 time-based UUIDs with a constant clock-sequence and node (`...4000 8000 0000 0000 000N`), so the "random activity UUID" premise is false for them.
- **SIP.** Call-ID is "globally unique", cryptographic randomness is only a SHOULD.
- **RTCP.** SRTCP encrypts everything after the first 8 bytes, so the report-block SSRC is ciphertext in WebRTC and SRTP traffic. An RR needs at least one block.

## 2. Do S6 and the loopback contain both directions?

| Corpus | Direction coverage | Consequence |
|---|---|---|
| S6 (first-message set, 1150 messages in my copy) | **client-to-server only: 0 server messages** | No echo relation can be evaluated or have its null measured on S6. |
| Released loopback F_S (my copy, 241 first messages) | **client-to-server only**; clusters present: NTP (6 sessions); none for DCE/RPC-DG, SIP, RTCP or NSDP | I cannot confirm any reply was captured; none is in what I hold. Three of the five relations have no loopback session at all. |
| Dissector-test captures (class D, 660 files, 446 both-direction UDP flows in 115 files) | NTP 5 flows in 1 file; SIP 5 both-direction flows (11 files hold SIP, mostly one-way CDR); DCE/RPC-DG 17 DCE files; RTCP 0; NSDP 0 | Relation holds where present, but this is synthetic, one lineage per file and N_eff is small. |
| Natural captures (class N) | **0 both-direction units in my holdings** | Each of the three is decisive and has no class-N evidence. |

(Four non-DCE files passed my loose DCE gate in the first scan with the relation holding in the reverse direction; I did not run them down and they do not enter the DCE count.)

## 3. Null screen: does the same placement echo in non-target flows?

For every both-direction UDP flow, equality of the relation's bytes at its placement, with trivially degenerate values (at most 2 distinct bytes) excluded, excluding files of the target protocol.

| Relation | Non-target hits | Reading |
|---|---|---|
| NTP, 8 B | 6 files (afs, dns, 4 gluster) | Structured constants (0x00000001 00000002, 0xdeadbeef, ASCII tail of a name, RPC fields). No random echo seen. |
| DCE/RPC, 16 B | 8 files (ayiya, bittorrent, bt_utp, cipmotion, cisco_sm, dlsw, do_irp, glusterd) | Patterns: 2001:db8 prefix, `00..11111111 22222222`, ASCII `IN IP4 192.0`, 10111213 test fill. No random echo seen. |
| RTCP, 4 B | 3 files (adwin-config, amt `12345678`, enrp) | Width 4 gives collisions at screen scale. |
| NSDP, 6 B + 2 B | **30 files of 115** | Header mirroring and test constants; the relation is not discriminating. |

Reading: "the source is high-entropy by spec" is a property of the target, not of the non-target null. The null is structural sharing and it is not zero: constants, header mirroring and test patterns match at the same placement. These are synthetic captures, so the rates are not estimates for real traffic, but they show that the 2^-bits model has no mechanism behind it. The conditions that would give an echo relation a null:

1. The matched value must not be a corpus-wide constant (not present at that placement in other flows), and not degenerate.
2. Zero or low-entropy values count 0.
3. A true-placement ladder per relation on class-N units, as for the checksum placements, not a placebo ladder.

## 4. Verdict for the coordinator

- NTP, DCE/RPC-DG and SIP: the three relations and offsets are **correct**. NTP and DCE/RPC offsets agree with the registry; SIP is header-anchored.
- None of the three has class-N or loopback both-direction evidence in what I hold (S6 has no server messages; the loopback copy holds first client messages only; DCE/RPC-DG, SIP and RTCP have no loopback sessions). So the capability count of 3 is a spec reading with **no measured null**. It does not move K-AUTH from "on the line" to "passed"; it stays a capability count under assumption A.
- NSDP is unverified and its relation fires in 30 of 115 non-target files: drop it from the capable count (no effect on the 24.3 line, it is not one of the three).
- RTCP is verified but narrow (cleartext RTCP only).
- Under my D-036 reading (P1), mechanism-bound bits come only from integrity checks. Echo bits are empirical structural bits and do not meet the mechanism-bound bar without a measured null on class-N units. That ruling on whether they count in K-AUTH is the PI's and theorist's; I label any echo-path claim "empirical, null not measured".

Asks to unblock: both-direction natural captures (or loopback sessions with server replies) for NTP, DCE/RPC-DG and SIP; from the engineer, the loopback generator's reply capture, if it exists.
