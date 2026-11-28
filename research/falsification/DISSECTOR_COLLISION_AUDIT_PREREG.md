# Preregistration: dissector-source collision audit (argument C of STRUCTURAL_COLLISION_BOUNDS, D-037)

Written and committed **before any search is run**. Read-only source audit of the Wireshark dissector tree; nothing but results is committed. Agent-authored classification, not human-authored. **No contract check applied.** A result here is an input to argument B (rule of three over known protocols), never a bound on unseen lineages.

## 1. Corpus
Wireshark GitLab, pinned commit **2cd559ff6312755d59b7ca4d9b67c5c79fecd244**: every `*.c`, `*.h` and `*.cpp` file under `epan/dissectors/` (including subdirectories) and `plugins/epan/`. The count of files and of distinct dissector protocols (files named `packet-*.c`, excluding `*-register` and header-only helpers) is reported. Files that fail to download after 3 attempts are listed and counted as not searched.

## 2. Candidates and mechanical search signatures (fixed now)
For each candidate the signature set is: the constant tokens below, in the spellings listed, searched case-insensitively in the raw text of every file. A **hit** is a file other than the candidate's home dissector(s) that contains a signature token. Spellings: hex byte list `0xAA, 0xBB`, 32-bit and 16-bit hex literals (with and without `U`/`L`/`ULL` suffix, with underscores or digit separators stripped), little- and big-endian forms for multi-byte values, and C string literals for text constants.
| Candidate | Home dissector(s) | Signature tokens (hit if any) |
|---|---|---|
| QUIC Initial AEAD | packet-quic.c | initial salt `38 76 2c f7 f5 59 34 b3 4d 17 9a e6 a4 c8 0c ad cc bb 7f 0a` (v1), `af bf ec 28 99 93 d2 4c 9e 97 86 f1 9c 61 11 e0 43 90 8b 2b` is not used; also the v2 salt `0d ed e3 de f7 00 a6 db 81 93 81 be 6e 26 9d cb 49 cf 6c 3c`; label strings `client in`, `quic key`, `quic iv` |
| DNP3 CRC-16 | packet-dnp.c | CRC polynomial `0x3D65`, `0xA6BC`, `0xBC4D`; link start `0x0564`; `0x05, 0x64` |
| Tuya LAN 3.3 | (none known) | `0x000055AA`, `0x55AA0000`, `0xAA55` together with `0x55AA` in the same file, `000055aa` |
| STUN | packet-stun.c | magic cookie `0x2112A442`, `0x42A41221`; FINGERPRINT xor constant `0x5354554E`; `0x8028` |
| Bitcoin P2P v1 | packet-bitcoin.c | magic `0xD9B4BEF9`, `0xF9BEB4D9`, `0x0709110B`, `0x0B110907`, `0xDAB5BFFA`, `0xFABFB5DA`; header layout is checked by reading |
| PROXY v2 | packet-proxy.c (if present) | 12-byte signature `0D 0A 0D 0A 00 0D 0A 51 55 49 54 0A` in any spelling; `\x0D\x0A\x0D\x0A\x00\x0D\x0A` |
| BGP marker | packet-bgp.c | 16 consecutive `0xFF` bytes (as a byte list, or `\xff` x16, or four `0xFFFFFFFF`) |
| ZMTP | packet-zmtp.c | `0xff` followed by eight zero/padding bytes and `0x7f`, string `ZMTP`, `\x00\x00\x00\x00\x00\x00\x00\x01\x7f` |
| SMB1/2 | packet-smb.c, packet-smb2.c | `0xFF 'S' 'M' 'B'` (`0xFF534D42`, `\xffSMB`), `0xFE 'S' 'M' 'B'` (`0xFE534D42`, `\xfeSMB`) |
| MQTT | packet-mqtt.c | strings `MQTT`, `MQIsdp` |
| AMQP | packet-amqp.c | string `AMQP` with version bytes; `0x414D5150` |
Additional candidates from E0-I are appended to the table with their signatures **before** they are searched; a candidate added after its search result was seen is marked as such.

## 3. Classification of hits (fixed now)
For each hit I read the 40 lines around each match and assign one class:
1. **home / variant**: the same protocol or a documented variant of it (for example `packet-quic.c` and its sub-dissectors).
2. **derived protocol**: a different protocol that reuses the same header or check by design (for example a fork of a protocol or a protocol embedded in the same framing). This is a **structural collision**.
3. **same constant, different role**: the constant appears but not at the same placement or for the same field (for example a polynomial used for a different CRC init/xor, or a magic number used as a data value). Not a collision for the rule; counted and listed.
4. **unrelated**: appears in a table, comment, test vector or unrelated numeric context.
A **collision** is a class-2 hit, or a class-3 hit where the same check at the same placement would also pass benign messages of that other protocol (decided by the algorithm parameters; I state the reason per case). For check candidates (DNP3, Bitcoin, QUIC, STUN, Tuya) the algorithm parameters (polynomial, init, reflection, final xor, byte order, coverage, field position) are compared explicitly; a CRC with the same polynomial but different init, reflection or xor is a **different check** and is not a collision.

## 4. What is reported
Per candidate: files searched, hits by class with file names and the line numbers read, collisions, and the reason. Overall: number of dissector files and distinct protocols searched; if a candidate has **zero collisions** among n distinct protocols, the rule-of-three 95% upper bound 3/n on the probability that a random known protocol collides (this is an input to argument B and says nothing about protocols outside the Wireshark registry or unseen implementations). Known out-of-tree families are listed from my knowledge as **not searched** (for example Bitcoin forks that reuse the same header and checksum with different magic bytes).

## 5. Kill and stop rules
Stop and report as is if more than 20% of files fail to download. No signature is changed after a result is seen; additions are appended with their timing marked. The search never reads user or captured traffic.
