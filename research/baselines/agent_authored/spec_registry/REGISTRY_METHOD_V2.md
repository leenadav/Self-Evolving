# Spec registry, method v2: assessment from primary sources (registered BEFORE any dissector source is downloaded or analysed)

Independently agent-authored (not human-authored). Extends `REGISTRY_METHOD.md` (sha256 7b76a99a1fb19795eb13365ae80d85ff732c55b3d3d2462658c6cde020e1cb49); the v1 recall annotations (PR #57) stay as a separate layer. Request from the PI: A6' needs at least 2,000 assessed entries, assessed from primary sources, not recall, in batches of about 300, each pushed with its hash, with the source file and line per annotation.

## Primary source and pin
The Wireshark dissector sources `epan/dissectors/packet-<name>.c` at one pinned master commit (the commit id is recorded in the output; every file is fetched at that id, raw, from gitlab.com/wireshark/wireshark). RFC text is used only where a note below says so. No traffic, no lab data, no rules.

## Mechanical extraction (`extract_ws.py`, sha256 29ef00d1a2e9cbfb9663e5d1d4f66ee5319f8ffeac17470b3c0e57a05f6d50d2, fixed now; its regexes are the definitions)
For each file: pairing evidence (identifiers or field labels such as request_in, response_frame, "Request in", "Response in", "Reply in"), matching code (`wmem_tree_insert32/lookup32`, `wmem_map_*`, `g_hash_table_*`, `*_trans*()`, `transaction*()` calls), key candidates (an assignment `var = tvb_get_*(tvb, off)` whose variable name is in the key-name family: xid, txid, transaction id, tid, seq, msg id, request id, call id, invoke id, session id, cookie, token, nonce, mid, identifier, id, stream id, ref, and that is used in or within 40 lines of a matching-code line), and registered ports (`dissector_add_uint*("udp.port"|"tcp.port"|"sctp.port", N)`, with same-file `#define` resolution).
Statuses (assessment of the **dissector**, which is evidence about the spec, not proof of it):
- `echo_resolved`: pairing evidence and matching code and at least one key candidate. Recorded per key: variable name, width from the accessor, offset expression, whether the offset is a numeric literal, source line. This says "the dissector matches responses to requests on this field", it does not say the field is echoed byte for byte at that offset in the response; a falsifier check against the spec or loopback is still needed.
- `echo_unresolved`: pairing evidence and matching code, no key candidate found mechanically (the key is a header name, a derived value or an expression the patterns do not catch).
- `no_match_code`: no pairing evidence or no matching code. Absence in a dissector does not prove absence in the spec; Wireshark does not track req/resp for every protocol.
Entropy class is **not** derivable from source: every relation carries `entropy: unknown_from_source`. Counter or random is left to the spec layer or to the falsifier's measurement.

## What counts as assessed (N_reg)
Reported three ways, so the falsifier can pick: (a) **source-assessed**: an entry with a dissector file analysed (the 1,721 Wireshark entries, including the 220 shared with IANA); (b) **port-assessed**: an IANA-only entry whose port and transport match a dissector's registered port, inheriting that dissector's status with the registration line as evidence; (c) **strict**: `echo_resolved` or `echo_unresolved` only. The v1 recall layer is kept and never counted in (a) to (c). Entries with several dissectors on one port take all of them, listed.

## Batches
Entries are ordered by normalized name; batches of about 300 are committed in order, each with the sha256 of the cumulative registry file; counts per status per batch are reported. Spot results are not used to change patterns: if a pattern is wrong, the fix is a new extractor version with its hash, and the corrected rerun is reported next to the original.

## Limits (stated now)
Mechanical key detection has false positives (a variable named `id` that is not a request id) and false negatives (keys read through helper functions or `proto_tree_add_item_ret_*`). The falsifier audits the assessed set in full. Disclosure: the extractor was written knowing from earlier work which families have echoes; I did not run it before writing this document.
