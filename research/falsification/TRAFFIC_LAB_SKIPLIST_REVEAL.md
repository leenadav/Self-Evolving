# Traffic lab: seed reveal and skip list (falsifier)

Follows ECHO_NULL_PROTOCOL_AND_HOLDOUT.md. The pool is the engineer's (branch `claude/traffic-lab-pool`, `POOL.json`, 170 entries, 43 families, 136 family-lineages, sha256 `b1ea2a9e131fc410e4355fd63e3d9c95284b8854ed6994e9af93437c69cf7aa6`, verified by recomputing the canonical form).

## Seed

The commitment `2c6574dbb64e437350e3dd8928a6a32d8bb45b5cb31ffa07b0bc5577419b675d` is the sha256 of the seed file, which is the 64 hex characters followed by one newline.

```
SEED = 1a7cffd08d836caf03bdd2f298d0194c3aae5bcfba5ff14d50f6bdbbfa7c4942
```

Reader check: `printf '%s\n' "$SEED" | sha256sum` must give the commitment above (I ran it: it does). Note: the first commit of this file carried a wrong placeholder seed value; ignore it, this is the real one.

## Rule (exactly as registered, with the separator fixed)

`rank(family, lineage) = sha256(SEED + "|" + family + "|" + lineage)` as UTF-8 hex.
1. A family is held out entirely if the first byte of `sha256(SEED + "|" + family)` is below 64.
2. Otherwise, within the family, lineages sorted by `rank`; the lowest ceil(n/3) are held out (families with one lineage follow rule 1 only).
3. A lineage held out in any family is held out everywhere (same code lineage: `lftp`).
4. Families that have a named draw (IKE, OpenVPN, NTP, SIP, RTCP, DCE/RPC-UDP, STUN, DTLS, QUIC, PCP, RTMP, TLS 1.3, WebSocket) follow the named table in ECHO_NULL_PROTOCOL_AND_HOLDOUT.md and ECHO_FAMILIES_VERIFICATION_AND_HOLDOUT.md, not rules 1 and 2. Pool families with a named draw: IKE, OpenVPN.

```python
import json, hashlib, math, collections
pool = json.load(open("POOL.json"))["pool"]; H = lambda s: hashlib.sha256(s.encode()).hexdigest()
fam = collections.defaultdict(set)
for e in pool: fam[e["family"]].add(e["lineage"])
held_f, held_l = set(), set()
for f in sorted(fam):
    if f in {"IKE", "OpenVPN"}: continue
    if int(H(SEED + "|" + f)[:2], 16) < 64: held_f.add(f); continue
    ls = sorted(fam[f], key=lambda l: H(SEED + "|" + f + "|" + l))
    held_l |= {(f, l) for l in ls[:math.ceil(len(ls) / 3) if len(ls) > 1 else 0]}
```

## Result

**Held-out families (all lineages, both roles):** HTTP2, IMAP-POP3, IPP, LDAP, Modbus, Redis, SSH, SVN, Telnet, ZeroMQ.

**Held-out lineages in the other families (both roles):**

| Family | Held out |
|---|---|
| AMQP | amqp-tools |
| BGP | FRRouting |
| CoAP | CoAPthon3 |
| DHCP | ISC dhclient, dhcpcd |
| DNS | ISC BIND, NLnet Unbound, NLnet ldns |
| FTP | Pure-FTPd, lftp |
| Git | git |
| HTTP | GNU wget, HAProxy, Tornado, nginx, python http.server, tinyproxy, lftp (rule 3) |
| IRC | ircd-hybrid |
| Kerberos | Heimdal |
| MQTT | Mosquitto, RabbitMQ MQTT |
| Memcached | memcached |
| MySQL | MariaDB |
| NATS | nats.py |
| PostgreSQL | PostgreSQL |
| RADIUS | FreeRADIUS |
| RDP | aardwolf/rdp python |
| SMB | impacket |
| SMTP | Exim, aiosmtpd, swaks |
| SNMP | pysnmp |
| SSDP-UPnP | miniupnpc |
| Syslog | python logging, rsyslog |
| TFTP | atftp |
| TLS | Go crypto/tls, stunnel |
| VNC | x11vnc |
| XMPP | slixmpp |
| etcd-gRPC | etcd |

That is 67 of the pool's 136 family-lineages, from 41 seeded lineage picks, 10 whole families and the `lftp` rule. The entries the lab cannot build (`Heimdal`, `miniupnpc`, `amqp-tools`, `libreswan`) are reported "not built" and never replaced.

## Adjustments to what the lab can obtain

- **NTP.** ntp.org and ntpsec are one lineage here. Open: that lineage, OpenNTPD client (a server needs to be synced first), busybox, library clients. Held out as named: chrony, systemd-timesyncd.
- **SIP.** Open: Asterisk, Linphone/belle-sip, library clients. Held out: FreeSWITCH (Sofia-SIP), baresip, the SER lineage (Kamailio, OpenSIPS). If one of these cannot be built, SIP supply drops and the SIP null is INCONCLUSIVE; nothing is substituted.
- **RTCP.** live555 may need a source build; that is fine and it stays held out. If it cannot be built, the RTCP hold-out is mediastreamer only and RTCP supply is flagged.
- **DCE/RPC over UDP.** No lineage yet (Samba and impacket speak TCP). The relation has no lab evidence: it is INCONCLUSIVE and drops out of the K-AUTH evidence until a lineage exists. If a connectionless stack is found (for example an Open Group DCE 1.2.2 source build), the first two lineages are open and every further one held out.
- **IKE.** Only strongSwan is obtainable (libreswan and OpenIKED not built): one lineage, so nothing is held out and the relation's cross-lineage recall is INCONCLUSIVE.
- **PCP.** One lineage at most (miniupnpd, if its build includes PCP): same reading.
- **OpenVPN.** One lineage (OpenVPN 2.6): same reading, with and without tls-auth.

For a family with one target lineage, a target relation can still be tested for its non-target null (that is what the pool supplies), but not for generalisation across implementations.

## Reminders

Held-out sessions are written only through the sealed pipeline of ECHO_NULL_PROTOCOL_AND_HOLDOUT.md; the engineer must not read their payloads or tune on them. Nothing in this file selects an implementation by result.
