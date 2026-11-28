# Registry v3 summary

Independently agent-authored (not human-authored). Method `REGISTRY_METHOD_V3.md` (sha256 46e81ecdc2782945d9bc99ca0292a1d5d7d0a9bdfe44b7016e9fb95730242a14) plus the addendum below; counts in `registry_v3_counts.json`; data in `protocol_registry_v3.json`.

## Counts (flow-capable, never added across rows)

- wireshark: {'rows': 1721, 'flow_dissectors': 695, 'with_relation': 31, 'with_placed_relation': 7, 'with_constants': 0}
- ndpi: {'rows': 265, 'flow_dissectors': 262, 'with_relation': 0, 'with_placed_relation': 0, 'with_constants': 127}
- scapy: {'rows': 1951, 'flow_dissectors': 32, 'with_relation': 6, 'with_placed_relation': 2, 'with_constants': 17}
- zeek: {'rows': 122, 'flow_dissectors': 87, 'with_relation': 8, 'with_placed_relation': 0, 'with_constants': 23, 'flow_strict': 51}
- **distinct_flow_protocols: 888**
- **distinct_flow_protocols_with_relation: 43**
- **distinct_flow_protocols_with_placed_relation: 9**
- **distinct_flow_protocols_with_source_constants: 150**
- **distinct_flow_protocols_without_wireshark: 193**
- **distinct_all_source_entries: 3256**

Port inheritance: v2 gave 287 IANA-only entries a status through a port; v3 (dedicated dissectors only, carriers excluded) gives 229; skipped: {'too_many_ports': 43, 'carrier': 13, 'ambiguous_no_name_match': 4}.

## Flow-capable protocols with a relation from source (name, source, key, width, placement)

- adwin [wireshark]: seq_num w4 off `4` (packet-adwin.c:608); seq_num w4 off `4` (packet-adwin.c:803)
- aeron [wireshark]: session_id w4 off `offset + O_AERON_PAD_SES` (packet-aeron.c:2320); stream_id w4 off `offset + O_AERON_PAD_STR` (packet-aeron.c:2322)
- atalk [wireshark]: tid w2 off `offset +2` (packet-atalk.c:927)
- BOOTP [scapy]: xid=xid w4 resp@4 req@4 (scapy/layers/dhcp.py:131)
- bt-utp [wireshark]: seq w2 off `offset` (packet-bt-utp.c:783); seq w2 off `offset` (packet-bt-utp.c:835)
- CLDAP [scapy]: messageID=messageID wNone resp@None req@None (scapy/layers/ldap.py:1165)
- coap [wireshark]: mid w2 off `offset` (packet-coap.c:1425)
- dji-uav [wireshark]: seq_no w2 off `offset + 4` (packet-dji-uav.c:101)
- dmp [wireshark]: msg_id w2 off `offset` (packet-dmp.c:2940)
- DNS [scapy]: id=id w2 resp@None req@None (scapy/layers/dns.py:1348)
- dns [zeek]: pairing words trans_id,pending,response,reply
- drbd [wireshark]: tid w4 off `0` (packet-drbd.c:1167)
- elasticsearch [wireshark]: request_id w8 off `offset` (packet-elasticsearch.c:459)
- ftp [zeek]: pairing words pending,seq
- gvcp [wireshark]: request_id w2 off `offset` (packet-gvcp.c:2579)
- http [zeek]: pairing words pending,request,response
- http2 [wireshark]: streamid w4 off `offset` (packet-http2.c:4594)
- ike [wireshark]: message_id w4 off `offset` (packet-ike.c:3712)
- ISAKMP [scapy]: init_cookie=init_cookie wNone resp@0 req@0 (scapy/layers/isakmp.py:317)
- lbmr [wireshark]: session_id w4 off `offset + O_LBMR_TIR_TCP_` (packet-lbmr.c:3932); session_id w4 off `offset + O_LBMR_TIR_LBTR` (packet-lbmr.c:3965)
- lbtrm [wireshark]: session_id w4 off `O_LBTRM_HDR_T_SESSION_ID` (packet-lbtrm.c:1156); sequence w4 off `L_LBTRM_HDR_T + O_LBTRM_` (packet-lbtrm.c:1228)
- LDAP [scapy]: messageID=messageID wNone resp@None req@None (scapy/layers/ldap.py:1128)
- ldap [zeek]: pairing words pending
- lisp-tcp [wireshark]: id w4 off `offset` (packet-lisp-tcp.c:479)
- NBNSHeader [scapy]: hashret OPCODE
- ndmp [wireshark]: seq w4 off `offset` (packet-ndmp.c:3165)
- netflow [wireshark]: id w2 off `offset` (packet-netflow.c:13477)
- pana [wireshark]: seq_num w4 off `12` (packet-pana.c:493)
- pdcp-nr [wireshark]: seqnum w2 off `offset` (packet-pdcp-nr.c:2293)
- p_mul [wireshark]: message_id w4 off `offset` (packet-p_mul.c:948); message_id w4 off `offset` (packet-p_mul.c:1082)
- ptpip [wireshark]: transactionID w4 off `*offset` (packet-ptpip.c:969)
- quic [zeek]: pairing words pending
- redis [zeek]: pairing words pending,reply
- rpc [wireshark]: xid w4 off `offset` (packet-rpc.c:1823); xid w4 off `0` (packet-rpc.c:1924)
- rtitcp [wireshark]: seq_num w8 off `offset` (packet-rtitcp.c:517)
- sbus [wireshark]: sequence w2 off `6` (packet-sbus.c:949)
- scylla [wireshark]: msg_id w8 off `offset + SCYLLA_RESPONSE` (packet-scylla.c:567); msg_id w8 off `offset + SCYLLA_HEADER_M` (packet-scylla.c:572)
- sip [zeek]: pairing words pending,request,response
- smb [zeek]: pairing words pending,response,reply
- spdy [wireshark]: stream_id w4 off `offset` (packet-spdy.c:1421)
- udpcp [wireshark]: message_id w2 off `offset` (packet-udpcp.c:292)
- udx [wireshark]: seq w4 off `12` (packet-udx.c:1198)
- usbip [wireshark]: seqnum w4 off `offset` (packet-usbip.c:402); seqnum w4 off `offset` (packet-usbip.c:524)
- wtp [wireshark]: TID w2 off `offCur + 1` (packet-wtp.c:397); TID w2 off `offCur + 1` (packet-wtp.c:407)
- xgt [wireshark]: invoke_id w2 off `16` (packet-xgt.c:755); invoke_id w2 off `offset` (packet-xgt.c:302)

## Addendum (extractor changes after the first run on the new sources; first-run Zeek output kept)
`extract_v3.py` was changed once after its first run: Zeek flow evidence was added (`flow_strict`: binpac or Spicy references to TCP or UDP, `.evt` files read) after the registered loose rule marked non-protocol analyzers (asn1, brotli, conn-size, mime) as flow-capable. The registered loose count (87) and the strict count (51) are both reported; the primary is the registered rule. Final extractor sha256 3ec2950fa1de69bfe815534ea4ec7b46fc19a6c9279c23237efc8b3a9b113c4f; `extract_flow.py` unchanged.

## Limits
Flow-capable means registered or bound on TCP, UDP or SCTP in the source, not that traffic of that protocol is in any corpus. nDPI carries constants, not relations. Wireshark constants were not extracted in v2 or v3, so the constants count excludes Wireshark-only protocols. Zeek and nDPI relations are not resolved to placements. 888 distinct flow-capable protocols is below the 2,000 that D-045 asked for in entries; I did not pad it with IANA-only port entries or with non-flow Scapy classes.
