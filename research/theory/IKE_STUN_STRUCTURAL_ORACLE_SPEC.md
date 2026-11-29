# Structural oracles for IKEv2 INIT and classic STUN: specification for the falsifier to implement and freeze (Sonnet 1, 2026-11-29)

**Status: SPECIFICATION (D4 of Lee's decision card; Lee chose option (b), oracle v1 for NTP frozen in #128). The theorist specifies, the falsifier implements, tests and hash-freezes; nothing here is frozen until that freeze. No hidden data, no candidate and no lab session was looked at; written from RFC 7296, RFC 3489 and RFC 5389 and from the public repository only. Points marked [V] are from memory of the RFC text and **the implementer must confirm each against the RFC text before the freeze**; where unconfirmed the default is neutral, never invalid. Labels: [T] derived, [G] guess.**

## 1. The contract (the same as `ntp_structural_oracle_v1.py`)
`classify(payload) -> 'valid_target' | 'invalid' | 'valid_other'`, a decidable function of the datagram bytes alone, with a **free-field mask** `free_mask(payload)` (True where any value keeps the class) and a **constrained-field table**.
- `valid_target`: a structurally valid message of the target kind: **a correct detector must identify it** (gain if newly identified, never a violation).
- `invalid`: not a valid message of the family: a detector **must not** identify it (a new identification rejects).
- `valid_other`: valid but outside the scope (neutral): identifying it is neither gain nor violation.
**Principles (as v1).** (1) Permissive reading of the RFC: a field is constrained only where the RFC says a receiver MUST reject, or a message cannot be well-formed otherwise; **everything a receiver ignores is free**. (2) **Uncertain means neutral**, never invalid, and never decided by what real implementations send (that is a sample, not the structure). (3) Written before any candidate is seen; independent of D0, of the lab sessions and of the old companions; **no value from D0's source** is used (D0 is the thing being tested). (4) A change after a candidate has run against a companion labelled by the oracle is a new version with a new freeze. (5) **Self-test:** for every free byte range, any value of the range keeps the class (first, last and a few values, exhaustively for short ranges); every constrained field has a boundary pair (last valid, first invalid); a valid message extended or truncated by one byte flips to invalid; the mask counts are asserted as in v1.

## 2. IKEv2 INIT oracle (RFC 7296)
**Scope [decision I-D1, default]:** an IKE_SA_INIT message (exchange type 34) on UDP port 500, both directions (request and response, including a COOKIE or error response). Other exchange types (35 to 37 and any other) → `valid_other`; datagrams on port 4500 (non-ESP marker) and IKEv1 (major version 1) → `valid_other` or out of scope, never `valid_target`; major version not 2 → `invalid` for an IKEv2 claim only if the byte pattern claims 2.x, else `valid_other` (implementer: decide and record; default `valid_other`).
**Header (28 bytes, RFC 7296 §3.1):**
| Bytes | Field | Rule |
|---|---|---|
| 0 to 7 | Initiator SPI | **constrained: not all zero** (a zero value is invalid) |
| 8 to 15 | Responder SPI | request (R flag 0): **must be all zero**; response: **free** [V: an error response to INIT may carry a zero SPI; if not confirmed, free, never invalid] |
| 16 | Next Payload | the type of the first payload; 0 means no payload; an assigned value (33 to 51) or an unassigned one, see 2.3 |
| 17 | Version | **high nibble must be 2** (constrained); **low nibble free** (minor version is ignored) |
| 18 | Exchange Type | **34** for scope; else `valid_other` |
| 19 | Flags | **constrained:** I flag (0x08) and R flag (0x20): request = I 1 and R 0; response = I 0 and R 1 (any other combination invalid [V]); **all other bits free** (reserved, ignored on receipt, including the V bit 0x10) |
| 20 to 23 | Message ID | **0** for IKE_SA_INIT (request and response) [V: the cookie retry also uses 0] |
| 24 to 27 | Length | **constrained: equals the datagram length and is at least 28** |
**2.2 Payload chain (generic header, §3.2):** each payload: Next Payload (1), Critical bit and 7 reserved bits (1; **reserved bits free**), Payload Length (2, **includes the 4-byte header, at least 4**), body. **Chain closure (constrained):** the payload lengths sum exactly to header Length − 28; the last payload's Next Payload is 0; no trailing bytes; a payload that overruns is invalid. **Order is free** except that a COOKIE notify, if present in a request, is the first payload [V → if unconfirmed, free].
**2.3 Unknown payload types:** an unassigned type with the critical bit clear is skipped by receivers → valid and its body is free; **with the critical bit set → `valid_other`** (a receiver rejects it, the structure is fine; decision I-D4, default neutral).
**2.4 Required payloads:** INIT request: SA (33), KE (34) and Nonce (40) present once; INIT response: SA, KE, Nonce **or** an error response whose only payloads are Notify. A request that lacks a required payload is `invalid`; a response with only Notify payloads is `valid_target` if every Notify is well formed (§2.5). [V: exact presence rules, in particular that an INIT response may omit KE when it carries a COOKIE or INVALID_KE_PAYLOAD; unconfirmed cases are neutral.]
**2.5 Notify payload (§3.10), the cycle-2 target:**
| Field | Rule |
|---|---|
| Protocol ID (1) | **0** for notifications in INIT (INIT notifications relate to no existing SA); other values invalid in INIT [V] |
| SPI Size (1) | **0** when Protocol ID is 0 (constrained); else equals the number of SPI bytes present |
| Notify Message Type (2) | **non-zero** (0 is reserved: invalid [V → neutral if unconfirmed]); **any other value is structurally valid** (an unrecognised status type is ignored by receivers, an unrecognised error type is an error response, not a malformed message) |
| Payload Length | equals 8 + SPI Size + data length (closure of the notify itself) |
| Notification Data | **free in general**; **constrained only for types whose body size the RFC fixes** (a small table the implementer builds from RFC 7296 §3.10.1 and the IANA registry file already pinned in `space_c2/iana_ikev2_notify_status_types.csv`; entries I am confident of: INVALID_KE_PAYLOAD (type 17): exactly 2 octets; NAT_DETECTION_SOURCE_IP (16388) and NAT_DETECTION_DESTINATION_IP (16389): exactly 20 octets; COOKIE (16390): 1 to 64 octets; every other type: **free** unless the RFC text the implementer reads says otherwise) |
**2.6 Other bodies [decision I-D2, default free]:** SA, KE and CERTREQ and Vendor ID bodies are free beyond the length floors (KE at least 4 + 4, Nonce data **16 to 256 octets** [V] constrained, Vendor ID any); deeper SA proposal and transform syntax is **not** enforced (a candidate for a notify arm is not judged on it); the implementer may add it as a later version.
**2.7 What the cycle-2 candidate is judged on:** a new identification of an INIT datagram counts as gain only if `classify` is `valid_target`; a notify arm for type T and body B that newly identifies a message whose Notify body is **not** permitted by the table (for example a 7-byte NAT_DETECTION body) or whose chain does not close is `invalid` and rejects. Nothing in the oracle prefers one notify type: the registry file already pinned lists the assigned types.

## 3. Classic STUN oracle (RFC 3489; RFC 5389 only to separate the two)
**Scope [decision S-D1, default]:** the three classic types **0x0001 Binding Request, 0x0101 Binding Response, 0x0111 Binding Error Response** → `valid_target` when structurally valid; **0x0002, 0x0102, 0x0112 (Shared Secret)** are valid classic messages outside the clause's type set → `valid_other`; **any message whose bytes 4 to 7 equal the magic cookie 0x2112A442** is an RFC 5389 reading and, since D0 already identifies it, → `valid_other` (a classic message that coincides with the cookie by chance, probability 2^-32, is neutral).
**Header (20 bytes):**
| Bytes | Field | Rule |
|---|---|---|
| 0 to 1 | Message Type | **top two bits 00** and the value one of the six classic types; any other value `invalid` |
| 2 to 3 | Message Length | **constrained: equals datagram length − 20 and is a multiple of 4** (attributes are 32-bit aligned in RFC 3489) |
| 4 to 19 | Transaction ID (16 octets) | **free** (any value, subject to the cookie rule above) |
**Attributes (type 2, length 2, value):** **chain closure (constrained):** attribute sizes (4 + value length, each a multiple of 4) sum exactly to Message Length; a value that overruns is `invalid`. **Known types, constrained value length [V each]:** MAPPED-ADDRESS 0x0001, RESPONSE-ADDRESS 0x0002, SOURCE-ADDRESS 0x0004, CHANGED-ADDRESS 0x0005, REFLECTED-FROM 0x000B: exactly **8** octets, family byte **0x01** (IPv4; the project is IPv4-only), the first octet reserved and **free**, port and address **free**; CHANGE-REQUEST 0x0003: **4** octets, the flag bits (A 0x04, B 0x02) free and the other bits free (reserved, ignored); USERNAME 0x0006 and PASSWORD 0x0007: a multiple of 4 and at most 128 octets, contents **free**; MESSAGE-INTEGRITY 0x0008: exactly **20** octets, contents **free**, and it is the last attribute [V → if unconfirmed, position free]; ERROR-CODE 0x0009: at least 4 octets, the class byte 1 to 6 [V], reason phrase **free** up to the RFC limit; UNKNOWN-ATTRIBUTES 0x000A: a multiple of 4, contents free. **Unknown attribute types: structurally valid** (the TLV closes; D0 does the same) [decision S-D3]; a message carrying an unknown comprehension-required type (0x0000 to 0x7FFF unassigned) is still `valid_target` structurally.
**Per-type mandatory attributes [V]:** a Binding Response must carry MAPPED-ADDRESS, a Binding Error Response must carry ERROR-CODE; a missing mandatory attribute is `invalid`; a Binding Request has no mandatory attribute; **optional attributes are free in any message type** (the oracle does not check applicability).
**Mask:** the transaction id (16 bytes), the reserved and address bytes of address attributes, the flags of CHANGE-REQUEST, the contents of USERNAME, PASSWORD, MESSAGE-INTEGRITY, the reason phrase and unknown-attribute values are **free**; Message Type, Message Length, attribute lengths and the address family byte are **constrained**.
**What cycle 3 is judged on:** the header clause identifies a datagram by type set and length closure and **leaves the old attribute walk**, so the oracle's attribute rules must agree with that walk where the walk is structural (a TLV that overruns): any datagram a candidate newly identifies must be `valid_target`, and a TFTP or DHCP datagram that satisfies the added clause by coincidence is `invalid` for STUN only if it is not a structurally valid classic message, which the length closure already excludes (the falsifier's harm-audit reach counts are the measured evidence).

## 4. What each oracle gives the verifier and the companions
1. **Verifier v5 classes** as in the NTP plan: gain only for `valid_target`; a new identification of an `invalid` case rejects; `valid_other` neutral; non-target families unchanged (0 new identifications).
2. **Fresh hidden companion per family, built after the freeze:** valid-preserving edits drawn from the free mask (`valid_target`, a detector must identify), invalid edits drawn from each constrained field (`invalid`), the unhinted capability block, and cross-family cases; single use; the old companions become development data. Counts fixed in advance by the falsifier.
3. **Controls before use (as for NTP):** an over-wide rule (any message type or exchange type, any length) is REJECTed; the intended minimal rule is ACCEPTed; the exact memoriser is accepted by the oracle test but not credited beyond Layer C; the planted-defect mutants are re-run and everything rejected today for a reason other than a damaged-but-valid message stays rejected.
4. **Labels:** E0 and above state the oracle hash; the false-positive claim stays over non-target lineages; the capability claim is at the oracle's scope. Nothing about constant bits, q_c, s_lo, the A6′.1 gate or the Layer C floors changes.

## 5. Decisions for Lee or the PI, with my defaults [G]
| Id | Question | Default |
|---|---|---|
| I-D1 | IKE scope | IKE_SA_INIT on UDP 500 only; other exchanges neutral |
| I-D2 | Deeper IKE payload bodies | free beyond length floors; add SA proposal syntax in a later version |
| I-D3 | Notify body sizes | enforced only where the RFC fixes the size; everything else free |
| I-D4 | Unknown critical payload | neutral |
| S-D1 | STUN scope | three classic types gain-eligible, Shared Secret types and cookie-bearing messages neutral |
| S-D2 | Attribute alignment | lengths multiples of 4 required |
| S-D3 | Unknown STUN attribute types | structurally valid |
The default for every [V] item the implementer cannot confirm is **neutral**.

## 6. Order of work
Falsifier: confirm each [V] against the RFC text and record the confirmation; implement `ike_structural_oracle_v1.py` and `stun_structural_oracle_v1.py` with the self-tests of section 1; freeze each with its hash **before its arm runs** (IKE before cycle 2, STUN before cycle 3); then the fresh companions and the verifier v5 classes. Theorist: review the written oracles against this specification (no hidden data) and report discrepancies.
