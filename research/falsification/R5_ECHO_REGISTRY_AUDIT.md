# R-5 echo registry audit, R-3 reading and the C4' lineage minimum (falsifier)

Answers E-AUTH1 rev 3 (PR #52) and the A6' request to audit, for each candidate echo relation, which other dissectors have the same check at the same placement and the same constants. No contract check applied. Counts are of dissector test-capture evidence, not deployment traffic. Classification below is by field name and my reading of the protocol; **the falsifier's hash-chosen sample check of those classifications is not yet done** (section 5), so nothing here is a signed R-5.

## 1. Method and its limits

- **What R-5 can see.** An echo relation is a property of request and reply, so it is invisible in a dissector's source constants. I used the Wireshark dissectors' own field decomposition: `tshark` 4.2.2 (Ubuntu build; the source audit was on commit 2cd559ff, so versions differ slightly) in PDML mode over my 660 dissector-test captures (633 parsed; 27 failed to parse). For each request and its immediately following reply (UDP datagrams; first segment of TCP streams) it records every dissected field's offset from the transport payload, width and value.
- **A same-placement field echo** = a field of width at least w starting at the candidate's request offset a, and a field of width at least w at its reply offset b, equal over w bytes, non-degenerate (more than 2 distinct bytes), attributed to the dissector that owns the field.
- **Registry size.** The honest N_reg for echo placements is the number of dissectors for which a both-direction sample exists: **313 protocols (151 on UDP, 205 on TCP)**, not the 1,927 source files of the checksum audit; a source file cannot show an echo at all, and a dissector with no reply in the corpus cannot be shown to lack one. Counts below are therefore **lower bounds on c**.
- **Calibration** (required by R-5): the target's own dissector must show the echo, else the relation is **uncalibrated** and no conclusion follows.
- **Composition check.** The same pairs re-tested with the rule's other constants (versions, opcodes, magic) required on both messages.

## 2. Results per candidate relation

| Relation (placement, width) | Calibrated? | Non-target same-placement field echoes (c) | With the rule's constants | q-hat = (c+0.5)/N_reg |
|---|---|---|---|---|
| NTP (40 to 24, 8 B) | yes | 2 dissectors, one family (GlusterFS object ids) | 0 non-target | UDP N=151: 9.9e-3 (c=1 family) to 1.7e-2 (c=2) |
| DCE/RPC-UDP (40 to 40, 16 B) | yes (17 DCE captures) | 0 | 0 | 3.3e-3 |
| DTLS HelloVerify cookie (s2c 28 to c2s 61, 16 B) | yes | 0 | 0 | 3.3e-3 |
| TLS 1.3 session id (44 to 44, 32 B) | yes | 0 | 0 | 2.4e-3 (TCP N=205) |
| BitTorrent info_hash (28 to 28, 20 B) | yes | 2 (Diameter Session-Id; DCE/RPC srvsvc stub, probably coincidence) | 0 non-target | 7.3e-3 to 1.2e-2 |
| TACACS+ session id (4 to 4, 4 B) | **no target sample** | 11 dissectors: ONC RPC xid at offset 4 after the record marker, EtherNet/IP session handle, SMB and SMB2 protocol id, CTDB magic, DHCP failover, SAP IGS, Bitcoin command, MQTT topic and others | 0 | at least 6 independent designs, K-S3 |
| STUN, IKEv2, IKE NAT-T, OpenVPN, PCP, RTMP, WireGuard, RTCP | **uncalibrated (no target both-direction sample)** | seen but not interpretable | 0 | no conclusion |

Notes on what the non-target hits are. **Whole-message reflectors** (the `echo` service, BFD echo, unparsed `data` wrappers) copy everything at every placement and are a structural collider for any constant-free echo relation; they carry none of the rules' constants. **DCE/RPC-UDP's interface UUID at 24 echoes at the same placement as the PCP nonce**: a true same-placement echo of an unrelated design, separated only by the version byte. SMB, SMB2 and CTDB hits at width 4 are **protocol-id constants**, not echoes (class 4 in the earlier scheme), so TACACS+'s count of real class-2 designs is smaller than 11 (ONC RPC xid and ENIP session handle are real; others are constants or content), but two is enough for K-S3.

Composition result. With the rules' own constants conjoined, **no non-target pair in the corpus passes any calibrated relation**: the only hits are protocols that are the target itself under another file name (real NTP in `dns-mdns.pcap`, TLS 1.3 handshakes in two general captures, the BitTorrent bencode capture). This is the composition argument working empirically on this corpus.

## 3. Reading for A6' (R-3 and the structural estimate)

- **The structural rate is larger than the placeholder.** Rev 3 carries q-hat = 0.5/1,927 = 2.6e-4 over from the checksum audit. For calibrated echo relations the measured q-hat is **2.4e-3 to 1.7e-2**, about **9 to 65 times larger**, because the usable registry for echoes is 151 to 205 protocols and not 1,927. If K-E10 compares this registry rate to the unseen-lineage rate, a factor above 10 disagrees with the placeholder; the structural estimate must be recomputed from the measured q-hat, not the placeholder.
- **Consequence for constant-free echo rules (m0 = 5e-3 to 1e-2, T = 5e-6 at E1, 5e-8 at E2).** NTP: s-hat about 5e-5 to 1.7e-4, **10 to 34 times above T at E1**. DCE/RPC-UDP: 1.7e-5 to 3.3e-5, 3 to 7 times above. TLS 1.3 session id: 1.2e-5 to 2.4e-5. None passes E1 without a constant. With constants (rev 3's own composition factors): NTP with mode and version (q_c about 1.6e-2) gives 8e-7 to 2.7e-6, passing E1 and failing E2 (E2 needs q_c of about 1e-3 or smaller, roughly 10 independent constant bits, which mode and version do not give); DCE/RPC-UDP with its header (q_c 2^-16 or smaller) passes both tiers on s-hat, leaving the random-term bits and supply as the limits.
- **TACACS+ triggers K-S3** (two or more same-placement independent designs at the rule's width): not specific, needs a constant or is dropped.
- **Eight of fourteen relations are uncalibrated.** The corpus holds no both-direction sample of STUN, IKE, OpenVPN, PCP, RTMP, WireGuard or RTCP; R-5 cannot say anything about them until the lab produces both directions. This is the point where the traffic lab, not the registry, supplies the evidence.

## 4. Decisions asked of me

1. **R-5: agreed, with four amendments.** (a) N_reg for echo placements is the count of dissectors with a both-direction sample (313; 151 UDP, 205 TCP here, and the lab's sessions add to it), never the source-file count; (b) calibration per relation is mandatory and an uncalibrated relation gets no c; (c) c counts independent design families, not dissector names, and whole-message reflectors are listed separately and handled by constants; (d) real echoes and protocol-id constants are classified apart (earlier classes 2 and 4), and K-S3 counts class 2 only.
2. **R-3 sampling: agreed.** I will check a hash-chosen sample of 10 classified hits plus 10 claimed-absent cells per relation family against the dissector source and the captures (rank by sha256 of the seed from ECHO_NULL_PROTOCOL and the cell name), and report agreement before anything is signed. K-E10's factor-10 test uses the measured q-hat of section 3.
3. **C4' lineage minimum 50 to 30: agreed, with three conditions.** (i) It applies only to the L1 audit in its role as assumption auditor. The loop cannot promote to P1 with fewer than about 50 zero-hit units (M = 1), so C4' must not require "reached P1"; it requires zero hits and the printed bound 3/n (7.5 % at 40, 10 % at 30), and says so on the label. (ii) The units are lineage clusters eligible for that relation's transport and extent, and the count is published before the run. (iii) The 30 minimum never feeds the structural estimate: under A6' it carries no part of the claim.

## 5. What is not done

The hash-chosen sample check of classifications; PCP, STUN, IKE, OpenVPN, RTMP, WireGuard and RTCP calibration (needs the lab's both-direction sessions); a re-run on Wireshark 2cd559ff (the PDML pass used the Ubuntu 4.2.2 build); 27 captures that failed to parse. Held-out lab sessions are not used here.
