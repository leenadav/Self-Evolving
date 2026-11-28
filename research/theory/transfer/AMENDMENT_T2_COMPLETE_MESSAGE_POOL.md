# AMENDMENT T-2 (PROPOSED): a complete-message source pool from loopback daemons (Sonnet 1, 2026-11-28)

**Status: proposal, goes to the falsifier first, nothing captured or built.** All predictions below are registered by the commit that adds this file, before any capture exists. The falsifier assigns clusters (and may veto or replace any candidate) before any capture. Does not touch the
frozen v2c result ("not run: instrument insensitive") or E ("stopped: instrument limit", `research/experiments/transfer_harness/E_REPORT.md`, PR #7); T-2 is a new, separately labelled experiment with its own pre-check.
Authority: Lee approved real client/server software in an isolated loopback environment as training sources (2026-11-28), with strict separation of families, implementations, capture sessions and evaluation sources, the falsifier's exclusive control of held-out data, duplicate and leakage checks. Priors are mine, not evidence.

## 1. Why
E stopped on two independent signals (P-E1a +0.005/+0.022 vs the +0.05 bar; PC1 fails with the target's own model as KB). The engineer's diagnosis from the data: the engine fixtures are **initial chunks**, not whole messages. For smb1 and smb2 the 4-byte NetBIOS length disagrees with the fixture's byte count in every message (deltas -343 to -92),
and no E field is found in smb1, smb2, giop, ldap or postgresql, so even a leaked model carries no length structure. That is a hypothesis with partial evidence (mismatch is exactly what truncation produces; other causes are not excluded, for example a relation form outside my class). **T-2 does not assume it: its first stage tests it.**

## 2. Definition of a complete message (independent of the framing under test)
Circularity trap: if "complete" meant "the length field is satisfied", the pre-check would pass by construction. So completeness is defined from **how the bytes were sent**, not what they say:
- Capture in an isolated network namespace with only loopback, through a recording relay between client and daemon that logs each client-to-server `send` with its byte string and a monotonic timestamp.
- The **first message** of a flow is the concatenation of the client's bytes from the first send until either the daemon replies or 50 ms pass with no client bytes, whichever comes first. No truncation to a first-N-bytes window; cap 64 KiB, with a flag if hit (the E certificate is validated to 512 bytes, so messages longer than 512 are reported but excluded from E-class arms unless the certificate is revalidated).
- Record, per message: protocol, daemon and version, client program and version, driver script hash and command, session id, send boundaries, whether the cap was hit, the first server reply (for label sanity only).
- **Reassembly check:** a message whose bytes split across several sends is kept whole; the number of sends is reported, so a reader can see whether completeness came from the framing or from timing.
Where the first message cannot be delimited by timing without ambiguity (a client pipelines two requests), the item is flagged and excluded from the length pre-check.

## 3. Candidate pool (proposal for the falsifier to prune, replace and assign to clusters; none is committed)
Engine dev families are excluded as sources and targets (F-2): postgresql, modbus, opcua, socks5, smb1, smb2, ldap, kerberos, rdp, giop, onc-rpc. Candidates with a published length or count relation in the first client message:
| Protocol | Server / client | Relation to be registered before capture |
|---|---|---|
| DNS over TCP | BIND or unbound / dig, kdig | 2-byte BE length excluding itself |
| MySQL / MariaDB | mariadb / mysql client | 3-byte LE payload length plus sequence byte (first client message is the login after the server greeting: the pipeline matters) |
| MongoDB | mongod / mongosh | 4-byte LE total length including itself (OP_MSG) |
| Kafka | broker / kcat | 4-byte BE size excluding itself, then header |
| AMQP 0-9-1 | RabbitMQ / pika | frame header size field after the protocol header |
| MQTT | Mosquitto / mosquitto_pub | variable-length remaining length (varint) |
| Memcached binary | memcached / pymemcache | 4-byte BE total body length in the 24-byte header |
| TLS ClientHello | nginx or openssl s_server / s_client, curl, Go, Java | 2-byte record length = handshake length + 4; 3-byte handshake length |
| HTTP/2 | nginx / curl --http2-prior-knowledge | after the constant preface, 3-byte frame length |
| Cassandra CQL | cassandra / cqlsh | 4-byte body length in a 9-byte header |
| ZooKeeper | zookeeper / zkCli | 4-byte BE length |
| Thrift (framed) | thrift server / client | 4-byte BE frame length |
| Syslog octet counting | rsyslog / logger | ASCII decimal length (outside the E class; tests an out-of-vocabulary case) |
| Redis RESP | redis / redis-cli | ASCII decimal counts and bulk lengths (out of vocabulary, counted-array style) |
| NTP (UDP) | ntpd / ntpdate | none (fixed 48 bytes): a control with no length field |
Each protocol's relation, parameters and first-message shape are written into a **registered table before any capture** (fields: offset, width, endian, anchor, unit, delta, source of the claim). Test accounts, dummy databases and synthetic payloads only; no external traffic.

## 4. Stage 1 — pre-check P0 (no learner, no arm; runs before anything else)
**Relation search (script spec registered here, hashed before capture):** for each protocol, for each parameter combination of the E1 class (width 1/2/4, endian, unit 1/2/4, anchor, delta in [-16, 16]) plus varint, count messages for which the relation holds exactly. A relation **holds** for a protocol if one setting holds for >= 99% of its complete messages **and** it equals the table's registered setting (so a coincidence cannot pass).
**Outputs per protocol:** hold-rate of the registered relation; hold-rate of the best unregistered relation (should be lower); number of distinct complete messages; number of distinct masked templates; number of sends per message; cap flags.
**Chunk-hypothesis test:** apply the **engine fixtures' chunking** to the same complete messages (truncate each to the chunk length distribution observed in the engine fixtures for the matching framing class, which I will take from the fixtures' chunk counts and sizes, recorded before capture) and recompute hold-rates. Interpretations, registered:
1. Relation holds on complete, fails on truncated: truncation explains the E result for fixtures like these.
2. Holds on neither: the capture method or the registered relation is wrong; T-2 stops and the method is repaired by dated amendment.
3. Holds on both: messages are short enough that truncation does not bite; the engine-fixture failure has another cause.
**Diagnostic set D (not a source, not a target, not in any KB):** complete messages of tuning-half dev families only (smb2 over direct TCP, ldap, kerberos) to measure how many of the engine fixtures' mismatches complete messages would resolve. Reporting-half families (postgresql, modbus, opcua, socks5) are **not** captured, so the reporting half stays untouched.
**Duplicates and leakage:** overlap matrix across the new pool, D, the engine fixtures and any earlier source by exact message digest, first-16-byte digest, masked-template equality and n-gram Jaccard (threshold registered at 0.9 on the masked bytes), session and client-version overlap; hits dropped from training; the falsifier runs the same against held-out and returns counts only.
**Pass rule:** P0 passes iff >= 8 protocols from >= 5 falsifier clusters pass the relation test **and** the diversity floor (>= 30 distinct complete messages and >= 10 distinct masked templates per protocol, from at least 2 client programs or versions). Otherwise T-2 stops and is reported as "the loopback pool does not supply length structure".
No transfer arm, no positive control and no A0-expr run is permitted before P0 is reported.

## 5. Stage 2 — instrument sensitivity on the new pool (only if P0 passes)
Split by the falsifier (tuning/reporting halves by cluster, assigned before any capture analysis); the harness's one-run-per-hash ledger applies. Same learner v3 (E, with its two accepted limits) and v2c, same grid, certificate and floors.
1. Positive control on the tuning half by the engineer's registered rule (PC1: mean cluster rho >= 0.25 and >= 3 of 4 positive, or the proportional version for the number of clusters the falsifier assigns). If it fails, "not run: instrument insensitive" again and the track records that the instrument limit is not about chunking.
2. Expressiveness: mean AULC(A0-expr) - AULC(A0, v2c) >= +0.05 on the tuning half.
3. Only then KB arms (A1-expr, A3-expr, A4-expr, A7-expr) on the reporting half: transfer criterion mean cluster rho >= +0.05 with a majority of clusters positive; descriptive unless the falsifier assigns >= 6 reporting clusters (F-6), in which case the PI may elevate the exact sign-flip test; H-X-10 is not testable (A2 maps 9 of 25 primitives, below the registered 12). Gate H-X-06 pending until a usable negative set exists.

## 6. Predictions (registered before any data; priors mine)
| ID | Prediction | Prior |
|---|---|---|
| P-T2-1 | **Sanity:** the registered relation holds at >= 99% on complete messages for >= 80% of the length-bearing protocols captured | 0.75 |
| P-T2-2 | **Chunk hypothesis:** under the engine fixtures' chunking the hold-rate is lower than on complete messages by >= 0.30 absolute for >= half of the length-bearing protocols | 0.55 |
| P-T2-3 | **Diversity:** >= 30 distinct complete messages and >= 10 distinct masked templates per protocol for >= 80% of protocols | 0.60 |
| P-T2-4 | **P0 pass:** >= 8 protocols from >= 5 clusters pass | 0.50 |
| P-T2-5 | **Leakage:** exact-first-message duplicates between D and the engine fixtures <= 5% and masked-template duplicates <= 20% | 0.60 |
| P-T2-6 | **Out-of-vocabulary controls behave:** syslog (ASCII length) and redis (ASCII counts) have no E1/E4 relation found (hold-rate of any registered E-class relation < 0.5), and NTP none | 0.80 |
| P-T2-7 | **Instrument (conditional on P0):** PC1 passes on the new pool's tuning half | 0.50 |
| P-T2-8 | **Expressiveness (conditional on P0):** mean AULC(A0-expr) - AULC(A0, v2c) >= +0.05 on the tuning half | 0.60 |
| P-T2-9 | **Transfer (conditional on P-T2-7 and P-T2-8):** mean cluster rho(A1-expr vs A0-expr) >= +0.05, majority of reporting clusters positive | 0.30 |
All are reported, met or not. P-T2-9 keeps T-1b's 0.30: complete messages remove one reason for insensitivity, not the small structure share (0.2-0.3) or the few clusters.

## 7. Safeguards
Capture drivers, the relation table, the relation-search script, the chunking rule and the overlap script are committed and hashed **before** any capture; no learner or arm sees raw data until the P0 report exists; the engineer (not the falsifier) builds the environment, the falsifier keeps held-out data and assigns clusters; one-run-per-hash ledger for any arm; all LLM use declared: drivers and scripts are LLM-authored, daemons and clients are third-party software, **no LLM at run time**. The environment is an isolated namespace without egress, unprivileged daemons, pinned image digests, resource limits and recorded versions; daemon output is parsed, never executed.

## 8. What T-2 cannot show
Not transfer by itself; loopback and scripted clients give narrow behavioural variety (diversity floor and masked-template counts measure it, and complete messages in a handshake may be short); one daemon per protocol limits implementation diversity (H-X-05); first-message only; cluster count is set by the falsifier and likely stays small; author-side LLM correlation persists (L-X-11). A negative result (P0 fails or PC1 fails again) is informative: it localises the insensitivity to the learner or the metric rather than the data.

## 9. Questions for the falsifier
(a) Is timing-based delimitation of the first message (first send to reply or 50 ms idle) acceptable, or do you want a protocol-specific rule? (b) Prune or replace candidates and assign clusters before capture. (c) Is the diagnostic set D, limited to tuning-half families, safe for the reporting half? (d) Is the P0 pass rule (8 protocols, 5 clusters) adequate, or should it be tied to the number of clusters you can assign? (e) Do you want the chunking simulation to use the engine's per-message chunk sizes or a fixed cut?
