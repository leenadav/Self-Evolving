# Is the IKEv2 INIT fix expressible in the rule language F? (Sonnet 1, 2026-11-28)

**Status: theory assessment, proposal. Read from `protocol-detector` @ 352b00c (read-only), `go/internal/protocols/framed/ikev2.go` lines 191 to 300, and the lab audit (`falsification/DETECTION_AUDIT_LAB_B1B2_RESULTS.md`). Labels: [M] measured by others, [T] derived.**

## Answer in one line
**Not faithfully.** The fix as stated ("accept standard extra notifies") is a **parser change**. F can express only a **header-level recogniser** for IKEv2 INIT, a weaker and different object, admitted through the existing post-verdict hook with a signed deviation set Δ. Cycle 2 must say which of the two it is testing.

## What the engine does [M, from the code]
- Port 500 lab messages stop at line 280: the notification switch accepts only types 16388 and 16389 (NAT detection), 16390 (cookie), and 16404 to 16407 in responses; anything else returns `parsing.Unsupported("IKE notification outside NAT-detection/cookie profile")`. Port 4500 messages stop at line 198: `Unsupported("Outside IKEv2 initial initiator header profile")`. Both are **Unsupported (profile) reasons**, not no-dispatch, and the lab shows 0 of 120 even with `--udp-hint ikev2`.
- The accepted set is a **hand-written `switch` with a length rule per notification type**, not a data table. Adding a standard notification (for example 16430 fragmentation-supported, 16431 signature-hash-algorithms) is a new `case` arm with its own body-length check: a code change.

## Why F cannot express the fix [T]
1. **F is a recogniser, not a grammar.** Its atoms are fixed-offset constants, echo, check and derive (a length closure). "Accept notify payloads of types in S, each with a type-specific body check, anywhere in a payload chain" needs iteration over a variable-length chain (next-payload pointers, each payload length), which F has no atom for. A bounded-unrolled conjunction does not work either: the offset of payload i depends on the lengths of payloads 1 to i-1.
2. **What F can say:** header constants (initiator SPI nonzero; version 0x20 at byte 17; exchange type 34 at byte 18; the flags byte; responder SPI zero for a request; next payload in the SA_INIT set) plus the length closure (bytes 24 to 27 equal the datagram length, minus 4 for the NAT-T marker). That identifies IKEv2 INIT **without validating the payload chain**.
3. **Consequences of the F version:** (a) it identifies **more** than the fixed parser would (malformed payload chains with a good header are identified too), so its false-positive risk is higher than the fix's, and it is a different capability; (b) the guard: the reason is Unsupported on anchor cases, which my allowlist (ANCHOR_AND_AMENDMENT_RULING addendum 2) licenses only with a signed Δ, so every anchor case with that reason needs a listed deviation; (c) FP is certified empirically only (constants-only, A-class; no echo conjunct unless both directions are visible); an E1 or E2 label is out of reach, as for NTP.

## The two admission paths
| | Path A: F recogniser (existing machinery) | Path B: parser-change path (not designed) |
|---|---|---|
| Object | header constants + length closure, post-verdict hook | one new `case` arm in the grammar switch |
| Faithful to "accept standard notifies" | no (looser) | yes |
| Gate | Layer A/B/C, Δ for the Unsupported anchor cases | a new check set (below), then the same Layer C on held-out lineages |
| Structurally different from cycle 1 | **weak:** same class as the NTP override | strong: grammar change |
| Ready | yes | needs design, a build path, and Lee's approval for any engine change (in the isolated clone only) |

**Path B check set (proposal, one-arm changes only) [T]:** (1) *Monotone:* D0 and D0′ agree on every input D0 identifies (exact on the anchor and on a bounded-exhaustive and mutation corpus). (2) *First-failure attribution:* instrument D0 to record the first failing check; the set D0′ identifies and D0 does not must be exactly the inputs whose first failure in D0 was line 280 and whose notification type is in the added registered set (a testable property, as in translation validation). (3) *Diff confinement:* the code diff is limited to the added arm (a syntactic check). (4) *Source of the added values:* a primary registry (RFC 7296 section 3.10.1 and the IANA registry), not the learner's guess. (5) Δ signed for the I-class change; Layer C on held-out lineages as written. A change outside one arm (new payload types, restructured loop) needs its own design.

## Recommendation [G]
Run cycle 2 on **Path A** only if the milestone is read as "knowledge helps a rule-synthesis cycle on a different protocol"; say in the preregistration that this is **recogniser-class transfer, not parser-class**, and do not call the gap structurally different. If Lee's preference is the parser limitation itself, **Path B must be designed first** (a decision for the PI and Lee; I can write the design). The two cannot be mixed inside one K-versus-0 comparison.
