# Registry method v3.2 (pre-registered amendment to v3.1; PI ruling D-051)

Independently agent-authored, not human-authored. Committed BEFORE any v3.2 extraction or count. Source evidence only (the pinned
Wireshark source, commit 2dead033ea2e1f376a3ccff7d7d260544b99ff01, archive sha256 4aa08d01...; other pins unchanged from v3.1).
The author has not seen captures. Trigger: falsifier note research/falsification/N_DEC_IN_N_FLOW_CHECK.md (R-5 decided designs absent
from the v3.1 lists: dtls, afs, bacapp, gluster, ...). The note's counts are not inputs to this method; no name is added by hand.
v3.1 (REGISTRY_METHOD_V3_1.md, STRATA_COLLAPSE_METHOD.md) stays valid and its outputs are kept next to the v3.2 outputs.

## 1. Four changes
**C1 Carriers are designs.** The carrier set (http, tls, ssl, dtls, tcp, udp, sctp, ip, rtp, rtcp, sip, websocket, xml, json, media, data, ...) was excluded
from the v3.1 strata lists by my own choice. v3.2 lists keep them: a carrier that is a wire protocol with its own message format (dtls, tls, sip, rtp,
http, websocket) is a design. Only non-protocol containers {xml, json, media, data, tcp, udp, sctp, ip, ipv6} stay excluded, as "non-designs". Both counts are
reported (with and without the old carrier set).

**C2 Flow evidence beyond direct port registration (Wireshark).** A dissector is flow-capable if, in addition to the v3.1 rules, its file contains
`dissector_add_for_decode_as*("udp.port"|"tcp.port"|"sctp.port"|"dccp.port", ...)` or `dissector_add_uint*_with_preference`/`_range*` on those tables
(already counted) or a `decode_as_t` entry whose table is `<name>.port`, or it registers with a heuristic table (v3.1). Class label `decode_as`. The
transport of that evidence gives the stratum (udp.port -> udp, tcp.port -> tcp, sctp.port -> sctp, dtls.port -> udp).

**C3 Sub-dissectors that ride a parent (collapse into the parent, never a new design).** Parent edges from source, all four mechanical:
1. Table ownership: file F registers a table `T` (`register_dissector_table*("T", ...)`); a file G registering into `T` (`dissector_add_*("T", ...)`) is a child of F.
   Tables owned by transport/link carriers (`udp.port`, `tcp.port`, `sctp.port`, `dccp.port`, `ip.proto`, `ethertype`, `eth.type`, `ppp.protocol`, `tls.port`, `dtls.port`, `media_type`? no: `media_type` is a parent table owned by http, kept as table ownership) are not parent edges; they are flow evidence.
2. Direct reference: file F contains `find_dissector("X")` or `find_dissector_add_dependency("X", proto_P)`, X a dissector registered in another file G; X is a sub-dissector of the file that is its ONLY referrer (exactly one referring file), when X has no direct port or heuristic registration of its own.
3. DCE/RPC: a file calling `dcerpc_init_uuid(` / `dcerpc_init_uuid_with_` is a child of `dcerpc`.
4. A child whose parent chain (<= 4 edges) reaches a flow-capable row is a sub-dissector: it is flow-capable by ride (class `rides`), takes the strata of its root, and its family key is the root's family key.
Roots with no flow-capable ancestor keep their own status (non-flow). No edge is added by name.

**C4 Multi-name families.** Stem of a row name = its first token (split on `-`, `_`, `.`, space; glued trailing version removed as in v3.1). Rows whose stems are equal form one family. A
stem S1 also absorbs a stem S2 when norm(S2) startswith norm(S1), len(norm(S1)) >= 3, S1 != S2, and S1 is not a carrier stem (tcp, udp, sctp, ip, http, tls, ssl are
excluded as absorbers). Applied after v3.1 version/suffix stripping and the v3.1 token-prefix parent rule, across all sources and all rows (flow or not), then only
families with at least one flow-capable member are counted; the family's strata are the union of its members'. Gluster, cip and dect-style families follow from the stem
rule, not from a list. A TIGHT variant (equal stems only, no glued absorption) is reported next to the headline so the theorist can see the cost of the glued rule.

## 2. Reported
Per stratum (udp, tcp, sctp, unknown, union): designs after v3.1 collapse, after v3.2 (headline), TIGHT variant; each with and without the old carrier set.
Counts of each mechanism (decode_as-added flow rows, rides rows by mechanism 1/2/3, rows absorbed by C4, designs removed by C4 beyond v3.1) and the 30 largest
families. Lists: `strata_v32_designs.json` (family key -> member names, per stratum) with a hash, plus a `name_index.json` (every row name, normalized -> family key)
so a name from a capture can be resolved without guessing. Lexical and source evidence only; no capture was used and a miss is a registry gap, not proof.
Scripts: extract_v32.py (source scan), build_registry_v32.py (rows and strata). Any change after the first run is an addendum with both runs reported.

## Addendum A (after the first run; the first run's outputs are kept in v32_run1/)
The first run of build_registry_v32.py showed bacapp resolving to http, because (i) the parent chain was followed to its topmost ancestor
(bacapp -> bacnet -> bvlc -> websocket -> http) instead of stopping at the first flow-capable ancestor, and (ii) rows that are already directly
flow-capable (bvlc registers udp.port) were also collapsed into a parent. Both contradict the intent of C3 (a sub-dissector rides the
parent it is called from). Corrected, declared before the second run:
- C3.4: the root is the NEAREST flow-capable ancestor (<= 4 edges), not the topmost.
- C3.5: a row that is directly flow-capable (port, decode_as or heuristic registration) is never collapsed by C3; it keeps its own family
  (C4 still applies). Only rows whose flow status comes from ride are collapsed into their root.
First-run counts (full|excluding_nondesigns): udp 457, tcp 448, sctp 39, union 746; first-run files sha256 are recorded by the committed v32_run1/.
Everything else in the method is unchanged. build_registry_v32.py after the fix is the one reported; it replaces the first-run builder in the repo (the
first-run code is the commit that precedes this addendum).
