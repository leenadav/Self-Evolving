# Registry v2 audit under A6′ (falsifier)

Subject: `protocol_registry_v2.json`, sha256 `ab2a3c2cb9c4ae248058dad55667c71df3985599e54deaf9f612bb35edbe2a73` (commit c6d3bd8, Wireshark pin 2dead033). `extract_ws_v2.py` sha256 4cac0bfc… and the registry hash both match the values the author gave. I fetched the 1,721 dissector sources from the pinned commit through the gitlab archive; its tarball hash (f4244e01…) differs from the author's (4aa08d01…), so I did not check byte equality, only the commit id and the file count (1,721, equal). No traffic and no lab data were used. No contract check applied. All results below are ESTIMATED, not measured false-positive rates.

## 1. Is N_reg ≥ 2,000 met?
As a count of assessed entries, yes: 2,008. As a count of relations that a collision rate can be measured over, no. The denominator of q̂ = (c+0.5)/N_reg must count units that could collide, meaning protocols that can appear as both-direction flows and that carry a relation with a placement.

| Unit (all counts from the registry file) | Entries | Distinct dissector files |
|---|---|---|
| Assessed | 2,008 | 1,721 (200 files serve more than one entry; packet-http.c and packet-rx.c serve 12 each) |
| with a registered tcp/udp/sctp port (flow-capable) | 481 | 371 |
| flow-capable and strict (pairing code) | 99 | 61 |
| flow-capable and echo_resolved (a key field) | 12 | 11 |
| all strict | 220 | 159 |
| all echo_resolved | 27 | 10 of the 27 have a numeric-literal offset on at least one key; the rest use `offset` or another expression |

1,522 of the 2,008 assessed entries are dissector entries with no registered port and no IP transport: sub-dissectors, link-layer and file formats, ASN.1 modules. They cannot be a both-direction lab flow, so they add nothing to a collision rate. Using 2,008 as N_reg understates q̂ by a factor of about 5.4 against 371 and about 33 against 61. My reading: N_reg ≥ 2,000 is **not met** in the sense A6′ needs. The honest denominator is 371 flow-capable dissectors (the number with a relation placement is far smaller). This agrees with my earlier R-5 figure of 313 protocols with a both-direction sample. Which denominator to use is for the PI and Lee; I recommend the 371 figure, stated as such.

## 2. Sample (rule fixed before reading any content)
Rank by sha256("R5V2-FALS|"+id) within stratum; strict stratum 220 entries, no_match_code stratum 1,788. Drawn: 60 strict + 141 no_match_code = 201 (max(59, 10 % of 2,008)). The 141 and 60 are a stratified draw, so figures are per stratum, not pooled.

### Strict stratum (60)
- 54 of 60 are `echo_unresolved`: pairing code exists but no key field and no placement, so they give a rule no usable relation.
- 6 of 60 have a key (http2 stream id, sbus sequence, adwin seq_num, three entries on packet-rpc.c: ONC RPC xid at offset 0, 4 B). The ONC RPC xid is a real echo. HTTP/2 stream id is real but sits in a TCP frame header. I did not confirm the sbus or adwin sequences against a spec.
- 8 of 60 strict entries are port-inherited and are misattributed to a different protocol: radanhttp, hkp, msruleengine (packet-http.c), ciscosccp (skinny), ethernetip1/2 (enip), shilp (rpc), rtspalt (rtsp). Duplicates on the same file inflate the count and are not independent units.

### no_match_code stratum (141)
I read only the regex hits of a looser independent screen (conversation, request_in, wmem_tree/map, transaction names), not whole files. 45 of 141 files had any loose hit. Judged by hand from the hit lines and protocol names, the clear false negatives (the spec has a request/response id and the dissector has the field but does not pair on it) include dhcpv6 (xid), netbios-ns (transaction id), bt-tracker (transaction id), megaco (transaction), 9p (tag, hash table present), tcpcl (transfer id), spdy (stream id). That is at least 7 of 141 (about 5 %, a lower bound from a loose screen). Eight dcerpc sub-interfaces (dcerpcbutc, dcerpcrpriv and the like) are dependent: the pairing is in packet-dcerpc.c, so they are not independent units.
Also note the entry `echo` (RFC 862): `no_match_code`, yet its spec echoes the whole payload. `no_match_code` is absence in the dissector, as the author says; it is not evidence that no echo exists.

## 3. The recalled echoes
Only 38 of the 109 recalled echoes are confirmed in code (6 echo_resolved and 32 echo_unresolved). 46 are no_match_code and 25 have no dissector. For recalled echoes the extractor misses 46 of 84 that have a dissector (55 %). That is the measured false-negative rate against recall and it is far above my loose-screen 5 % for the unrestricted stratum, which fits: the recalled set is where echoes are.

## 4. What this means for A6′
1. Use 371 (flow-capable dissectors) as N_reg, not 2,008; state it. The relation-bearing count is much smaller, so q̂ from this registry will be in the band R-5 already measured (about 1e-3 to 1e-2), not near 1e-4.
2. Unresolved pairing is not a relation. Only the 27 echo_resolved entries (12 flow-capable) have a placement from source; the rest need a spec layer or measurement.
3. Collapse entries that share a dissector file before counting.
4. Source-derived entropy is `unknown_from_source` everywhere, so no entry carries credited bits.
5. Estimate wording: "ESTIMATED, structural term from registry audit, no contract check applied".

Not done: whole-file reading of the 141 no_match_code sample, byte comparison of the archive, a spec check of the sbus and adwin sequences. The D-045 negative-validity sample (at least 59 no_match_code dissectors per transport, checked at 4, 8 and 16 byte widths) is next.
