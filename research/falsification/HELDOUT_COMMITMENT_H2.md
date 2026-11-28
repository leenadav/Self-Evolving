# Commitment H-2 (hash only, published before the fresh-slice run)

Author of the descriptions: independent agent (agent-authored, not human-authored). Description file sha256 f7aae5705ecaa17162998682556ec7056230100a243ad764054a09697a262a5c (verified against PR #6 head 8c6f101).

Run label: H-2 descriptions. H4 message set reuse count: 2. Gate: cgate-v1 as frozen. Build: v2, sha256 2196f20c87eb434b3360e9c701d06a0605734be19fbeea35adf7cb149b79c19c.

| artefact | sha256 |
|---|---|
| converted description (desc_h2.json) | fb25535f94d02b7ce22db75abb91c33c2c470baf15daec82a187296e9e63208d |
| compiled set | babfe2221c85480e48920356e34ffc8692a06b6e970340411726a574508d66ea |
| A-ANCH set without 5 DCE/RPC-family rules (signature >512 chars) | 2258d0716cdf08d02b3ce206f2eb1d2738865712ac32efaa244098e930f3eb2b |
| counterfactual set (enum/mask/range/length_of replaced by any) | 1cea57a3724134c534602a0f0491220655473ed2e1c205cd6f67c512812bfb85 |
| converter conv.py | 20c5ae53aa0dec901da7f281cc441185327ca75f948bbf7882e6d1a4f30adcad |
| H4 messages (unchanged) | 2551c5b85745d7eb49213b5fd91fa4c53d465bb990f8fdffc4e7d23adfa1102a |
| training set (unchanged) | ce5411177122c6d0a1e958f2e3ba1c5aaba9ecb84b066381ea6edc593ab4a32f |
| fresh-slice messages (9) | dc88e7def7df4b3342208869242a1ef8bed8b76fcb44a1c40547038e98a47bc4 |
| fresh-slice labels (private) | b5bc48d10e8e5ab74fcf4c157325ea5093e51640630d09a55e6f91145f24afdf |

Fresh slice (ranks 134-141): under the obtainability rule (at least 3 IPv4 TCP/UDP flows with payload, at most 8 MB), 0 of 8 headings are obtainable. Flows found: STANAG 1, MS-TSCH 1, Iu-CS 2, SMB3.1.1 1, RFID 0, Wi-Fi 0/0/0; usbdump and Kaspersky are not pcap in my parser. The run below is a below-rule look at 9 messages from the 4 captures that had flows. It supports no rate claim.

Conversion choices (sound relaxations): enum wider than 8 bytes or of variable length becomes const alternatives; an open upper message length becomes 16777219; one SIP window (7-byte literal, extent 1992) exceeds the format limits (3-6 bytes, extent <= 256) and is dropped.
