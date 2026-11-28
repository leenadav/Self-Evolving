# Detection audit, part 2: IKEv2 re-score and the breadth batch (falsifier)

Same engine, build, command and scoring as `DETECTION_AUDIT_LAB_B1B2_RESULTS.md` (frozen v2 at 352b00c, binary sha256 fa75138c…, `analyze --sessions --json`, no hint), with mapping v1.1 (`LAB_LABEL_MAPPING_v1_1.json`, sha256 8552b004…, committed before any batch 3 file was run). Batch 3: manifest sha256 c867d2f0…, 1,760 open pcaps, all both-direction at packet level. Sealed rows untouched. No contract check applied. Counts are exact for these files; with 1 to 7 open lineages per family no interval is given.

## 1. IKEv2 re-score (the PI's request)
Of the 121 strongSwan pcaps, 40 start with IKE_SA_INIT on 500/500 and 80 are 4500 flows (IKE_AUTH and INFORMATIONAL after NAT-T); one 4444 file is non-IKE and one-sided. I first split them by the session's server port; the engineer's per-session annotation from the pcap bytes (`ike_session_annotation_batch2.jsonl`, sha256 e8130232…) gives the same split file by file (40 IKE_SA_INIT, 40 IKE_AUTH on 4500, 40 INFORMATIONAL on 4500, 1 non-IKE). In each of the 40 INIT-first pcaps the first datagram is an IKE_SA_INIT request (exchange type 34, initiator flag set).
| Subset | Sessions | Identified (client / server), unhinted | with `--udp-hint ikev2` |
|---|---|---|---|
| INIT-first, 500/500 | 40 | 0 / 0 | 0 / 0 |
| post-NAT-T, 4500 | 80 | 0 / 0 | 0 / 0 |
**The 40 INIT-first sessions still score 0, so this is an engine gap, not a lab splitting artifact.** The engine's reason on both directions is "IKE notification outside NAT-detection/cookie profile". Each of the 40 requests carries five notify payloads: types 16388 and 16389 (NAT detection source and destination, which the profile accepts) and 16406, 16430 and 16431. 16430 and 16431 are IKEV2_FRAGMENTATION_SUPPORTED and SIGNATURE_HASH_ALGORITHMS as I remember the IANA registry; for 16406 the engineer and I remember different names (REDIRECT_SUPPORTED against MULTIPLE_AUTH_SUPPORTED) and neither of us looked it up, so I leave its name open. The three types are ones the engineer says strongSwan 5.9 sends by default. I read them as what the profile rejects; I did not change the engine to test that, so it is a reading of the reason text and the payload list. The 4500 flows are a separate gap: they start with a four-byte zero non-ESP marker, which the engine's initiator-header profile does not strip ("Outside IKEv2 initial initiator header profile"). That is the marker-aware gap the PI named.

## 2. Breadth batch, whole session, both directions (WRONG = engine gave a label not in the accepted set)
| Family (open lineages, server / client) | Sessions | P-client correct | P-server correct | Notes |
|---|---|---|---|---|
| HTTP (7 / 5) | 620 | 620 | 620 | |
| TLS (3 / 4) | 420 | 420 | 420 | |
| SNMP (1 / 1) | 20 | 20 | 20 | |
| DNS (2 / 1) | 40 | 39 | 39 | 1 session abstains (malformed) in each direction |
| MQTT (1 / 2) | 60 | 60 | 0 | the server side has no profile (PROTOCOLS.md lists the MQTT server as unsupported), so the 60 server abstains are outside documented coverage, not a defect |
| WebSocket (5 / 4) | 400 | 320 | 320 | **80 sessions labelled `http/1.1` in both directions: WRONG-CARRIER** (see below) |
| FTP (2 / 3) | 180 | 0 | 0 | engine abstains on every session (see below) |
| Memcached (1 / 1) | 20 | 0 | 0 | engine abstains on every session (see below) |
No pcap in this batch held more than one session, so there was no session-selection ambiguity.

### Reading
- **Misidentification:** the only WRONG verdicts are the 80 WebSocket sessions labelled `http/1.1`. Under the mapping rule an http label on a WebSocket session is WRONG-CARRIER, shown separately; it is also what an HTTP Upgrade request literally is, so I do not count it as a confusion with another protocol. All 80 are the combinations of server and client where the engine stayed at HTTP: Python websockets with Node ws, Python websockets with Python websockets, aiohttp with Node ws, aiohttp with Python websockets (20 each). The other 320 are identified as `websocket`. No file was labelled with a different protocol. Of the 1,479 client-side verdicts that are correct plus the 80 carrier cases, none names a protocol outside the truth family, but with 8 families and one lineage for several of them this is not a deployment precision.
- **FTP 0 of 180:** the engine's own reasons are ambiguity, as designed: the 220 server greeting "alone is ambiguous between SMTP and FTP; a client command is required", and the first client command "shared by FTP and POP3; the server greeting decides". Each direction defers to the other, so neither is ever committed. This is an abstain by design on a first-message basis; whole-session it still never resolves. 60 of the 180 sessions also carry no payload in one direction.
- **Memcached 0 of 20:** the client sends the text protocol in one segment (`set k0 0 0 2\r\nhi\r\nget k0\r\nquit\r\n`) and the engine reports "Unsupported HTTP/1.x start-line" (malformed), so the text `set` is read as HTTP first. One server and one client (netcat) only, so I do not generalise to other clients.

## 3. Disclosures
- The WebSocket mapping entry was added in v1.1 because v1 did not list the family; no WebSocket file had been run when it was committed. The versioned-label comparison rule is stated in v1.1 and is unchanged from the part 1 disclosure.
- The scoring selects the session whose client endpoint matches the manifest; none of these pcaps held more than one.
- Not done: first-message-only variant; the sealed lineages (most of DNS, HTTP, TLS and WebSocket, and all of Redis, SMTP and SSH are sealed by the draw); the confusion matrix needs more confusable pairs (SMTP, IMAP, POP3 are sealed or absent).
