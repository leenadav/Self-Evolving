# Registry method v3.1 (pre-registered amendment to v3)

Independently agent-authored, not human-authored. Written and committed BEFORE any v3.1 extraction is run.
Instruction: PI relay 2026-11-28T21:00Z (add Suricata + tshark heuristic lists; Snort only with source evidence;
extract constants from Wireshark; add source-resolved relations; fix the <=4-port rule).
v3 (REGISTRY_METHOD_V3.md, 46e81ecd...) stays valid; v3 results are kept next to v3.1 results.

## 1. New sources (all pinned, public source only, no traffic)
- Wireshark commit 2dead033ea2e1f376a3ccff7d7d260544b99ff01, archive sha256 4aa08d01f9b0c6a2b1dc1d8837783edd8fc0fe8d47af52d091aa47d9dde39293
  (same pin as v2/v3): now used also for constants (section 3) and heuristic lists (section 2).
- Suricata (OISF/suricata) commit 2dd24e7818f996b797e3cd280d5ff7e5d9e2a8a3, `git archive --format=tar HEAD | sha256sum` =
  13595860a9cc2a80df8d57296d06d5cbf40af18c919d3056a513d913a1d6abc4. Files: rust/src/<dir>/*.rs, src/app-layer-*.c.
- nDPI, Scapy, Zeek: pins unchanged from v3 (8e207738..., 0257318c..., d57e0fed...).
- Snort: not included. Rule/signature text is not source evidence of a field relation; it would be added only with a pinned
  source tree and an extractor, neither of which was requested with a pin. Reported as "not added".
- "tshark heuristic lists": tshark has no list of its own; the lists are the heur_dissector_list registrations in the pinned
  Wireshark source (heur_dissector_add / heur_dissector_list). Extracted from the same archive.

## 2. Heuristic lists
Every `heur_dissector_add("<list>", ..., "<name>", ..., <PROTO>, ...)` with list in {udp, tcp, sctp, ip, http, ...} is
recorded as (list, dissector). Flow-capable evidence: list in {udp, tcp, sctp}. Counts as a flow-capable dissector as in v3
(registered via heuristic). Carrier lists (http, tls, ...) are recorded but not flow-capable.

## 3. Constants from Wireshark (source-searched files only: the 1,721 dissector files)
Per dissector file, report (a) memcmp/tvb_memeql against a literal (MEMEQL), (b) tvb_get_* compared with a literal or #define
resolved to a literal (CMP), (c) #define names matching MAGIC|SIGNATURE|COOKIE|PREAMBLE|SYNC|IDENT resolved to literals (DEFM),
each with offset when a literal offset is visible. A dissector "has a source constant" if any of (a)-(c) yields a constant of
>=2 bytes (flagged separately: >=7 bytes = A-expressible by the cgate rule). Constants are evidence, not extra echo claims.

## 4. Relations resolved from source (the weak count, 43 in v3)
A relation is resolved when a request field and a response field pair with offset and width visible. Added sources:
- Wireshark: MEMBER keys (KEY name family in a struct/ett pairing) and INLINE lookup keys with a literal offset (extract_v31 wsconst).
- Suricata: `let (i, name) = be_u16(i)` sequences (offset = sum of preceding fixed widths), do_parse `name: be_u16 >>`, and
  pair expressions (extract_v31 suricata).
- Zeek: binpac `record` / Spicy `unit` fields with key-named fields and cumulative offsets (zeekrec).
- Scapy: hashret/answers bodies resolved to field, width, offset (scapy2).
KEY name family is the v2 definition unchanged. "Placed" = offset known; "resolved" = field + width known; otherwise unresolved.
No relation is accepted from a name alone.

## 5. Port-inheritance fix (replaces the v3 <=4-port cap)
v3 dropped a dissector registered on >4 (transport, port) pairs, which also dropped legitimate aliases (domain -> dns).
v3.1 rule, fixed here before running:
1. Carriers stay excluded (v3 CARRIER set unchanged).
2. A dissector D donates to IANA service S when (normalized S name or description contains normalized D) OR (S, D) is in the
   alias table below. A match by name/alias is accepted with no port cap (the name is the guard).
3. Without a name/alias match, the v3 rule applies unchanged (<=4 ports, single candidate or containment tie-break).
4. Alias table: domain:dns, bootps:dhcp, bootpc:dhcp, snmp-trap:snmp, kerberos-sec:kerberos, ms-sql-s:mssql, ms-sql-m:mssql,
   microsoft-ds:smb, netbios-ns:nbns, netbios-dgm:nbdgm, netbios-ssn:nbss, ldaps:ldap, sunrpc:rpc, radius-acct:radius,
   ipsec-nat-t:isakmp, mdns:mdns, ssdp:ssdp, nfs:nfs.
5. Regression expectations: hkp and radanhttp stay excluded (no name match, carrier ports).

## 6. Counts reported
Distinct flow-capable protocols (v3 definition, now with Suricata app-layers and Wireshark heuristics); with a resolved relation;
with a placed relation; with a source constant (>=2 B, >=7 B); non-port-inherited (own evidence); each against v3 numbers and
the 2,000 bar. Entries are not counted (D-046). Extractor: extract_v31.py sha256 9f075d7429428250d545778154897c1f7621e7d6fbba233d7a945e41962d1e15.
Any extractor change after the first run is an addendum with both runs reported.

## Addendum A (written after the first extractor run, before any count was computed)
First `wsconst` run crashed (`int('00000001', 0)` on a leading-zero #define) and wrote no output; the other three modes ran
and wrote output. Fix: `_int()` falls back to base 10. extract_v31.py sha256 after the fix:
9f55d3133e89adc171692609a6bbce6faa5965669ada81d53f949c749c158f14 (first version: 9f075d74...). All four outputs
come from this fixed file (re-run). Reading the output schemas (not counts) showed that constants must be split, so
the "source constant" count is reported twice, declared here:
- STRICT: Wireshark kinds `bytes`/`word` with >=2 bytes (memeql / tvb_get compare); Suricata `tag` with >=2 bytes and
  `const_bytes` except PARSER_NAME, PARSER_ALIAS, LABEL_PREFIX (they are the protocol's own name, not wire bytes).
- LOOSE: STRICT plus Wireshark `define` kinds (flag/magic-named defines, many are flag values) and Suricata `magic` kinds
  (status-code names). Reported for transparency, not used as the headline.
Relations: Wireshark `extra_keys` (member-assigned keys) count as relation; placed only when `offset_literal`.
Suricata `keys` count as relation and are placed when offset is not null. Zeek records: relation if any key-named field,
placed when offset not null. Scapy2: a class relation is resolved when width and both offsets are not null.
Heuristic list: a Wireshark dissector with a heuristic table in {udp, tcp, sctp} is flow-capable (union with v3 flow).
Port-inheritance counts are reported on the IANA-entry layer only; they do not enter the distinct-protocol counts.
