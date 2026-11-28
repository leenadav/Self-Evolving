# Spec registry, method v3: flow-capable protocols from nDPI, Zeek, Scapy and Wireshark (registered BEFORE any nDPI, Zeek or Scapy file is analysed)

Independently agent-authored (not human-authored). Extends `REGISTRY_METHOD_V2.md` (sha256 ffd716b3bc1e8171f1b2f75242c95aa96d5693aa20d151b183249c42aea99896). Request (PI, D-045 and D-046, via the coordinator): widen the registry with nDPI, Zeek, Scapy and standards lists; count in **distinct flow-capable dissectors and protocols**, not entries (a falsifier audit found only 371 of v2's entries flow-capable); resolve key fields and placement from source wherever possible; fix port inheritance (for example `hkp` and `radanhttp` were taken from the HTTP dissector); pin every source by hash. I have not read the falsifier's audit, only its headline number as relayed.

## Pins (fixed now; shallow clones through the session's read-only git proxy; the tar hash is `git archive --format=tar HEAD | sha256sum`)
| Source | Commit | Tar sha256 |
|---|---|---|
| Wireshark dissectors (v2 pin, unchanged) | 2dead033ea2e1f376a3ccff7d7d260544b99ff01 | repository archive of `epan/dissectors` sha256 4aa08d01f9b0c6a2b1dc1d8837783edd8fc0fe8d47af52d091aa47d9dde39293 |
| nDPI | 8e2077388b6817876ddd2f2899c4c4da56ff317d | b2ca26d3de0dafa5dd24eca7c8b990540dc268ab036f73d5ec9f454005e66b92 |
| Scapy | 0257318c5dd48b929d2311282be02ac5d43e72a2 | 24786ad04e1ed819d09049a868373bc607ff10a97a3ac1f544335c9123789946 |
| Zeek | d57e0fed9d4543749da41ac668a11fb8c34ac4f5 | 70cafaa99761a710b506e8ed94f5f6b6788ac515e2d93be87c9d1f45f52fed58 |
IANA service registry: unchanged (v1). "Standards lists" beyond IANA are added only if the counts below fall short; any added list is pinned the same way and reported.

## Extractors (fixed now; their regexes and AST rules are the definitions)
- `extract_flow.py` (sha256 ae801f8bb78aa7e9a8851131158e3817176282b030eaec18c4c2f49944d8ecd0): a Wireshark dissector is **flow-capable** iff its source registers on `tcp.port`, `udp.port` or `sctp.port` (any registration, literal or not) or calls `heur_dissector_add` on `tcp`, `udp` or `sctp`; the lines are the evidence.
- `extract_v3.py` (sha256 b086ac37031b154b1e9e70c703d3cc13608bd7869f9e07119b6275722d0211c2), reads source text and never executes it:
  - **nDPI** `src/lib/protocols/*.c`: one entry per file. Flow-capable iff the file names a TCP, UDP or SCTP selection bitmask or touches `packet->tcp` or `packet->udp`. Constants: payload comparisons (`memcmp`, `strncmp`, `strncasecmp` on `packet->payload`, single-byte and 16/32/64-bit word equalities) with offset, bytes and line. nDPI does not encode echo relations; `echo` is `not_extracted`.
  - **Scapy** `scapy/layers/**/*.py`: one entry per class that has `fields_desc`, `answers` or `hashret`, or is the target of a `bind_layers`/`bind_bottom_up`/`bind_top_down` call. Flow-capable iff the class is bound to `UDP`, `TCP` or `SCTP` in its module. Relations: every `self.X == other.Y` comparison in `answers()` (self is the response, other the request) with the width and offset of the field resolved from `fields_desc` while the preceding fields are fixed-width; the field names read in `hashret()`. Constants: non-zero defaults of fixed fields.
  - **Zeek** analyzer directories under `src/analyzer/protocol`, `src/packet_analysis/protocol` (analyzers and their scripts) and `scripts/base/protocols`: one entry per directory. Flow-capable: all `src/analyzer/protocol` and `scripts/base/protocols` entries except ICMP-family names; constants: `&check(...)` expressions in binpac files and rows of `consts.zeek` tables; pairing words in scripts (`pending`, `trans_id`, `seq`, ...). Relations are not resolved for Zeek beyond the pairing words.

## Port inheritance fix (changes v2's rule, recorded as a correction)
An IANA-only entry inherits a Wireshark dissector's assessment through a registered port only if the dissector is **dedicated**: it registers at most 4 distinct (transport, port) pairs and is not a carrier. Carriers, which never donate a status: http, http2, http3, tls, ssl, dtls, tcp, udp, sctp, ip, ipv6, rtp, rtcp, sip, websocket, xml, json, media, data. A port with several dedicated dissectors is inherited only if the IANA name or description contains the dissector's normalized name; otherwise the entry stays `not_assessed` and the collision is listed. The v2 result is kept next to the corrected one.

## What is counted (N_flow), reported separately and never added across rows
(a) distinct flow-capable **dissectors** per source (a Wireshark file, an nDPI file, a Zeek analyzer, a Scapy class); (b) distinct flow-capable **protocols**: dissectors merged when their normalized names are equal across sources (no semantic aliasing); (c) the part of (b) with a **resolved relation** (key field with width and placement from source); (d) the part of (b) with source-searched **constants**. Port-inherited entries are shown separately and not counted in (a) to (d). Scapy's sub-record classes (answers, queries) are counted in (a) but merged into their parent protocol only when the name prefix matches; otherwise they stay separate and are labelled.

## Limits
nDPI regexes miss constants built through helper macros; Scapy resolution stops at the first variable-width field; flow evidence is registration evidence, not proof the dissector sees full flows. No traffic, no lab data, no learner or falsifier material was used. Disclosure: I chose the count definitions after seeing the PI's note, before running anything.
