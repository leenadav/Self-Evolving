#!/usr/bin/env python3
"""Non-target pool of the traffic lab: (family, lineage, role, version) published with its sha256 BEFORE any non-target traffic is generated.
Target families (NTP, SIP, RTCP, DCE/RPC-UDP and the widened echo set) are governed by the falsifier's hold-out draw and are not in this pool.
Versions come from dpkg where the lineage is a Debian package, otherwise the tag 'pip'/'go'/'npm' (resolved and recorded per session at generation)."""
import json, hashlib, subprocess
def v(p):
    r = subprocess.run(["dpkg-query", "-W", "-f=${Version}", p], capture_output=True, text=True)
    return r.stdout or "unavailable"
# family: [(lineage, role, package-or-tag)]  role: server | client
P = {
 "DNS": [("ISC BIND","server","bind9"),("NLnet Unbound","server","unbound"),("dnsmasq","server","dnsmasq"),("Knot DNS","server","knot"),("PowerDNS","server","pdns-server"),
         ("ISC BIND","client","bind9-dnsutils"),("NLnet ldns","client","ldnsutils"),("Knot DNS","client","knot-dnsutils"),("dnspython","client","pip"),("miekg/dns","client","go")],
 "DHCP": [("ISC dhcpd","server","isc-dhcp-server"),("ISC Kea","server","kea-dhcp4-server"),("dnsmasq","server","dnsmasq"),("ISC dhclient","client","isc-dhcp-client"),("busybox udhcpc","client","udhcpc"),("dhcpcd","client","dhcpcd")],
 "SNMP": [("net-snmp","server","snmpd"),("net-snmp","client","snmp"),("pysnmp","client","pip"),("gosnmp","client","go")],
 "TFTP": [("tftp-hpa","server","tftpd-hpa"),("atftp","server","atftpd"),("tftp-hpa","client","tftp-hpa"),("libcurl","client","curl")],
 "Syslog": [("rsyslog","server","rsyslog"),("syslog-ng","server","syslog-ng"),("util-linux logger","client","util-linux"),("python logging","client","pip")],
 "RADIUS": [("FreeRADIUS","server","freeradius"),("FreeRADIUS","client","freeradius-utils"),("pyrad","client","pip")],
 "LDAP": [("OpenLDAP","server","slapd"),("OpenLDAP","client","ldap-utils"),("python-ldap3","client","pip")],
 "Kerberos": [("MIT krb5","server","krb5-kdc"),("MIT krb5","client","krb5-user"),("Heimdal","server","heimdal-kdc"),("Heimdal","client","heimdal-clients")],
 "CoAP": [("libcoap","server","libcoap3-bin"),("libcoap","client","libcoap3-bin"),("CoAPthon3","server","pip"),("CoAPthon3","client","pip")],
 "MQTT": [("Mosquitto","server","mosquitto"),("Mosquitto","client","mosquitto-clients"),("Eclipse paho python","client","pip"),("RabbitMQ MQTT","server","rabbitmq-server"),("MQTT.js","client","npm")],
 "AMQP": [("RabbitMQ","server","rabbitmq-server"),("pika","client","pip"),("amqp-tools","client","amqp-tools")],
 "NATS": [("nats-server","server","nats-server"),("nats.py","client","pip")],
 "ZeroMQ": [("libzmq","server","pip"),("libzmq","client","pip")],
 "HTTP": [("nginx","server","nginx"),("Apache httpd","server","apache2"),("lighttpd","server","lighttpd"),("HAProxy","server","haproxy"),("Squid","server","squid"),("tinyproxy","server","tinyproxy"),
          ("Caddy","server","caddy"),("python http.server","server","python3"),("aiohttp","server","pip"),("Tornado","server","pip"),("Go net/http","server","go"),("Node http","server","npm"),
          ("libcurl","client","curl"),("GNU wget","client","wget"),("python urllib","client","python3"),("httpx","client","pip"),("Go net/http","client","go"),("Node fetch","client","npm"),("lftp","client","lftp")],
 "HTTP2": [("nghttp2","server","nghttp2-server"),("nghttp2","client","nghttp2-client"),("nginx","server","nginx"),("Caddy","server","caddy"),("hypercorn/h2","server","pip"),("Go net/http","server","go")],
 "TLS": [("OpenSSL","server","openssl"),("OpenSSL","client","openssl"),("GnuTLS","server","gnutls-bin"),("GnuTLS","client","gnutls-bin"),("Go crypto/tls","server","go"),("Go crypto/tls","client","go"),
         ("Node tls","server","npm"),("Node tls","client","npm"),("stunnel","server","stunnel4"),("python ssl","client","python3")],
 "SMTP": [("Postfix","server","postfix"),("Exim","server","exim4-daemon-light"),("aiosmtpd","server","pip"),("swaks","client","swaks"),("msmtp","client","msmtp"),("python smtplib","client","python3"),("libcurl","client","curl")],
 "IMAP-POP3": [("Dovecot","server","dovecot-imapd"),("libcurl","client","curl"),("python imaplib","client","python3"),("python poplib","client","python3")],
 "PostgreSQL": [("PostgreSQL","server","postgresql"),("libpq psql","client","postgresql-client"),("psycopg2","client","pip")],
 "MySQL": [("MariaDB","server","mariadb-server"),("MariaDB","client","mariadb-client"),("PyMySQL","client","pip")],
 "Redis": [("Redis","server","redis-server"),("redis-cli","client","redis-tools"),("redis-py","client","pip")],
 "Memcached": [("memcached","server","memcached"),("pymemcache","client","pip")],
 "FTP": [("vsftpd","server","vsftpd"),("Pure-FTPd","server","pure-ftpd"),("pyftpdlib","server","pip"),("lftp","client","lftp"),("libcurl","client","curl"),("python ftplib","client","python3")],
 "SMB": [("Samba","server","samba"),("Samba","client","smbclient"),("impacket","client","pip")],
 "Rsync": [("rsync","server","rsync"),("rsync","client","rsync")],
 "SSH": [("OpenSSH","server","openssh-server"),("OpenSSH","client","openssh-client"),("Dropbear","server","dropbear-bin"),("Dropbear","client","dropbear-bin"),("Paramiko","client","pip"),("Go x/crypto/ssh","server","go"),("Go x/crypto/ssh","client","go")],
 "Telnet": [("inetutils","server","inetutils-telnetd"),("inetutils","client","telnet")],
 "VNC": [("TigerVNC","server","tigervnc-standalone-server"),("x11vnc","server","x11vnc"),("vncdotool","client","pip")],
 "RDP": [("xrdp","server","xrdp"),("aardwolf/rdp python","client","pip")],
 "Git": [("git-daemon","server","git"),("git","client","git")],
 "SVN": [("svnserve","server","subversion"),("svn","client","subversion")],
 "IPP": [("CUPS","server","cups"),("CUPS ipptool","client","cups-ipp-utils")],
 "mDNS": [("Avahi","server","avahi-daemon"),("Avahi","client","avahi-utils")],
 "SSDP-UPnP": [("miniupnpd","server","miniupnpd"),("miniupnpc","client","miniupnpc")],
 "IRC": [("ngIRCd","server","ngircd"),("ircd-hybrid","server","ircd-hybrid"),("irssi","client","irssi")],
 "XMPP": [("Prosody","server","prosody"),("ejabberd","server","ejabberd"),("slixmpp","client","pip")],
 "BGP": [("BIRD","server","bird2"),("FRRouting","server","frr"),("BIRD","client","bird2"),("FRRouting","client","frr")],
 "iperf3": [("iperf3","server","iperf3"),("iperf3","client","iperf3")],
 "Modbus": [("pymodbus","server","pip"),("pymodbus","client","pip")],
 "WireGuard": [("wireguard-go","server","wireguard-go"),("wireguard-go","client","wireguard-go")],
 "OpenVPN": [("OpenVPN","server","openvpn"),("OpenVPN","client","openvpn")],
 "IKE": [("strongSwan","server","strongswan-charon"),("strongSwan","client","strongswan-charon"),("libreswan","server","libreswan"),("libreswan","client","libreswan")],
 "etcd-gRPC": [("etcd","server","etcd-server"),("etcdctl","client","etcd-client")],
}
rows = []
for fam, items in sorted(P.items()):
    for lin, role, pkg in items:
        ver = pkg if pkg in ("pip", "go", "npm") else (v(pkg) if pkg != "python3" else v("python3"))
        rows.append(dict(family=fam, lineage=lin, role=role, version=ver))
rows.sort(key=lambda r: (r["family"], r["lineage"], r["role"]))
canon = json.dumps(rows, sort_keys=True, separators=(",", ":"))
h = hashlib.sha256(canon.encode()).hexdigest()
json.dump(dict(pool=rows, sha256=h, note="canonical form: json.dumps(pool, sort_keys=True, separators=(',',':')); an entry that cannot be built is reported as 'not built', never replaced"), open("POOL.json", "w"), indent=1)
fams = {}
for r in rows: fams.setdefault(r["family"], set()).add(r["lineage"])
print(len(rows), "entries,", len(fams), "families,", sum(len(x) for x in fams.values()), "family-lineages, sha256", h)
