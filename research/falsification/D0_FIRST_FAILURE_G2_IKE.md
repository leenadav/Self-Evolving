# D0 first-failure recorder on IKE traffic: gap set G2 (P0 for Path B)

ESTIMATED, empirical, counts from the lab's coverage; no contract check applied. Engine: frozen v2 build 352b00c (D0), `--udp-hint ikev2`, per-datagram reasons. First failure = the reason on the first datagram in each direction of a session. "r280" = `IKE notification outside NAT-detection/cookie profile`. Notify types read by tshark (numeric; the names are not asserted here) in payload order as listed.

Sessions: open lab IKE (batch 2 strongSwan 121, batch 6 open 100), plus the 80 libreswan-initiator sessions of batch 6, reclassified dev by D-056 and decrypted for this run. The blind-sealed batch 7 was not opened. Public: the 212 ikev2-labelled public cases of the frozen fixtures.

## G2 by lineage (initiator = client of the session)

| initiator | responder | port | direction | first failure | notify types in that datagram | sessions |
|---|---|---|---|---|---|---|
| strongSwan 5.9.13 | strongSwan | 500 | request | r280 | 16388,16389,16430,16431,16406 | 40 |
| strongSwan | libreswan 4.14 | 500 | request | r280 | 16388,16389,16430,16431,16406 | 20 |
| libreswan 4.14 | libreswan | 500 | request | r280 | 16430,16388,16389 | 20 |
| libreswan | strongSwan | 500 | request | r280 | 16430,16388,16389 | 20 |
| strongSwan | strongSwan | 500 | response | r280 | 16388,16389,16430,16431,16418,16404 | 40 |
| strongSwan | libreswan | 500 | response (libreswan) | r280 | 16430,16388,16389,16418 | 20 |
| libreswan | libreswan | 500 | response | r280 | 16430,16388,16389,16418 | 20 |
| libreswan | strongSwan | 500 | response (strongSwan) | r280 | 16388,16389,16430,16418,16404 | 20 |
| ike-scan 1.9.5 | libreswan | random | response (libreswan) | r280 | 14 | 20 |

First rejected notify type in every request and response above except ike-scan's: 16430 (it follows the accepted 16388/16389 in the strongSwan messages and comes first in the libreswan ones). In the ike-scan session the first rejected type is 14 on the response.

Counts: 100 INIT request sessions and 100 INIT responder datagrams (plus 20 ike-scan error responses) with r280 as first failure, over 2 initiator implementations and 2 responder implementations (one code base each).

## Not G2

| case | first failure | count |
|---|---|---|
| ike-scan request to either responder | `IKE encryption offer outside AES-CBC/GCM profile` (not r280) | 40 |
| ike-scan INIT error response from strongSwan | `Outside IKEv2 initial initiator header profile` | 20 |
| port 4500 datagrams (IKE_AUTH exchange 35, INFORMATIONAL 37, NAT-T) | `Outside IKEv2 initial initiator header profile` | 120 sessions (both directions) |
| sessions starting with exchange 37 on port 500 (libreswan-initiated, dev) | same header reason | 40 sessions |

These are different arms (header profile, encryption-offer profile) and are out of scope for the notify arm.

## Public fixtures (212 ikev2-labelled cases, anchor replay)

25 identified (19 initial requests, 6 responses), r280 first failure on 4, the rest malformed, budget or other unknown reasons (mostly synthetic negatives). So the notify arm touches 4 public cases.

## Reading for Layer C
- Implementations in G2: strongSwan and libreswan, so two initiator lineages and two responder lineages, not the five held-out lineages the design asks for. As agreed, this is reported as "1 held-out lineage" for libreswan (the sealed batch 7) if the held-out set is libreswan only.
- The added set is small: types 16430 and 16431 (and 16406 in a request, 14 in an error response), all of which appear in every INIT of these implementations. A single arm could cover all G2 sessions, so the difference set would be near-universal on these lineages; the non-target pool count of r280 hits (design section 4) is then the evidence that matters.
- Order dependence: "first rejected type" assumes tshark lists notify types in payload order. This was not checked against the raw bytes.
