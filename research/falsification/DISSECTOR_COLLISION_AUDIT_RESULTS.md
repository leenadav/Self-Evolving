# Dissector-source collision audit: results (method preregistered in DISSECTOR_COLLISION_AUDIT_PREREG.md, committed before any search)

Agent-authored classification. Read-only source audit; nothing from the corpus is committed. **No contract check applied.** An input to argument B (rule of three over known protocols), not a bound on unseen lineages or on out-of-tree implementations.

## 1. Corpus (smaller than the 3 000 the request assumed)
Wireshark GitLab commit 2cd559ff6312755d59b7ca4d9b67c5c79fecd244, `epan/dissectors/` and `plugins/epan/`: 2 653 source files (`.c`, `.h`, `.cpp`), of which **1 887 distinct `packet-*.c` dissectors, 15 `data-*.c` and 25 `file-*.c`: 1 927 distinct protocol/format dissector files**. All files downloaded (tarball of the pinned commit, no failures). Not searched: `wsutil/` (where CRC and hash primitives live), `wiretap/`, out-of-tree dissectors, and Wireshark's coverage of protocols (it has no Tuya dissector).

## 2. Calibration rule
A signature set counts as informative only if it hits the candidate's home dissector. Where it did not, that is reported as **uncalibrated** and no collision conclusion is drawn (a miss in the registry would otherwise be an artefact of spelling).

## 3. Results per candidate
| Candidate | Home dissector hit | Non-home hits | Classification | Collisions |
|---|---|---|---|---|
| QUIC Initial salts (v1, v2, draft-29) and labels | yes (packet-quic.c, 6 hits) | 0 | - | **0** |
| DNP3 (CRC polynomials 0x3D65 / 0xA6BC, start 0x0564) | yes (packet-dnp.c) | polynomial tokens: 0; start token 0x0564 and 0xBC4D: 5 files (data-bluetooth, data-ncsi, data-usb, packet-usb-hid, packet-ip) | all class 4: vendor-ID and PCI-ID tables, an IPsec label constant | **0** (CRC primitives in `wsutil` not searched) |
| Tuya LAN | no Tuya dissector exists in the tree | 1 (0xAA55 and 0x55AA both present in a PCI-ID table, data-ncsi.c) | class 4 | **uncalibrated** (registry silent: no dissector implements Tuya) |
| STUN (cookie 0x2112A442 / 0x42A41221, FINGERPRINT xor 0x5354554E) | yes (packet-stun.c) | cookie: 3 files; xor constant: 0; 0x8028 (attribute id): 18 files, all numeric tables (read: IDL, enums, vendor tables) | packet-classicstun.c: variant of STUN (class 1); packet-acdr.c: tests the cookie at offset 4 to **dispatch real STUN packets to the STUN dissector** (class 3, a true positive for a STUN rule); **packet-rtitcp.c: defines `RTITCP_CONTROL_MAGIC_COOKIE 0x2112A442`, an RTI DDS-over-TCP control channel framed like STUN** (class 2) | **1 structural collision for a cookie-only rule (RTITCP control)**; **0** for the FINGERPRINT CRC-32 xor constant |
| Bitcoin P2P v1 (five network magics) | yes (packet-bitcoin.c) | 0 | - | **0** in the tree; out-of-tree Bitcoin-derived chains reuse the same header and checksum with other magic (known from outside the corpus, **not searched**) |
| PROXY v2 signature | yes (packet-proxy.c) | 0 | - | **0** |
| BGP 16-byte marker | yes (packet-bgp.c) | 0 | - | **0** |
| ZMTP | string `ZMTP`: yes (6) | 0 | - | **0** for the string; the preregistered byte pattern `0xff` + 8 bytes + `0x7f` did not hit the home dissector (**uncalibrated**) |
| SMB1/SMB2 magic | **no** (none of the preregistered or the added spellings hits packet-smb.c or packet-smb2.c; I tried `0xFF534D42`, `\\xffSMB`, `'S','M','B'`, little-endian 32-bit and `\\377SMB`) | 0 | - | **uncalibrated: not informative** (the identification mechanism in these dissectors is not captured by these spellings) |
| MQTT strings `MQTT`, `MQIsdp` | yes (packet-mqtt.c, 5) | 0 | - | **0** |
| AMQP string `AMQP`, 0x414D5150 | yes (packet-amqp.c, 16) | 0 | - | **0** |

## 4. Reading
- Calibrated candidates with zero collisions among 1 927 files: QUIC, DNP3 (polynomial), Bitcoin (tree only), PROXY v2, BGP, ZMTP (string), MQTT, AMQP, STUN FINGERPRINT constant. For these the rule-of-three 95% upper bound on the chance that a random known protocol in the registry collides is 3/1 927 = **1.6e-3**. That figure is about this registry only; it says nothing about unseen implementations, other registries, or protocols outside Wireshark. It cannot support a per-rule bound of 5.6e-9; it is an input for argument B.
- The one positive finding is a genuine structural collision: **STUN's magic cookie is reused by the RTI DDS-over-TCP control protocol**. A rule that tests only the cookie would also accept RTITCP control messages. A STUN rule must therefore not rely on the cookie alone; the CRC-32 FINGERPRINT (algebraic) or attribute structure separates them, and the FINGERPRINT xor constant has no other user in the tree.
- Three results are uninformative and are reported as such: SMB (no spelling reaches its home dissector), Tuya (no dissector), ZMTP's byte pattern.
- Coverage warning: a dissector registry lists protocols that someone dissects, which over-represents common protocols and under-represents proprietary and unseen ones; the unseen-lineage term of paths-document P1 is untouched.

## 5. Answer on checks at the Bitcoin placement (the question from the variant F design)
The Bitcoin header checksum is **not** a CRC-32; it is the first 4 bytes of double SHA-256 of the payload (verified in Bitcoin Core `net.cpp`). In this registry no other dissector implements a 4-byte hash-prefix checksum at offset 20 behind a 12-byte command and 4-byte length (no non-home hit on any of the five magics). Outside the registry, Bitcoin-derived networks share the identical header and checksum with different magic bytes: a rule that requires the five Bitcoin magics does not pass them; a rule on the checksum alone would. So the rule must include the magic as a constant, and the algebraic bits are the 32 of the checksum; the magic bits are constant-class.
