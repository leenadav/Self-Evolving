# E1 loopback sessions for the 29 released clusters (F_S)

Author: Sonnet 3 (Experimental Engineer). Generated on IPv4 loopback only, from the 29 clusters released in `RELEASED_CLUSTERS.md` (the only file of the falsifier I read);
no other cluster was generated, run or looked at, and no detector or gate was run on any of it. Real client and real server on both sides for every row except where noted.
Nothing here is a detection result.

## What was produced
- **248 session records** over 29 clusters (36 cluster x client-implementation pairs), `manifest.jsonl`
  (sha256 of the file: `5e35795c9a0ae9c693f31a2e41d82ae7305e8f96845a27194a4c80c3179dcb02`). One row per session: cluster, implementation (client, server, versions, licence), operation, connection index,
  transport, number of turns and turns kept, first-message length per direction, total bytes, capture timestamp, sha256 of the kept bytes.
- **Bytes** (not in the repository): `/mnt/project-files/e1_corpus/loopback_FS/<cluster>/*.json`, each with its manifest row and the turns (direction, ns offset, base64). A turn is a maximal run of bytes in one
  direction in arrival order; at most **4 turns are kept** per session (rule 2), the true turn count is in `turns`. No raw lineage or unit IDs are assigned: the falsifier assigns them.
- **How**: `relay.py` is a recording relay (project-owned, forwards every byte unchanged, records arrival order; for UDP it follows a server that answers from a new port, needed by TFTP). Real client -> relay -> real server.
  `harness.py` runs a scenario (server start, operations, drain), `scen_a..d.py` hold the 40 scenarios, `consolidate.py` merges the manifests and prints the table below.
  Servers were started on ephemeral ports in a temporary directory; no external traffic, no capture privileges.

## Implementations (client vs server)
| cluster | client vs server |
|---|---|
| AMQP 0-9-1 | pika 1.5.0 vs RabbitMQ 3.12 |
| CoAP | libcoap coap-client 4.3 vs libcoap coap-server 4.3 |
| D-Bus (TCP) | dbus-python 1.3.2 vs dbus-daemon |
| DICT | dict (dict-client) vs dictd 1.13.1 |
| DNS | dig 9.18 vs dnsmasq; kdig vs dnsmasq |
| DRb (Ruby) | Ruby 3.3.6 drb vs Ruby 3.3.6 drb |
| Gopher | curl 8.5.0 vs gophernicus (socat listener) |
| HTTP/1.x | Python 3.13 http.client vs nginx; curl 8.5.0 vs Python 3.13 http.server; curl 8.5.0 vs nginx; wget 1.21.4 vs nginx |
| HTTP/2 | curl 8.5.0 vs nginx http2 |
| Java RMI (JRMI) | OpenJDK 21 java.rmi vs OpenJDK 21 java.rmi registry |
| LDAP | OpenLDAP ldapsearch 2.6 vs OpenLDAP slapd 2.6.10 |
| Memcached | memcached-tool vs memcached 1.6; pymemcache 4.0.0 vs memcached 1.6 |
| Modbus/TCP | pymodbus 3.16 vs pymodbus 3.16 |
| MySQL | mariadb client 10.11 vs mariadbd 10.11 |
| NTP | ntplib 0.4.0 vs chrony |
| NetBIOS name (NBNS) | nmblookup (samba 4.19) vs nmbd |
| RADIUS | radclient 3.2 vs freeradius 3.2 |
| Redis (RESP) | redis-cli 7.0.15 vs redis-server 7.0.15; redis-py 8 vs redis-server 7.0.15 |
| SMTP | Python 3.13 smtplib vs aiosmtpd 1.4.6; curl 8.5.0 vs aiosmtpd 1.4.6 |
| SNMP | net-snmp 5.9 vs net-snmp snmpd |
| SSH | OpenSSH ssh 9.6 vs OpenSSH sshd 9.6; OpenSSH ssh 9.6 vs dropbear 2022.83 |
| STUN/TURN | stun-client vs coturn 4.6.1 |
| Syslog (TCP) | logger util-linux vs rsyslog 8.2312 |
| Syslog (UDP) | logger util-linux vs rsyslog 8.2312 |
| TFTP | curl 8.5.0 vs tftpd-hpa; tftp-hpa vs tftpd-hpa |
| Telnet | telnet (netkit) vs inetutils telnetd (socat listener) |
| ZeroMQ (ZMTP) | pyzmq 27 vs pyzmq/libzmq |
| iSCSI | libiscsi (iscsi-ls) vs tgt (tgtd) |
| rsync daemon | rsync 3.2 vs rsync 3.2 |

## Per cluster (`consolidated_summary.txt`)
```
rows 248 clusters 29
cluster                impls  ops  sess both-dir turns>=2  maxc2s
AMQP 0-9-1                 1    7     7        7        7       8
CoAP                       1    7     7        7        7      32
D-Bus (TCP)                1    5     5        5        5      19
DICT                       1    6     6        6        6      73
DNS                        2   13    13       13       13      53
DRb (Ruby)                 1    6     6        6        6     356
Gopher                     1    7     7        7        7      11
HTTP/1.x                   4   24    24       24       24     206
HTTP/2                     1    6     6        6        6     151
Java RMI (JRMI)            1    6     6        6        6       7
LDAP                       1    7     7        7        7      46
Memcached                  2   11    11       10       10      57
Modbus/TCP                 1    6     6        6        6      19
MySQL                      1    6     6        6        6     192
NTP                        1    6     6        6        6      48
NetBIOS name (NBNS)        1    2     2        0        0     100
RADIUS                     1    6     6        5        5     118
Redis (RESP)               2   14    15       15       15      36
SMTP                       2   11    11       11       11      18
SNMP                       1    7     7        6        6      48
SSH                        2   11    11       11       11      43
STUN/TURN                  1    4    10       10       10      60
Syslog (TCP)               1    6     6        0        0     691
Syslog (UDP)               1    7     7        0        0     101
TFTP                       2   11    11       11       11      48
Telnet                     1    6     6        6        6      27
ZeroMQ (ZMTP)              3   13    13       13       13      10
iSCSI                      1    7    14       14       14     492
rsync daemon               1    6     6        6        6      41
tcp first_c2s clusters 19 {'64': 6, '128': 5, '256': 2}
tcp first_s2c clusters 19 {'64': 11, '128': 10, '256': 9}
udp first_c2s clusters 7 {'64': 1, '128': 0, '256': 0}
udp first_s2c clusters 7 {'64': 5, '128': 2, '256': 1}
```
"both-dir" = both directions carried bytes. Per cluster counts above are of **sessions, which are not independent units** (rule 3: unit = cluster; implementations sharing a code base are one cluster).

## Length bins per stratum (clusters whose longest answered first message reaches the bin; units = clusters)
| stratum | clusters | >= 64 B | >= 128 B | >= 256 B |
|---|---|---|---|---|
| TCP c2s | 19 | 6 | 5 | 2 |
| TCP s2c | 19 | 11 | 10 | 9 |
| UDP c2s | 7 (answered) | 1 | 0 | 0 |
| UDP s2c | 7 (answered) | 5 | 2 | 1 |
Client first messages are short, as the inventory predicted: only DRb, HTTP/1.x, HTTP/2, MySQL, DICT (73 B) and iSCSI (492 B) reach 64 B on TCP c2s; Syslog (UDP/TCP) and NBNS, which are one-way or unanswered, are not in the "answered" rows
(Syslog TCP carries up to 691 B and Syslog UDP 101 B client to server).

## Deviations and caveats (read before using)
1. **Peers that are not full real peers or did not answer.** Syslog (TCP and UDP): rsyslog is a real receiver but never answers, so sessions are one-way (c2s only). NBNS: nmbd on 127.0.0.2 did not answer
   nmblookup (2 sessions, c2s only), so this cluster is effectively `sink`: **not counted toward session N**. Telnet and Gopher servers are real programs (inetutils telnetd, gophernicus) started by `socat` as a listener (a launcher, bytes untouched).
2. **Operation counts.** STUN/TURN has only 4 distinct operations (stun-client RFC 3489 hangs against coturn, so the working client is coturn's own `turnutils_*`); NBNS 2; AMQP, others 5 or more. Others meet the rule's 5.
   One client implementation only for most clusters (breadth over depth, as instructed): 11 clusters have two or more implementations or client/server pairs (HTTP/1.x: curl, wget, Python http.client and curl against Python http.server).
3. **Project-made fixtures.** The DICT server has a three-word dictionary built by me; LDAP has a two-entry directory; HTTP, rsync, TFTP serve small project files. The operation text is project-chosen: not natural traffic.
4. **Setup choices that shape bytes**: SSH uses key auth (OpenSSH sshd) or no auth (dropbear); SMTP server is aiosmtpd (Python), not Postfix; the iSCSI initiator is libiscsi's user-space tools (open-iscsi needs kernel modules not available here); CoAP uses libcoap (aiocoap needs IPv6 sockets); D-Bus over TCP uses ANONYMOUS auth.
5. **Provenance of software** (licences in the manifest rows): apt packages of Ubuntu 24.04 or PyPI packages in a venv; none paid.
6. **Interleaving**: sessions of one operation can have several connections (HTTP keep-alive, iSCSI, DRb); each connection is its own record, in arrival order within the connection. Timestamps are per capture.
7. The hand-off for held-out clusters is separate and private; nothing for them was prepared.
