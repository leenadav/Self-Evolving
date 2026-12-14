# profile/1: the one declarative rule format every entrant and arm emits (draft 3, SYNTH-B, 14 Dec 2026)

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
- Meaning: the flow is the label iff ANY clause holds (all its atoms true) OR any lookup entry matches. At most 8 clauses, 64 atoms
  per clause, 4096 lookup entries.
- Evaluated on the client's first payload: a UDP datagram, or the start of a TCP stream. On TCP every clause and every lookup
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
| `lenfield` | o, w, e, c (0..65535) | field at start offset o == len(d) - c |
| `text` | t ("id" \| "xor" \| "autokey"), k (0..255) | decode(d) is non-empty and every byte is 0x20-0x7e, \t, \n or \r |
| `json` | t, k | decode(d) is exactly one JSON document (RFC 8259 plus NaN, Infinity, -Infinity; nesting <= 64) |

"field" at `at`="start" is d[o : o+w]; at "end" it is d[len-o-w : len-o]. Decode: id = identity; xor = each byte XOR k; autokey =
plain[i] = d[i] XOR prev, where prev starts at k and is then the previous ciphertext byte. `text`/`json` are SUPPLIED knowledge: an
entrant that uses them says so in its own report.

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
