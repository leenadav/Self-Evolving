# Spec-derived echo∧const rules for the evolution targets: custody record (independently agent-authored, not human-authored)

Thirteen rules for NTP (RFC 5905), IKEv2 on UDP 500 and 4500 (RFC 7296: SPI echo, INIT with zero responder SPI, cookie/INVALID_KE/NAT-detection notes, the four-zero non-ESP marker, the 0xFF keepalive boundary), classic STUN over UDP and TCP (RFC 3489, 128-bit transaction ID, not RFC 5389) and the Memcached text protocol (get, gets, meta opaque, UDP request ID). Each rule gives request and response gate constants, the echo placement on both sides, the claim, screens and a confidence label, in the `echo` atom form of VARIANT_F_DESIGN.md s.10.

Written from the spec texts only (hashes below), before any learner output was seen: no lab captures, no held-out data, no engineer or learner material. Never run against traffic by the author.

Custody: the rule files are in a handoff folder for the falsifier (name sent to the coordinator); the falsifier recomputes the hashes and deletes the folder. Only hashes are committed, so the learner side cannot read the rules before its own rules are frozen.

| File | sha256 |
|---|---|
| echo_spec_rules_agent.json | 1f2cc4586fca2758af003f49422870d51d95102dfbf51f095e3252ea1fb4f316 |
| echo_spec_rules_README.md | 60a559a385a8e44d02a96957cbc2d51a6b8ac1fc331f42c129031e0c0db8051f |

Spec texts (public): rfc5905.txt 8b7abd90…, rfc7296.txt b6c1bf39…, rfc3489.txt 2d696278…, memcached doc/protocol.txt (master, fetched 2026-11-28) fbd6f3ac….
Counts: 13 rules (NTP 2, IKEv2 5 including one boundary note without an echo, STUN 2, Memcached 4); none is a 7-byte constant run, the echo carries the claim. Labels: high 8, medium 4, low 1.
Not echo and not credited, recorded for the falsifier: the IKEv2 COOKIE and INVALID_KE_PAYLOAD chain relations (response to next request), NAT-detection hashes, Message ID and exchange-type echoes (low entropy).
