import os, subprocess, shutil, time
from harness import Scenario, VENV
def W(p, s): open(p, "w").write("\n".join(l.strip() for l in s.strip().splitlines()) + "\n")
S = []
D = lambda *a: ["dig", "+time=2", "+tries=1", "@127.0.0.1", "-p", "{P}"] + list(a)
S.append(Scenario("DNS", "dig 9.18", "dig 9.18", "9.18", "MPL-2.0", ["dnsmasq", "-k", "--port={S}", "--listen-address=127.0.0.1", "--bind-interfaces", "--no-resolv", "--no-hosts", "--address=/example.test/10.1.2.3", "--txt-record=example.test,hello", "--mx-host=example.test,mail.example.test,10", "--user=root"],
    [("a", D("example.test", "A")), ("aaaa", D("example.test", "AAAA")), ("mx", D("example.test", "MX")), ("txt", D("example.test", "TXT")), ("any", D("example.test", "ANY")), ("chaos", D("version.bind", "TXT", "CH")), ("nxdomain", D("nope.invalid", "A")), ("edns", D("+bufsize=4096", "+dnssec", "example.test", "A")), ("noedns", D("+noedns", "example.test", "A"))], udp=True, srv_impl="dnsmasq"))
S.append(Scenario("DNS", "kdig (knot-dnsutils)", "kdig", "3.3", "GPL-3", ["dnsmasq", "-k", "--port={S}", "--listen-address=127.0.0.1", "--bind-interfaces", "--no-resolv", "--no-hosts", "--address=/example.test/10.1.2.3", "--user=root"],
    [("a", ["kdig", "@127.0.0.1", "-p", "{P}", "example.test", "A"]), ("aaaa", ["kdig", "@127.0.0.1", "-p", "{P}", "example.test", "AAAA"]), ("ns", ["kdig", "@127.0.0.1", "-p", "{P}", "example.test", "NS"]), ("noedns", ["kdig", "@127.0.0.1", "-p", "{P}", "+noedns", "example.test", "A"]), ("cookie", ["kdig", "@127.0.0.1", "-p", "{P}", "+cookie", "example.test", "A"])], udp=True, srv_impl="dnsmasq"))

def snmp_setup(ports):
    t = ports["T"]; W(f"{t}/snmpd.conf", "rocommunity public 127.0.0.1\nrwcommunity private 127.0.0.1\nsysLocation lab\nsysContact x@y\n")
SN = lambda c, *a: [c, "-t", "2", "-r", "0", "-c", "public"] + list(a)
S.append(Scenario("SNMP", "net-snmp 5.9 tools", "net-snmp 5.9", "5.9.4", "BSD", ["snmpd", "-f", "-C", "-c", "{T}/snmpd.conf", "-Lo", "-p", "{T}/snmpd.pid", "udp:127.0.0.1:{S}"],
    [("get_v2c", SN("snmpget", "-v2c", "127.0.0.1:{P}", "1.3.6.1.2.1.1.1.0")), ("get_v1", SN("snmpget", "-v1", "127.0.0.1:{P}", "1.3.6.1.2.1.1.5.0")), ("getnext", SN("snmpgetnext", "-v2c", "127.0.0.1:{P}", "1.3.6.1.2.1.1")),
     ("walk", SN("snmpwalk", "-v2c", "127.0.0.1:{P}", "1.3.6.1.2.1.1")), ("bulk", SN("snmpbulkget", "-v2c", "-Cn1", "-Cr3", "127.0.0.1:{P}", "1.3.6.1.2.1.1")),
     ("set", ["snmpset", "-t", "2", "-r", "0", "-v2c", "-c", "private", "127.0.0.1:{P}", "1.3.6.1.2.1.1.6.0", "s", "lab2"]), ("badcomm", ["snmpget", "-t", "1", "-r", "0", "-v2c", "-c", "wrong", "127.0.0.1:{P}", "1.3.6.1.2.1.1.1.0"])], setup=snmp_setup, udp=True, srv_impl="net-snmp snmpd"))

def tftp_setup(ports):
    t = ports["T"]; os.chmod(t, 0o777); os.makedirs(f"{t}/root", exist_ok=True); os.chmod(f"{t}/root", 0o777)
    open(f"{t}/root/small.txt", "w").write("tftp small file\n"); open(f"{t}/root/big.bin", "wb").write(os.urandom(2000)); os.chmod(f"{t}/root/small.txt", 0o666); os.chmod(f"{t}/root/big.bin", 0o666)
    open(f"{t}/root/up.txt", "w").close(); os.chmod(f"{t}/root/up.txt", 0o666)
TS = ["/usr/sbin/in.tftpd", "-4", "-L", "--address", "127.0.0.1:{S}", "-s", "{T}/root", "-c", "-u", "root"]
S.append(Scenario("TFTP", "tftp-hpa client", "tftp-hpa", "5.2", "BSD", TS,
    [("get_small", ["tftp", "127.0.0.1", "{P}", "-c", "get", "small.txt", "{T}/o1"]), ("get_big", ["tftp", "127.0.0.1", "{P}", "-c", "get", "big.bin", "{T}/o2"]), ("get_missing", ["tftp", "127.0.0.1", "{P}", "-c", "get", "nothing", "{T}/o3"]),
     ("put", ["sh", "-c", "echo up > {T}/u.txt; tftp 127.0.0.1 {P} -c put {T}/u.txt up.txt"]), ("binary", ["tftp", "127.0.0.1", "{P}", "-m", "binary", "-c", "get", "small.txt", "{T}/o4"]), ("blksize", ["tftp", "127.0.0.1", "{P}", "-c", "get", "big.bin", "{T}/o5"])],
    setup=tftp_setup, udp=True, srv_impl="tftpd-hpa", settle=0.8))
S.append(Scenario("TFTP", "curl 8.5.0", "curl 8.5.0", "8.5.0", "curl", TS,
    [("get", ["curl", "-s", "tftp://127.0.0.1:{P}/small.txt"]), ("get_big", ["curl", "-s", "tftp://127.0.0.1:{P}/big.bin"]), ("missing", ["curl", "-s", "tftp://127.0.0.1:{P}/none"]), ("put", ["sh", "-c", "echo x | curl -s -T - tftp://127.0.0.1:{P}/up.txt"]), ("blk", ["curl", "-s", "--tftp-blksize", "512", "tftp://127.0.0.1:{P}/big.bin"])],
    setup=tftp_setup, udp=True, srv_impl="tftpd-hpa", settle=0.8))

def rsys_setup(ports):
    t = ports["T"]; W(f"{t}/rsyslog.conf", f"""module(load=\"imudp\")
        module(load=\"imtcp\")
        input(type=\"imudp\" port=\"{ports['S']}\" address=\"127.0.0.1\")
        input(type=\"imtcp\" port=\"{ports['S']}\" address=\"127.0.0.1\")
        *.* {t}/out.log""")
RS = ["rsyslogd", "-n", "-f", "{T}/rsyslog.conf", "-i", "{T}/rs.pid"]
LG = lambda *a: ["logger", "-d", "-n", "127.0.0.1", "-P", "{P}"] + list(a)
def pylog(ports):
    subprocess.run(["python3", "-c", f"import logging,logging.handlers as h;l=logging.getLogger('x');l.setLevel(10);l.addHandler(h.SysLogHandler(('127.0.0.1',{ports['P']})));l.info('py msg');l.error('py err')"], timeout=15)
S.append(Scenario("Syslog (UDP)", "logger (util-linux)", "logger util-linux", "2.39", "BSD", RS,
    [("plain", LG("hello world")), ("prio", LG("-p", "local3.err", "boom")), ("tag", LG("-t", "mytag", "tagged")), ("pid", LG("-i", "pid msg")), ("rfc5424", LG("--rfc5424", "five")), ("rfc3164", LG("--rfc3164", "three")), ("py", pylog)], setup=rsys_setup, udp=True, srv_impl="rsyslog 8.2312"))
LT = lambda *a: ["logger", "-T", "-n", "127.0.0.1", "-P", "{P}"] + list(a)
S.append(Scenario("Syslog (TCP)", "logger -T (util-linux)", "logger util-linux", "2.39", "BSD", RS,
    [("plain", LT("hello world")), ("prio", LT("-p", "local3.err", "boom")), ("tag", LT("-t", "mytag", "tagged")), ("rfc5424", LT("--rfc5424", "five")), ("multi", ["sh", "-c", "printf 'a\\nb\\nc\\n' | logger -T -n 127.0.0.1 -P {P}"]), ("long", LT("x" * 600))], setup=rsys_setup, srv_impl="rsyslog 8.2312"))

CS = ["coap-server-notls", "-A", "127.0.0.1", "-p", "{S}"]
CCl = lambda m, path, *a: ["coap-client-notls", "-m", m] + list(a) + ["coap://127.0.0.1:{P}" + path]
S.append(Scenario("CoAP", "libcoap 4.3 client", "libcoap coap-client 4.3", "4.3.4", "BSD-2", CS,
    [("get_time", CCl("get", "/time")), ("wkc", CCl("get", "/.well-known/core")), ("put", CCl("put", "/time", "-e", "x")), ("post", CCl("post", "/time", "-e", "y")), ("notfound", CCl("get", "/none")), ("block", CCl("get", "/time", "-b", "16")), ("con_noresp", CCl("get", "/time", "-N"))],
    udp=True, srv_impl="libcoap coap-server 4.3"))

def chrony_setup(ports):
    t = ports["T"]; W(f"{t}/chrony.conf", f"port {ports['S']}\nbindaddress 127.0.0.1\nallow 127.0.0.1\nlocal stratum 10\ncmdport 0\nrtcsync\ndriftfile {t}/drift\nlogdir {t}\n")
def ntpc(v):
    def f(ports): subprocess.run(["/tmp/e1/venv/bin/python3", "-c", f"import ntplib;ntplib.NTPClient().request('127.0.0.1',version={v},port={ports['P']},timeout=3)"], timeout=15, capture_output=True)
    return f
S.append(Scenario("NTP", "ntplib 0.4", "ntplib 0.4.0", "0.4.0", "MIT", ["chronyd", "-d", "-x", "-u", "root", "-f", "{T}/chrony.conf", "-p"] if False else ["chronyd", "-d", "-x", "-u", "root", "-f", "{T}/chrony.conf"],
    [("v3", ntpc(3)), ("v4", ntpc(4)), ("v2", ntpc(2)), ("v1", ntpc(1)), ("v3b", ntpc(3))] + [("chronyd_q", ["chronyd", "-Q", "-x", "-u", "root", "server 127.0.0.1 port {P} iburst minsamples 1 maxsamples 1"])], setup=chrony_setup, udp=True, srv_impl="chrony", settle=1.0))

STUNC = lambda *a: ["stun", "127.0.0.1", "-p", "{P}"] + list(a)
S.append(Scenario("STUN/TURN", "stun-client 0.97", "stun-client", "0.97", "GPL-2", ["turnserver", "-n", "--no-auth", "--listening-ip=127.0.0.1", "--listening-port={S}", "--no-tls", "--no-dtls", "--no-cli", "--no-tcp-relay", "--log-file=/dev/null", "--pidfile={T}/t.pid", "--userdb={T}/u.db"],
    [("basic", STUNC()), ("v", STUNC("-v")), ("vv", STUNC("-v", "-v")), ("src", STUNC("-i", "127.0.0.1")), ("utils", ["turnutils_stunclient", "-p", "{P}", "127.0.0.1"]), ("utils_f", ["turnutils_stunclient", "-p", "{P}", "-f", "127.0.0.1"]), ("utils_c", ["turnutils_stunclient", "-p", "{P}", "-c", "127.0.0.1"]), ("utils_n", ["turnutils_stunclient", "-p", "{P}", "-n", "1", "127.0.0.1"]), ("uclient", ["timeout", "8", "turnutils_uclient", "-p", "{P}", "-n", "1", "-m", "1", "-l", "10", "-y", "127.0.0.1"]), ("uclient_auth", ["timeout", "8", "turnutils_uclient", "-p", "{P}", "-u", "bob", "-w", "pw", "-n", "1", "-m", "1", "-l", "10", "127.0.0.1"]), ("uclient_perm", ["timeout", "8", "turnutils_uclient", "-p", "{P}", "-n", "1", "-m", "1", "-l", "10", "-e", "127.0.0.1", "127.0.0.1"])], udp=True, srv_impl="coturn 4.6.1"))

def radius_setup(ports): os.chmod(ports["T"], 0o755)
RC = lambda typ, attrs: ["sh", "-c", f"printf '{attrs}' | radclient -x -t 2 -r 1 127.0.0.1:{{P}} {typ} testing123"]
S.append(Scenario("RADIUS", "radclient (freeradius-utils)", "radclient 3.2", "3.2.5", "GPL-2", ["freeradius", "-f", "-i", "127.0.0.1", "-p", "{S}", "-d", "/etc/freeradius/3.0", "-l", "stdout"],
    [("auth", RC("auth", "User-Name = bob, User-Password = hello")), ("auth2", RC("auth", "User-Name = alice, User-Password = x, NAS-IP-Address = 127.0.0.1")), ("auth_nas", RC("auth", "User-Name = bob, User-Password = hello, NAS-Port = 5, Service-Type = Login-User")),
     ("status", RC("status", "Message-Authenticator = 0x00")), ("acct", RC("acct", "User-Name = bob, Acct-Status-Type = Start, Acct-Session-Id = 1")), ("auth_long", RC("auth", "User-Name = " + "u" * 60 + ", User-Password = p"))], udp=True, srv_impl="freeradius 3.2", settle=0.8))
