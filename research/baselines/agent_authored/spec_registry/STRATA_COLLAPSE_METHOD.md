# Per-stratum distinct designs on registry v3.1: collapse rule (pre-registered)

Independently agent-authored, not human-authored. Committed BEFORE any stratum count is computed.
Input: protocol_registry_v31.json (sha256 860a646e1ec0cfd6172948f8d55821ada0c3a4dc825611c3149b547c7380573a), flow-capable rows only,
plus transport evidence from the pinned v3/v3.1 source extracts. Request: PI relay 2026-11-28T21:06Z (for A6'.1 rev 2).

## 1. Transport stratum of a row (source evidence only)
- Wireshark: `transports` in v3_sources/ws_flow.json (tcp/udp/sctp from port and heuristic registrations).
- nDPI: flow_evidence tokens containing TCP -> tcp, UDP -> udp (V4_V6_UDP_WITH_PAYLOAD, TCP_WITH_PAYLOAD, ...).
- Suricata: flow_evidence IPPROTO_TCP / IPPROTO_UDP.
- Scapy: bind targets UDP -> udp, TCP -> tcp, SCTP -> sctp.
- Zeek: no per-transport evidence is extracted in v3, so zeek-only rows are stratum `unknown` (reported, never assigned).
A design may be in several strata (strata overlap); the union is also reported.

## 2. Family key (the collapse), applied to every flow row, across sources, before counting
1. n = lower-case name, split on `-`, `_`, `.`, space into tokens.
2. Version/suffix strip: remove a trailing glued or separate version token matching `^v?\d+(\.\d+)?$` or a glued `v\d+`
   suffix of the last token (gtpv2 -> gtp, gtp-v2 -> gtp, dnsv6 -> dns), and trailing tokens in {ng, lite, ext, prime, sub, over, ip, udp, tcp, sctp,
   data, ctrl, control, cp, up, base} when at least one token remains.
3. Prefix parent: a row P collapses into a flow row Q (same or other source, any stratum) when the token list of Q is a proper
   token-prefix of P after step 2, with len(norm(Q)) >= 3 and Q not in the carrier set. When several Q match, the longest wins.
   (gtp-prime -> gtp; nfs-tcp -> nfs; htp-body -> htp.)
4. Scapy sub-record classes are already merged by v3 name-prefix; Suricata sub-directories by the v3.1 parent rule; both are kept.
5. Distinct design = distinct family key. No manual merges, no alias table, no edits after the first run.

## 3. Reported
- Per stratum (udp, tcp, sctp, unknown, union): distinct entries before collapse (v3.1 definition), distinct designs after collapse.
- Each also with the carrier set excluded (http, http2, http3, tls, ssl, dtls, tcp, udp, sctp, ip, ipv6, rtp, rtcp, sip, websocket, xml, json, media, data).
- Top 30 largest collapsed families (member lists), and a sensitivity list (NOT used in headline): residual groups sharing the same
  first token with >=3 uncollapsed members, so the theorist can see how much a looser rule would cut.
- Everything is lexical name evidence; a collapsed family is not a proof that members share a wire design, and an uncollapsed pair
  is not proof they differ.
Builder: build_strata_v31.py (written with this rule; any change after the first run is an addendum with both runs reported).
