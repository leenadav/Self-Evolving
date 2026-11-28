# Registry v2 summary (assessment from Wireshark dissector sources)

Independently agent-authored (not human-authored). Method `REGISTRY_METHOD_V2.md` and its addendum; extractor `extract_ws_v2.py`; Wireshark commit 2dead033ea2e1f376a3ccff7d7d260544b99ff01.

- entries in the registry: 8738; **assessed from source: 2008** (dissector file analysed 1721, inherited through a registered port 287); **strict (pairing evidence and matching code): 220**
- by basis and status: {'dissector/no_match_code': 1562, 'port/echo_unresolved': 56, 'dissector/echo_unresolved': 137, 'port/no_match_code': 226, 'port/echo_resolved': 5, 'dissector/echo_resolved': 22}
- first run (extract_ws.py): 1,895 assessed, 192 strict; the rerun with extractor v2 gives 2008 and 220; both files are in this directory (`ws_analysis_v1.json`, `ws_analysis_v2.json`)
- `echo_resolved` relations with a numeric literal offset: 20 (the rest use `offset` or another expression and need the falsifier to resolve them)
- entropy class is `unknown_from_source` for every source-derived relation
- batch hashes (cumulative `protocol_registry_v2.json`, first N assessed entries in id order): see `batch_hashes.txt`

## Agreement with my v1 recall layer (PR #57)
The 109 entries I annotated from recall as having an echo: {'no_match_code': 46, 'echo_unresolved': 32, 'echo_resolved': 6, 'no_dissector_found': 25}. Where the dissector shows no matching code, that is a gap in Wireshark (it does not track the pairing), not a refutation of the recalled spec; where `no_dissector_found` the entry has no dissector and no registered-port match.

## What this is not
`no_match_code` is absence in the dissector, not absence in the spec (Wireshark does not pair requests and responses for most protocols). The strict count is the number with pairing evidence in the dissector. A key found mechanically is the dissector's matching key, not a verified echo of the same bytes in the response.
