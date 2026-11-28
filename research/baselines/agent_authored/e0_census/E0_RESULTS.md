# E0 structural census: result (independently agent-authored, not human-authored)

Method: `E0_COUNT_METHOD.md`, registered at commit 427cad0 (sha256 4a5579e6c01ba52bf0639247e4e427f1dafe4e1a2295e5750f9e438e37726ae1) before this tally. Code: `e0_tally.py` (standard library; reads `../descriptions/agent_descriptions.json`, sha256 f7aae570…262a5c). Output: `e0_tally.json` (sha256 0aeeca91877ec94d5fede6d893d456581de29e9d03b75f2f83a60a71a71fcd07). Spec-only: no B-AGENT rule files, no held-out data, no traffic. My own implementation of the plan's formulas; the frozen `specc` was not used and the engineer should cross-check.

## Verdict against the plan's go criterion
**Not met. 0 of 40 protocols are C-only and verified-capable at any N up to 909**, under the primary reading and under both sensitivities. By the plan's own rule this is the kill/redirect branch: the C-over-A claim looks structure-limited for this protocol set, not data-limited. Plan items: 28 protocols described with constants, 6 not applicable (no IPv4 TCP/UDP first message), 6 with no usable spec constants.

## Tally (primary: strict rare blocks, theta 27.4)
| N | verified-capable | of which A already covers | C-only |
|---|---|---|---|
| 20 | 0 | 0 | 0 |
| 40 | 0 | 0 | 0 |
| 72 | 1 (WITNESS) | 1 | 0 |
| 100 | 1 | 1 | 0 |
| 190 | 4 (WITNESS, NSPI, AirTunes, Browser Elections*) | 4 | 0 |
| 909 | 6 (adds ROP, WINREG) | 6 | 0 |

*Browser Elections rests on low-confidence derived offsets. Sensitivities: lenient rarity (S1) gives 6 capable at N=72 and 7 at 190, all A-covered, C-only 0; adding window literals and from-end constants (S2) gives 2 at N=72 and 4 at 190, C-only 0; theta 26.3 and 24.3 give the same counts as 27.4 on this grid. Median N_req of the protocols A does not cover (criterion b): not meaningful, only 2 have a finite N_req and both need m=1 (about 2.9e8).

## Why
The protocols that reach 4 or more rare blocks do so with a long contiguous constant (UUID pairs in DCE/RPC interface binds, the BROWSE mailslot name, the RAOP request line), which A can already express as a 7-byte literal. Short-run protocols (SMB2, PostgreSQL, NSDP, HCrt, ACN) hold 1 to 2 rare blocks: their other spec-fixed bytes are zeros, small codes or ASCII framing that the strict rule rejects. No protocol has several short constants separated by variable fields at a total of 4 or more rare blocks, which is where C would beat A.

## Bounds and unknowns (method item 11)
- Lower bound for C-only at N <= 190: 0. The six entries with no usable structure (Alcatel-Lucent ua/udp/ua3g/noe, openSAFETY, DOF, DECT-MITEL-RFP, STANAG 5066, Asphodel) and DJI (no IPv4 first message known) could in principle move the count, so the strict upper bound is 7. Reaching 3 would need three of those proprietary or restricted protocols to be C-only; I have no evidence for that.
- Low-confidence described entries (FCIP, Pro-MPEG FEC, Browser Elections): none is C-only; none changes the verdict.
- A-expressible here means only a 7-byte constant run exists. NFS has an 8-byte run of zeros and a small constant; A could write it but the gate would reject it as a frequent value, so "A covers it" is generous to A for NFS.

## Caveats
1. This counts what a spec fixes. Real implementations add constants (capability bitmaps, product strings, TSAP values) that a spec does not require; those would only support same-implementation generalisation and are out of this census.
2. The frequent-value rejection is stood in for by two fixed byte classes; the data-driven excess test may reject more (or fewer) blocks. m is an upper bound on usable blocks.
3. The descriptions were written from memory (confidence labels per protocol, no online verification). A wrong constant or offset changes a row; the table shows which entries are low confidence.
4. The 40 are the H4 headings; the 8 fresh-slice headings were not tallied.
5. Reach (end offset of the last counted block): about 47-51 for the DCE/RPC interface binds, 167 for Browser Elections, 16 for AirTunes; the column is in the table.

## Per-protocol table
| Protocol (best first-message type) | status | m strict | m lenient | longest const run | A-expressible | N_req (theta 27.4) | reach (byte) | confidence |
|---|---|---|---|---|---|---|---|---|
| SAN protocols (iSCSI, ATAoE, FC, SCSI-OSD) (FCIP (Fibre Channel over TCP) | described | 1 | 1 | 4 | no | >1e6 | 4 | low |
| OpenFlow (OpenFlow) | described | 0 | 0 | 1 | no | n/a (m=0) | - | high |
| NTP (NTP) | described | 0 | 0 | 0 | no | n/a (m=0) | - | high |
| DHCPFO (DHCP failover (CONNECT)) | described | 0 | 0 | 1 | no | n/a (m=0) | - | medium |
| DCE/RPC and MSRPC (DCE/RPC connection-oriented ) | described | 0 | 0 | 3 | no | n/a (m=0) | - | medium |
| WITNESS interface (MS-SWN Witness Protocol) | described | 5 | 5 | 21 | yes | 72 | 51 | medium |
| Alcatel-Lucent ua/udp, ua3g, noe | no described structure | - | - | - | - | - | - | - |
| TTEthernet | not applicable | - | - | - | - | - | - | - |
| NTLMSSP | not applicable | - | - | - | - | - | - | - |
| ACN (ACN root layer (ANSI E1.17 /) | described | 2 | 4 | 16 | yes | 21412 | 12 | high |
| Pro-MPEG FEC over RTP (Pro-MPEG COP3 / SMPTE 2022-1) | described | 0 | 0 | 0 | no | n/a (m=0) | - | low |
| Nano/RaiBlocks (Nano node protocol) | described | 0 | 0 | 1 | no | n/a (m=0) | - | medium |
| SMB3.1 handshake (SMB2/3 NEGOTIATE) | described | 1 | 1 | 30 | yes | >1e6 | 8 | medium |
| SIP and RTP (SIP request) | described | 0 | 1 | 4 | no | n/a (m=0) | - | high |
| SNMP (SNMP (v1/v2c/v3) message) | described | 0 | 0 | 1 | no | n/a (m=0) | - | high |
| TDS (MS SQL) (TDS PRELOGIN) | described | 0 | 0 | 2 | no | n/a (m=0) | - | medium |
| openSAFETY | no described structure | - | - | - | - | - | - | - |
| Gopher (Gopher request) | described | 0 | 0 | 0 | no | n/a (m=0) | - | high |
| Netgear NSDP (Netgear Switch Discovery Pro) | described | 1 | 1 | 4 | no | >1e6 | 28 | medium |
| NSPI MSRPC interface (MS-NSPI Name Service Provide) | described | 4 | 5 | 21 | yes | 186 | 47 | medium |
| X11 (X11 connection setup) | described | 0 | 1 | 6 | no | n/a (m=0) | - | high |
| DJI drone control | not applicable | - | - | - | - | - | - | - |
| Harman Pro HiQnet (HiQnet) | described | 0 | 0 | 2 | no | n/a (m=0) | - | medium |
| Browser Elections (MS Browser protocol, Electio) | described | 4 | 5 | 17 | yes | 186 | 167 | low |
| NFS family (ONC RPC call, UDP) | described | 0 | 1 | 8 | yes | n/a (m=0) | - | high |
| ROP MSRPC interface (MS-OXCRPC EMSMDB (carries Re) | described | 3 | 5 | 21 | yes | 904 | 47 | medium |
| WINREG interface (MS-RRP Windows Remote Regist) | described | 3 | 5 | 21 | yes | 904 | 43 | medium |
| STANAG 5066 DTS | no described structure | - | - | - | - | - | - | - |
| S7COMM (ISO-on-TCP (RFC 1006) COTP C) | described | 0 | 0 | 3 | no | n/a (m=0) | - | high |
| IuB interface | not applicable | - | - | - | - | - | - | - |
| HCrt (Hotline) (Hotline Connect) | described | 2 | 3 | 12 | yes | 21412 | 8 | medium |
| DOF protocols | no described structure | - | - | - | - | - | - | - |
| DECT-MITEL-RFP | no described structure | - | - | - | - | - | - | - |
| legacy SMB (SMB1 / CIFS and NBSS) | described | 1 | 2 | 9 | yes | >1e6 | 8 | medium |
| PostgreSQL v3 (PostgreSQL frontend/backend ) | described | 1 | 2 | 8 | yes | >1e6 | 8 | high |
| Asphodel | no described structure | - | - | - | - | - | - | - |
| H.223 | not applicable | - | - | - | - | - | - | - |
| AirTunes (RAOP / AirPlay audio (RTSP)) | described | 4 | 5 | 20 | yes | 186 | 16 | medium |
| H.265/HEVC (HEVC RTP payload (RFC 7798)) | described | 0 | 0 | 0 | no | n/a (m=0) | - | medium |
| X.509 certificates | not applicable | - | - | - | - | - | - | - |
