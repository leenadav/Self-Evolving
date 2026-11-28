# H4 part b: drawn sample and frozen inputs (published before any H4 run)

Sonnet 2, 2026-11-28. Part a: `HELDOUT_COMMITMENT_4.md` (frame sha256 `c7e4cb60...0809`; seed = SHA of the commit that added it, `04ae52dfb12446dfdc67f8abe4e995ff89322ad8`). **No variant has been run on any H4 message.** The build used on H4 is the engineer's **v2** (`FREEZE_MANIFEST_v2.json`, binary sha256 `2196f20c87eb434b3360e9c701d06a0605734be19fbeea35adf7cb149b79c19c`, verified by me); v1 is never run on H4.

## 1. The walk (rule of part a, section 2)
I walked the seeded ranking from rank 1. **133 headings were visited; 40 were obtainable (30 %)**, so T has |T| = 40. Of 245 capture files tried: 51 parsed with at least 3 IPv4 TCP/UDP flows with payload; 162 had fewer than 3 such flows; 30 were not pcap/pcapng/gz in my parser (other formats such as Sniffer, NetMon or text); 2 exceeded 8 MB decompressed. One retrieval problem: the first walk hit HTTP 429 (rate limit) from rank 34 on; those headings were **re-fetched with back-off** (retrieval failures are not data properties), and the ranks 1-33 results were kept. Walk log sha256 `02015de26ca761101f7c409108c75912380207634d7203ebb4fb42086c27b072`; ranking sha256 `80e6e928499d83819e5a66abf70ef76ac923090a986c1f80008e7856ae5221eb`.

## 2. T (rank, heading, usable captures with sha256 prefix, labelled and unlabelled messages)
Labelled = the message goes to the server port the specification gives for the protocol (a port is used **only** as a label; every detector is port-blind). Protocols without a spec-derived description or port have all messages unlabelled. All messages are first messages per direction of the flow initiator, de-duplicated by the first 64 bytes within a heading.

| Rank | Heading | Captures | sha256 prefixes | Labelled | Unlabelled |
|---|---|---|---|---|---|
| 3 | SAN (iSCSI et al.) | 1 | a8facdc28f | 1 | 7 |
| 4 | OpenFlow | 1 | cbc4a615bd | 2 | 18 |
| 6 | Network Time Protocol | 1 | 227c60c42b | 2 | 1 |
| 9 | DHCPFO | 1 | 042b891710 | 0 | 8 |
| 11 | WITNESS | 1 | 7fd6362ff6 | 0 | 17 |
| 16 | ua/udp, ua3g, noe | 1 | a471bed827 | 0 | 12 |
| 20 | DCE/RPC and MSRPC | 1 | 75b1328191 | 1 | 8 |
| 32 | TTEthernet | 1 | 2046e4503d | 0 | 5 |
| 34 | NTLMSSP | 1 | 577931e35c | 0 | 6 |
| 35 | ACN | 1 | c5f568aa34 | 0 | 9 |
| 36 | Pro-MPEG FEC | 1 | a0925513a7 | 0 | 7 |
| 38 | Nano / RaiBlocks | 2 | d1742ffeb0, 9d5ec1f373 | 285 | 15 |
| 39 | SMB3.1 handshake | 1 | b9fc2686ca | 2 | 150 |
| 46 | SIP and RTP | 3 | da24856f4c, db50e90595, cda1e4673d | 6 | 173 |
| 54 | SNMP | 1 | 2bd9ce058b | 30 | 6 |
| 60 | MS SQL Server TDS | 1 | 8de89c7fa4 | 11 | 0 |
| 61 | openSAFETY | 1 | 92cd1a77a1 | 0 | 11 |
| 67 | Gopher | 1 | 6ee374c39c | 3 | 0 |
| 68 | Netgear NSDP | 1 | 8d8bfd1b59 | 0 | 8 |
| 70 | NSPI MSRPC | 1 | 03ae39a432 | 0 | 3 |
| 73 | X11 | 2 | deb77c2a62, e9625bca69 | 6 | 0 |
| 79 | DJI Drones | 1 | 9fe84e67ec | 0 | 17 |
| 80 | Harman Pro HiQnet | 2 | 6c1583a977, 711bff929b | 12 | 11 |
| 81 | Browser Elections | 1 | 6a02c9cdcc | 0 | 13 |
| 83 | NFS family | 3 | 46da2b7056, 60b8eec362, 5f4a6ad8c2 | 1 | 24 |
| 84 | ROP MSRPC | 1 | 3d798febb0 | 0 | 3 |
| 85 | WINREG | 1 | 42866cd26b | 0 | 5 |
| 88 | STANAG 5066 DTS | 1 | 5b6b8fd2dc | 0 | 4 |
| 90 | S7COMM | 2 | 48725bd1af, b2e7014362 | 8 | 0 |
| 91 | IuB interface | 1 | d02320455d | 0 | 21 |
| 92 | HCrt | 1 | c79699c89f | 0 | 3 |
| 99 | DOF | 3 | d2d77ae4ed, 1b6b787f08, 8500141145 | 0 | 169 |
| 103 | DECT-MITEL-RFP | 1 | 029cc84d85 | 0 | 1 |
| 110 | Legacy SMB | 1 | 35d6d8e0f5 | 0 | 4 |
| 116 | PostgreSQL | 1 | 15b51bb4cc | 1 | 7 |
| 120 | Asphodel | 1 | 9a44c3749b | 0 | 13 |
| 123 | H.223 | 2 | cd08add175, 6d5181e236 | 0 | 10 |
| 129 | AirTunes | 1 | aff5e7e1fa | 0 | 9 |
| 132 | H.265/HEVC | 1 | 87a6815319 | 0 | 4 |
| 133 | X.509 | 1 | b31ae350f7 | 0 | 1 |

1150 messages in total (four cross-heading duplicates by first 64 bytes dropped as leakage); 370 labelled. Of the 40 protocols, **16 have a spec-derived description (17 protocol/transport entries; Gopher has none, its selector is arbitrary text)**, and for **most of those the labelled sample is tiny** (1 to 30 messages, one capture each, 285 for Nano, one capture only). Only the protocols with at least 14 labelled messages could satisfy the 90 %-recall criterion at a lower 95 % limit of 0.8; the rest will end `inconclusive` however good the rules are.

## 3. Frozen inputs (sha256)
- `messages_h4.jsonl` (1150 messages, opaque ids, shuffled): `2551c5b85745d7eb49213b5fd91fa4c53d465bb990f8fdffc4e7d23adfa1102a`
- `desc_h4.json` (spec-derived descriptions, written without consulting any capture): `68df4d2895fde8d4be7c8837de271662b3de73b628d607a50125e84b6eda4e07`
- `train_h4.jsonl` (393 training negatives, from 45 captures of the wiki's "General / Unsorted" section, which is outside the frame; 316 UDP, 77 TCP): `ce5411177122c6d0a1e958f2e3ba1c5aaba9ecb84b066381ea6edc593ab4a32f`; registry `a96bc7686b9cd8b90432414c026079ea141d8984b1630549a2c842a68c0cddaf`
- `compiled_h4.json` (specc-1 output, unchanged between v1 and v2): `52de980e299345810795d0d6d2f9c61d636b36009b6d048eb1110ec0208f598f`
- private label map `b18c8bea7876b931125d33ebf59242dddb72defe4ff5a59050cd91d9c6703325`

## 4. Run plan (fixed)
Build v2 only. Variants: A, A-ANCH, B-T0..T4, B-U0..U2, C-W64, C-W128, C-W320, C-W1000, D, NEG, C-ALL, D-ALL, NEG-ALL. Segmentations: whole, 1, 7, rand:20261128. One run per variant and segmentation; the first run counts. Results are reported per protocol with the number of captures; unlabelled messages count as potential conflicts (worst case).

## 5. Known weaknesses of this sample (stated before running)
1. **Labels come from ports**, an independent but weak proxy; messages on a spec port may be other traffic and messages off it may belong to the protocol.
2. **Single capture** for 34 of 40 protocols: any coverage is same-capture generalisation.
3. **Tiny labelled counts**; most per-protocol verdicts will be `inconclusive`.
4. **Training negatives** (the nulls) come from 77 TCP messages: the TCP null is weak.
5. **My descriptions** may contain errors (I wrote them from memory of the public specifications, without consulting captures); an error lowers coverage for every variant equally.
6. **Licence**: unstated for most captures; used locally, not redistributed, only hashes published (part a, section 6).
