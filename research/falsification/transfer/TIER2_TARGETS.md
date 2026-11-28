# Tier 2 target pool (Falsifier-owned)

PI decision (via the coordinator, 2026-11-28): expand to at least 8 independent clusters with real loopback client/server software; record "not run" only if fewer than 6 are feasible, and do not lower the threshold. The traffic was generated here by running real servers and clients on 127.0.0.1 and recording the first client-to-server chunk of each connection through a small local TCP relay (no packet capture, no external network). Payloads stay in the Falsifier's workspace; only counts and hashes are committed.

## Candidate list (committed)
File `tier2_candidates.json` (SHA-256 of the file bytes, no trailing newline):

`tier2_list_sha256 = a4e6b045371f9f3adfcb78b3b0edc18e847dcbe83833b73e37a2e235cd4ed2d5`

## Feasibility evidence (first run, small samples; not the final target data)

| ID | Protocol | Server (independent of the clients) | Clients | First-message sample | Notes |
|---|---|---|---|---|---|
| T2-MQTT | MQTT 3.1.1/5 | mosquitto 2.0.18 | paho-mqtt, mosquitto_pub | 12 connections, 12 distinct, lengths 16-30 | two client implementations, two protocol versions |
| T2-DNSTCP | DNS over TCP | dnsmasq 2.91 | dig, dnspython | 6, 6 distinct, lengths 34 and 57 | two clients; more servers (unbound, bind9) are installable |
| T2-MEMCB | memcached binary | memcached 1.6.24 | python-binary-memcached | 4, 4 distinct, length 36 | one client implementation so far; needs a second client |
| T2-H2C | HTTP/2 (prior knowledge) | node 22 http2 | curl (nghttp2), python h2 | 8, 8 distinct, lengths 94 and 108 | clients independent; server is node's |
| T2-ZK | ZooKeeper | ZooKeeper 3.9.1 (Java) | kazoo | 4, **1 distinct**, length 49 | handshake repeats exactly; needs parameter variation or the target fails the diversity rule |
| T2-THRIFT | Thrift binary, framed | python thrift 0.25 and node thrift (both directions) | node thrift, python thrift | 4 + 4, 8 distinct, lengths 29-34 | both ends are independent implementations |
| T2-BT | BitTorrent peer handshake | node bittorrent-protocol | libtorrent 2.1.3, node bittorrent-protocol | 4, 4 distinct, length 68 | handshake content is mostly random (info hash, peer id); the fixed part is a constant 28-byte prefix |
| T2-KAFKA | Kafka wire | Kafka 4.2.2 (Java broker, KRaft) | Kafka Java client | 2, **1 distinct**, length 47 | kafka-python 3.0.13 failed against the 4.x broker (not yet working); one client so far |

A commitment over the captured feasibility payloads (salted SHA-256 over the concatenated store files, salt withheld): `tier2_feasibility_data_commitment = 17458b861f0ebff69c7acc34c0af1ef9f162f150a523116060883b84c12f2bcf`. As with the sealed sets, it is verifiable only if my workspace survives.

## Eligibility rules (registered now, before any KB freeze)
A candidate becomes a Tier 2 target only if, after scale-up, it has: (1) at least 10 distinct first client messages (the frozen grid needs held-out messages); (2) at least two independent client implementations, or two independent server implementations, so that H-X-05 (unseen implementations) is testable; (3) cleartext first message; (4) lineage outside every source cluster and its adjacency (cluster map); (5) no shared session, implementation build or generator with any source, dev or negative data (`tools/leakage_audit.py`). Candidates that fail the diversity rule are dropped, not relaxed.

## Cluster assignment for the pool (per the map's rules)
Each is its own cluster: MQTT (OASIS), DNS (IETF; the 2-byte length prefix is a framing-class resemblance to RPC record marking, not a lineage link), memcached binary, HTTP/2 (new binary framing; HTTP/1 is text and not a source), ZooKeeper (Jute), Thrift (Apache/Facebook; own encoding rules), BitTorrent, Kafka. Framing-class note: ZooKeeper, Thrift (framed) and Kafka all use big-endian length prefixes, as do some source families; this is reported as a covariate, not as adjacency.

## Status against the PI's requirement
- Candidates: 8, in 8 distinct clusters. Feasibility shown for all 8 on loopback, with real servers.
- Expected eligible after scale-up: MQTT, HTTP/2, DNS, Thrift, BitTorrent, memcached (given a second client) are likely; ZooKeeper and Kafka are at risk (identical handshakes, one working client). If both fail eligibility, 6 remain, which is the minimum for the confirmatory family (amendment F-2).
- Not yet done: scale-up to 10+ distinct messages per target, second clients for memcached and Kafka, assignment of data to sealed held-out custody, and the audit run. These are next, and they do not depend on the harness.
