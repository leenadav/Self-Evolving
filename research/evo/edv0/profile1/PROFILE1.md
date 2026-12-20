# profile/1: the one declarative rule format every entrant and arm emits (draft 4, SYNTH-B, 14 Dec 2026)

Owner: SYNTH-B (PI ruling 16:56Z). ONE shared compiler (research/evo/edv0/profile1/compile.py, tier-1 PR; `compile.matches` is the reference semantics, and
`verify.py` checks the built engine against it row by row) turns a profile/1 file into the Go
validator + registration patch that Day 4 section 3 judges. The compiler freezes before any entrant freezes. Send objections before then.

## Document
```json
{
  "schema": "profile/1",
  "label": "lbl-token",
  "entrant": "opaque-entrant-id",
  "clauses": [ {"transport": "udp", "atoms": [ {"a": "len_ge", "n": 8}, {"a": "eq", "at": "start", "o": 0, "w": 1, "v": 36} ]} ],
  "lookup": [ {"transport": "udp", "hex": "2400...", "near": 0} ]
}
```
- `label`: the family label token from the dev rows, `^[a-z0-9][a-z0-9./+-]{0,40}$`. It is the ONLY family-specific text that reaches Go
  (as a string literal). Go identifiers are derived from sha256(label), never from the label.
- `entrant`: free id, recorded in the compile report, never emitted into Go.
- Meaning: the flow is the label iff ANY clause holds (all its atoms true) OR any lookup entry matches. Caps: 16 clauses, 64
  atoms per clause, 16 decode atoms (`text`, `json`, `tv`, `js`) per profile, 4096 lookup entries and 262,144 lookup bytes in all
  (TCP entries count their first 24 bytes).
- An EMPTY profile (no clause, no lookup entry) is valid and compiles to nothing: the tree stays byte-identical (the arms' base).
- Evaluated on the client's first payload: a UDP datagram, or the start of a TCP stream (a TCP `payload` clause, FRAME-1 below:
  the whole client direction at its trusted end). On TCP every other clause and every lookup
  entry is a UNIT with its own frame (below); the label holds when some unit's frame has arrived and the unit holds on the frame's
  bytes. Bytes after a frame are the next message and are not seen; `end` atoms read the frame's end. An atom that reads outside
  the payload is FALSE. `compile.matches` is the reference; the compiled engine agrees with it on every dev row (verify.py).

## Atoms (the shared menu; `at` = "start" | "end", `o` in 0..63, `w` in 1, 2, 4, `e` = "be" | "le", `e` ignored when w = 1)
| a | fields | true when |
|---|---|---|
| `len_ge` | n | len(d) >= n |
| `len_le` | n | len(d) <= n |
| `eq` | at, o, w, e, v | field == v |
| `in` | at, o, w, e, vs (1..16 values) | field in vs |
| `mask` | at, o, w, e, m, v | field & m == v |
| `range` | at, o, w, e, lo, hi | lo <= field <= hi |
| `bytes` | at, o, hex (1..32 bytes) | the bytes at that position equal hex |
| `lenfield` | o, w, e, c (-4..65535) | field at start offset o == len(d) - c (c < 0: the field counts up to 4 bytes more) |
| `text` | t ("id" \| "xor" \| "autokey"), k (0..255) | decode(d) is non-empty and every byte is 0x20-0x7e, \t, \n or \r |
| `json` | t, k | decode(d) is exactly one JSON document (RFC 8259 plus NaN, Infinity, -Infinity; nesting <= 64) |
| `tv` | t, k, s (0..63), v, [hex, o] | the shared transform menu's atom (below) holds on d[s:] |
| `js` | t, k, s, depth?, num?, top?, keys_hex? | menu rev 3 (below): tv json holds on d[s:] and the decoded document is within the JSON-structure limits |
| `ft` | k + the kind's fields | menu rev 4 (below): one text-structure check of the fable_dev learner, identity view |
| `kif` | o, v, then | menu rev 5 (below): if byte o exists and equals v, every consequent in then holds |
| `tlv` | k, gs + the kind's fields | menu rev 6 (below): one nested tag-length-value check of the fable_dev learner |

"field" at `at`="start" is d[o : o+w]; at "end" it is d[len-o-w : len-o]. Decode: id = identity; xor = each byte XOR k; autokey =
plain[i] = d[i] XOR prev, where prev starts at k and is then the previous ciphertext byte. `text`/`json` are SUPPLIED knowledge: an
entrant that uses them says so in its own report.

## Transform-validator atom `tv` (the shared menu, struct0-transform-menu rev 2, sha256 a2fe8e2a3e7d1ab439b7b889f99496484d5f5cdcb23a2b1302d947a8432605cf; rev 1 dcb2a227... had the same atom semantics)
Report every result that uses it with "transform atoms: designer-knowledge menu, not discovered". Decode x = T(d[s:]), false if
s > len(d) or the input is not a valid encoding, then test V on x:
- T (`t`, `k`): `id`; `xor` (each byte XOR k); `autokey` (as for `text`); `base64` (standard alphabet, padding optional: the input
  is `[A-Za-z0-9+/]*` then at most two `=`, a padded input has length % 4 == 0, an unpadded length % 4 != 1, no whitespace;
  non-zero trailing bits are accepted); `zlib` (RFC 1950, checksum checked) and `deflate` (raw RFC 1951): the whole input is ONE
  stream that ends exactly at the input's end, output at most 65,536 bytes, else false (a decompression bomb is false).
- V (`v`): `json`: valid UTF-8 and exactly one strict RFC 8259 document (no NaN/Infinity), nesting <= 64; `printable_balanced`:
  non-empty, at least 90% of bytes printable ASCII (0x20..0x7e, tab, LF, CR), `()[]{}` properly nested and closed, an even
  number of `"` (byte level: brackets inside quotes count); `const_run`: x[o : o+len(hex)] == hex (1..32 bytes).
- On TCP a `tv` atom needs a lenfield frame, like `text`/`json`.

## JSON-structure atom `js` (menu rev 3; opt-in; SELECTED-ON one dev family; JSON-specific supplied knowledge)
`{"a": "js", "t": T, "k": K, "s": S, "mode"?: "lenient", "depth": D?, "num": N?, "top": [types]?, "keys_hex": [hex]?}`, with
T/K/S as for `tv` and at least one of the four limits. It holds iff ALL of these hold:
- x = T(d[S:]) is valid UTF-8 and passes exactly `tv` json (one strict RFC 8259 document, nesting <= 64); with `"mode":
  "lenient"`, the grammar of the `json` atom instead (RFC 8259 plus the NaN, Infinity and -Infinity literals, which then count as
  number tokens). Strict is the default and is never written, so a strict profile's canonical form has no `mode`;
- `depth` (0..64): the open containers at the deepest point of x are <= D (a scalar document is 0, `{}` and `[]` are 1);
- `num` (1..4096): every number token of x has <= N raw bytes (sign, fraction and exponent count);
- `top` (a subset of array, bool, null, number, object, string): x is an object and every top-level value's type is in `top`;
- `keys_hex` (1..64 keys of 0..64 bytes, lowercase hex): x is an object and every top-level key's RAW token bytes (between the
  quotes, escapes not decoded, so `"\u0061"` and `"a"` are different keys) are in `keys_hex`. Nested keys and values are not
  checked by `top`/`keys_hex`. Duplicate top-level keys are accepted, as `tv` json accepts them; each one is checked.
`canonical()` sorts and de-duplicates `top` and `keys_hex`, and refuses a `js` atom with no limit or a `keys_hex` over the caps.
Every limit only narrows, so a strict `js` atom implies the `tv` json atom with the same T/K/S (a lenient one implies the `json`
atom's grammar on T(d[S:])). A profile without `js` compiles to the
same bytes as before menu rev 3 (the Go helper `p1JS` is emitted only when some profile uses `js`).

Offer rule, the same for every entrant and arm, in ONE function (`compile.offer_js(positive payloads, starts, settings)`):
strict first: the first menu setting (T, then K ascending, then start) on which every positive passes strict `tv` json; only if
there is none, the first setting on which every positive passes the `json` atom's grammar (the atom gets `"mode": "lenient"`).
It returns the one canonical `js` atom to offer, with its limits from `fit_js`, or None. The caller adds it as a weak predicate,
used only while a negative still passes.
Fitting rule (`compile.fit_js`, called by `offer_js`): on the decoded positives under the chosen (T, K, S) and mode, depth = the max; num = the longest number token (left out when no positive has a number, or when one is over 4,096 bytes: never clamped) (with `num` left out, a document with numbers is not refused for them: limits only narrow); top = the union of
top-level value types and keys_hex = the union of raw top-level keys, both only when every positive is an object; keys_hex is
left out, not cut, above 64 keys or a key over 64 bytes. Parameters come from positives only. Lenient mode is offered only when
strict `tv` json fails on some positive under every menu setting and the lenient grammar holds on all of them (one positive with a
NaN literal is enough); lenient reuses the `json` atom's supplied grammar, so it adds no supplied knowledge. Report every result that uses `js`
with "js atom: JSON-specific designer knowledge (menu rev 3), selected on one dev family". Honest limit: `keys_hex` learns the key
vocabulary of the dev split, so positives with unseen top-level keys are missed; depth/num/top reject only structural outliers.
On TCP a `js` atom needs a lenfield frame, like `tv`.

## Text-structure atom `ft` (menu rev 4, TEXT-1; opt-in)
(R) generic structure atom, Fable section 9 class D design convention; no protocol constants, no family names; the engine's rule
language, not supplied knowledge about any protocol. `compile.ft_holds` is a byte-exact port of `fable_dev/m_text.py` `_ev` on the
identity view (the extended menu's other views have no ft atom). Every parameter is learnt per rule; `ft_convert.to_ft` maps a
fable_dev text atom to it. Kinds (`k`) and fields:
- message: `pmin` n (printable share in sixteenths >= n), `plen` n (printable prefix >= n), `cls` vs (every byte's class in vs;
  classes A a 0 space p w z c h), `alpha` vs (every byte in vs), `end` hex (suffix), `tcnt`/`cset` hex ns (non-overlapping count
  in ns), `cmin` hex n (count >= n), `b`/`e`/`bc`/`ec` o vs (byte o from the start / end, or its class, in vs; vacuous when the
  message is too short), `tok1` hex lower toks / `shp1` hex toks (the token before the first hex, optionally ASCII-lowercased, or
  its class-run shape, in toks; vacuous when hex is absent).
- bracket structure, with `pairs` (open/close byte pairs, all bytes distinct), `q` quote byte, `e` escape byte (-1 = none): the
  skeleton drops each escape byte with the byte after it and replaces each quoted token by one marker (256); a message with an
  odd number of quote bytes has no skeleton. `bal` (the brackets are properly nested, depth <= 64), `top` (one top-level group,
  nothing outside), `ngrp` ns (top-level groups in ns), `out` vs (code points outside every group in vs, 256 = a quoted token),
  `dmax`/`dmin` n (deepest nesting <= / >= n); all but `bal` are vacuous when the structure does not hold. `keys` sep lvl toks:
  every quoted token directly followed by sep at depth lvl (1 or 2), cut to 48 bytes, is in toks (needs a quote byte).
  `upunct` vs (non-alphanumeric bytes of the skeleton in vs), `ushape` toks (letter/digit-run shapes, cut to 12, in toks),
  `uword` toks (stand-alone letter words, cut to 48, in toks), `bigram` grams (adjacent symbol pairs, with 258 before and 259
  after, in grams); these four are vacuous when a quote is left open.
Caps: 64 ft atoms per profile, 256 values per set (1,024 grams). On TCP an ft atom needs a lenfield frame. Cost: 4 visits a byte
per ft atom (the Go helper reads the bracket structure in one pass with a stack, which equals fable_dev's round-by-round
reduction because the bracket bytes are distinct; sets are binary-searched). Profiles without ft compile byte-identically to
menu rev 3.

## Keyed-implication atom `kif` (menu rev 5, KIF-1; opt-in)
(R) generic structure atom, Fable section 9 class G design convention; no protocol constants, no family names; the engine's rule
language, not supplied knowledge about any protocol. `compile.kif_holds` is a byte-exact port of `fable_dev/m_rel.py` `_kif` with
a byte key (`("kb", o, v)`; the transport and bit keys are not ported, the conservative miner never emits them). One kif atom is
the AND of all of Fable's kif atoms with one key (an implication distributes over AND); `kif_convert.to_kif` / `group` map them.
`{"a": "kif", "o": 0..63, "v": 0..255, "then": [1..16 consequents]}`: vacuous when len(d) <= o or d[o] != v; otherwise every
consequent holds. Consequents (`c`), every value and adjustment learnt per rule:
- `len` ns: len(d) is in ns (Fable lset). `b` o vs: byte o is in vs, vacuous when the message is too short.
- `lf` o w e adj: the field d[o : o+w] (w 1, 2, 4; e be/le, be when w = 1) equals len(d) - adj; false when unreadable (Fable lf, eq).
- `z` lo hi: bytes lo..hi-1 are all zero, bytes past the end ignored (0 <= lo < hi <= 64).
- `sum` o r adj: the sum of the r (2..4) bytes at o equals len(d) - adj; false when unreadable.
adj is in -8..64 (Fable's generic ADJ range). Caps: 16 consequents per atom, 16 values per `len`/`b` set (Fable's miner emits
singletons). On TCP a kif atom needs a lenfield frame (or a FRAME-1 payload clause, where every atom is allowed). Cost: 1 visit for the key plus, per consequent, 1 + (len 0, b 1, lf w,
z hi - lo, sum r). Profiles without kif compile byte-identically to menu rev 4 (the Go helper is emitted only when used).
Parity: `kif_parity.py` mines every kif atom Fable's conservative miner emits on the dev training folds and requires
`kif_holds` == fable_dev `core.holds` on all 799 rows, singly and grouped by key, plus seeded fuzz.

## Nested record atom `tlv` (menu rev 6, TLV-1; opt-in)
(R) generic structure atom, Fable section 9 class D design convention; no protocol constants, no family names; the engine's rule
language, not supplied knowledge about any protocol. SUPPLIED generic structure knowledge (port of fable_dev atoms), no protocol
constants or names. `compile.tlv_holds` is a byte-exact port of `fable_dev/m_tlv.py` (`parse`, `_nodes`, `tree`, `_seqs`, `_at`,
`_ok_tree` and the nine `_h_*` kinds) for the conservative menu of `fable_dev/plain.py`: fixed-width length codes only (the
top-bit escape code `v` is not in the menu) and starts as offsets (never keyed by the transport). Every grammar, address, tag,
length, byte and count is learnt per rule; `tlv_convert.to_tlv` maps a fable_dev tlv atom to it (and refuses the two left-out
forms).
- `gs`: 1..4 alias grammars `{"s": [1..3 increasing offsets 0..63], "tw": 0|1|2, "le": "1"|"2b"|"2l"|"4b"|"4l", "incl": 0|1,
  "pad": 1|2|4}`. A grammar reads d at the first of its starts at which the record sequence (tag of tw bytes, length field, value;
  incl = the length counts the whole record; each record padded to a multiple of pad from the sequence start) ends exactly at
  the end of d with >= 1 record. Below a record, its value is read again as a record sequence when it tiles, down to 8 levels.
- `path`: 0..8 steps; a hex string (tw bytes) selects every child with that tag, a final integer i (-256..255, negative from the
  end) child i of each sequence reached. An index may only end the path of X, L, B and T (T must end with one).
- Kinds (`k`): `tlv` (d tiles under some grammar), `g` c (under some grammar every record whose [parent tag or null at the top
  level, tag] key is in c, reached through such records, has a tiling value), `X` path (a record exists at path under some
  grammar); and, under EVERY grammar that tiles d (vacuous when none does): `L` path ns (value lengths in ns), `B` path j vs
  (value byte j in vs when the value is longer than j), `T` path tags (tags in tags), `K` path tags (every child of every
  sequence at path has its tag in tags), `N` path ns (record counts of the sequences at path in ns), `M` path n (counts >= n).
Caps: 64 tlv atoms and 4 distinct grammars per profile (fable-b0's SEL-DESIGN rules use at most 3), 256 values per set. On TCP a
tlv atom needs a lenfield frame or a FRAME-1 payload clause (Fable's atoms read the whole payload). The Go clause function that holds a tlv atom builds
each grammar's tree once per evaluation (a cache owned by the clause), into a pooled arena sized once to the most records the
datagram can hold; a start or value that does not tile is scanned without allocating. Cost per clause evaluation: per distinct
grammar (starts + 3) visits a byte (the header bytes of one tree are disjoint), plus per atom one node visit a byte per grammar
of its own. Profiles without tlv compile byte-identically to the compiler without it.
The 64-atom cap counts every tlv atom of the profile, copies included: a tlv atom that an adapter repeats in several clauses (for
example one per length interval) counts once per clause, because each clause evaluates it and the cap bounds that real cost
(CF ruling, 19 Dec). The cap is fixed before any result and applies to every arm alike; it is not raised after seeing counts.
Measured worst cases (budget.py, pinned Go): p1-worst-t 91 ms/op, p1-worst-u 226 ms/op and 32 MB/op, the largest per-message cost
of any atom so far (ft worst case 104 ms/op). Counted use of a tlv profile needs a new freeze, arms parity, an isolated-gate trace
and a UP-1 amendment for menu rev 6.

## Cost (CF condition 3; in every compile report as `cost`)
Worst case per evaluation, in byte visits, for a message of 65,536 bytes (the engine's default byte budget; longer datagrams are
refused before the hook, a stream parser never buffers more and returns `parsing.Budget` past it; a UDP validator returns
`parsing.Budget` over `Limits.MaxBytes`): 2 x 65,536 per decode atom (zlib/deflate: 65,536 + 2 x 65,536), 32 per fixed atom,
lookup bytes (x5 + 15 per NEAR entry); a `js` atom adds one more scan of the decoded document, x8 with `keys_hex` (each
top-level key is binary-searched in the sorted list). Each TCP unit is tested at most once per stream; a segment costs O(undecided units).
`budget.py` builds profiles at the caps on the pinned Go: about 7-8 ms per 65,536-byte datagram (8 clauses x 64 atoms + 16
decode atoms + 3 NEAR entries of 64 KiB), per 64-byte datagram against 4,096 NEAR entries, and per 65,536-segment TCP stream;
0.13 ms for a 10 MiB zlib bomb (stopped at the cap); 8.7 ms per 65,536-byte JSON datagram against 16 `js` atoms with every limit
set (63 keys of 64 bytes), each failing only at the last key; 7.7 ms for 16 `js` zlib atoms that each inflate ~61.5 KiB to
depth-63 JSON of 4,096-byte numbers; 0.1 ms for a `js` atom on the 10 MiB zlib bomb. Its js agreement test checks Go == the
reference on 2,826 edge cases (NaN, duplicate and escaped keys, depth 0..65, 4,096/4,097-byte numbers, 64/65 keys of 64 bytes,
every transform, broken encodings, the bomb). Its tv agreement test checks Go == the reference on 4,374 generated cases.
p1-worst-g (menu rev 5): 16 clauses x 64 kif atoms x 16 consequents (the caps) of 49..64-byte zero runs on a 65,536-byte
datagram, each clause failing only in its last atom: on the 19 Dec host about the same time as p1-worst-a and p1-worst-d
(validator + label, 21 ms each there; that host is about 2x slower than the one that measured the numbers above).
FRAME-1: a TCP payload unit is tested once, at the trusted end of the client direction, on at most PAYLOAD_MAX (16,384 <= 65,536)
bytes, so the bound above covers it; while the turn arrives its need is O(1) per segment. p1-worst-p (16 payload clauses x 4 ft
atoms on a 16,384-byte depth-60 text turn fed in 1,024-byte segments, then EndInput) takes about 8.4 ms per op.
Menu rev 6 adds p1-worst-t (16 clauses x 4 tlv atoms of 4 grammars x 3 starts on 65,535 zero bytes and 0xff: nothing tiles, every
start reads to the last byte) and p1-worst-u (the same caps on 65,536 zero bytes: 4 trees of up to 65,536 nodes per clause,
three atoms visit every node, the fourth fails); see the TLV-1 evidence for the measured times.

## Not expressible (a mapper drops these and counts them; the same for every arm and entrant)
BER-form lengths; end-anchored length relations; a `tv` start other than a fixed offset 0..63 (a length field's end is a fixed
offset once the field is fixed).

## Lookup (MEMORISE form)
`{"transport", "hex", "near"}`. UDP: matches a datagram equal to hex (near = 0), or within Levenshtein distance <= 2 of it
(near = 2, Day 4 NEAR). TCP: the entry is its FIRST 24 BYTES (the engine's dispatch lookahead; the compiler cuts longer entries),
and it matches a stream whose first len(entry) bytes equal it, or are within Levenshtein 2 of it for near = 2. A stream shorter
than the entry does not match. Reason: a longer TCP entry would be selected on 24 bytes and then wait for bytes the stream may
never send, which turns `!unknown` rows into `!incomplete` (2 such regressions on dev before the cut, 0 after).

## TCP framing and dispatch (compiler behaviour, reported in the compile report)
- Each TCP clause frames on its own: with a `lenfield`, as its widest lenfield's field + c bytes; without one, as the furthest
  byte its start atoms read (at least its `len_ge`), and then `end` atoms, `len_le`, `text` and `json` are refused for it. A
  lookup entry's frame is its (cut) length. Clauses of one label no longer share a frame.
- Stream dispatch sees at most 24 bytes. Hook 1 (always): on the generic unknown path (`candidate == Unknown`), the prefix check (the
  clause's start atoms that end within 24 bytes, and min(len_ge, 24)) selects the label, then the full clause is checked on the frame.
  Hook 2 (bounded, only when needed): if a first-byte value the clause admits is routed to another family by the tree's dispatch
  table, a check at the top of Select fires ONLY for those first-byte values and only when the prefix check holds. The report lists
  `dispatch: unknown-path` or `dispatch: bounded first bytes [...]`; lookup entries are reported as one `lookup` path. A TCP
  lookup check on the lookahead IS the full test (entries are at most 24 bytes).
- UDP: the label is added to the datagram's candidate list when a clause or lookup matches the whole datagram (unknown path and routed
  path alike). Other candidates stay.
- Catalog: if the label has no entry in the tree's content pack or serve catalog, a MINIMAL entry is added (label token and required
  fields only; no profile text, ports or description). The report says `catalog: present` or `catalog: minimal entry added`.
- Output is deterministic (the same profile and tree give byte-identical files), gofmt-clean, and builds offline on the pinned Go.

## TCP "payload" frame (FRAME-1; opt-in clause field; engine behaviour and rule-language scope change; dev only)
(R) generic structure atom, Fable §9 class D design convention; no protocol constants, no family names; the engine's rule
language, not supplied knowledge about any protocol. Design note (KH + CF read before code): FRAME_DESIGN.md (rev 0, 0c7f80b7).
- A TCP clause may carry `"frame": "payload"` (UDP refuses it). Such a clause is judged like a UDP clause on the WHOLE client
  direction: it holds iff 1 <= len(d) <= PAYLOAD_MAX (16,384) and every atom holds on d. Every atom is allowed (len_le, `end`
  atoms, decode atoms, ft, js, tv); a lenfield atom is then an exact length atom (field + c == len(d)), not a frame. Clauses
  without the field keep today's framing and bytes (canonical form, Go, hooks and report).
- What d is: everything the client direction carried until its end, not the first message. A dev row is one client turn staged
  as handshake, turn, client FIN, so the two agree there; a flow with two client requests, a pipelined second message or a
  client turn after server bytes is judged as the whole client direction (server bytes never enter it).
- When the engine decides: only at a TRUSTED end of the client direction (compile.END_REASONS: the session tracker's contiguous
  FIN, the library host's EndEOF, a replay stream case's "fin"), and only if the byte allowance cut nothing (this direction's
  BytesReceived <= cfg.MaxBytes; both counts are per direction). Retirement (RST, idle timeout, capture end, truncation, limits),
  an aborted or reset end, or any other end text decide nothing (the turn may be cut: a gap, a lost tail).
- Trust of the replay "fin" end (KH condition 4): a replay stream case that ends with "fin" is TRUSTED as the true end of the client
  direction. Any staging that feeds payload rules (dev rows, a gate holdout, a counted run) must therefore end a stream case with
  "fin" only at the true end of a complete client turn; a cut, truncated or partial turn must end with another value (or none),
  which decides nothing. Counted use needs this checked in the gate trace with the hooks present.
- Host EOF (KH condition 5): "Direction ended before identification" is the engine's sentence for the host's EndEOF cause only
  (the peer finished sending: FIN or a clean EOF); an invalid cause is mapped to the aborted cause, expiry and reset use other
  sentences. The engine cannot check the host's claim; a host that reports EndEOF on a cut stream breaks this assumption.
- LIMITATION (live use): a connection that stays open after a request/response is decided only when the client ends its
  direction with a FIN; an idle or reset connection gets no answer from a payload clause. Fixed and lenfield units of the same
  rule still decide as the bytes arrive. Option B (a turn signal from the host layers) is not built.
- Two labels: stream dispatch tries only the FIRST label (compile order = sorted labels) whose dispatch check holds, exactly as for
  other TCP clauses; a second label sharing that check is never tested on the flow. Deterministic, and stated.
- HOLD RULE (ENDPATH option E; design note endpath_b/E_NOTE.md 0a0189db, KH + CF accepted with conditions; definitions FROZEN
  here). A payload clause's dispatch check would otherwise admit and hold every unknown TCP stream until its end (45 reference go
  tests failed with one broad payload clause). So:
  - Fixed bytes: the byte positions that the clause's start-anchored `bytes` atoms and `eq` atoms (all w bytes of an eq, by its
    endianness) fix to one value, counting only atoms that lie wholly inside the first LOOKAHEAD (24) bytes. `in`, `mask`, `range`, `end` atoms and every other atom fix
    nothing. One function (`compile.fixed_bytes`) gives this set to both the refusal and the hold test.
  - Refusal (canonical): a payload clause with fewer than HOLD_K = 2 fixed bytes is refused, and so is one whose atoms fix one
    position to two values. Unsatisfiable length bounds (len_le < max(1, len_ge)) are refused too (a correctness fix, the same
    for every arm and entrant). A mapper drops a refused clause and counts it, the same for every entrant.
  - Hold test, on the bytes seen so far: every fixed byte inside the seen prefix equals its value and at least HOLD_K of them
    were seen -> the stream is held for the payload clause; a seen fixed byte differs -> not held, the stream goes down the base
    unknown path on arrival, unchanged; otherwise (fewer than 24 bytes seen) -> wait, as Select's Wait does, on the generic unknown
    path only (hook "pwait").
  - HOLD_K = 2 and LOOKAHEAD = 24 are fixed design constants chosen from the go-test mechanism (a stream must show 2 fixed bytes
    before it is held), not tuned on figures. A bits-of-constraint rule was considered and NOT adopted. Option E was chosen on
    mechanism, not on figures; every design figure has fewer TP than Fable native (selected-on, design, not a score).
  - Stated cost of the wait (CF ruling 19 Dec): a stream that matches the first fixed byte but mismatches a later one is
    inspected up to LOOKAHEAD bytes before it takes the base unknown path; the final answer is the base's, bytes_inspected differs
    (reference go test, fixed bytes at 0 and 23: one pair of recorded random stream cases, bytes_inspected 7 -> 24).
- FALLBACK (option A): a held payload stream that is not accepted goes to the engine's OWN unknown-path function
  (`profile1Unknown`, the same code as inspector's unknown branch) with the held bytes, at every non-accepted end: an untrusted end
  (RST, idle, capture end, truncation), an allowance cut (hook "pbudget"), a parser failure past PAYLOAD_MAX (hook "pfail"), a
  trusted end where no clause holds, and a waiting prefix at the end for which Select still says Unknown. Stated differences from
  the base: the final answer equals the base's final answer for the same stream but arrives later (at the end, not on arrival);
  metrics (bytes inspected, parser calls) differ; arrival-time events for a held stream are absent (a gate that reads events at
  arrival sees the difference); a held stream that never ends stays undecided. Metrics of held streams that end (differential
  without signatures, 742 held+ended cases, final and events equal): bytes_inspected up, parser_calls up or down, updates up;
  candidates_selected, bytes_received, events_emitted and signature_candidates equal. With an unknown-tcp signature set (1,050
  held+ended cases) signature_candidates only goes down: a held stream is evaluated once at the end over the same bounded buffer
  instead of after every update. candidates_selected is +1 only on held streams that have not ended (still selected).
- Segmentation: on the unknown path the wait makes the result independent of segment sizes (frame_check: 1-byte, 2-byte, 5+rest,
  6+rest, 23+rest, 24+rest and one-chunk flows give the same label). A prefix that the bounded first-byte dispatch (profile1Dispatch)
  left waiting does NOT wait for a payload hold test; it is checked at the trusted end only (hook E2). Stated limit.
- Two labels: stream dispatch tries only the FIRST label (compile order = sorted labels) whose dispatch check holds, exactly as for
  other TCP clauses; a second label sharing that check is never tested on the flow. Deterministic, and stated.
- Go: a payload unit's prefix check is the hold test (== 1); payload units are never accepted on arrival (their need is unknown up
  to PAYLOAD_MAX bytes); Inspector.End calls profile1End (hooks E1/E2, before the unknown-tcp signature block), which calls
  P1Stream.EndInput on a trusted end and the fallback otherwise. The hooks end, pfail, pbudget and pwait are inserted only when some
  profile has a payload clause; apply refuses a tree where an anchor or an end-reason text does not occur exactly once. A tree that
  kept the end hook from an earlier apply gets stub functions, so it still builds. Profiles without a payload clause compile to
  byte-identical trees (checked against cda98c2d and #530).
- Counted use: refused. check_setup --counted (synth auto) refuses a SYSTEM ledger that shows a payload frame and a compiler whose
  sha differs from the freeze record's profile1_compile_sha256. Counted use would need a new freeze, arms parity, an isolated-gate
  trace with the hooks, and a UP-1 §B5 amendment (menu rev 4 + payload frame) signed by Lee.
- Evidence: frame_check.py (engine + replay flows, segmentation and status flows, planted bugs incl. nohold / noretire / hold24;
  run by hand), difftest.py --payload, budget.py p1-worst-p.

## Seeded differential (`difftest.py`, dev-only)
Run it from its place in `profile1/` (it imports `compile.py` from its own folder and the adapter from the parent folder):
`python3 difftest.py --tree TREE --work NEW_DIR [--seed N]` compiles random profiles over every atom kind into one tree and
requires the Go answer to equal `compile.matches` on every generated case. Run before the freeze: seed 20261214 (120 profiles,
9,600 cases), seeds 1 and 2 (200 profiles, 16,000 cases each); all agree.
`--js` (menu rev 3) also draws `js` atoms (fit_js on a JSON template, then loosened or tightened) on JSON-heavy templates and their
structural variants (a key added or dropped, a value nested or retyped); without `--js` a seed gives the same profiles and cases
as before `js` existed (seed 777: 9,600 cases, unchanged). With `--js`, seeds 777, 1, 2 and 20261215 (200 profiles, 16,000
cases each) all agree, and 5 of 5 planted bugs in the Go helper are caught.
`--kif N` (menu rev 5) adds N kif profiles from their own random stream after the others (UDP, or TCP behind a 2-byte
lenfield; length fields and sums are sometimes written into the template so that they hold); without it a seed gives the same
profiles and cases as before kif existed. Seed 777 with `--kif 400`: 45,600 cases agree; 8 of 8 planted bugs in the kif helper
and its rendering are caught.
`--tlv N` (menu rev 6) adds N profiles of 1..4 tlv atoms drawn on records built under random grammars (deep trees past the
8-level limit in 3 of 10), UDP or TCP behind a 1-byte lenfield; without it the profiles and cases are unchanged.
