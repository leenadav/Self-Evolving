#!/usr/bin/env python3
"""E1 step 1 (second pass): inventory of runnable (protocol family, implementation) pairs on IPv4 loopback, free software only.
Presence and versions were checked on this machine (software_verified.json, pypi_verified.json). NO traffic was generated or captured.
Everything else (first-message length bin, multi-message yield) is an expectation from the protocol, labelled [G] until E1 step 2 measures it.

Row = (family, implementation of the observed side) in a stratum. Observed side: client for c2s, server for s2c.
tier  : A = Ubuntu apt or already present; P = PyPI package installed in /tmp/e1/venv (free licence, listed in pypi_verified.json).
peer  : real = a real, different implementation answers on the other side (installed here); sink = a raw listener only records;
        stub = a project-owned canned peer (client bytes authentic, server bytes not).
len   : expected first-message bin [G]: S <64 B, M 64-127, L 128-255, X >=256.
sess  : 1 = first message only; rr = request/response pairs; hs = handshake with several flights; long = many messages.
session_peer: real when the multi-message session is produced against a real installed peer (never a stub).
risk  : setup risk for step 2: low (one command per side), med (config file, certificates or users), high (two daemons with
        distinct addresses, kernel or privileged features, or an unproven container limit).
cluster: independent cluster for the stop rule (conservative merge): WebSocket, IPP, gRPC/etcd -> parent HTTP; SOCKS4/5 -> SOCKS; NBSS -> SMB.
"""
import csv, json, collections

rows = []
def add(family, impls, side, tr, peer, ln, sess, risk, note="", tier="A", cluster=None, lic=""):
    for i in impls:
        rows.append(dict(tier=tier, family=family, cluster=cluster or family, impl=i, side=side, transport=tr, peer=peer, len_bin=ln, sess=sess,
                         session_peer=("n/a" if sess == "1" else ("real" if peer == "real" else "stub")), risk=risk, licence=lic, note=note))

HTTP_CL = ["curl 8.5.0", "wget 1.21.4", "Python 3.13 http.client", "requests 2.34 / urllib3", "httpx2 (h11)", "httplib2 0.20.4", "Go 1.24.7 net/http",
           "Node 22 http", "Ruby 3.3.6 net/http", "Perl 5.38 HTTP::Tiny", "PHP 8.3 streams", "OpenJDK 21 HttpClient", "Chromium 1243"]
HTTP_SRV = ["nginx", "apache2", "lighttpd", "caddy 2.6.2", "haproxy", "squid", "tinyproxy", "Python 3.13 http.server", "uvicorn+starlette (h11)", "Go net/http",
            "Node http", "JDK com.sun.net.httpserver", "PHP -S", "npm http-server", "npm serve", "Flask 3.1 (werkzeug)", "cupsd (IPP over HTTP)"]
# ===================== TCP client -> server =====================
add("HTTP/1.x", HTTP_CL, "c2s", "tcp", "real", "M", "long", "low", f"servers: {len(HTTP_SRV)} real HTTP servers installed; keep-alive and pipelining give many messages")
add("HTTP/1.x", ["nginx proxy_pass", "haproxy", "squid", "apache2 mod_proxy", "caddy reverse_proxy", "lighttpd mod_proxy", "tinyproxy"], "c2s", "tcp", "real", "M", "long", "med",
    "reverse proxies are HTTP clients to an upstream real server (client side authentic, config needed)")
add("WebSocket (HTTP Upgrade)", ["Chromium 1243", "Node 22 WebSocket (undici)", "websockets 15 (P)"], "c2s", "tcp", "real", "L", "long", "med",
    "real WebSocket server: aria2c --enable-rpc, or websockets/Twisted (P)", cluster="HTTP/1.x", )
add("IPP (HTTP/1.1)", ["ipptool (cups-ipp-utils)"], "c2s", "tcp", "real", "L", "rr", "med", "cupsd on loopback", cluster="HTTP/1.x")
add("HTTP/2", ["curl 8.5.0 (h2c)", "Go net/http (h2c)", "Node 22 http2", "nginx (h2c upstream)", "haproxy", "h2 4.4 (P)"], "c2s", "tcp", "real", "L", "long", "med",
    "servers: nginx, apache2, caddy, haproxy, hypercorn, Node, Go (cleartext h2c)")
add("gRPC", ["grpcio 1.85 (P)", "etcdctl 3.4 (Go grpc)", "grpcurl-less: Go grpc"], "c2s", "tcp", "real", "L", "long", "med",
    "etcd server and grpcio server are real gRPC peers", cluster="HTTP/2")
add("TLS", ["OpenSSL 3.0.13 s_client", "curl (OpenSSL)", "wget (GnuTLS)", "git (libcurl-gnutls)", "Python ssl", "Node tls", "Go crypto/tls", "OpenJDK JSSE",
            "Ruby openssl", "PHP openssl", "Chromium (BoringSSL)", "pyOpenSSL (P)", "stunnel4 client mode", "nginx upstream ssl", "haproxy ssl", "mbsync/isync (OpenSSL)"],
    "c2s", "tcp", "real", "X", "hs", "med", "ClientHello; real TLS servers: nginx, apache2, haproxy, stunnel4, caddy, s_server, dovecot, postfix, mosquitto")
add("FTP", ["curl", "wget", "lftp", "tnftp", "Python ftplib", "Perl Net::FTP", "Ruby net-ftp", "PHP ftp ext"], "c2s", "tcp", "real", "S", "long", "med",
    "servers: vsftpd, proftpd, pure-ftpd (alt install), pyftpdlib (P); users and chroot config")
add("SMTP", ["curl", "swaks", "msmtp", "Python smtplib", "Perl Net::SMTP", "Ruby net-smtp", "Go net/smtp", "OpenSSL -starttls smtp", "postfix smtp client", "exim4 smtp client"], "c2s", "tcp",
    "real", "S", "rr", "med", "servers: postfix, exim4 (alt), OpenSMTPD (alt), aiosmtpd (P)")
add("POP3", ["curl", "Python poplib", "Perl Net::POP3", "Ruby net-pop", "OpenSSL -starttls pop3", "fetchmail"], "c2s", "tcp", "real", "S", "rr", "med", "server: dovecot-pop3d; Twisted mail (P)")
add("IMAP", ["curl", "Python imaplib", "Ruby net-imap", "git imap-send", "OpenSSL -starttls imap", "isync mbsync", "fetchmail"], "c2s", "tcp", "real", "S", "long", "med", "server: dovecot-imapd")
add("NNTP", ["Perl Net::NNTP", "OpenSSL -starttls nntp"], "c2s", "tcp", "stub", "S", "rr", "low", "no real NNTP server could be installed (inn2 postinst failed, leafnode unusable): stub only")
add("MySQL", ["PHP mysqli/mysqlnd", "mariadb client 10.11", "PyMySQL (P)"], "c2s", "tcp", "real", "M", "long", "med", "server: mariadbd; client reply to the greeting")
add("PostgreSQL", ["libpq 16", "OpenSSL -starttls postgres", "asyncpg (P)", "psycopg2 (P)"], "c2s", "tcp", "real", "S", "long", "low", "server: postgresql-16")
add("Redis (RESP)", ["redis-cli 7.0.15", "PHP redis ext", "redis-py 8 (P)", "redis-server as replica (PSYNC)"], "c2s", "tcp", "real", "S", "long", "low", "server: redis-server")
add("Memcached", ["memcached-tool", "pymemcache (P)"], "c2s", "tcp", "real", "S", "rr", "low", "server: memcached (ASCII protocol)")
add("LDAP", ["curl (OpenLDAP 2.6)", "OpenJDK JNDI", "ldapsearch/ldapwhoami", "ldap3 (P)"], "c2s", "tcp", "real", "S", "rr", "med", "server: slapd 2.6.10 (config via slapadd)")
add("Telnet", ["curl", "telnet (netkit)", "Twisted telnet (P)"], "c2s", "tcp", "real", "S", "long", "med", "server: inetutils-telnetd via inetd/xinetd; login needs a user")
add("SSH", ["OpenSSH ssh 9.6", "dropbear dbclient", "libssh 0.10.6 (curl sftp)", "paramiko (P)", "asyncssh (P)"], "c2s", "tcp", "real", "S", "hs", "med",
    "servers: sshd, dropbear, tinysshd, paramiko, asyncssh; host keys and a key-based user")
add("Gopher", ["curl"], "c2s", "tcp", "real", "S", "1", "med", "server: gophernicus via xinetd")
add("RTSP", ["curl", "ffmpeg"], "c2s", "tcp", "real", "M", "rr", "med", "peer: ffmpeg -rtsp_flags listen (limited server)")
add("MQTT", ["curl", "mosquitto_pub/sub", "paho-mqtt 2.2 (P)", "amqtt (P)"], "c2s", "tcp", "real", "S", "long", "low", "servers: mosquitto, amqtt broker")
add("SMB", ["curl (smb)", "smbclient 4.19", "rpcclient", "impacket (P)"], "c2s", "tcp", "real", "L", "long", "med", "server: samba smbd; impacket smbserver (P)")
add("NetBIOS session (NBSS)", ["smbclient -p139"], "c2s", "tcp", "real", "S", "rr", "med", "smbd on 139 (privileged port: needs root or a redirect)", cluster="SMB")
add("RTMP", ["curl (librtmp)", "ffmpeg"], "c2s", "tcp", "real", "X", "hs", "med", "peer: ffmpeg -listen 1 (RTMP server)")
add("SOCKS4", ["curl --socks4"], "c2s", "tcp", "real", "S", "rr", "low", "server: ssh -D (OpenSSH speaks SOCKS4/4a/5)", cluster="SOCKS")
add("SOCKS5", ["curl --socks5", "OpenSSH ProxyCommand-less -D client", "Chromium --proxy-server=socks5"], "c2s", "tcp", "real", "S", "rr", "low", "server: ssh -D", cluster="SOCKS")
add("PROXY protocol v1", ["curl --haproxy-protocol", "haproxy send-proxy"], "c2s", "tcp", "real", "S", "1", "med", "peer: nginx listen proxy_protocol")
add("XMPP", ["OpenSSL -starttls xmpp", "slixmpp 1.18 (P)"], "c2s", "tcp", "real", "M", "long", "high", "server: prosody (VirtualHost, TLS certs, accounts)")
add("DICT", ["curl", "dict client"], "c2s", "tcp", "real", "S", "rr", "low", "server: dictd")
add("rsync daemon", ["rsync 3.2"], "c2s", "tcp", "real", "S", "long", "low", "rsync --daemon with a module")
add("BitTorrent peer wire", ["transmission-daemon", "aria2c"], "c2s", "tcp", "real", "M", "long", "med", "each is the other's peer on loopback; tracker needs an HTTP tracker (small script or none)")
add("X11", ["xdpyinfo", "xlsfonts", "xclock"], "c2s", "tcp", "real", "S", "rr", "low", "server: Xvfb -listen tcp (setup request 12 B then replies)")
add("IRC", ["irssi", "Twisted words (P)"], "c2s", "tcp", "real", "S", "long", "low", "server: ngircd; ircd-hybrid (alt, refuses root)")
add("BGP", ["bird 2.14", "exabgp 5 (P)"], "c2s", "tcp", "real", "S", "long", "high", "two daemons on different loopback addresses (127.0.0.2); OPEN, KEEPALIVE, UPDATE")
add("ZooKeeper", ["zkCli (Java)"], "c2s", "tcp", "real", "S", "long", "med", "server: zookeeper 3.9.1")
add("AMQP 0-9-1", ["pika 1.5 (P)"], "c2s", "tcp", "real", "S", "long", "high", "server: rabbitmq-server (Erlang boot, epmd, config)")
add("NATS", ["nats-py 2.17 (P)"], "c2s", "tcp", "real", "S", "long", "low", "server: nats-server 2.10")
add("iSCSI", ["iscsiadm (open-iscsi)"], "c2s", "tcp", "real", "L", "hs", "high", "server: tgtd; discovery works without a kernel initiator; needs privileges")
add("Modbus/TCP", ["pymodbus 3.16 (P)"], "c2s", "tcp", "real", "S", "long", "low", "pymodbus server (P)")
add("ZeroMQ (ZMTP)", ["pyzmq 27 (P)"], "c2s", "tcp", "real", "M", "hs", "low", "pyzmq peer; the 64 B greeting is exchanged both ways")
add("Thrift", ["thrift 0.25 (P)"], "c2s", "tcp", "real", "S", "long", "low", "thrift server (P)")
add("ONC RPC (portmap)", ["rpcinfo"], "c2s", "tcp", "real", "S", "rr", "low", "server: rpcbind (privileged port 111: needs root)")
add("Kerberos", ["kinit (MIT krb5)"], "c2s", "tcp", "real", "M", "rr", "high", "server: krb5kdc (realm database via kdb5_util)")
add("Syslog (TCP)", ["logger -T (util-linux)", "rsyslog omfwd", "syslog-ng network()"], "c2s", "tcp", "real", "M", "long", "med", "receivers: rsyslog imtcp, syslog-ng")
add("OpenVPN (TCP)", ["openvpn 2.6 client"], "c2s", "tcp", "real", "S", "hs", "high", "peer: openvpn server, static key or test PKI; may need a TUN device (--dev null avoids it)")
add("Git (git://)", ["git 2.43.0"], "c2s", "tcp", "real", "M", "rr", "low", "git-daemon")
add("Java RMI (JRMI)", ["OpenJDK 21 java.rmi"], "c2s", "tcp", "real", "S", "rr", "low", "")
add("DRb (Ruby)", ["Ruby 3.3.6 drb"], "c2s", "tcp", "real", "S", "long", "low", "")
add("D-Bus (TCP)", ["dbus-python 1.3.2", "PyGObject Gio"], "c2s", "tcp", "real", "S", "long", "low", "dbus-daemon tcp:host=127.0.0.1")
add("DNS (TCP)", ["dig +tcp", "kdig +tcp", "dnspython (P)"], "c2s", "tcp", "real", "S", "rr", "low", "servers: bind9, unbound, knot, nsd, dnsmasq (2-byte length prefix)", cluster="DNS")

# ===================== TCP server -> client (first server message) =====================
add("HTTP/1.x", HTTP_SRV + ["hypercorn 0.18 (P)", "aria2c RPC"], "s2c", "tcp", "real", "L", "long", "low", "first message is the response head; keep-alive gives many responses")
add("HTTP/2", ["Node http2 server", "Go h2c server", "nginx", "caddy", "haproxy", "apache2 mod_http2", "hypercorn (P)"], "s2c", "tcp", "real", "S", "long", "med", "server SETTINGS first")
add("gRPC", ["etcd 3.4", "grpcio server (P)"], "s2c", "tcp", "real", "S", "long", "med", "", cluster="HTTP/2")
add("TLS", ["OpenSSL s_server", "Python ssl", "Node tls", "Go crypto/tls", "OpenJDK JSSE", "Ruby openssl", "PHP stream ssl", "nginx", "apache2", "haproxy", "stunnel4", "caddy (Go)", "dovecot", "postfix", "mosquitto"],
    "s2c", "tcp", "real", "X", "hs", "med", "ServerHello..Finished flight; local self-signed certificate")
add("FTP", ["vsftpd", "proftpd", "pure-ftpd", "pyftpdlib (P)"], "s2c", "tcp", "real", "S", "long", "med", "220 banner is the first message")
add("SMTP", ["postfix", "exim4", "OpenSMTPD", "aiosmtpd (P)"], "s2c", "tcp", "real", "S", "rr", "med", "220 banner")
add("POP3", ["dovecot-pop3d"], "s2c", "tcp", "real", "S", "rr", "med", "+OK banner")
add("IMAP", ["dovecot-imapd"], "s2c", "tcp", "real", "M", "long", "med", "* OK [CAPABILITY ...] banner")
add("SSH", ["OpenSSH sshd", "dropbear", "tinysshd", "paramiko (P)", "asyncssh (P)"], "s2c", "tcp", "real", "S", "hs", "med", "version banner, then KEXINIT")
add("MySQL", ["mariadbd 10.11"], "s2c", "tcp", "real", "M", "long", "med", "server greeting")
add("PostgreSQL", ["postgresql-16"], "s2c", "tcp", "real", "S", "long", "low", "")
add("Redis (RESP)", ["redis-server 7.0.15"], "s2c", "tcp", "real", "S", "long", "low", "")
add("Memcached", ["memcached"], "s2c", "tcp", "real", "S", "rr", "low", "")
add("LDAP", ["slapd 2.6.10"], "s2c", "tcp", "real", "S", "rr", "med", "")
add("Telnet", ["inetutils-telnetd"], "s2c", "tcp", "real", "S", "long", "med", "option negotiation first")
add("MQTT", ["mosquitto", "amqtt (P)"], "s2c", "tcp", "real", "S", "long", "low", "CONNACK")
add("SMB", ["samba smbd", "impacket smbserver (P)"], "s2c", "tcp", "real", "M", "long", "med", "")
add("IRC", ["ngircd", "ircd-hybrid (alt)"], "s2c", "tcp", "real", "M", "long", "low", "")
add("XMPP", ["prosody"], "s2c", "tcp", "real", "L", "long", "high", "")
add("BGP", ["bird 2.14", "exabgp 5 (P)"], "s2c", "tcp", "real", "S", "long", "high", "OPEN")
add("ZooKeeper", ["zookeeper 3.9.1"], "s2c", "tcp", "real", "S", "long", "med", "")
add("AMQP 0-9-1", ["rabbitmq-server"], "s2c", "tcp", "real", "X", "long", "high", "Connection.Start")
add("NATS", ["nats-server 2.10"], "s2c", "tcp", "real", "L", "long", "low", "INFO is the first message (server speaks first)")
add("iSCSI", ["tgtd"], "s2c", "tcp", "real", "M", "hs", "high", "")
add("Modbus/TCP", ["pymodbus (P)"], "s2c", "tcp", "real", "S", "long", "low", "")
add("ZeroMQ (ZMTP)", ["pyzmq (P)"], "s2c", "tcp", "real", "M", "hs", "low", "")
add("Thrift", ["thrift (P)"], "s2c", "tcp", "real", "S", "long", "low", "")
add("rsync daemon", ["rsync 3.2"], "s2c", "tcp", "real", "S", "long", "low", "@RSYNCD banner")
add("DICT", ["dictd"], "s2c", "tcp", "real", "M", "rr", "low", "")
add("Gopher", ["gophernicus"], "s2c", "tcp", "real", "M", "1", "med", "")
add("X11", ["Xvfb"], "s2c", "tcp", "real", "L", "rr", "low", "")
add("BitTorrent peer wire", ["transmission", "aria2c"], "s2c", "tcp", "real", "M", "long", "med", "")
add("ONC RPC (portmap)", ["rpcbind"], "s2c", "tcp", "real", "S", "rr", "low", "")
add("Kerberos", ["krb5kdc"], "s2c", "tcp", "real", "L", "rr", "high", "")
add("SOCKS", ["OpenSSH ssh -D"], "s2c", "tcp", "real", "S", "rr", "low", "")
add("RTMP", ["ffmpeg -listen"], "s2c", "tcp", "real", "X", "hs", "med", "")
add("RFB (VNC)", ["TigerVNC on Xvfb"], "s2c", "tcp", "real", "S", "hs", "med", "'RFB 003.008' banner")
add("Git (git://)", ["git-daemon"], "s2c", "tcp", "real", "L", "rr", "low", "")
add("Java RMI (JRMI)", ["OpenJDK java.rmi registry"], "s2c", "tcp", "real", "S", "rr", "low", "")
add("DRb (Ruby)", ["Ruby drb server"], "s2c", "tcp", "real", "S", "long", "low", "")
add("D-Bus (TCP)", ["dbus-daemon"], "s2c", "tcp", "real", "S", "long", "low", "")
add("DNS (TCP)", ["bind9 named", "unbound", "knot", "nsd", "dnsmasq"], "s2c", "tcp", "real", "S", "rr", "low", "", cluster="DNS")

# ===================== UDP client -> server =====================
add("DNS", ["glibc resolver (getaddrinfo)", "Node c-ares", "Go net.Resolver", "Ruby Resolv", "JNDI DNS", "Chromium resolver", "dig", "kdig", "drill (ldns)", "dnspython (P)", "dnslib (P)", "aiodns (P)"],
    "c2s", "udp", "real", "S", "rr", "low", "servers: bind9, unbound, knot, nsd, dnsmasq")
add("NTP", ["chronyd", "ntpsec ntpd (alt)", "ntplib (P)"], "c2s", "udp", "real", "M", "rr", "med", "chronyd or ntpsec as the server; poll gives repeated exchanges")
add("SNMP", ["snmpget/snmpwalk 5.9", "pysnmp (P)"], "c2s", "udp", "real", "M", "rr", "low", "server: snmpd")
add("RADIUS", ["radclient"], "c2s", "udp", "real", "M", "rr", "med", "server: freeradius")
add("Kerberos", ["kinit"], "c2s", "udp", "real", "M", "rr", "high", "krb5kdc", cluster="Kerberos")
add("TFTP", ["curl", "tftp-hpa"], "c2s", "udp", "real", "S", "long", "med", "server: tftpd-hpa; RRQ then DATA/ACK")
add("Syslog (UDP)", ["Python SysLogHandler", "Go log/syslog", "logger (util-linux)", "rsyslog omfwd"], "c2s", "udp", "real", "M", "1", "low", "receivers: rsyslog imudp, syslog-ng")
add("STUN/TURN", ["Chromium", "stun-client 0.97"], "c2s", "udp", "real", "M", "rr", "med", "server: coturn")
add("QUIC", ["Chromium (forced QUIC)", "aioquic 1.9 (P)"], "c2s", "udp", "real", "X", "hs", "high", "servers: caddy (HTTP/3), aioquic (P)")
add("DTLS", ["OpenSSL s_client -dtls", "OpenJDK JSSE"], "c2s", "udp", "real", "L", "hs", "low", "s_server -dtls")
add("ONC RPC (portmap)", ["rpcinfo -u"], "c2s", "udp", "real", "S", "rr", "low", "rpcbind (privileged port)")
add("NetBIOS name (NBNS)", ["nmblookup"], "c2s", "udp", "real", "S", "rr", "med", "nmbd on 137 (privileged)")
add("IKEv2", ["strongSwan charon"], "c2s", "udp", "real", "X", "hs", "high", "two charon instances on distinct addresses and ports")
add("OpenVPN (UDP)", ["openvpn 2.6 client"], "c2s", "udp", "real", "S", "hs", "high", "peer: openvpn server")
add("CoAP", ["aiocoap 0.4 (P)"], "c2s", "udp", "real", "S", "rr", "low", "aiocoap server (P)")

for r in rows:
    r["tier"] = "P" if "(P)" in r["impl"] else r["tier"]
fields = ["tier", "family", "cluster", "impl", "side", "transport", "peer", "len_bin", "sess", "session_peer", "risk", "note"]
with open("inventory.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields, extrasaction="ignore"); w.writeheader(); w.writerows(rows)

def stratum(r): return f"{r['transport'].upper()} {r['side']}"
def summarise(rs):
    multi_real = [r for r in rs if r["sess"] in ("rr", "hs", "long") and r["session_peer"] == "real"]
    real = [r for r in rs if r["peer"] == "real"]
    cl = {r["cluster"] for r in rs}
    return dict(pairs=len(rs), distinct_families=len({r["family"] for r in rs}), independent_clusters=len(cl), pairs_real_peer=len(real), pairs_stub=sum(r["peer"] == "stub" for r in rs),
        clusters_real_peer=len({r["cluster"] for r in real}), len_bins=dict(collections.Counter(r["len_bin"] for r in rs)),
        clusters_ge64=len({r["cluster"] for r in rs if r["len_bin"] != "S"}), clusters_ge128=len({r["cluster"] for r in rs if r["len_bin"] in ("L", "X")}),
        clusters_ge256=len({r["cluster"] for r in rs if r["len_bin"] == "X"}),
        pairs_multi_real=len(multi_real), clusters_multi_real=len({r["cluster"] for r in multi_real}),
        clusters_multi_real_lowrisk=len({r["cluster"] for r in multi_real if r["risk"] == "low"}),
        clusters_low_risk=len({r["cluster"] for r in rs if r["risk"] == "low"}), clusters_low_or_med=len({r["cluster"] for r in rs if r["risk"] in ("low", "med")}))
summ = {}
for label, ok in (("all", lambda r: True), ("apt-only (no PyPI)", lambda r: r["tier"] == "A")):
    for s in ("TCP c2s", "TCP s2c", "UDP c2s"):
        summ[f"{label} {s}"] = summarise([r for r in rows if ok(r) and stratum(r) == s])
# cluster -> pair counts for the TCP c2s stratum, so the cluster list is reproducible
cl_tcp = collections.defaultdict(list)
for r in rows:
    if stratum(r) == "TCP c2s": cl_tcp[r["cluster"]].append(r["impl"])
summ["TCP c2s clusters"] = {k: len(v) for k, v in sorted(cl_tcp.items())}
json.dump(summ, open("inventory_summary.json", "w"), indent=1)
for k, v in summ.items(): print(k, v)
