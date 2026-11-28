# Spec-side protocol registry with request/response echo annotations: method (registered BEFORE any registry file is built)

Independently agent-authored (not human-authored). Request (PI via coordinator): at least 2,000 public dissector or standard entries, each with any request-to-response echo, its placement, width and gating constants, for the falsifier's A6' audit (sample of at least max(59, 10 %)). Specs and public registries only: no traffic, no lab data, no rules, no learner or engineer material.

## Sources (fixed now)
- **S1** IANA Service Name and Transport Protocol Port Number Registry (`service-names-port-numbers.csv`, fetched 2026-11-28; the file's sha256 is recorded in the registry). Entries whose name is empty, or whose description is Reserved or Unassigned, are dropped; rows are merged by service name into one entry with its ports and transports.
- **S2** Wireshark dissector list: the file names `packet-<name>.c` under `epan/dissectors` on the project's master branch (GitLab repository tree listing, fetched 2026-11-28; the listing's sha256 is recorded). The `<name>` is the entry; ASN.1 helper dissectors are kept and marked `kind: dissector`.
- **S3** Entries I add from RFCs or vendor specs that S1 and S2 name differently, marked `source: S3`, with the spec reference I recall.
Entries from S1 and S2 are merged when the normalized name (lowercase, non-alphanumerics removed) matches or a curated alias in the annotation table says so; an unmatched pair stays two entries.

## Annotation (the part that needs judgment)
Each entry has `status` in exactly these values:
- `echo`: the spec has a request-to-response relation in which a field of the response equals a field of the request. Recorded per relation: request placement and response placement (fixed offsets in the UDP payload or TCP stream, or a header/element name), width in bytes, entropy class (`random`: the spec asks for a random or unpredictable value; `counter`: counter or small value; `derived`: public deterministic function of the request field; `keyed`: needs a secret), gating constants on both sides (the bytes that identify the protocol), the pair kind (request then response, or another turn pair), and confidence (high, medium or low).
- `none`: I know the spec and it has no such relation, with a reason class: `one_way`, `stream_no_id`, `text_no_id`, `keyed_only`, `no_pairing`, `not_a_message_protocol`.
- `not_assessed`: **the default.** I do not recall the spec well enough. No status is inferred from the description text, the port number or the name. The registry reports the share of `not_assessed` entries openly; it is expected to be large.
Annotations come from my own recall of the specs, written into the table once and never adjusted after seeing any traffic or audit result; corrections after the falsifier's audit are logged as corrections, not silent edits.

## Outputs and checks
`protocol_registry.json` (entries with sources, ports, status and relations), its sha256, `registry_summary.md` (counts per source and status, entropy-class counts, the number of distinct echo placements and how many are shared by two or more entries: the collision list that A_d2 needs), the build script and the annotation table. Self-checks: entry count at least 2,000; every `echo` relation has placement, width, entropy class and confidence; every placement string parses; duplicated names are merged.
Not claimed: that any entry is complete, that `none` is proved (it records my recall, which the audit tests), or that a protocol appears on the wire in a sample corpus. Disclosure: I know from earlier work which families qualify as authority candidates; annotating them first is not independent of that.
