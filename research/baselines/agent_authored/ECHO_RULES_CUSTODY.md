# Echo-rule descriptions: custody record (independently agent-authored, not human-authored)

Fifteen echo rules, one per family that reaches 24.3 bits in the primary list of the E0-D universe census (PR #41): NTP, DCE/RPC over UDP, SIP, STUN/TURN, DTLS, QUIC, IKE (UDP 500), OpenVPN (UDP), PCP, RTMP, TLS 1.3 session-id echo, WebSocket, DHCP, BitTorrent, WS-Discovery. They are the independent baseline against which the engineer's learner-proposed echo rules will be compared. Each gives the request and response gating constants, the echoed field placement on both sides, the claim (32 bits, the census cap) and the screens (all-zero, all-0xFF, reflection with MinDiff = 4, family-specific), in the `echo` atom form of the variant F design addendum (PR #37, section 10).

Written from specs and memory only: no lab traffic, no held-out data, no learner or engineer material. Time: about 25 minutes for the draw, not timed per rule.

The rules were moved to the falsifier's custody on 2026-11-28 following the B-AGENT precedent (`RULES_CUSTODY.md`); only the hashes are committed, so the learner side cannot read them.

| File | sha256 |
|---|---|
| echo_rules_agent.json | 2570f5e9747eafbfbeaa4474c07900e202d0e960624fc76558b0111d09fa755b |
| echo_rules_README.md (per-rule table) | 755c7a42e0a3f76f404591f59fe74671c44cdd0fc4f99d17f7ad0935006eecba |

Counts: 15 rules; 3 high confidence, 12 medium by the author's own labels; 3 are A-expressible by a constant run (DHCP, BitTorrent, WS-Discovery); 1 (WebSocket) is a derived relation that needs a hash primitive, not a plain equality.

Exposure to be aware of when judging leakage: the echoed-field placements (offsets and widths) already appear in `e0d_universe/e0d_universe_structures.json` and `e0s_census/e0s_structures.json` in this repository, because the census needed them. What stays in custody is the gating constants, the screens, the pairing notes and the per-rule confidence.
The handoff folder name is in the message to the coordinator; the falsifier recomputes the hashes and deletes the folder, as in the B-AGENT handoff.
