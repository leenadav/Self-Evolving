# H-2 descriptions: results (label "H-2 descriptions", H4 message reuse count 2)

Descriptions: independent agent-authored (not human-authored), sha256 f7aae570...a5c. Build v2 (2196f20c...), gate cgate-v1 as frozen, hashes in HELDOUT_COMMITMENT_H2.md (fc11b70). 19 variants x 4 segmentations on the 1150 H4 messages. 90 candidate rules from 40 protocol entries; theta 27.4 bits.

## Conversion (mine, sound relaxations)
Enum wider than 8 bytes or variable length became const alternatives (6 entries; SIP 14 methods). Open upper length became 16777219 (4 messages). One SIP window (7-byte literal, extent 1992; format allows 3-6 bytes, extent <= 256) was dropped. First conversion attempts were rejected by the runner (16 SIP/TCP rules for an open length, 14 SIP/UDP for the window); those runs were discarded and the set recompiled before the commitment. A-ANCH on the full set fails: five DCE/RPC-family rules (WITNESS, NSPI, ROP, WINREG, MS-TSCH) give an anchored signature over 512 characters. A-ANCH was therefore run on the set without those five ("A-ANCH-x5", 75 candidates).

## Admission
A 30/90 admitted (rest inexpressible), B-T0..T4 and B-U0..U2 30/90, C-W64 51/90, C-W128 62/90, C-W320 / C-W1000 / D / C-ALL / D-ALL 63/90, NEG and NEG-ALL 90/90 (gates off).

## Recall (labels = the author's server ports; label only, detectors are port-blind)
Only one protocol gains over A on real traffic with no field-bit dependence:
- MS Browser election (NetBIOS mailslot BROWSE, udp/138): C-W320, C-W1000, D, C-ALL, D-ALL match 32 of 32 udp/138 messages; A and every B variant match 0. Only 6 of the 32 come from the Browser-heading capture; 26 come from other headings' captures (background NetBIOS). All 32 are on the author's port. I have not adjudicated them beyond the port (the rule requires election-request structure, but this is not a content check). Its admission is 63.6 bits, 53.1 without field atoms, both above theta: no field-bit dependence. It depends on the window atom, which only C/D can express. One gain protocol is far short of the G-V2 target (5 gains, 0 losses out of 30).
- ACN: 9 matches in A and in C/D alike (A already expresses it).

## Admissions that depend on field bits (flag for the cgate-v1 field-power review)
Counterfactual compile with enum/mask/range/length_of replaced by `any`: 63 admitted become 58. Five rules are admitted only because of field bits (bits with, bits without, theta 27.4):
- E22-HiQnet-tcp: 33.7 / 16.0 (length-consistency field). Produces the 4 of 11 HiQnet-TCP matches in C/D.
- E00-iSCSI-tcp: 29.9 / 24.9 (mask + range). Produces the single D / C-ALL / D-ALL iSCSI match (1 of 1).
- E15-TDS_PRELOGIN-tcp: 27.9 / 17.1. No matches.
- E28-COTP (RFC 1006): 36.4 / 27.3 (0.1 under theta). No matches.
- E34-PostgreSQL: 49.5 / 8.0 (length field + 4-byte enum). The 10.6-bit length-consistency issue I raised earlier is now 41.5 field bits. No matches.
So 5 of the 5 true-positive matches that are not Browser/ACN rest on field bits. Field bits come from the unmodified cgate-v1 composition; the event test has little power at 14-19 training units (open escalation).

## Misfires
No cross-heading labelled misfire in any C or D variant. A: 3 (DHCPFO x2, NFS x1 against SAN captures; A signatures of the 16-byte zero run and ONC RPC). B-T4: 7, B-T3: 3, B-T0: 3, B-T2: 1; B-U variants 0. NEG-ALL (all gates off): 428 matches including 285 Nano on its port, 30 SNMP, which shows what the gate removes.

## Not covered by any production variant
Nano (285 msgs on its ports), SNMP (40), TDS (11), NTP (5), S7COMM (8), X11 (6), SMB2/3 (6), OpenFlow (2), Gopher (3), ONC RPC (18), NFS, DCE/RPC family: no production variant matches them. Reasons are weak constants (below theta), already identified by the engine, or inexpressible. NTP is matched only by NEG (5/5).

## Segmentation
0 differing results for every variant at 1-byte, 7-byte and random segmentation, except A-ANCH-x5 at 1-byte: 3 messages go from unknown to budget_exhausted (both no_match).

## Fresh slice (ranks 134-141), first look
Not obtainable under the rule: STANAG SIMPLE 1 flow, MS-TSCH 1, Iu-CS 2, SMB3.1.1 1, RFID 0, Wi-Fi 0, usbdump and Kaspersky not pcap in my parser. 0/8. A below-rule look at the 9 messages from the four captures with flows (no rate claim): A, C-W320, D, D-ALL: 0 matches (abstentions on MS-TSCH and SMB3.1.1 for C/D). B-T3 labels the MS-TSCH RPC message as iSCSI (a misfire; the MS-TSCH rule did not fire). Nothing tested on the author's 2 applicable fresh entries beyond that.

## Statements
This set contradicts neither the engineer's gate nor the H4 conclusion: the independent author's descriptions raise the number of admitted protocols with a gain over A from 0 to 1 (Browser), plus 2 whose only support is field bits. G0-type rates remain unestablished (1 gain protocol among 40 headings, upper 95% ~13% for a 1/40 rate). Limits: my conversion choices, the 40-heading sample, 26 port-only labels for Browser.
