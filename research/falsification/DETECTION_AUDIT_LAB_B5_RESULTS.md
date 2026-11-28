# Detection audit, part 4: batch 5, CoAP and DHCP (falsifier)

Same engine, build, command and scoring as parts 1 to 3 (frozen v2 at 352b00c, binary sha256 fa75138c…, `analyze --sessions --json`, no hint), mapping v1.2. Batch 5: manifest sha256 d9d38f0f… (84 rows), sealed list sha256 cdb0170b… (2 files, CoAPthon3 client against node-coap; not touched). 64 open pcaps run. The CoAP and DHCP rows of batch 4 are superseded by this batch and are not used here. No contract check applied. One server lineage per family, so no interval.

## Results
| Family | Sessions | Engine result |
|---|---|---|
| CoAP, node-coap server with libcoap client (20) and with node-coap client (20) | 40 | client 40 / 40 `coap`, server 40 / 40 `coap`; no wrong verdict |
| DHCP, dnsmasq with udhcpc (20 both-direction, 1 one-sided) and dhclient (3) | 23 both-direction | every flow in every file is labelled `dhcp/4` (see below); no wrong verdict |

## How DHCP is scored, and why not as P-server
The engineer's splitter now keys DHCP sessions by transaction id, so one pcap holds an exchange whose client side is 0.0.0.0:68 to the server on port 67 and whose reply goes from port 67 to port 68 on another address. The engine keys flows by 5-tuple, so each exchange is **two flows**, and in each it sees one direction only. Across the 24 + 23 flows in the open DHCP files, **all 47 are labelled `dhcp/4`** (24 request-side flows from port 68, 23 reply-side flows from port 67). The server slot of every session record is empty because no flow carries both directions, so the P-server column that works for unicast protocols reads 0 / 23 here and would be a measurement artifact. I report the per-flow result instead: every DHCP message in the open files is identified as DHCP, requests and replies alike. This follows the prereg's definition (a direction's label is scored where the engine can see that direction); it is a departure I decided after seeing the records, so I state it. It touches one lineage pair (dnsmasq with udhcpc and dhclient) and no sealed data.

## Not done
First-message-only variant; sealed run; confusion matrix. CoAP has no libcoap server in the lab (batch 4's 96 libcoap-server sessions stay client-only and are not scored).
