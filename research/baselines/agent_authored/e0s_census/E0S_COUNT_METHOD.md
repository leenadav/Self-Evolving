# E0-S headroom census for authoritative structural certificates: count method (registered BEFORE structures and tally)

Independently agent-authored (not human-authored). Spec reader for E0-S. Inputs: my merged descriptions (`../descriptions/agent_descriptions.json`, sha256 f7aae5705ecaa17162998682556ec7056230100a243ad764054a09697a262a5c) for A-reach and turn-1 facts, and a new structure file `e0s_structures.json` written after this registration (specs from memory, per-item confidence). No held-out data, no traffic, no B-AGENT rule files. Disclosure as in E0-E: I had already thought about which protocols have integrity fields (for example Iu-UP) before registering; the numbers below were fixed before the script ran.

## Question
For the 40 H4 headings (scored per sub-protocol): how many have spec-supported structural constraints that a rule could verify from the message alone (or, for sessions, from echoes) worth at least 20 bits or 27.4 bits of chance-match under a conservative null, and are outside A's reach.

## Constraint classes (what counts)
1. **Integrity** (keyless only): CRC, Adler, ones'-complement or additive checksum, an unkeyed digest. HMACs, CMACs, MACs with a key, signatures that need a key not in the message, and encryption are excluded and listed as excluded. A field counts only if the covered region is at least as long as the field.
2. **Length consistency:** a self-describing length that must equal the actual size (up to a fixed constant), the second and later length relations in the same message, and nested TLV records that must tile the message exactly.
3. **Enum validity:** fields restricted by the spec to a valid set, range or bit pattern.
4. **Redundancy relations:** complement or duplicate fields (field B equals field A or its complement).
5. **Echoed IDs** (session only, from E0-E): a field copied from an earlier turn.
Not counted here: constants, reserved-must-be-zero fields and fixed magic (that is E0, and zeros are frequent values); free-text grammar validity (no conservative estimate without data); any relation that needs data from a flow's other messages other than class 5.

## Conservative bit rules (chance-match bits; fixed now)
- **R1 integrity:** CRC of width w: min(w, 32). Ones'-complement checksum: w - 1. Additive checksum: w - 2. Adler: w - 8. Several independent integrity fields add (header CRC and payload CRC); class total capped at 48. The 2^-w assumption is only to first order, which is why Adler and checksums are discounted; weak or degenerate coverage (fewer covered bytes than w/8) counts 0.
- **R2 length:** the first length equality counts min(8w, H_len) with **H_len = 6 bits** (the assumed entropy of the first-message length distribution of the null; sensitivities 4 and 8). If the equality allows s distinct lengths (padding, rounding), subtract log2(s). Each further length relation or each additional record in a tiling chain adds 2 bits; the sum of these additions is capped at 8.
- **R3 enum:** a field of b bits with k valid values: min(b - log2(k), 0.375 * b) bits (the cap is 3 bits per byte). A field counts 0 if k >= 2^(b-1). The class total is capped at 12.
- **R4 redundancy:** min(b, 16) bits per relation, class total capped at 32.
- **R5 echo:** min(b, 16) per relation, class total capped at 32; reported separately as the session figure.
- **bits_msg** = R1 + R2 + R3 + R4, capped overall at 64. **bits_session** = bits_msg + R5.
- Items I recall with low confidence count only in sensitivity S3. Medium and high count in the primary.

## Tally
- Per sub-protocol, best message type by bits_msg; heading qualifies if any sub-protocol qualifies.
- **Reach counts:** headings with bits_msg >= 20 and >= 27.4, and again with bits_session; each both overall and **outside A** (the E0 definition: no constant run of at least 7 bytes at a fixed offset in the best turn-1 initiator message), and a stricter outside-A (also no such run in any of turns 1-4, from the E0-E structure file as merged in its PR).
- Sensitivities: H_len in {4, 8}; S3 (low-confidence items counted); S5: the E0 rare constant blocks credited at 6.88 bits each (log2(190/1.609)) added to bits_msg, labelled a mixed-unit figure.
- Unknown sub-protocols (no usable spec structure) are listed, never counted.

## Reading the result
These are modelled chance-match bits, not measured false-positive rates. Reaching a threshold here means the spec supports enough structure that a certificate might exist; it does not mean the traffic-null false-positive rate is that low. No traffic was used to estimate any null distribution; H_len is an assumption.
