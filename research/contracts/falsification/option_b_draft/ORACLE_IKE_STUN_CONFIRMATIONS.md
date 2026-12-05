# IKEv2 INIT and classic STUN oracles: confirmation of the [V] items against the RFC text

ESTIMATED, empirical; custody: convention only. Falsifier, 2026-11-29. RFC texts fetched from rfc-editor.org (RFC 7296, RFC 3489, RFC 5389). Specification: theorist's `IKE_STUN_STRUCTURAL_ORACLE_SPEC.md`. Oracles: `ike_structural_oracle_v1.py`, `stun_structural_oracle_v1.py`; both self-tests pass. DRAFT: not frozen. No D0 source, lab session, candidate or companion was looked at.

## IKEv2 (RFC 7296)
| Spec item | Result |
|---|---|
| Initiator SPI not zero | confirmed (3.1: "MUST NOT be zero") |
| Responder SPI zero in a request; free in a response | confirmed (3.1 "MUST be zero in the first message of an IKE initial exchange"; 2.6 "if the responder sends a non-zero responder SPI, the initiator should not reject the response") |
| Major version 2; minor ignored | confirmed (3.1). Major above 2: reject (MUST reject or ignore): `invalid`. Major 0 or 1: not covered, `valid_other` |
| Flags: I and R constrained, others free | confirmed (3.1: X bits "MUST be ignored on receipt"; V "MUST ignore it in incoming messages"). I set in messages from the original initiator, cleared from the responder; R clear in requests, set in responses |
| Message ID 0 for INIT, including COOKIE and INVALID_KE_PAYLOAD retries | confirmed (2.2) |
| Length equals datagram length, at least 28 | header size 28, "Length of the total message" (3.1) |
| Payload header: critical bit and reserved bits free for understood types | confirmed (3.2: critical "MUST be ignored by the recipient if the recipient understands the payload type code"; reserved "MUST be ignored on receipt"). For an unknown type the critical bit decides skip or reject, so it is constrained there |
| Assigned payload types 33 to 48 | confirmed (3.2) |
| Nonce data 16 to 256 octets | confirmed (3.9: "MUST be between 16 and 256 octets") |
| COOKIE: 1 to 64 octets; first payload in the retried request | confirmed (2.6). After the theorist's review: a COOKIE that is not first is `valid_other` (the RFC puts it on the sender), not `invalid` |
| INVALID_KE_PAYLOAD data: 2 octets | confirmed (1.2) |
| NAT_DETECTION data: 20 octets | confirmed (SHA-1 digest, 2.23) |
| Notify Protocol ID | **corrected**: the spec said constrained to 0; the RFC says "If the SPI field is empty, this field MUST be sent as zero and MUST be ignored on receipt" (3.10), so it is **free** |
| Notify SPI Size 0 in INIT | confirmed as a sender requirement (3.10). After the theorist's review: a non-zero SPI size is `valid_other`, not `invalid` |
| Notify type 0 | not defined in the RFC text: `valid_other` (neutral) |
| Other notify types: any data | confirmed (3.10.1: unrecognised status types MUST be ignored; unrecognised error types in a request are ignored, in a response the request has failed; neither is a malformed message) |
| Required payloads: request SA, KE, Nonce; response SA, KE, Nonce, or a Notify-only error or cookie response | confirmed by Appendix C.1 (informative): normal response SA, KE, Nr; cookie response N(COOKIE); INVALID_KE_PAYLOAD response. Vendor ID and Notify may appear in any message |
| Unknown payload types | skipped if the critical bit is clear (3.2, 2.5); critical set: the message is rejected: `valid_other` (I-D4) |

## Classic STUN (RFC 3489)
| Spec item | Result |
|---|---|
| Six classic types; Shared Secret types outside | confirmed (11.1). Cookie 0x2112A442 is RFC 5389 |
| Message length = datagram length minus 20 | confirmed (11.1: "count, in bytes, of the size of the message, not including the 20 byte header") |
| **Message length multiple of 4** | **not confirmed.** RFC 3489 requires multiples of 4 only for USERNAME, PASSWORD, the ERROR-CODE reason phrase and UNKNOWN-ATTRIBUTES (11.2.6, 11.2.7, 11.2.9, 11.2.10); the generic padding rule is RFC 5389. Default applied: a message whose length is not a multiple of 4 is `valid_other`, never `invalid`. Spec decision S-D2 changes accordingly |
| Address attributes: 8 octets, family 0x01, first byte ignored | confirmed (11.2.1: "first 8 bits ... are ignored"; address family is always 0x01; IPv4 address 32 bits). A family byte other than 1: `valid_other` |
| CHANGE-REQUEST 4 octets | confirmed (11.2.4: "32 bits long") |
| MESSAGE-INTEGRITY 20 octets, last attribute | confirmed (11.2.8: "MUST be the last attribute") |
| ERROR-CODE at least 4 octets; reason phrase multiple of 4; code 100 to 699 | confirmed (11.2.9). A class outside 1 to 6: `valid_other` (the text describes the range, it does not say MUST reject) |
| UNKNOWN-ATTRIBUTES multiple of 4 | confirmed (11.2.10) |
| Mandatory attributes | Table 2: a Binding Response has **MAPPED-ADDRESS, SOURCE-ADDRESS and CHANGED-ADDRESS** all mandatory (the spec listed MAPPED-ADDRESS only). Applied: MAPPED-ADDRESS missing is `invalid`; SOURCE or CHANGED missing is `valid_other` (neutral, uncertain whether a receiver rejects); a Binding Error Response needs ERROR-CODE (`invalid` otherwise) |
| Attributes not applicable to a message type | confirmed: "MUST be ignored" (11.2), so free |
| Unknown attribute types | valid structurally (TLV closes); S-D3 default |

## Decisions: which need Lee
- **Defaults are enough** for I-D1 (INIT on UDP 500 only), I-D3 (notify sizes only where the RFC fixes them), I-D4 (unknown critical payload neutral), S-D1 and S-D3.
- **Tell Lee, default recommended:** I-D2. Leaving SA proposal and transform syntax unchecked means a notify-arm candidate that also accepts an INIT with a garbage SA body is not penalised by the oracle; it only narrows what the cycle-2 gain claim covers (every structurally valid INIT with a well-formed notify chain, not valid crypto proposals). A later version can add proposal syntax.
- **Lee should confirm S-D2 as changed:** the specification asked for "lengths multiples of 4 required". The RFC does not say that for the whole message, so the oracle treats a non-multiple as neutral. If cycle 3's header clause requires a multiple of 4 and the PI wants that treated as the standard, that is Lee's choice; the effect is on which invalid negatives the companion can contain.
- Two spec corrections recorded above (IKE notify protocol ID free; STUN Binding Response mandatory attributes) need no decision.

## Changes after the theorist's review (PR #130)
- STUN: the RFC 5389 cookie and Shared Secret rule now runs right after the length check, so no classic attribute rule can make an RFC 5389 message `invalid` (the three probes are in the self-test). Transaction-id bytes 4 to 7 are constrained in the free mask (one bit away from the cookie changes the class); bytes 8 to 19 are free.
- IKE: the two neutral-versus-invalid choices above; the always-true assertion is replaced by an exact free-bit count of the plain request (4 + 6 + 24 + 64 + 320 + 256 = 674 bits) and a SPI-size self-test.
