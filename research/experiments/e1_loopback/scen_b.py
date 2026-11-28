import os, subprocess, textwrap, time, shutil
from harness import Scenario, VENV
def W(p, s): open(p, "w").write("\n".join(l.strip() for l in s.strip().splitlines()) + "\n")
S = []
Q = lambda **k: k

# ---- Java RMI registry ----
JAVA = """
import java.rmi.*; import java.rmi.registry.*; import java.rmi.server.*;
public class R {
  public interface Hello extends Remote { String hi() throws RemoteException; }
  public static class Impl extends UnicastRemoteObject implements Hello { public Impl(int p) throws RemoteException { super(p); } public String hi() { return "hi"; } }
  public static void main(String[] a) throws Exception {
    System.setProperty("java.rmi.server.hostname", "127.0.0.1");
    String m = a[0]; int port = Integer.parseInt(a[1]);
    if (m.equals("server")) { Registry r = LocateRegistry.createRegistry(port); r.rebind("hello", new Impl(Integer.parseInt(a[2]))); Thread.sleep(600000); }
    else { Registry r = LocateRegistry.getRegistry("127.0.0.1", port); String op = a[2];
      try {
        if (op.equals("list")) r.list();
        else if (op.equals("lookup")) r.lookup("hello");
        else if (op.equals("lookup_missing")) { try { r.lookup("nothing"); } catch (NotBoundException e) {} }
        else if (op.equals("bind")) { try { r.bind("b" + System.nanoTime(), new Impl(0)); } catch (Exception e) {} }
        else if (op.equals("rebind_unbind")) { r.rebind("tmp", new Impl(0)); r.unbind("tmp"); }
        else if (op.equals("lookup_call")) { ((Hello) r.lookup("hello")).hi(); }
      } catch (Exception e) {}
      System.exit(0); } } }
"""
def jrmi_setup(ports):
    t = ports["T"]; W(f"{t}/R.java", JAVA); subprocess.run(["javac", "-d", t, f"{t}/R.java"], cwd=t, capture_output=True, timeout=120)
def jrmi_srv(ports):
    return subprocess.Popen(["java", "-cp", ports["T"], "R", "server", str(ports["S"]), str(ports["S2"])], cwd=ports["T"], stdout=open(ports["T"] + "/server.out", "w"), stderr=subprocess.STDOUT, start_new_session=True)
def jc(op): return ["java", "-cp", "{T}", "R", "client", "{P}", op]
S.append(Scenario("Java RMI (JRMI)", "OpenJDK 21 java.rmi", "OpenJDK 21 java.rmi", "21", "GPL-2 CPE", jrmi_srv, [(o, jc(o)) for o in ("list", "lookup", "lookup_missing", "bind", "rebind_unbind", "lookup_call")], setup=jrmi_setup, srv_impl="OpenJDK 21 java.rmi registry", settle=0.6))

# ---- D-Bus over TCP ----
def dbus_setup(ports):
    t = ports["T"]
    W(f"{t}/bus.conf", f"""<!DOCTYPE busconfig PUBLIC "-//freedesktop//DTD D-Bus Bus Configuration 1.0//EN" "http://www.freedesktop.org/standards/dbus/1.0/busconfig.dtd">
      <busconfig><type>session</type><listen>tcp:host=127.0.0.1,port={ports['S']}</listen><auth>ANONYMOUS</auth><allow_anonymous/>
      <policy context="default"><allow send_destination="*" eavesdrop="true"/><allow eavesdrop="true"/><allow own="*"/><allow user="*"/></policy></busconfig>""")
def dbc(body):
    def f(ports):
        subprocess.run(["/usr/bin/python3.12", "-c", f"import dbus,dbus.connection\nc=dbus.connection.Connection('tcp:host=127.0.0.1,port={ports['P']}')\n{body}"], timeout=20, capture_output=True)
    return f
BUS = "o=c.get_object('org.freedesktop.DBus','/org/freedesktop/DBus')\ni=dbus.Interface(o,'org.freedesktop.DBus')\n"
S.append(Scenario("D-Bus (TCP)", "dbus-python 1.3.2", "dbus-python 1.3.2", "1.3.2", "MIT/AFL", ["dbus-daemon", "--nofork", "--config-file={T}/bus.conf"],
    [("hello", dbc("pass")), ("listnames", dbc(BUS + "i.ListNames()")), ("getid", dbc(BUS + "i.GetId()")), ("requestname", dbc(BUS + "i.RequestName('org.test.X',0)")),
     ("namehasowner", dbc(BUS + "i.NameHasOwner('org.freedesktop.DBus')")), ("introspect", dbc("o=c.get_object('org.freedesktop.DBus','/org/freedesktop/DBus')\no.Introspect(dbus_interface='org.freedesktop.DBus.Introspectable')"))],
    setup=dbus_setup, srv_impl="dbus-daemon"))

# ---- SSH ----
def ssh_setup(ports):
    t = ports["T"]; os.chmod(t, 0o755); os.makedirs("/run/sshd", exist_ok=True)
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", f"{t}/hostkey"], capture_output=True)
    subprocess.run(["ssh-keygen", "-q", "-t", "ed25519", "-N", "", "-f", f"{t}/id"], capture_output=True)
    shutil.copy(f"{t}/id.pub", f"{t}/authorized_keys"); os.chmod(f"{t}/authorized_keys", 0o600)
    W(f"{t}/sshd_config", f"Port {ports['S']}\nListenAddress 127.0.0.1\nHostKey {t}/hostkey\nAuthorizedKeysFile {t}/authorized_keys\nPermitRootLogin yes\nPasswordAuthentication no\nPidFile {t}/sshd.pid\nStrictModes no\nUsePAM no\n")
SSH = lambda *a: ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o", "LogLevel=ERROR", "-o", "BatchMode=yes", "-i", "{T}/id", "-p", "{P}", "root@127.0.0.1"] + list(a)
S.append(Scenario("SSH", "OpenSSH ssh 9.6", "OpenSSH ssh 9.6", "9.6p1", "BSD", ["/usr/sbin/sshd", "-D", "-e", "-f", "{T}/sshd_config"],
    [("true", SSH("true")), ("echo", SSH("echo hello")), ("uname", SSH("uname -a")), ("bigout", SSH("seq 1 2000")), ("exitcode", SSH("exit 3")), ("authfail", ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o", "BatchMode=yes", "-o", "PreferredAuthentications=password", "-p", "{P}", "root@127.0.0.1", "true"])],
    setup=ssh_setup, srv_impl="OpenSSH sshd 9.6"))
def drop_setup(ports):
    ssh_setup(ports); t = ports["T"]; subprocess.run(["dropbearkey", "-t", "ed25519", "-f", f"{t}/dkey"], capture_output=True)
S.append(Scenario("SSH", "OpenSSH client vs dropbear", "OpenSSH ssh 9.6", "9.6p1", "BSD", ["dropbear", "-F", "-E", "-s", "-p", "127.0.0.1:{S}", "-r", "{T}/dkey"],
    [("none", ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o", "BatchMode=yes", "-p", "{P}", "root@127.0.0.1", "true"]), ("version", ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o", "BatchMode=yes", "-o", "Ciphers=aes128-ctr", "-p", "{P}", "root@127.0.0.1", "true"]),
     ("kex2", ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o", "BatchMode=yes", "-o", "KexAlgorithms=curve25519-sha256", "-p", "{P}", "root@127.0.0.1", "true"]),
     ("key", ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o", "BatchMode=yes", "-i", "{T}/id", "-p", "{P}", "root@127.0.0.1", "true"]),
     ("mac", ["ssh", "-o", "StrictHostKeyChecking=no", "-o", "UserKnownHostsFile=/dev/null", "-o", "BatchMode=yes", "-o", "MACs=hmac-sha2-256", "-p", "{P}", "root@127.0.0.1", "true"])], setup=drop_setup, srv_impl="dropbear 2022.83"))

# ---- Telnet (inetutils telnetd under socat as the listener) ----
S.append(Scenario("Telnet", "telnet (netkit) vs inetutils telnetd", "telnet (netkit)", "0.17", "BSD", ["socat", "TCP-LISTEN:{S},bind=127.0.0.1,reuseaddr,fork", "EXEC:/usr/sbin/telnetd --debug --exec-login=/bin/cat"],
    [("plain", ["sh", "-c", "(sleep 1; printf 'hello\\r\\n'; sleep 1) | timeout 6 telnet 127.0.0.1 {P}"]), ("user", ["sh", "-c", "(sleep 1; printf 'x\\r\\n'; sleep 1) | timeout 6 telnet -l bob 127.0.0.1 {P}"]), ("eightbit", ["sh", "-c", "(sleep 1; printf 'x\\r\\n'; sleep 1) | timeout 6 telnet -8 127.0.0.1 {P}"]),
     ("noesc", ["sh", "-c", "(sleep 1; printf 'x\\r\\n'; sleep 1) | timeout 6 telnet -E 127.0.0.1 {P}"]), ("empty", ["sh", "-c", "(sleep 2) | timeout 4 telnet 127.0.0.1 {P}"]), ("ctrl", ["sh", "-c", "(sleep 1; printf 'a\\x03b\\r\\n'; sleep 1) | timeout 6 telnet 127.0.0.1 {P}"])], srv_impl="inetutils telnetd (socat listener)"))

# ---- Gopher (gophernicus under socat) ----
def gopher_setup(ports):
    t = ports["T"]; os.chmod(t, 0o755); os.makedirs(f"{t}/g", exist_ok=True); os.chmod(f"{t}/g", 0o755)
    W(f"{t}/g/file.txt", "gopher file\n"); W(f"{t}/g/gophermap", "iWelcome\t\t\t\n0A file\t/file.txt\t127.0.0.1\t70\n")
    os.chmod(f"{t}/g/file.txt", 0o644); os.chmod(f"{t}/g/gophermap", 0o644)
GO = lambda sel: ["sh", "-c", f"printf '{sel}\\r\\n' | timeout 5 nc 127.0.0.1 {{P}}"]
S.append(Scenario("Gopher", "netcat/curl vs gophernicus", "curl 8.5.0", "8.5.0", "curl", ["socat", "TCP-LISTEN:{S},bind=127.0.0.1,reuseaddr,fork", "EXEC:/usr/sbin/gophernicus -r {T}/g -h 127.0.0.1 -p {S}"],
    [("curl_root", ["curl", "-s", "gopher://127.0.0.1:{P}/"]), ("curl_file", ["curl", "-s", "gopher://127.0.0.1:{P}/0/file.txt"]), ("nc_root", GO("")), ("nc_file", GO("/file.txt")), ("nc_caps", GO("caps.txt")), ("nc_search", GO("/x\\tquery")), ("nc_missing", GO("/nonexist"))],
    setup=gopher_setup, srv_impl="gophernicus (socat listener)"))

# ---- MySQL (MariaDB) ----
def mysql_setup(ports):
    t = ports["T"]; os.chmod(t, 0o755)
    subprocess.run(["mariadb-install-db", "--user=root", f"--datadir={t}/data", "--auth-root-authentication-method=normal", "--skip-test-db"], capture_output=True, timeout=120)
MY = lambda sql: ["mariadb", "-h127.0.0.1", "-P{P}", "-uroot", "--protocol=tcp", "-e", sql]
S.append(Scenario("MySQL", "mariadb client 10.11", "mariadb client 10.11", "10.11", "GPL-2", ["mariadbd", "--user=root", "--datadir={T}/data", "--port={S}", "--bind-address=127.0.0.1", "--socket={T}/s.sock", "--skip-name-resolve", "--skip-grant-tables", "--pid-file={T}/m.pid"],
    [("select1", MY("select 1")), ("show_db", MY("show databases")), ("create", MY("create database t1; create table t1.a(i int); insert into t1.a values (1),(2)")), ("selectall", MY("select * from mysql.user limit 2")), ("version", MY("select version()")), ("bad_sql", MY("selec nope"))],
    setup=mysql_setup, srv_impl="mariadbd 10.11", settle=0.6))

# ---- SMTP (aiosmtpd server) ----
SMTPD = "import asyncio\nfrom aiosmtpd.controller import Controller\nclass H:\n    async def handle_DATA(self,s,se,e):\n        return '250 OK'\nc=Controller(H(),hostname='127.0.0.1',port=%d)\nc.start()\nimport time\ntime.sleep(600)"
def smtpd(ports):
    return subprocess.Popen([VENV, "-c", SMTPD % ports["S"]], cwd=ports["T"], stdout=open(ports["T"] + "/server.out", "w"), stderr=subprocess.STDOUT, start_new_session=True)
def sm(body):
    def f(ports):
        subprocess.run([VENV, "-c", f"import smtplib\ns=smtplib.SMTP('127.0.0.1',{ports['P']},timeout=8)\n{body}\ntry: s.quit()\nexcept Exception: pass"], timeout=20, capture_output=True)
    return f
MSG = "'From: a@x.org\\r\\nTo: b@y.org\\r\\nSubject: t\\r\\n\\r\\nbody\\r\\n'"
S.append(Scenario("SMTP", "Python 3.13 smtplib", "Python 3.13 smtplib", "3.13", "PSF-2.0", smtpd,
    [("ehlo", sm("s.ehlo()")), ("sendmail", sm(f"s.sendmail('a@x.org',['b@y.org'],{MSG})")), ("multi_rcpt", sm(f"s.sendmail('a@x.org',['b@y.org','c@y.org','d@y.org'],{MSG})")), ("noop_rset", sm("s.noop();s.rset()")),
     ("vrfy", sm("s.vrfy('bob')")), ("helo", sm("s.helo('myhost')"))], srv_impl="aiosmtpd 1.4.6"))
S.append(Scenario("SMTP", "curl 8.5.0", "curl 8.5.0", "8.5.0", "curl", smtpd,
    [("mail", ["sh", "-c", "printf 'Subject: x\\r\\n\\r\\nhi\\r\\n' | curl -s smtp://127.0.0.1:{P} --mail-from a@x.org --mail-rcpt b@y.org -T -"]), ("vrfy", ["curl", "-s", "smtp://127.0.0.1:{P}", "-X", "VRFY bob"]), ("expn", ["curl", "-s", "smtp://127.0.0.1:{P}", "-X", "EXPN list"]),
     ("rcpt2", ["sh", "-c", "printf 'x\\r\\n' | curl -s smtp://127.0.0.1:{P} --mail-from a@x.org --mail-rcpt b@y.org --mail-rcpt c@y.org -T -"]), ("helo", ["curl", "-s", "smtp://127.0.0.1:{P}/myhost", "-X", "NOOP"])], srv_impl="aiosmtpd 1.4.6"))

# ---- LDAP (slapd) ----
def ldap_setup(ports):
    t = ports["T"]; os.chmod(t, 0o755); os.makedirs(f"{t}/db", exist_ok=True)
    W(f"{t}/slapd.conf", f"""include /etc/ldap/schema/core.schema
        pidfile {t}/slapd.pid
        modulepath /usr/lib/ldap
        moduleload back_mdb
        database mdb
        suffix "dc=example,dc=com"
        rootdn "cn=admin,dc=example,dc=com"
        rootpw secret
        directory {t}/db
        index objectClass eq""")
    W(f"{t}/base.ldif", "dn: dc=example,dc=com\nobjectClass: top\nobjectClass: dcObject\nobjectClass: organization\no: ex\ndc: example\n\ndn: cn=u1,dc=example,dc=com\nobjectClass: person\ncn: u1\nsn: one\n")
    subprocess.run(["slapadd", "-f", f"{t}/slapd.conf", "-l", f"{t}/base.ldif"], capture_output=True)
LS = lambda *a: ["ldapsearch", "-x", "-H", "ldap://127.0.0.1:{P}"] + list(a)
S.append(Scenario("LDAP", "OpenLDAP ldap-utils 2.6", "OpenLDAP ldapsearch 2.6", "2.6.10", "OpenLDAP", ["slapd", "-f", "{T}/slapd.conf", "-h", "ldap://127.0.0.1:{S}/", "-d", "1"],
    [("rootdse", LS("-b", "", "-s", "base")), ("anon_search", LS("-b", "dc=example,dc=com")), ("bind_search", LS("-D", "cn=admin,dc=example,dc=com", "-w", "secret", "-b", "dc=example,dc=com", "(cn=u1)")),
     ("whoami", ["ldapwhoami", "-x", "-H", "ldap://127.0.0.1:{P}", "-D", "cn=admin,dc=example,dc=com", "-w", "secret"]), ("badbind", ["ldapwhoami", "-x", "-H", "ldap://127.0.0.1:{P}", "-D", "cn=admin,dc=example,dc=com", "-w", "wrong"]),
     ("add", ["sh", "-c", "printf 'dn: cn=u2,dc=example,dc=com\\nobjectClass: person\\ncn: u2\\nsn: two\\n' | ldapadd -x -H ldap://127.0.0.1:{P} -D cn=admin,dc=example,dc=com -w secret"]),
     ("compare", ["ldapcompare", "-x", "-H", "ldap://127.0.0.1:{P}", "-D", "cn=admin,dc=example,dc=com", "-w", "secret", "cn=u1,dc=example,dc=com", "sn:one"])], setup=ldap_setup, srv_impl="OpenLDAP slapd 2.6.10", env={"LD_LIBRARY_PATH": ""}))
