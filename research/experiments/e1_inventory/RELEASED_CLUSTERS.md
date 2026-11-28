# E1: released clusters and generation rules (from the falsifier)

Universe: `inventory.csv` at cc73a92, sha256 2256f6cfa14a771cf1f3b425f80e88cc8f1624a4f02e34fddc7fc1fd0720fd91. Draw seed: the commit SHA cc73a92cfe0d2df4cf0700140eb12b04b0db60bb; the draw is by cluster, deterministic and recorded as a hash only (commitment LB, sha256 of the held-out list with a private salt: df44ff0ab4a7ff4f816b11efc4a34b55bfd62d4e0d83d8eb0298027e31e2e873). The held-out clusters are not listed here; they are the remaining 29 clusters of the universe.

## Clusters you may generate sessions for (F_S, 29)
AMQP 0-9-1, CoAP, D-Bus (TCP), DICT, DNS, DRb (Ruby), Gopher, HTTP/1.x, HTTP/2, Java RMI (JRMI), LDAP, Memcached, Modbus/TCP, MySQL, NTP, NetBIOS name (NBNS), RADIUS, Redis (RESP), SMTP, SNMP, SSH, STUN/TURN, Syslog (TCP), Syslog (UDP), TFTP, Telnet, ZeroMQ (ZMTP), iSCSI, rsync daemon.
sha256 of this list (sorted, one name per line, final newline): e3e869335e05280359ea18662e026aa72e5c36a0aaf50df26b1bd892608adab9.
Do not generate, run, capture or look at any other cluster of the universe. Do not run a detector, `specc` or the gate on anything outside this list. Do not add clusters; additions need a new draw.

## Generation rules
1. IPv4 loopback only (127.0.0.0/8). No external or user traffic. Real client and server software; sink and stub peers are allowed but marked `sink` or `stub` and never counted toward session N.
2. Per implementation, at least 5 sessions with different client operations (not only the default), both directions, up to 4 turns each. A turn is a maximal run of bytes in one direction in arrival order. Record per session: cluster, implementation name and version, licence, operation, turn index, direction, capture timestamp, bytes. Record interleaved sessions as they arrive; do not re-order.
3. Unit = cluster. Implementations that share a code base are one cluster. Sessions of one implementation are never independent units.
4. Keep the first message of each direction as its own record (for the first-message experiments) and the turn list (for variant E).
5. Manifest: one row per session with sha256 of its bytes; commit the manifest and hashes, not the bytes.
6. Do not copy bytes of the held-out or of any public capture into this corpus; the falsifier checks first-64-byte duplicates against S6 and the training sets.
7. Report the length bins (at least 64, 128, 256 bytes) per stratum, and cluster counts per stratum.
8. The held-out clusters' traffic will be requested later through a separate private handoff; do not prepare it now.
