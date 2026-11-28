#!/usr/bin/env python3
"""E1 step 1: inventory of runnable (protocol family, implementation) pairs on IPv4 loopback with free software.
Presence and versions were checked on this machine (no traffic generated or captured). Everything else (first-message
length bin, multi-message yield) is an expectation from the protocol and is labelled [G] until E1 step 2 measures it.

needs: real = a real peer implementation answers (tier A, installed); sink = the client speaks first and a raw listener only records;
       stub = the peer must greet first, answered by a project-owned canned greeting (the client side is authentic, the server side is not).
len bin (expected first message, [G]): S <64 B, M 64-127, L 128-255, X >=256.
sess (multi-message yield, [G]): '1' only the first message; 'rr' request/response pairs (>=2 client messages possible with a real peer or a scripted stub);
       'hs' handshake with several flights; 'long' sessions of many messages (keep-alive, pipelining, bulk).
"""
import csv, json, collections, sys

A = "A"  # installed here
rows = []
def add(family, impl, side, tr, needs, lb, sess, note="", tier=A, lic=""):
    rows.append(dict(family=family, impl=impl, side=side, transport=tr, needs=needs, len_bin=lb, sess=sess, note=note, tier=tier, licence=lic))

def many(family, impls, side, tr, needs, lb, sess, note="", lic=""):
    for i in impls:
        add(family, i, side, tr, needs, lb, sess, note, A, lic)

# ---- TCP client -> server (the stratum the plan's stop rule counts) ----
many("HTTP/1.x", ["curl 8.5.0", "wget 1.21.4", "Python 3.13 http.client", "requests 2.34 / urllib3 2.8", "httpx2 2.13 (h11)", "httplib2 0.20.4",
      "Go 1.24.7 net/http", "Node 22.23.5 http", "Ruby 3.3.6 net/http", "Perl 5.38 HTTP::Tiny", "PHP 8.3 streams", "OpenJDK 21 HttpClient", "Chromium 1243"],
     "c2s", "tcp", "sink", "M", "long", "keep-alive, pipelining, POST bodies, Range, auth, cookies: many messages per connection with a real server (Tier A has 8)")
for i, lb in [("Chromium 1243 (WebSocket)", "L"), ("Node 22 WebSocket (undici)", "L")]:
    add("WebSocket (HTTP Upgrade)", i, "c2s", "tcp", "sink", lb, "long", "first message is the HTTP Upgrade request; frames follow with a real server (none installed: Tier B)")
many("HTTP/2", ["curl 8.5.0 (h2c prior knowledge)", "Go 1.24.7 net/http (unencrypted h2)", "Node 22 http2"], "c2s", "tcp", "sink", "L", "long",
     "connection preface + SETTINGS first; streams follow with a real server")
many("TLS", ["OpenSSL 3.0.13 s_client", "curl 8.5.0 (OpenSSL)", "wget 1.21.4 (GnuTLS)", "git 2.43 (libcurl-gnutls)", "Python 3.13 ssl", "Node 22 tls",
      "Go 1.24.7 crypto/tls", "OpenJDK 21 JSSE", "Ruby 3.3.6 openssl", "PHP 8.3 openssl", "Chromium 1243 (BoringSSL)"], "c2s", "tcp", "sink", "X", "hs",
     "ClientHello; with a real TLS server the handshake has 2-3 flights per direction, then application data (see HTTP). Stacks: OpenSSL x6, GnuTLS x2, Go, JSSE, BoringSSL")
for fam, impls, lb in [
    ("FTP", ["curl 8.5.0", "wget 1.21.4", "Python ftplib", "Perl Net::FTP", "Ruby net-ftp 0.3.4", "PHP 8.3 ftp ext"], "S"),
    ("SMTP", ["curl 8.5.0", "Python smtplib", "Perl Net::SMTP", "Ruby net-smtp 0.4.0.1", "Go 1.24.7 net/smtp", "OpenSSL 3.0.13 -starttls smtp"], "S"),
    ("POP3", ["curl 8.5.0", "Python poplib", "Perl Net::POP3", "Ruby net-pop 0.1.2", "OpenSSL 3.0.13 -starttls pop3"], "S"),
    ("IMAP", ["curl 8.5.0", "Python imaplib", "Ruby net-imap 0.4.9.1", "git 2.43 imap-send", "OpenSSL 3.0.13 -starttls imap"], "S"),
    ("NNTP", ["Perl Net::NNTP", "OpenSSL 3.0.13 -starttls nntp"], "S"),
    ("MySQL", ["PHP 8.3 mysqli/mysqlnd"], "M"),
]:
    many(fam, impls, "c2s", "tcp", "stub", lb, "rr", "server greets first; the c2s first message is the client's reply, so a project-owned greeting stub is needed (no real server installed; Tier B has one). Command/response sessions of several messages are scriptable with the stub")
add("DICT", "curl 8.5.0", "c2s", "tcp", "stub", "S", "rr", "server banner first (stub)")
many("LDAP", ["curl 8.5.0 (OpenLDAP 2.6.10)", "OpenJDK 21 JNDI"], "c2s", "tcp", "sink", "S", "rr", "BindRequest first; search/unbind follow only with a server (none installed)")
add("Telnet", "curl 8.5.0", "c2s", "tcp", "sink", "S", "rr", "option negotiation; a stub would be needed for more")
add("SSH", "libssh 0.10.6 via curl sftp/scp", "c2s", "tcp", "stub", "S", "hs", "version banner first, KEXINIT after the server banner (stub gives 2-3 client messages; no real server installed)")
add("Gopher", "curl 8.5.0", "c2s", "tcp", "sink", "S", "1", "one selector line")
add("RTSP", "curl 8.5.0", "c2s", "tcp", "sink", "M", "rr", "OPTIONS/DESCRIBE; more with a stub")
add("MQTT", "curl 8.5.0", "c2s", "tcp", "sink", "S", "rr", "CONNECT then SUBSCRIBE/PUBLISH after CONNACK (stub)")
add("SMB", "curl 8.5.0 (smb)", "c2s", "tcp", "sink", "L", "rr", "Negotiate first; Session Setup after the response (stub)")
add("RTMP", "curl 8.5.0 (librtmp 2.3)", "c2s", "tcp", "sink", "X", "hs", "C0+C1 handshake (1537 B), C2 after S0S1S2 (stub)")
add("SOCKS4", "curl 8.5.0", "c2s", "tcp", "sink", "S", "rr", "request; payload after the reply (stub)")
add("SOCKS5", "curl 8.5.0", "c2s", "tcp", "sink", "S", "rr", "method selection, then request after the reply (stub)")
add("PROXY protocol v1 (HAProxy)", "curl 8.5.0 --haproxy-protocol", "c2s", "tcp", "sink", "S", "1", "header line then the HTTP request")
add("XMPP", "OpenSSL 3.0.13 -starttls xmpp", "c2s", "tcp", "sink", "M", "rr", "stream header first (stub for more)")
many("PostgreSQL", ["libpq 16 (psql, pgbench, pg_dump)", "OpenSSL 3.0.13 -starttls postgres (SSLRequest)"], "c2s", "tcp", "real", "S", "long",
     "postgresql-16 server installed: startup, auth, simple and extended queries, COPY: many messages; replication protocol via pg_basebackup/pg_receivewal")
many("Redis (RESP)", ["redis-cli 7.0.15 (hiredis)", "PHP 8.3 redis ext", "redis-server 7.0.15 as replica (PSYNC)"], "c2s", "tcp", "real", "S", "long",
     "pipelining, pub/sub, transactions, replication stream")
add("Git (git://)", "git 2.43.0", "c2s", "tcp", "real", "M", "rr", "git-daemon installed: upload-pack negotiation (want/have), receive-pack; multi-flight")
add("Java RMI (JRMI)", "OpenJDK 21 java.rmi", "c2s", "tcp", "real", "S", "rr", "handshake then call/return messages; JMX-over-RMI too")
add("DRb (Ruby)", "Ruby 3.3.6 drb 2.2.0", "c2s", "tcp", "real", "S", "long", "length-prefixed Marshal call/return pairs")
many("D-Bus (TCP)", ["dbus-python 1.3.2 (libdbus)", "PyGObject 3.48 Gio"], "c2s", "tcp", "real", "S", "long", "dbus-daemon over tcp:host=127.0.0.1: SASL auth then Hello and method calls")
# ---- TCP server -> client (first server message) ----
many("HTTP/1.x", ["Python 3.13 http.server", "uvicorn 0.54 + starlette (h11)", "Go 1.24.7 net/http", "Node 22 http", "OpenJDK 21 com.sun.net.httpserver",
      "PHP 8.3 built-in server (php -S)", "npm http-server 14.1.1 (Node http)", "npm serve 14.2.6 (Node http)"], "s2c", "tcp", "real", "L", "long",
     "first server message is the response head after the client's request; keep-alive gives many responses")
many("HTTP/2", ["Node 22 http2 server", "Go 1.24.7 net/http (unencrypted h2)"], "s2c", "tcp", "real", "S", "long", "server preface (SETTINGS) then frames")
many("TLS", ["OpenSSL 3.0.13 s_server", "Python 3.13 ssl", "Node 22 tls", "Go 1.24.7 crypto/tls", "OpenJDK 21 JSSE (keytool keystore)", "Ruby 3.3.6 openssl", "PHP 8.3 stream ssl"],
     "s2c", "tcp", "real", "X", "hs", "ServerHello..Finished flight (self-signed certificate made locally with openssl or keytool)")
add("PostgreSQL", "postgresql-16 server", "s2c", "tcp", "real", "S", "long", "first message is a one-byte SSL reply or an Authentication request")
add("Redis (RESP)", "redis-server 7.0.15", "s2c", "tcp", "real", "S", "long", "first message is a reply to the client's command")
add("Git (git://)", "git-daemon 2.43.0", "s2c", "tcp", "real", "L", "rr", "ref advertisement after the request line")
add("Java RMI (JRMI)", "OpenJDK 21 java.rmi registry", "s2c", "tcp", "real", "S", "rr", "ProtocolAck then returns")
add("DRb (Ruby)", "Ruby 3.3.6 drb server", "s2c", "tcp", "real", "S", "long", "reply messages")
add("RFB (VNC)", "TigerVNC x0tigervncserver on Xvfb", "s2c", "tcp", "real", "S", "hs", "'RFB 003.008' banner first, then security and init messages; framebuffer updates give long sessions")
add("D-Bus (TCP)", "dbus-daemon (tcp:host=127.0.0.1)", "s2c", "tcp", "real", "S", "long", "auth replies, then messages")
# ---- UDP client -> server ----
many("DNS", ["glibc stub resolver (getaddrinfo: Python, curl, wget, PHP)", "Node 22 c-ares", "Go 1.24.7 net.Resolver", "Ruby 3.3.6 Resolv", "OpenJDK 21 JNDI DNS", "Chromium 1243 built-in resolver"],
     "c2s", "udp", "sink", "S", "rr", "one query per datagram; a stub answer gives retries and follow-ups (qtype variety), not long sessions")
add("TFTP", "curl 8.5.0", "c2s", "udp", "sink", "S", "rr", "RRQ/WRQ; DATA/ACK exchange with a stub")
add("STUN (WebRTC ICE)", "Chromium 1243", "c2s", "udp", "sink", "M", "rr", "binding requests repeat; a stub reply moves ICE on")
add("QUIC", "Chromium 1243 (forced QUIC to 127.0.0.1)", "c2s", "udp", "sink", "X", "hs", "Initial (>=1200 B) then retransmissions; no real HTTP/3 server installed")
many("DTLS", ["OpenSSL 3.0.13 s_client -dtls", "OpenJDK 21 JSSE (SSLEngine DTLS)"], "c2s", "udp", "real", "L", "hs", "ClientHello, HelloVerifyRequest cookie round trip, flights (openssl s_server -dtls is a real peer)")
many("Syslog (UDP)", ["Python 3.13 logging.SysLogHandler", "Go 1.24.7 log/syslog"], "c2s", "udp", "sink", "M", "1", "one datagram per message")
add("DTLS", "OpenSSL 3.0.13 s_server -dtls", "s2c", "udp", "real", "S", "hs", "HelloVerifyRequest")

# ---- Tier B: obtainable from the PyPI index (reachable from this sandbox; index checked, nothing installed or licence-reviewed) ----
B = "B"
def b(family, impl, side, tr, needs, lb, sess, lic, note=""):
    add(family, impl, side, tr, needs, lb, sess, note or "not installed; PyPI index reachable", B, lic)
b("FTP", "pyftpdlib 2.2.0 (server)", "s2c", "tcp", "real", "S", "long", "MIT")
b("SMTP", "aiosmtpd 1.4.6 (server)", "s2c", "tcp", "real", "S", "rr", "Apache-2.0")
b("SSH", "paramiko 5.1.0 (client and server)", "c2s", "tcp", "real", "S", "hs", "LGPL-2.1")
b("SSH", "paramiko 5.1.0 (client and server)", "s2c", "tcp", "real", "S", "hs", "LGPL-2.1")
b("Modbus/TCP", "pymodbus 3.16.2 (client and server)", "c2s", "tcp", "real", "S", "long", "BSD-3")
b("WebSocket", "websockets 17.4 (client and server)", "c2s", "tcp", "real", "L", "long", "BSD-3")
b("gRPC (HTTP/2)", "grpcio 1.85.4", "c2s", "tcp", "real", "L", "long", "Apache-2.0")
b("Thrift", "thrift 0.25.0", "c2s", "tcp", "real", "S", "long", "Apache-2.0")
b("ZeroMQ (ZMTP)", "pyzmq 27.3.0 (libzmq)", "c2s", "tcp", "real", "S", "long", "BSD-3 (libzmq LGPL-3)")
b("MQTT", "paho-mqtt 2.2.0 client + amqtt 0.12.2 broker", "c2s", "tcp", "real", "S", "long", "EPL-2.0/EDL-1.0 and MIT")
b("IRC", "Twisted 26.10 (words/irc)", "c2s", "tcp", "real", "S", "long", "MIT")
b("Telnet", "Twisted 26.10", "c2s", "tcp", "real", "S", "long", "MIT")
b("IMAP / POP3 / SMTP servers", "Twisted 26.10 mail", "s2c", "tcp", "real", "S", "long", "MIT")
b("SMB / MSRPC", "impacket 0.13.1 (client and server)", "c2s", "tcp", "real", "L", "long", "custom Apache-1.1-based; licence needs review")
b("LDAP", "ldap3 2.9.1 (client)", "c2s", "tcp", "sink", "S", "rr", "LGPL-3")
b("Memcached", "pymemcache 4.0.0 (client)", "c2s", "tcp", "sink", "S", "rr", "Apache-2.0")
b("SNMP", "pysnmp 7.1.34 (agent and manager)", "c2s", "udp", "real", "M", "rr", "BSD-2")
b("NTP", "ntplib 0.4.0 (client)", "c2s", "udp", "sink", "S", "1", "MIT")
b("DNS", "dnslib 0.9.26 / dnspython 2.9.2 (server and client)", "c2s", "udp", "real", "S", "rr", "MIT / ISC")

licences = {  # upstream licences of the installed software (not re-verified against each package's copyright file)
 "curl": "curl (MIT-style)", "wget": "GPL-3+ with OpenSSL exception", "OpenSSL": "Apache-2.0", "Python": "PSF-2.0", "Go": "BSD-3", "Node": "MIT",
 "Ruby": "Ruby / BSD-2", "Perl": "Artistic / GPL", "PHP": "PHP-3.01", "OpenJDK": "GPL-2 with Classpath exception", "Chromium": "BSD-3 (and bundled)",
 "redis": "BSD-3 (7.0.x)", "postgresql": "PostgreSQL licence", "git": "GPL-2", "TigerVNC": "GPL-2+", "dbus": "AFL-2.1 / GPL-2+", "libssh": "LGPL-2.1",
}
def lic(impl):
    for k, v in licences.items():
        if k.lower() in impl.lower(): return v
    for k in ("libpq", "psql"):
        if k in impl.lower(): return licences["postgresql"]
    if "uvicorn" in impl or "httpx" in impl or "requests" in impl or "httplib2" in impl or "http-server" in impl or "serve " in impl: return "BSD/MIT/Apache (upstream)"
    return "see tier"
for r in rows:
    if not r["licence"]: r["licence"] = lic(r["impl"])

REAL_SESSION_FAMS = {"HTTP/1.x", "HTTP/2", "TLS", "PostgreSQL", "Redis (RESP)", "Git (git://)", "Java RMI (JRMI)", "DRb (Ruby)", "D-Bus (TCP)", "DTLS", "RFB (VNC)"}
for r in rows:  # which peer would produce a multi-message session: a real installed peer, or a project-owned stub (client-side bytes stay authentic)
    if r["sess"] == "1": r["session_peer"] = "n/a"
    elif r["tier"] == "A": r["session_peer"] = "real" if r["family"] in REAL_SESSION_FAMS else "stub"
    else: r["session_peer"] = "real (tier B)" if r["needs"] == "real" else "stub"
CLUSTER = {"WebSocket (HTTP Upgrade)": "HTTP/1.x", "WebSocket": "HTTP/1.x", "SOCKS4": "SOCKS", "SOCKS5": "SOCKS"}
for r in rows: r["cluster"] = CLUSTER.get(r["family"], r["family"])
fields = ["tier", "family", "cluster", "impl", "side", "transport", "needs", "len_bin", "sess", "session_peer", "licence", "note"]
with open("inventory.csv", "w", newline="") as f:
    w = csv.DictWriter(f, fieldnames=fields); w.writeheader(); w.writerows(rows)

def stratum(r): return f"{r['transport'].upper()} {r['side']}"
summ = {}
for tier_set, label in ((["A"], "A"), (["A", "B"], "A+B")):
    for s in ("TCP c2s", "TCP s2c", "UDP c2s"):
        rs = [r for r in rows if r["tier"] in tier_set and stratum(r) == s]
        fams = sorted({r["family"] for r in rs})
        real_fams = sorted({r["family"] for r in rs if r["needs"] == "real"})
        # "authentic pairs" = both sides are real software we run: needs real, or needs sink (client speaks first, the sink only records)
        auth = [r for r in rs if r["needs"] in ("real", "sink")]
        multi = [r for r in rs if r["sess"] in ("rr", "hs", "long")]
        multi_real = [r for r in rs if r["sess"] in ("rr", "hs", "long") and r["session_peer"].startswith("real")]
        bins = collections.Counter(r["len_bin"] for r in rs)
        summ[f"{label} {s}"] = dict(pairs=len(rs), distinct_families=len(fams), independent_clusters=len({r["cluster"] for r in rs}), pairs_real_peer=sum(r["needs"] == "real" for r in rs),
            pairs_sink=sum(r["needs"] == "sink" for r in rs), pairs_stub=sum(r["needs"] == "stub" for r in rs),
            families_with_real_peer=len(real_fams), expected_len_bins=dict(bins),
            pairs_ge64=sum(r["len_bin"] != "S" for r in rs), pairs_ge128=sum(r["len_bin"] in ("L", "X") for r in rs), pairs_ge256=sum(r["len_bin"] == "X" for r in rs),
            pairs_multi_message=len(multi), clusters_multi_message_real_session_peer=len({r["cluster"] for r in multi_real}), pairs_multi_message_real_session_peer=len(multi_real),
            families_multi_message=len({r["family"] for r in multi}), families_multi_message_real_session_peer=len({r["family"] for r in multi_real}))
json.dump(summ, open("inventory_summary.json", "w"), indent=1)
for k, v in summ.items(): print(k, v)
