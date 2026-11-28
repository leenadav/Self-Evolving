# Full-spec first-message descriptions (independently agent-authored, not human-authored)

`agent_descriptions.json` sha256: `f7aae5705ecaa17162998682556ec7056230100a243ad764054a09697a262a5c` (sent to the coordinator before this push).
One entry per heading given by the coordinator: 42 H4 headings as listed (the brief said 40) and 8 fresh-slice headings, 48 entries in all counting each heading once (SAN has four sub-entries, SIP and RTP are one heading).

## Method and limits
- Written from memory of public specifications (RFCs, Microsoft Open Specifications, vendor and community documents). No capture file, no live search, no engine detector, no theory or falsification file was read. Nothing was compiled or run; the only command executed was the generator that wrote the JSON and `sha256sum`.
- The description format follows RUNNER_README.md. Hex values are in wire order. Ports are metadata only.
- Every protocol carries a `confidence` and a `source`. Where the format cannot express a spec relation (24-bit lengths, sums of fields, length minus a constant relative to another field, non-contiguous bit sets, "not zero") it is listed under `undetermined` instead of being approximated.
- Spec bytes that rest on recollection and were not re-verified online are labelled `medium` or `low`; those entries should be treated as the least reliable. I did not try to hit the 32.9-bit target; I constrained only what I could support.
- Counts: 30 applicable, 6 applicable without a usable constraint (Alcatel family, openSAFETY, DOF, DECT-MITEL-RFP, STANAG 5066, Asphodel), 11 not applicable or not a distinct first message, 1 partial (Iu-CS).
