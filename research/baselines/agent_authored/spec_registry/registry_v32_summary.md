# Registry v3.2 results (independently agent-authored, not human-authored)
Method: REGISTRY_METHOD_V3_2.md + addendum A (committed before the second run; first run kept in v32_run1/). Source: pinned Wireshark source, no captures.

Designs after collapse, non-designs (xml json media data tcp udp sctp ip ipv6) excluded (headline = `full`):
| Stratum | v3.1 published | v3.2 headline (full) | v3.2 tight (no glued stem absorption) | v3.2 headline, old carrier set also excluded |
|---|---|---|---|---|
| UDP | 520 | 471 | 514 | 465 |
| TCP | 485 | 458 | 490 | 451 |
| SCTP | 36 | 40 | 40 | 36 |
| unknown | 18 | 14 | 16 | 14 |
| union | 853 | 767 | 847 | 758 |

- The count goes DOWN with the collapse: C4 (glued stem absorption) removes about 80 designs (tight 847 vs full 767); carriers back in adds about 13.
  C2/C3 add names to membership more than designs: 93 dcerpc children, 163 table-owner children, 68 sole-referrer children ride a flow-capable parent (rows flow 1,111 -> 1,435); 74 directly flow-capable rows are not collapsed.
- Resolution of names the falsifier listed: dtls (own design, already flow), afs -> rx, bacapp -> bacnet, cip/cipsafety -> cip/enip, blip -> websocket, corosync_totemsrp -> corosync.
  NOT resolved by the registered rules: glusterfs/glusterd (ONC-RPC programs, no port, table or sole-referrer edge found), dect, daap, bpv7/bundle, ams. They stay non-flow rows (index value null). A later method (v3.3) would need an ONC-RPC program edge (rpc_init_prog -> rpc) etc.; not added after seeing the result.
- Over-collapse risk of the glued rule (flagged, not corrected): stems such as ieee, sap, file, server, mka absorb distinct designs; see absorb_examples in strata_v32_counts.json. The tight variant is the lower-risk bound.
- Files: strata_v32_designs.json (family -> members per stratum), name_index_v32.json (normalized row name -> family key, null = non-flow), strata_v32_counts.json, v32_sources/ws_v32.json.
