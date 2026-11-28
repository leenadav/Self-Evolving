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

---

# Addendum (coordinator redirect, after the E0-S census, PR #35): the `echo` atom

**Why.** The census finds integrity checks supply 0 of 40 headings at theta = 24.3 and session echo the only 3 that reach it (NTP origin
timestamp, DCE/RPC-UDP activity UUID, SIP Call-ID), with Netgear NSDP (client MAC) a fourth at 24 bits for eps = 1e-4. So the `check` atoms of
sections 1 to 8 stay as designed but are not where authority comes from; echo is. Design only. Nothing here runs until the falsifier confirms
the relations and the theorist signs the bit table. Facts about the three protocols are from spec memory (offsets unverified): the census
itself is from memory, so the falsifier's spec reader is the arbiter.

## 10. The atom
An `echo` atom is evaluated on a **paired unit** (one request message, the first response of the same flow) and says: the field F_resp
extracted from the response equals the field F_req extracted from the request.
```json
{"kind":"echo",
 "req": {"extract":"bytes|header","offset":o1,"width":w,"endian":"be|le"  |  "name":"Call-ID","aliases":["i"],"until":"CRLF"},
 "resp":{"extract":"bytes|header", ... same placement semantics ...},
 "claim":{"bits":k,"assumption":["A_d1","A_d2","A_d3","A_d4","A_d5"]}}
```
Placement is fixed per rule (one test, no search over offsets). Header extraction (SIP) is a case-insensitive name match up to the delimiter, value
capped at `MaxEchoBytes`; a missing header, or a value longer than the cap, makes the unit ineligible (not a mismatch).
Candidates of the three kinds known so far: NTP request transmit timestamp (client packet offset 40, 8 bytes) = response origin timestamp (offset 24);
DCE/RPC-UDP activity UUID (offset 40, 16 bytes in the connectionless header, same in request and response); SIP Call-ID, with Via branch and From tag as
further relations. All unverified here.

## 11. Bit claim and its null
The claim is the entropy of the echoed field **under the null of non-target traffic**, not the field width.
- Null model: for a non-target request/response pair, F_req and F_resp are independent, so P(pass) = sum_v p(v)^2, the collision probability of the
  field's value distribution at that placement. Claim k = -log2 of it (Renyi-2 entropy), estimated on S_learn request fields only, with the Wilson upper
  limit on the top-value share and a floor so that counters, small values and all-zero or all-0xFF values count **zero**: a value cell holding at least
  2^-4 of the non-target requests contributes q = 1 (the same screen as the learner's frequent-value region).
- Cap: k <= 32 for every echo atom, as the census assumes; a 64-bit NTP timestamp or a 128-bit UUID is not credited beyond 32, because Renyi-2
  estimated on a few clusters cannot support more.
- Where the estimate is thin (fewer than 30 non-target request samples at the placement) the claim is labelled `assumed` with the spec bits, never
  `verified`; the label prints on the rule (mechanism-bound under assumptions, as in the paths doc).

Named assumptions (printed with every echo rule):
- **A_d1** the field is high-entropy in non-target requests at this placement (Renyi-2 on S_learn, counters and small values screened);
- **A_d2** no non-target lineage echoes at the same (offset_req, offset_resp, width) placement. Echo is common across request/response protocols, so
  the spec reader enumerates the lineages that do, and the placebo ladder below catches those present in the data; unseen mass is bounded by Good-Turing;
- **A_d3** pairing is reliable: same 5-tuple (or the protocol's own connection identity), request strictly before response, direction known, one
  outstanding request per key unless the rule names the key;
- **A_d4** benign traffic only: an echo is craftable by anyone who has seen the request (the paths doc's universal limit);
- **A_d5** **non-reflection**: the response is not a copy of the request. A reflector, port mirror, NAT hairpin or duplicated capture frame satisfies
  every echo atom for free; the rule requires at least `MinDiff` = 4 bytes of the response to differ from the request outside the echoed field, and the
  eligibility screen drops byte-identical pairs.
Not claimed: SIP over TCP needs stream reassembly; the claim there is conditional on the engine delivering the reassembled first response.
NSDP echo of the client MAC is a **4th relation, 24 bits at best** (a MAC's OUI is low entropy): it stays at the census figure and is not part of the authority set.

## 12. Pairing, memory and time limits (every one explicit)
The engine today inspects one direction of one ordered stream; the pairing is the Manager-level piece of variant E. In the isolated clone it is a
`PairIndex` that sits next to the loop and is fed packets of both directions; it produces paired units. Limits:
| Limit | Value | On exceeding |
|---|---|---|
| bytes kept per pending request | `MaxEchoBytes` = 64 (only the extracted field, never the whole message) | ineligible |
| outstanding requests per flow | 8 | the oldest is evicted, counted as `evicted`, never a match |
| pending entries, global | 65 536 (about 8 MB worst case at 64 B + 64 B overhead) | evict oldest first; counted |
| wait for the response | `T_pair` = 10 s capture time for UDP, first 8 KB of the reverse stream for TCP | the request expires: ineligible, counted |
| compare work per pair | at most 8 x 64 byte compares | cap-work abstain |
| flows tracked | bounded by the same global pending cap; no unbounded per-flow state | oldest flow state dropped |
No data crosses the pair index except the extracted field and flow identity; the index never mutates the packets and never writes to the authoritative path.
Time added to the identification: a rule decides at the first response, not at the request. That is a recall and latency cost, reported, never hidden.

## 13. Loop interface
The v4 `Applier` gives the per-rule eligibility and collapse key; echo needs one more optional piece, **a paired unit**: `Unit.Pair *PairWindows{Req,
Resp []byte}` and an optional `PairCandidate{ EvalPair(req, resp []byte) (fire bool, work int64) }`, used when `Pair != nil` and the candidate implements it.
A non-pair candidate sees `Window` as before. Collapse key: hash of the echoed value (units with the same ID are one observation). The authoritative digest
guard covers both windows. This is an additive change on top of v4; it is not built until the falsifier agrees the shape.

## 14. Calibration and kills (to be agreed, then fixed before any data)
- **Cross-pair placebo** (tests A_d1 and the null): pair each response with a request of a different flow at the correct placement; the pass rate of the first j bits
  must follow 2^-j, j = 1..12, except for degenerate values. **K-D2** (mine, mirroring K-A2): deviation by more than a factor of 3 at two or more j in 4..10
  after the degenerate screen voids the claim for that placement.
- **Within-pair on non-target flows** (tests A_d2): the echo rule evaluated at its own placement on genuinely paired non-target flows of the corpus; any pass is a
  structural collision to list. The falsifier holds that data; I supply the evaluator as a stand-alone tool, as for the checks.
- **K-D1 (census):** fewer than 2 of the 3 relations confirmed by the spec reader, or both directions absent in the corpus for them: no echo prototype.
- **K-D3** the A_d5 screen removes more than 10 % of genuine target pairs on the planted set (a screen that eats the recall).
- Prototype scope when cleared: the three relations, on planted synthetic pairs (valid echo, one-bit-flipped echo, mispaired, reflected copy) and the loopback
  sessions that contain both directions (the loopback corpus carries turns for NTP is NOT guaranteed, a count is needed). No number is claimed from real traffic by me.

## 15. Open questions for sign-off
Q6 theorist: Renyi-2 with the 2^-4 frequent-cell screen and the cap of 32, or min-entropy? Q7 theorist: is the 32-bit cap consistent with the census (NTP 32, DCE/RPC 32, SIP 32)?
Q8 falsifier: confirm the three relations and their placements from the specs, and which non-target lineages echo at those placements (A_d2 list). Q9 falsifier: the
cross-pair placebo as an evaluator tool on your alignments, same format as the check placebo? Q10 both: is a reflected copy (A_d5, MinDiff = 4) the right screen, and is the
`PairWindows`/`PairCandidate` shape acceptable for the loop?

## 16. Addendum 2 (coordinator): the `derive` relation and turn-2 to turn-3 pairing
Both are spec-public facts, so no secret is involved; both stay design only.

**derive atom.** `echo` says F_resp = F_req. `derive` says F_resp = g(F_req [, public constant]) for a fixed public function g:
```json
{"kind":"derive","req":{...placement...},"resp":{...placement...},"fn":"ws_accept|b64|sha1|sha256|crc32|...","const":"258EAFA5-E914-47DA-95CA-C5AB0DC85B11","claim":{...}}
```
First instance: WebSocket (RFC 6455), `Sec-WebSocket-Accept` = base64(SHA-1(`Sec-WebSocket-Key` value || GUID)), 160 bits of output (28 base64 characters).
- **Bit claim.** The relation holds for a non-target pair with probability about 2^-min(160, H) where H is the Renyi-2 entropy of the response value, never more than the entropy of the *request key* (a client that sends a fixed key, or a server that answers a fixed value, gives 0 bits: screened as a frequent value). Cap 32 as for echo, label `assumed` until measured; the cross-pair placebo is the same (response of flow i against request of flow j, derived with g) and tests the null directly.
- **Assumptions** A_d1 to A_d5 as for echo, plus **A_d6**: g is public and total, the function and its constants are fixed in the rule (no search), and the extraction handles the encoding exactly (header value trimmed, base64 canonical).
- **Limits.** `fn` is chosen from a closed list; input bytes at most `MaxEchoBytes` (64); work = one hash compression per 64 bytes, at most 2; no allocation beyond the stack buffer. An unknown `fn`, a malformed encoding or an over-cap input makes the unit ineligible, never a match.
- **Spoofing.** The universal limit applies: anyone who sees the request can compute the answer (public function, public key), so this is a benign-traffic discriminator, not authentication.

**Turn-2 to turn-3 pairing (DTLS and other multi-round handshakes).** The echo carries a value that is first created by the server in turn 2 (the cookie of a HelloVerifyRequest) and is echoed by the client in turn 3 (the second ClientHello). So the pair is (server message of turn 2, client message of turn 3) instead of (request, first response). The atom gets an explicit pairing selector: `pair:{"from":{"dir":"s2c","turn":2},"to":{"dir":"c2s","turn":3}}`, where a turn is the maximal same-direction run (the loopback definition), counted per flow.
- Pairing memory: the pending table keeps at most the extracted field of the *source* message per flow and per selector, under the same global cap, outstanding limit and `T_pair` as section 12; a source message older than `T_pair` expires.
- The null differs: the value is server-generated, so the independence assumption becomes "the server cookie is unpredictable to a client of a different session"; the cross-pair placebo pairs a cookie of one session with the turn-3 message of another. A server that uses a fixed or counter cookie gives 0 bits (frequent-value screen).
- Loop interface: the paired unit holds `Pair{Src, Dst []byte}` and turn labels; `PairCandidate.EvalPair(src, dst)` is unchanged in shape.
- Not claimed: reassembly of fragmented DTLS handshake messages (a cookie split across datagrams makes the unit ineligible), and retransmitted ClientHellos (the first copy at turn 3 is used; duplicates are one observation by the collapse key).
- Open questions: Q11 theorist, cap 32 for `derive` as well? Q12 falsifier, which sealed lineages carry DTLS and WebSocket for the cross-pair placebo, and are the turn definitions of the loopback corpus (maximal same-direction run) the right ones for DTLS flights?
