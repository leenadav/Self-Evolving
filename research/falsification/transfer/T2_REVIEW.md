# Review of amendment T-2 (complete-message loopback pool), the E stop, and cluster assignment for sources

Read: AMENDMENT_T2_COMPLETE_MESSAGE_POOL.md (PR #5 head 546bf15) and `E_REPORT.md` (PR #7). Decision: **T-2 accepted with modifications (Amendment F-9)**, after two free checks that I ran on existing data and that change what T-2 should test first.

## 1. Audit of the E stop and the post-stop PC run
**The stop is procedurally correct.** T-1b says E stops if P-E1a fails; P-E1a was +0.005 (uniform) and +0.022 (frequency-ordered) against +0.05, and both are below the bar, so no choice of comparator rescues it. I re-derived both means from the E_REPORT table (uniform: 0.0047; frequency: 0.0216). The tuning half is the seven registered families. No reporting-half run, no learner hash, empty ledger: F-7 conditions 2 and 7 are met. PC1 and PC2 were run after the stop and are labelled descriptive, which is acceptable; PC1 (+0.025, 1 of 4 positive) fails the F-8 bar of 0.25 with C = 4.

**The stated cause is not supported by the fixtures.** E_REPORT says the engine fixtures are initial chunks so that length relations never hold, and that the source search finds no E field in smb1, smb2, giop, ldap or postgresql. I measured the best single length relation (|delta| <= 16, width 1/2/4, either endianness, anchor after the field or at message start, offset < 16) on the raw fixtures at 352b00c, using the same message definition as the registered structure-share analysis (all chunks of a case concatenated):

| Family | Messages | Best single relation: consistent messages |
|---|---|---|
| kerberos | 25 | 25 (offset 0, 4 B, BE, delta 0) |
| onc-rpc | 11 | 11 |
| modbus | 12 | 12 |
| opcua | 10 | 10 |
| giop | 11 | 10 (offset 8, 4 B, BE, delta 0) |
| rdp | 15 | 13 |
| ldap | 64 | 51 (offset 1, 1 B, delta 0: the BER length) |
| postgresql | 14 | 10 |
| smb2 | 58 | 19 (offset 0, 4 B, BE: the NetBIOS length) |
| socks5 | 12 | 5 |
| smb1 | 31 | 0 |

(Some of these best fits may be partly coincidental for tiny families; the point is that relations hold for a large share of messages in most families.) So length structure is present in raw fixtures for giop, ldap and postgresql, contradicting "no E field found". A likelier explanation for the harness result: the source model is learned from **all** messages of a family at once, so one inconsistent message (giop 1 of 11, ldap 13 of 64, postgresql 4 of 14: mutated or malformed cases that the engine still classifies) removes the length field from the whole model. Only smb1 (0 of 31) looks truncated by design, and smb2 partly. I recommend the engineer verify this by checking how many source models contain a LEN or E field when the field is required in at least 90% of messages instead of all; any change goes through F-3.

**A second, independent reason that complete messages may not change anything.** Using my own simplified re-implementation of the v2c template learner (no certificate; not the harness), I decomposed held-out misses by cause on 200 resamples per size, on the 11 dev families. The length field is almost never the cause: at n = 6 the misses are 0 to 2 points from length mismatch, and 0 to 17 points from constants that happened to be constant in the few training messages (for example ldap n = 2: recall 0.51 with 0.39 lost to constants, n = 6: 0.80 with 0.12 lost; opcua n = 2: 0.44 with 0.56... of misses from constants). Recall rises with n because constants get broken, not because structure is found. In the MDL objective a variable field costs 8 bits per training message while a constant costs nothing in data, so no prior over kinds (the only thing a KB can supply under v2c) can reverse that choice at n = 2 to 6. If this holds in the harness, complete messages will not make the instrument sensitive: the bottleneck is the constant-versus-variable decision and the 8-bit data cost of VAR, which belong to the learner's likelihood, not to the data. This is a hypothesis from a re-implementation; the check is cheap (Stage 0 below). It also lowers my prior that PC1 passes on the new pool (T-2 gives 0.50; I would say 0.25).

## 2. Answers to the questions in T-2 section 9
**(a) Timing-based delimitation (first send until the daemon replies or 50 ms idle).** Acceptable, because it does not depend on the framing under test. Conditions: record the send boundaries and the number of sends (done); a flow where the client pipelines several PDUs in the first send is flagged and kept out of the length test; the first server reply is the primary delimiter and the 50 ms idle is the fallback.

**(b) Prune, replace and assign clusters.** See section 3.

**(c) Diagnostic set D (tuning-half families only: smb2 direct TCP, ldap, kerberos).** Safe for the reporting half provided D is not used for learner tuning, as a source, as a target or in any KB, and its captures use daemons and clients different from any Tier 2 or negative-set data. slapd, MIT krb5 and Samba are installable here. It is diagnostic for the question "do complete messages restore the relation", nothing else.

**(d) P0 pass rule (8 protocols from 5 clusters).** Unreachable after pruning (section 3) and the wrong quantity: P0 tests capture method and relation, not cluster count. Replace with: P0 passes iff at least **4 protocols from at least 4 clusters**, each with a registered in-vocabulary relation (E1 widths 1/2/4 or a varint), pass the relation test (>= 99% hold, equal to the registered setting) and the diversity floor (>= 30 distinct complete messages, >= 10 distinct masked templates, >= 2 client programs or versions). Out-of-vocabulary controls are reported and do not count.

**(e) Chunking simulation.** Use the fixtures' actual chunk lists (`cases.json` stores each case as `chunks`) per framing class, not a fixed cut. Note that the structure-share analysis and, as far as I can see, the harness define a message as all chunks concatenated, so the "chunk" hypothesis is about whole-case truncation (case-level), which smb1 shows; the simulation should truncate to the first chunk, first two chunks and to the engine's 24-byte lookahead, and report all three.

## 3. Candidate pruning and the source/target split (Amendment F-9)
Rule: a protocol is either a source or a Tier 2 target, never both, and no source may be in a cluster adjacent to a target for that target's round. Tier 2 pool as committed (MQTT, DNS over TCP, memcached binary, HTTP/2, ZooKeeper, Thrift framed, BitTorrent, Kafka) **stays on the target side**. All T-2 candidates that duplicate it are removed from the source side.

| T-2 candidate | Decision | Reason |
|---|---|---|
| DNS over TCP, Kafka, MQTT, memcached binary, HTTP/2, ZooKeeper, Thrift | removed from sources | Tier 2 targets |
| MongoDB | removed | no server package here (not in the Ubuntu repository) |
| AMQP 0-9-1 | removed | the client's first send is the constant 8-byte protocol header, which carries no length; RabbitMQ is also heavy |
| Cassandra CQL | removed | heavy (no apt package here) and lower value than the options below |
| NTP (UDP) | removed | datagram path not in this harness; fixed 48 bytes adds nothing |
| TLS ClientHello | **kept: source, new cluster C-TLS** | record length 2 B BE, extension TLVs; rich variety. Use openssl s_client, Python ssl, Node tls, Go and Java clients with nginx or openssl s_server; avoid curl (curl is the Tier 2 HTTP/2 client). ALPN values must not name any Tier 2 protocol (no h2, mqtt, and so on): use none or http/1.1 only |
| MySQL / MariaDB | **kept as an out-of-vocabulary control, cluster C-MYSQL** | 3-byte LE length is not in E widths; the first client message is the login after the server greeting; framing-adjacent to dev C-DBWIRE only |
| Redis RESP | kept as an out-of-vocabulary control, cluster C-RESP | ASCII counts and lengths; redis-server present, redis-tools installable |
| Syslog octet counting | kept as an out-of-vocabulary control, cluster C-SYSLOG | rsyslog installable; ASCII decimal length |
| (new) BGP | **added: source, cluster C-BGP** | 16-byte marker then a 2-byte BE length covering the whole message (anchor at message start); first client message is OPEN; bird2 and ExaBGP are independent implementations; no adjacency |
| (new) Gearman | **added: source, cluster C-GEARMAN** | magic, type, 4-byte BE size; gearmand with the `gear` client; **adjacent to Tier 2 memcached binary** (shared authors and design style), so it is excluded as a source for any memcached-binary target |
| (new) Tarantool IProto | **added: source, cluster C-IPROTO** | 0xCE then a 4-byte BE length; tarantool 2.6 and its Python client are installable; the client speaks after the server greeting |
| (new) X11 setup | optional out-of-vocabulary control, cluster C-X11 | counted, padded name and data fields; Xvfb with an X client |
| ZeroMQ, FastCGI, Zabbix, OpenVPN, Gearman-like alternatives | removed | ZMTP's first send is a constant greeting, FastCGI coalesces several records, no Zabbix package, OpenVPN's hard reset has one template |

In-vocabulary sources that can count toward P0 after pruning: C-TLS, C-BGP, C-GEARMAN, C-IPROTO (4 clusters, which is why the P0 rule above is 4 and 4). Out-of-vocabulary controls: C-MYSQL, C-RESP, C-SYSLOG, optionally C-X11. Machine-readable assignment: `cluster_map_sources_v2.json`. Adjacency: none among these and the dev or Tier 2 clusters except C-GEARMAN with T2-MEMCB and C-MYSQL with dev C-DBWIRE.

Two implementation-sharing rules for sources: no source may share an implementation product or build with any Tier 2 target (Node's TLS stack for sources is acceptable, Node's http2, thrift and bittorrent packages are targets), and every capture session is new (never a Tier 2, dev or negative-set session).

## 4. Stage 0, new, before any capture (Amendment F-9)
Two free checks on existing data. They decide whether capturing is worth it.
1. **Source-model consistency:** for each dev family count source models that contain a LEN or E field with the all-messages rule versus a 90% rule (engineer, harness code). If most of the fixture families recover the field under the 90% rule, the E stop and PC1 result are partly an artefact of the all-or-nothing builder, and PC1 must be rerun on a robust builder (F-3 rules: data-only, A0-only, listed variants) before T-2 captures anything.
2. **Miss decomposition:** in the harness, attribute A0 (v2c and A0-expr) held-out misses at n in {2, 3, 4, 6} to (i) length or E-field mismatch, (ii) a constant that varies in held-out messages, (iii) abstention. If length or E-field causes account for under 20% of A0's missed recall on at least 8 of the 11 families, then complete messages cannot make recall respond to structure, and T-2 should be re-scoped to the real bottleneck (the constant-versus-variable likelihood) before spending capture effort. That re-scoping is a design change for the PI, not something I can set; I flag it as the likeliest explanation.

If Stage 0 passes (the structure causes are material), go ahead with T-2 Stages 1 and 2 as modified.

## 5. Amendment F-9 (in force on PI release; the PI has accepted T-2 in principle through the coordinator)
1. T-2 accepted with the pruning and cluster assignment in section 3; P0 rule replaced with 4 protocols from 4 clusters; Stage 0 added and required first; D safe under (c); chunk simulation per (e); timing delimitation per (a).
2. Sources and targets are disjoint by protocol and by adjacency; Tier 2 stays as committed.
3. T-2's P-T2-4 (8 protocols, 5 clusters) is superseded by the P0 rule above. P-T2-7's prior is recorded by me as 0.25 against the Theorist's 0.50; both stand as registered predictions of their authors.
4. All capture drivers, the relation table, the relation-search script, the chunking rule and the overlap script are hashed before capture, as T-2 section 7 requires; the Falsifier keeps held-out and negative sets and runs the leakage audit with `tools/leakage_audit.py`.
