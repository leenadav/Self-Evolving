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

## 5. Theorist's answers (21:30 UTC; details in `research/theory/ANCHOR_AND_AMENDMENT_RULING.md`, PR #66)

1. **Length atom: yes, in set form.** It is datagram-only and credited 0 bits: `len_in {48, 68, 72}`, not exactly 48, because exact 48 would lose authenticated NTP and extensions. A conjunct only narrows the firing set, so the bounds stay valid. It does not replace the byte 0 and stratum 0 constants, which carry the credited bits. If Lee wants credit for it, its match rate is measured like any constant's.
2. **A1(a), and the public part of A1(c), hold by construction**, with two provisos:
   - B(R) differs from D0 only by the hook. To be checked: a reproducible build of D0 plus the hook, diffed against B(R).
   - The hook has no side effects. To be checked: flag-off byte identity, and an exhaustive test of the guard over status × hint.

   B's job does **not** reduce to A1(b)/(c) and A8. On an anchor case, `unknown`/`malformed` → `identified` is not a relabel, so A11 (0 byte differences on anchor cases) and A1(d) carry the weight. The SIP half case is exactly that.
3. The 0-of-495 footprint is in-sample. For unseen datagrams the false-positive claim rests on Layer C (A6′), not on B. A1(b) and A1h are stream only, so a **datagram hidden companion** is requested from the falsifier.

Implementation adds: the `len_in` atom (variant F extension, frozen separately), the D0-plus-hook diff test, and the exhaustive guard test. It starts after the falsifier answers §4.

## 6. Theorist's change request (addendum 2): the guard becomes an allowlist of reason codes

The override fires only on these `(status, reason)` pairs, with no hint:
- `(unknown, "No supported datagram structure selected")`, which is no-dispatch;
- `(malformed, "QUIC Version Negotiation requires a list of 32-bit versions")`, which is the QUIC misreading.

I measured both on the anchor build: an all-zero NTPv4 client datagram starting with `0xe3` gives the QUIC VN reason, while `0x23`, `0x1b` and a realistic `0xe3` datagram give no-dispatch.

Excluded explicitly: `unknown/ambiguous` (A2), and every other `malformed` or profile-unsupported reason. On an anchor case those need a signed delta in the authoritative fields.

The touchable public cases drop from 495 to **145**, all of them no-dispatch; no public case carries the QUIC VN reason. The full 495 by status and reason is in `DATAGRAM_TOUCHABLE_CLASSIFICATION.md`, for the Falsifier's N/U/I classes.

Footprint on the 145:
- The constants rule fires on 0.
- The naive "mode 3, version 1 to 4, at least 48 bytes" rule now fires on 0. The SIP half case is outside the guard.
- A mode-3-only rule with no length or version fires on **8**. That is the new positive control for A11 and A1(d): v3 must reject it. *(Corrected at 21:55 UTC, measured on a real build: the 8 are six truncated Kerberos halves, one WireGuard half and one mutated SNMP datagram, not eight Kerberos AS-REP halves as first written. The test pins the exact list.)*

The guard test is exhaustive over (status × reason class × hint).

## 7. Target backlog after NTP (PI, from the falsifier's audits #76 and #78)

In order: IKEv2 INIT with standard extra notifies (0 of 40); classic STUN per RFC 3489, with no magic cookie, read as malformed TFTP (0 of 40); IKE over 4500 with the non-ESP marker; Memcached text read as HTTP; the OpenVPN server. FTP and MQTT-server are left out.

Each target needs its own guard allowlist entry: the exact `(status, reason)` the anchor gives on that family's lab messages, measured as in §6. Classic STUN, for example, needs the malformed-TFTP reason. Each target also needs its own footprint on the touchable public cases before any build. The zero-misidentification condition holds by construction, because the guard never touches an identified answer.

## 8. Implementation (clone commits `2fdfb28`, `0a81dc8`; experimental mode only)

- **Engine hook.** `engine.DatagramOverride`, a package variable that is nil unless set. `Datagram.InspectFlow` calls it after the engine's own answer when there is no error. The diff is 8 lines (`src/internal__engine__datagram.go.diff.txt`).
- **Guard and rule** (`internal/exp/rules/auth.go`). The two allowlisted `(status, reason)` pairs from §6, hint empty, then `len_in`, then the first authoritative rule by id that fires (`EvalWindow`; pair rules are refused). The result is `identified`, with `scope: "evolved_rule"`, one evidence tuple `[application_protocol, <family>, evolved_rule:<id>, heuristic]`, and the engine's own reason kept inside the new reason. The allowlist map is unexported, so no package can widen it; the accessor returns a copy.
- **Builder** (`internal/exp/rulebuild/auth.go`). `BuildAuth(rules, witness, family)` builds the candidate with no L1 rules plus the authoritative set, and B(∅) from the same tree. The generated hook also calls `rules.Install`, which sets the override only when the embedded set has authoritative rules. Attestation now includes `exp-auth-hash`. The authoritative witness goes through the binary's own `replay` command, the verifier's entry point. It must be `identified <family>` in the candidate and must not be identified in B(∅). L1 requests never carry authoritative rules, so the L1 path is unchanged.

**Tests** (all pass, `-race` clean; vet and gofmt clean):

| Test | Result |
|---|---|
| Exhaustive guard: 8 statuses × 289 reasons (every datagram reason in the frozen answers, the A2 ambiguity reason, near-misses of the two allowed ones) × 7 hints | guard true on exactly 2 of 16,184 |
| No side effects: an always-firing rule over the same grid | outside the guard, output deep-equal to input; input never mutated |
| Flag-off byte identity: B(∅) against the same tree with no hook, and against pristine `352b00c` | 7,474 replay answers byte-identical to both |
| Constants rule (`e3 00`, `23 00`, `1b 00`, `len_in {48,68,72}`) | lab NTP client and the all-zero QUIC-VN misread both become `identified ntp`; 49 bytes does not; **0 of 7,474** frozen answers change |
| Mode-3-only control | exactly the 8 cases above change, each from no-dispatch to `identified` with scope `evolved_rule` |
| Build errors | empty set, non-firing witness, witness already identified, duplicate id and pair rule: all errors |

**What this does not show.** These are in-sample results on public cases, and no verifier ran. B's verdict on the constants rule (accept expected) and on the control (reject expected) is the falsifier's run against their D0 `64606189…` and companion. Per their 21:39 answer, NTP counts as claimed for A5, so through the Chain the authoritative NTP request is refused by A (`evidence-unavailable`, `B:collision`) until v4 and a datagram companion exist. The falsifier's run therefore calls verifier v3 on the `BuildAuth` binaries directly. `gaterun` has no authoritative mode yet; I can add one if they want it. For unseen datagrams the false-positive claim rests on Layer C (A6′), not on B.

**Found on the way.**
- `cmd/protodetect`'s `TestNoPrivilegeChangesAnywhereInTheProduct` fails on L1's `contract_exec.go` (the RunAs `Chown` and `Credential`). It already failed at `b0f175e`, so it is not from this change. Sent to the L1 engineer.
- The repository's registry test also flagged the gate's exported `BKinds`/`CKinds`. Both are now unexported.
