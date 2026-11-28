# Authoritative-channel build for the first evolution target (NTP dispatch, D-049): design before code

Author: Engineer (integration gate). Status: **design for the contract falsifier and theorist; no code.** Why it is needed: the PR #80 builder embeds rules in the shadow channel only. Shadow rules never reach `replay`, so Layer B is nearly vacuous for them (falsifier #77). They also cannot fix the D-049 target. On lab NTP the engine's answer is `malformed`, because the first byte `0xe3` sends the unhinted datagram into a QUIC Version Negotiation reading (`DETECTION_AUDIT_LAB_B1B2_RESULTS.md`: 0 of 60 unhinted; 120 of 120 client messages with `--udp-hint ntp`). An improvement has to change authoritative output, and that is exactly where B matters.

## 1. The smallest hook (clone only)

`Datagram.InspectFlow` (already wrapped by the cgv2 tap) gets one post-verdict step, compiled into the candidate binary by the builder's generated hook and absent from the anchor:

- It applies **only when there is no caller hint** and the engine's own status is `unknown` or `malformed`. An `identified` answer is never touched, so no relabel of anything the engine identifies is possible by construction (A1(a); the "zero misidentifications" condition of the PI backlog).
- An embedded rule at the authoritative tier that fires on the datagram turns the observation into `identified`, with protocol = the rule's family, `scope: "evolved_rule"`, evidence strength `heuristic` and the rule id in the reason. This keeps the result distinguishable from the engine's own answers (A11, A12).
- The L1 tiers P0 to P3 stay shadow. The authoritative tier is a new tier **above** L1 (call it A), reachable only through the Chain with `C:certificate` (A6′ at E2 for the "authoritative" label, D-044), signed by Lee's Tier 0 key. Until a certificate exists, A is reachable in **experimental mode only**: the build is made and judged by B, but its result is labelled experimental and never promoted.

## 2. What B will say: measured on the public anchor cases now (no hidden data)

Among the 1,122 public datagram cases, the ones whose payload has an NTP client shape (mode 3, version 1 to 4, at least 48 bytes) and that the anchor does **not** identify:

| Case | Anchor answer | Hint |
|---|---|---|
| `datagram/udp2-12-ntp/whole` (`13 00 00 00…`, NTPv2) | unknown ("Only NTPv3/v4 client/server modes supported") | ntp, so the hook never applies |
| `datagram/udp5-12-sip/half` (`SIP/2.0 …`, 102 bytes) | malformed | none |

So the naive rule "mode 3 and version 1 to 4" would turn a truncated SIP datagram into `ntp`. That is a new identification on an anchor case, and verifier v3 rejects it, correctly. **Positive control for B on the authoritative channel:** that naive rule must be rejected. A rule that adds the client's constant fields (stratum 0, and LI/VN/mode exactly `0xe3`, `0x23` or `0x1b`) does not fire on that SIP case. It fires on none of the 495 public datagram cases the hook can touch (unhinted, not identified), while the naive rule fires on exactly one: the SIP case. So its anchor footprint is 0 new identifications, and B accepts on the public side. Whether it holds on the companion is the falsifier's run.

**A limit of the rule language, found here:** `fprim` has no datagram-length atom. "Exactly 48 bytes" can only be expressed through a `check` with a length field, which NTP lacks. Proposal: an `eq_len` atom (one integer, 0 bits credited) in variant F, or accept that the rule relies on constants alone. This is a theorist question, because length is not a constant of the payload bytes.

## 3. What each layer checks for this candidate

| Layer | Check |
|---|---|
| A | The registry entry `A1`, `A8` and `A10` apply. A5 applies if the target family is one the anchor already identifies **with a hint** (NTP is). Decision needed: is a hint-gated profile a "claimed" family? If so, the candidate needs `B:collision` evidence that no layer produces yet. |
| Build | The canary and witness as in PR #80, plus an authoritative witness: the witness datagram must be `identified ntp` in B(R) and `malformed` in the parent. |
| B (v3) | Public plus companion retention against D0 (D-050), 0 new identifications on anchor cases (until v4), and A8. |
| C | e-BH on lab S_learn units (exists). For the authoritative label: an A6′ certificate on held-out lab lineages (E-AUTH1, falsifier). |

## 4. Questions

- **Falsifier:** is the post-verdict override (unhinted, non-identified only) an acceptable channel? Does the hint-gated NTP profile make NTP "claimed" for A5?
- **Theorist:** add an `eq_len` atom, or keep constants only? Does the override's restriction to non-identified answers give A1(a) by construction, so that B's job here is A1(b)/(c) and A8 only?
