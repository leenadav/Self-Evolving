# Variant F: structural-check primitives in the rule language (design, before any code or number)

Author: Sonnet 3 (Experimental Engineer). **Design only; no number is shown.** Experimental clone only (pinned 352b00c), additive,
cgate-v1/v2, theta and every authoritative output untouched. Vocabulary follows `AUTHORITATIVE_CERTIFICATION_PATHS.md` (D-036):
assumptions A_a1 to A_a4, the placebo-placement ladder O-a2, kill K-A2. **Sign-off wanted before any evaluation:** the theorist
on the bit claims (section 3), the falsifier on the plant set, the placebo ladder and the unchecked-candidate list (section 6).

## 1. What F adds
A rule today is a conjunction of atoms over fixed byte offsets (const, enum, mask, range, length_of). F adds one atom kind,
`check`, so a rule can say: constant X at offset o AND the check over [a, b) matches the field at c.
Evaluation order is cost-ordered: all cheap atoms first; a `check` runs only if every cheap atom matched, so work is spent only on near-candidates.

```json
{"kind":"check","algo":"crc32|crc16|crc32c|inet16|fletcher16|fletcher32|sha256d4|sha1",
 "params":{"poly":"…","init":"…","xorout":"…","refin":false,"refout":false},   // fixed in the rule; no search
 "cover":{"start":a,"end":b}  or  {"start":a,"len_field":{"offset":..,"width":..,"endian":..,"plus":..}},
 "at":{"offset":c,"width":w,"endian":"be|le"},
 "claim":{"bits":k,"assumption":"A_a1..A_a4","degenerate_screen":true}}
```
Other primitives: `magic_cookie` (constant atom with an explicit "claimed constant" tag, bits empirical, see 3.5) and
`len_equals_actual` (field at o equals the unit length minus a constant). Fixed placement, fixed algorithm, **one test per rule**: no
scanning of extents or variants inside a rule (multiplicity would cut the bits; A_a1 header of the paths doc).

## 2. Limits (explicit, per check, non-negotiable)
- **Cover cap** `MaxCover` = 1500 bytes (configurable down, never up). A cover beyond the cap or beyond the window is **not a mismatch**: it is
  `ineligible` (the unit is not an observation for the rule), the same abstain class as G4 `window-truncated`/`cap-work`. Never a match.
- **Work** = bytes covered (CRC, Fletcher, Internet), 2x ceil(bytes/64) compressions (sha256d), ceil(bytes/64) (sha1). Fed to the loop's
  existing `WorkPerEval` and `MaxTotalWork`; a check that exceeds its per-eval cap busts the rule (rollback), as today.
- **Memory**: no per-check allocation; CRC tables are package constants (1 KB for 32-bit tables, 512 B for 16-bit); hash state on the stack.
- **Length field**: `len_field` must satisfy end <= min(window, MaxCover) or the unit is ineligible.
- The primitive never reads outside the private window copy, never mutates it, and has no input but the window (no clock, no state).

## 3. Bit claims, primitive by primitive, under a named assumption
Claim means the **a priori false-pass probability 2^-k for a non-target message** under the assumption; it is a prior used for ranking
(the learner's risk score) and for the structural tier's theta gate, **never a certificate and never a count of units**. The falsifier's placebo
ladder measures it; K-A2 voids the claim for the algorithm.

| Primitive | Claimed bits k | Binding assumption | Where the claim is reduced or void |
|---|---|---|---|
| CRC-16 (e.g. DNP3 0xA6BC) | 16 | A_a1 field independent of covered bytes at this placement; A_a2 no non-target lineage uses the same CRC at the same placement; A_a3 coverage non-degenerate | per block; the header CRC and each data-block CRC are **separate checks** of 16 bits each only if the covered ranges differ (blocks are different bytes) |
| CRC-32 / CRC-32C | 32 | same | **zlib/PNG/gzip/ZIP/Ethernet FCS share CRC-32 (IEEE)**: any non-target lineage carrying that CRC at the same placement is a structural collision (A_a2); the spec reader enumerates them, the placebo ladder cannot see them (only the alignments that exist) |
| Internet checksum (16-bit ones-complement) | 15 | same | 0x0000 and 0xFFFF are both valid zeros: one bit lost. Order of 16-bit words does not change the sum, so two messages differing by a swap collide; claim stays 15 for random content, void for low-entropy covers |
| Fletcher-16 / -32 | 15.9 (two mod-255 sums) / 31.9 (mod 65535) | same | 0xFF and 0x00 are equivalent mod 255: not 16 bits |
| sha256d prefix (Bitcoin) / sha1 | 32 (4-byte prefix) / up to 160 as used | A_a1 pseudorandom hash; A_a2; A_a3 | payload length 0 gives a constant (verack-like): claim 0 for len 0 |
| magic + cookie (constants) | **empirical**: -log2 of the measured eligible-negative frequency, with the learner's Wilson upper limit | no model | not a mechanism: the same status as today's A atoms; F adds no bits here |
| length equals actual | **empirical** only (3-4 bits per stratum, D-036 section 4b) | none: length-prefix framing is common in non-target traffic | claim never 2^-16 |

Not claimed anywhere: keyed checks (HMAC, MAC), which are not computable from the message alone; adversarial spoofing (every public check
here is craftable; the paths doc's "universal limit" applies).
**Selection multiplicity.** A rule has one check, fixed before data. If the learner ever chooses among N candidate (algo, cover, at) triples
using data, the claim is k - log2(N) and the choice is made on S_learn only. In the first prototype nothing is chosen: the five rules are written from the specs.

## 4. Degenerate-content screen (A_a3), mechanical
A check only fires if the covered range has at least ceil(2k/8) bytes that are not an all-equal run and the field is not all-zero or all-0xFF.
Reason: with init 0, an all-zero cover and field pass some CRCs, and padding/zero-fill is the commonest non-target content. The screen
reduces the claim for no one: it removes degenerate messages from the match set, so recall, not false passes, is what it costs.

## 5. Where it plugs in, and what does not change
- Candidate interface unchanged except the rule evaluator (adapter) understands `check` atoms; the loop sees ordinary `Eval` and work.
- With the v4 `Applier`, a check rule's collapse key is the hash of the covered bytes plus field (units identical over the extent are one observation).
- The learner is untouched in this step; its risk score would use the claim (2^-k, floored) for check atoms once the theorist signs the table in 3.
- Parity gates, frozen answers, cgate-v1/v2 and the engine are untouched; this lives in `go/internal/exp/` of the isolated clone.

## 6. Prototype scope and what is deliberately not claimed
Five candidates the engine does not check. State of my knowledge differs and decides what F can gain (honest, from the headroom inventory):
| Candidate | What F can use | Expected gain over A |
|---|---|---|
| Bitcoin (version msg) | magic 4 B + command 12 B (constants), length LE32 at 16, **sha256d 4-byte checksum at 20 over [24, 24+len)** | the real structural gain: 32 mechanism bits on top of ~16 constant bits |
| PROXY v2 | 12-byte signature (constant); optional CRC32C TLV (type 0x03) | none for the signature (A already has it); the CRC is conditional on presence, so it can **reject** a malformed message but supplies no bits when absent |
| ZMTP greeting | signature 0xFF..0x7F and mechanism string (constants), zero filler | none from checks; constants only (zero-run bytes are frequent in negatives, screened) |
| AMQP | 8-byte header constant | none; an A rule already expresses it. Included as a control: F must not change its result |
| MQTT CONNECT | 'MQTT' + level; remaining-length varint = actual remaining bytes | length-equals-actual claim is empirical, a few bits; not a mechanism claim |
So **only Bitcoin and, partly, PROXY v2 test a mechanism claim**; ZMTP, AMQP and MQTT are controls for "F adds nothing where there is no
integrity field", and the report must say so. None of the five reach theta alone for R = 90 at 1e-6 except where a 32-bit check exists.

## 7. Evaluation plan (after sign-off; nothing run before)
1. **Unit tests** of each primitive against published test vectors (CRC-32 "123456789" = 0xCBF43926, CRC-32C 0xE3069283, CRC-16/DNP 0xEA82, Fletcher, Internet checksum RFC 1071 vectors, sha256d of known version messages), work/cap behaviour, ineligible on cover > cap, degenerate screen.
2. **Planted positives** generated from the spec (synthetic messages with valid checks) to show recall 100 % for well-formed messages; **planted negatives**: same messages with one flipped bit in cover or field must fail with probability 1 - 2^-k (flip tests, not statistics).
3. **Placebo ladder (falsifier's O-a2)** on S6 and the released clusters for each algorithm: pass rate of the first j check bits vs 2^-j, j = 1..12. K-A2 applies verbatim. I do not run it; the falsifier holds the data. I supply the check functions as a stand-alone tool that takes the falsifier's alignments.
4. **Loop**: the five rules enter the L1 loop with the v4 Applier; shadow only, no authoritative tier is created, no ρ claimed.
5. Report: per primitive, work per eval, memory, ineligible share, and the claim table with the falsifier's measured deviations next to it. Unlabelled counts everywhere the loop reports.

## 8. Kill and abort conditions (mine, preregistered here)
- **K-F1** any primitive fails a published test vector: no use of it.
- **K-F2** a check needs more than `MaxCover` or more than the per-eval work cap on more than 5 % of unit windows of its stratum: the primitive is not usable on first messages; report as a limit.
- **K-F3** the falsifier's K-A2 fires for an algorithm: its claim is void and the primitive is removed from the table, not tuned.
- **K-F4** a control (AMQP) changes result under F: bug, stop.
- **K-F5** I see held-out data, hidden planted sets or the falsifier's custody files: stop and report.

## 9. Open questions for sign-off
Q1 theorist: 15 bits for the Internet checksum and 15.9 for Fletcher-16 acceptable, or take 14 and 14 to be conservative? Q2 theorist: do per-block
DNP3 CRCs count as independent 16-bit checks (they cover different bytes) for the same message, or only the first? Q3 falsifier: which non-target
lineages should the spec reader list as CRC-32 holders at the Bitcoin placement (offset 20)? Q4 falsifier: do you want the primitives as a standalone
Go/Python tool for the placebo ladder, and in which alignment format? Q5 both: the loop's collapse key for check rules (hash of covered bytes plus field): agree?
