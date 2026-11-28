# Detection audit, part 3: batch 4 (falsifier)

Same engine, build, command and scoring as parts 1 and 2 (frozen v2 at 352b00c, binary sha256 fa75138c…, `analyze --sessions --json`, no hint). Mapping v1.2 (`LAB_LABEL_MAPPING_v1_2.json`, sha256 0bf0d5c2… of the committed text; same JSON value as the file I generated, whose `…` characters the commit tool stored as UTF-8 instead of `…` escapes), committed before any batch 4 file was run: it adds the family label `STUN/TURN`. Batch 4: manifest sha256 d36bc036… (731 rows), sealed list sha256 0a8dffbc… (22 files, all hashes match). 412 open pcaps run; sealed rows untouched. No contract check applied. Counts are exact for these files; 1 server and 1 to 4 clients per family, so no interval.

## Results (both-direction sessions, WRONG = 0 everywhere)
| Family | Both-direction sessions | P-client correct | P-server correct | Notes |
|---|---|---|---|---|
| STUN/TURN, aioice | 19 | 19 | 19 | |
| STUN/TURN, turnutils_stunclient | 21 | 20 | 20 | 1 session has no label in either direction |
| STUN/TURN, turnutils_uclient | 100 | 100 | 100 | |
| STUN/TURN, stun-client | 40 | 0 | 0 | see below |
| Syslog over TCP (logger-tcp) | 20 | 20 | 0 | the server sends no payload; a server abstain is not a defect |
| CoAP | 0 | n/a | n/a | all 96 sessions are one-sided (no server reply) |
| DHCP | 0 | n/a | n/a | all 5 sessions are one-sided |
Plus 1 STUN session with no session record (NO-RECORD). One-sided STUN and Syslog-UDP stubs are excluded from the claim set.

## Findings
1. **Classic STUN (RFC 3489) is not identified.** The 40 stun-client sessions send a Binding Request without the 0x2112A442 magic cookie (bytes 4 to 7 are `01cd7f60`, a transaction-id fragment). The engine reads the client datagram as a malformed TFTP read request (opcode 0001, "Invalid TFTP filename/mode/options") and abstains on the server reply ("No supported datagram structure selected"). 0 of 40 in both directions. This looks like a profile covering RFC 5389 only; I did not check the engine's STUN source. Whether a real client population still sends classic STUN is outside this lab. One client (stun-client) only.
2. **STUN from RFC 5389 clients (aioice, coturn tools) is identified: 139 of 139 both-direction sessions.**
3. **Stray flows in the pcaps.** Some one-sided stub pcaps contain flows that are not the session under test: server port 67 (DHCP, engine label `dhcp/4`) in 4 uclient, 1 aioice and 1 stun-client file, and one Syslog-UDP file with a flow to port 5683 (engine label `coap`). These look like background traffic captured by the lab (a DHCP exchange and a CoAP flow). They are outside the claim set, since the session under test is picked by the manifest's client endpoint; I report them so the engineer can filter the capture, and I did not count the labels for or against the engine.
4. **CoAP and DHCP: no both-direction data**, as the engineer said, so nothing can be said about them from this batch.

## Disclosures
- The `STUN/TURN` label was missing from v1.1; v1.2 adds it before the run. v1, v1.1 and v1.2 each stay in the repository.
- Not done: first-message-only variant; sealed lineages (LDAP, MySQL, PostgreSQL, and pion-stun); the confusion matrix.
