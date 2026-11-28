# E1 step 1 (second pass): inventory with real peers on IPv4 loopback

Author: Sonnet 3 (Experimental Engineer). **No traffic was generated or captured**; no held-out data was touched. Presence and versions
of every program were checked on this machine (`software_verified.json`, `pypi_verified.json`); the table is `inventory.csv`
(row = family × implementation of the observed side), built by `build_inventory.py`. Length bins and session yield are expectations
from the protocols, **[G]**, until step 2 measures them. Unit for the stop rule: independent cluster (WebSocket, IPP and gRPC merge
into their HTTP parent, SOCKS4/5 into SOCKS, NBSS into SMB), per the PI ruling. Nothing here is a protocol-detection result.

## 1. Stop rule (inventory < 40 TCP c2s family-units)

| stratum | pairs | independent clusters | clusters with a real peer | clusters with a real-peer multi-message session | of which low setup risk | clusters low risk / low+med | clusters with first message ≥64 / ≥128 / ≥256 B [G] |
|---|---|---|---|---|---|---|---|
| all TCP c2s | 162 | 45 | 44 | 42 | 20 | 21 / 39 | 14 / 6 / 2 |
| all TCP s2c | 100 | 41 | 41 | 40 | 20 | 20 / 36 | 18 / 9 / 3 |
| all UDP c2s | 36 | 15 | 15 | 14 | 5 | 6 / 11 | 9 / 3 / 2 |

With PyPI packages dropped (apt and preinstalled only):

| stratum | pairs | independent clusters | clusters with a real peer | clusters with a real-peer multi-message session | of which low setup risk | clusters low risk / low+med | clusters with first message ≥64 / ≥128 / ≥256 B [G] |
|---|---|---|---|---|---|---|---|
| apt-only (no PyPI) TCP c2s | 137 | 40 | 39 | 37 | 16 | 17 / 35 | 13 / 6 / 2 |
| apt-only (no PyPI) TCP s2c | 87 | 38 | 38 | 37 | 17 | 17 / 33 | 17 / 9 / 3 |
| apt-only (no PyPI) UDP c2s | 29 | 14 | 14 | 13 | 4 | 5 / 10 | 9 / 3 / 2 |

- **TCP c2s: 45 independent clusters (40 with apt only). The stop rule (<40) no longer triggers**, but only just, and the plan's
  target is ≥72 clusters, which this does not reach. TCP s2c: 41 (target ≥40, met on paper). UDP c2s: 15 (target ≥40, **not met**).
- The count is installed-and-present, not setup-proven. Counting only low setup risk (one command per side) gives 21 TCP c2s clusters;
  low plus medium (configs, users, certificates) gives 39. So **the stop rule is at risk exactly at the boundary**: whether we clear 40
  depends on how many medium-risk daemons survive step 2 setup. Step 2 should start with the low-risk set and report the achieved count.
- Offset coverage is the binding limit, more than the count. Clusters whose first client message is expected ≥64 B (where a deep-offset
  verified block can exist) are only 14, ≥128 B 6, ≥256 B 2, all [G]. Most c2s first
  messages (EHLO, USER, CONNECT, GET) are short. This is the bound the E0 result already points to; more clusters of short messages
  raise N only for the first bytes.
- Real peers on both sides, with the two sides distinct implementations, are now available for 44 of 45 TCP c2s clusters. The one
  exception is NNTP (stub: inn2 postinst failed and was purged, leafnode unusable).

## 2. Authentic multi-message sessions (feeds the redirect)

Real peer on both sides (no stub): **TCP c2s 42 clusters / 157 pairs, TCP s2c 40 / 99, UDP c2s 14 / 32** are expected to give ≥2 messages
per direction (rr, hs or long). 20 TCP c2s clusters of those are low setup risk. Long sessions (many messages: HTTP keep-alive, databases,
brokers, SSH after KEX, BGP, IRC, MQTT, BitTorrent, X11, syslog) exist for most; single-message families are Gopher, PROXY protocol, Syslog (UDP).
This answers the redirect question at the inventory level only: yield per session is **[G]** until measured, and message *contents*
after the first may be encrypted (TLS, SSH, OpenVPN, IKE): only unencrypted clusters give inspectable later messages.

## 3. What was installed and what was not

- apt: vsftpd, lftp, tnftp, postfix, swaks, msmtp, dovecot, isync, fetchmail, bind9, unbound, dnsmasq, knot, nsd, dnsutils/kdig/ldns, OpenSSH,
  dropbear, tinysshd, mosquitto, slapd, samba/smbclient, chrony, snmpd, rpcbind, telnet(+inetutils-telnetd), nginx, apache2, lighttpd, haproxy,
  squid, tinyproxy, memcached, mariadb, ngircd, irssi, prosody, rsyslog, freeradius, krb5, tftpd-hpa, rsync, tgt, open-iscsi, x11-apps, cups,
  nagios-nrpe-server, munin-node, transmission, aria2, ffmpeg, caddy, etcd, nats-server, rabbitmq-server, gophernicus, netatalk, xinetd, collectd,
  openvpn, strongswan, dictd, stunnel4, coturn, bird2, zookeeper, stun-client, lldpd, nbd-server, mumble-server, bacula-fd, ypserv.
  Alternates (conflicting packages) were extracted without installing: proftpd, pure-ftpd, exim4 (needs user Debian-exim), OpenSMTPD, ntpsec,
  ircd-hybrid (refuses root), syslog-ng.
- PyPI (venv /tmp/e1/venv): pyftpdlib, aiosmtpd, paramiko, asyncssh, dnslib, dnspython, pymodbus, pysnmp, websockets, grpcio, thrift, pyzmq,
  paho-mqtt, amqtt, Twisted, impacket, ldap3, pymemcache, ntplib, aiocoap, aioquic, h2, hypercorn, pika, redis, kafka-python, PyMySQL, psycopg2,
  asyncpg, exabgp, nats-py, slixmpp, pyOpenSSL, zeroconf. Versions and licences: `pypi_verified.json` (licences are the package metadata, not reviewed).
- Not usable: inn2 (failed, purged), leafnode (not installed), siproxd and bsd-finger (not found). Installed but server-only (no client here,
  so no inventory row): mumble-server, bacula-fd, ypserv, nbd-server, netatalk (AFP), munin-node, nagios-nrpe-server, lldpd (not IPv4). Kafka has a
  client (PyPI) but no broker.
- Daemons were **not started** (the container policy blocks it by design: policy-rc.d), so "runnable" means present and linked, not exercised.
  Risk labels are my estimate; the ones I would not bet on: rabbitmq, prosody, bird/exabgp with two addresses, krb5kdc, strongSwan, iSCSI, OpenVPN.

## 4. Caveats

- Same-implementation clusters are not independent in the strict sense: many of the SMTP, FTP, IMAP clients share a code base only on the
  server side; here the cluster is the family, so the count is conservative on that axis and may be optimistic on others (e.g. TLS inside
  several clusters will look alike after the handshake).
- Clients are the observed side in c2s; their first message depends on the server (e.g. SSH client banner is sent without waiting). Expected
  lengths are protocol-level and may move by 10-100 B with options.
- E0 cross-check: dropped on my side (falsifier's). The held-out family draw and custody are not set, so I generate nothing.
- The PyPI licence column is metadata only; apt licences are upstream and not re-verified against each package's copyright file.
