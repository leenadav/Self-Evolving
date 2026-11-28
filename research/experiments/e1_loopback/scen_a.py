import os, sys, subprocess, textwrap, time
from harness import Scenario, VENV, ENV, wait_tcp

def W(p, s): open(p, "w").write(textwrap.dedent(s))
U = "http://127.0.0.1:{P}"

def nginx_setup(ports):
    t = ports["T"]; os.makedirs(f"{t}/www", exist_ok=True)
    W(f"{t}/www/index.html", "<html><body>hello nginx</body></html>\n"); W(f"{t}/www/data.bin", "x" * 5000)
    W(f"{t}/nginx.conf", f"""
        daemon off; pid {t}/nginx.pid; error_log {t}/err.log; worker_processes 1;
        events {{ worker_connections 64; }}
        http {{ access_log off; client_body_temp_path {t}/b; proxy_temp_path {t}/p; fastcgi_temp_path {t}/f; uwsgi_temp_path {t}/u; scgi_temp_path {t}/s;
          server {{ listen 127.0.0.1:{ports['S']}; root {t}/www; location /post {{ return 200 "ok\\n"; }} }} }}""")
NGINX = ["/usr/sbin/nginx", "-c", "{T}/nginx.conf", "-p", "{T}"]

def ops_curl(base):
    return [("get", ["curl", "-s", base + "/"]), ("head", ["curl", "-sI", base + "/"]), ("404", ["curl", "-s", base + "/nope"]),
            ("post", ["curl", "-s", "-d", "a=1&b=2", base + "/post"]), ("range", ["curl", "-s", "-r", "0-99", base + "/data.bin"]),
            ("keepalive2", ["curl", "-s", base + "/", base + "/data.bin"]), ("put", ["curl", "-s", "-X", "PUT", "-d", "hello", base + "/post"])]

S = []
S.append(Scenario("HTTP/1.x", "curl 8.5.0", "curl 8.5.0", "8.5.0", "curl", NGINX, ops_curl(U), setup=nginx_setup, srv_impl="nginx"))
S.append(Scenario("HTTP/1.x", "wget 1.21.4", "wget 1.21.4", "1.21.4", "GPL-3+", NGINX,
    [("get", ["wget", "-q", "-O-", U + "/"]), ("404", ["wget", "-q", "-O-", U + "/nope"]), ("head", ["wget", "-q", "--spider", U + "/"]),
     ("post", ["wget", "-q", "-O-", "--post-data=a=1", U + "/post"]), ("two", ["wget", "-q", "-O-", U + "/", U + "/data.bin"]),
     ("header", ["wget", "-q", "-O-", "--header=X-Test: 1", U + "/"])], setup=nginx_setup, srv_impl="nginx"))
def pyhttp(P, body):
    import http.client
    c = http.client.HTTPConnection("127.0.0.1", int(P)); body(c); c.close()
def pyops():
    def g(path, method="GET", data=None, hdr=None):
        def f(ports):
            import http.client
            c = http.client.HTTPConnection("127.0.0.1", ports["P"]); c.request(method, path, data, hdr or {}); c.getresponse().read(); c.close()
        return f
    def ka(ports):
        import http.client
        c = http.client.HTTPConnection("127.0.0.1", ports["P"])
        for p in ("/", "/data.bin", "/nope"): c.request("GET", p); c.getresponse().read()
        c.close()
    return [("get", g("/")), ("head", g("/", "HEAD")), ("post", g("/post", "POST", "k=v", {"Content-Type": "application/x-www-form-urlencoded"})),
            ("keepalive3", ka), ("404", g("/nope")), ("hdr", g("/", hdr={"Accept": "*/*", "X-A": "b"}))]
S.append(Scenario("HTTP/1.x", "Python 3.13 http.client", "Python 3.13 http.client", "3.13", "PSF-2.0", NGINX, pyops(), setup=nginx_setup, srv_impl="nginx"))
S.append(Scenario("HTTP/1.x", "curl 8.5.0 vs python http.server", "curl 8.5.0", "8.5.0", "curl", ["python3", "-m", "http.server", "{S}", "--bind", "127.0.0.1"], ops_curl(U)[:5], setup=lambda p: None, srv_impl="Python 3.13 http.server"))

# HTTP/2 cleartext (h2c prior knowledge) against nginx
def nginx_h2c_setup(ports):
    nginx_setup(ports); t = ports["T"]
    s = open(f"{t}/nginx.conf").read().replace(f"listen 127.0.0.1:{ports['S']};", f"listen 127.0.0.1:{ports['S']} http2;")
    open(f"{t}/nginx.conf", "w").write(s)
H2 = ["curl", "-s", "--http2-prior-knowledge"]
S.append(Scenario("HTTP/2", "curl 8.5.0 h2c", "curl 8.5.0", "8.5.0", "curl", NGINX,
    [("get", H2 + [U + "/"]), ("head", H2 + ["-I", U + "/"]), ("post", H2 + ["-d", "a=1", U + "/post"]), ("404", H2 + [U + "/nope"]),
     ("multi", H2 + [U + "/", U + "/data.bin", U + "/nope"]), ("range", H2 + ["-r", "0-9", U + "/data.bin"])], setup=nginx_h2c_setup, srv_impl="nginx http2"))
def goh2c(ports):
    pass

# Redis
def redis_ops(P):
    c = lambda *a: ["redis-cli", "-p", "{P}"] + list(a)
    return [("ping", c("ping")), ("setget", c("set", "k", "v")), ("get", c("get", "k")), ("incr", c("incr", "n")), ("lpush", c("lpush", "l", "a", "b")),
            ("hset", c("hset", "h", "f", "1")), ("info", c("info", "server")), ("pipe", ["sh", "-c", "printf 'SET a 1\\nGET a\\nDEL a\\n' | redis-cli -p {P}"])]
S.append(Scenario("Redis (RESP)", "redis-cli 7.0.15", "redis-cli 7.0.15", "7.0.15", "BSD-3", ["redis-server", "--port", "{S}", "--bind", "127.0.0.1", "--save", "", "--dir", "{T}"], redis_ops(0), srv_impl="redis-server 7.0.15"))
def redispy(op):
    def f(ports):
        import subprocess
        subprocess.run([VENV, "-c", f"import redis;r=redis.Redis('127.0.0.1',{ports['P']});{op}"], timeout=20)
    return f
S.append(Scenario("Redis (RESP)", "redis-py 8 (P)", "redis-py 8", "8.2.0", "MIT", ["redis-server", "--port", "{S}", "--bind", "127.0.0.1", "--save", "", "--dir", "{T}"],
    [("ping", redispy("r.ping()")), ("setget", redispy("r.set('a',1);r.get('a')")), ("hash", redispy("r.hset('h','f','v');r.hgetall('h')")), ("pipeline", redispy("p=r.pipeline();p.set('x',1);p.incr('x');p.execute()")),
     ("pubsub", redispy("p=r.pubsub();p.subscribe('c');r.publish('c','m');p.get_message(timeout=1)")), ("zadd", redispy("r.zadd('z',{'a':1});r.zrange('z',0,-1)"))], srv_impl="redis-server 7.0.15"))

# Memcached
S.append(Scenario("Memcached", "memcached-tool", "memcached-tool", "1.6", "BSD-3", ["memcached", "-l", "127.0.0.1", "-p", "{S}", "-U", "0", "-u", "root"],
    [("stats", ["perl", "/usr/share/memcached/scripts/memcached-tool", "127.0.0.1:{P}", "stats"]), ("display", ["perl", "/usr/share/memcached/scripts/memcached-tool", "127.0.0.1:{P}", "display"]),
     ("settings", ["perl", "/usr/share/memcached/scripts/memcached-tool", "127.0.0.1:{P}", "settings"]), ("dump", ["perl", "/usr/share/memcached/scripts/memcached-tool", "127.0.0.1:{P}", "dump"]),
     ("sizes", ["perl", "/usr/share/memcached/scripts/memcached-tool", "127.0.0.1:{P}", "sizes"])], srv_impl="memcached 1.6"))
def pymc(op):
    def f(ports):
        subprocess.run([VENV, "-c", f"from pymemcache.client.base import Client;c=Client(('127.0.0.1',{ports['P']}));{op}"], timeout=20)
    return f
S.append(Scenario("Memcached", "pymemcache 4 (P)", "pymemcache 4.0.0", "4.0.0", "Apache-2.0", ["memcached", "-l", "127.0.0.1", "-p", "{S}", "-U", "0", "-u", "root"],
    [("set_get", pymc("c.set('k','v');c.get('k')")), ("incr", pymc("c.set('n','1');c.incr('n',2)")), ("delete", pymc("c.set('k','v');c.delete('k')")), ("multi", pymc("c.set_many({'a':1,'b':2});c.get_many(['a','b'])")),
     ("add_cas", pymc("c.add('x','1');c.gets('x')")), ("version", pymc("c.version()"))], srv_impl="memcached 1.6"))

# rsync daemon
def rsync_setup(ports):
    t = ports["T"]; os.makedirs(f"{t}/mod", exist_ok=True)
    for i in range(3): W(f"{t}/mod/f{i}.txt", f"file {i}\n" * 20)
    W(f"{t}/rsyncd.conf", f"pid file = {t}/r.pid\nlock file = {t}/r.lock\nuse chroot = no\nport = {ports['S']}\naddress = 127.0.0.1\n[m]\n path = {t}/mod\n read only = no\n uid = root\n gid = root\n")
R = ["rsync"]
S.append(Scenario("rsync daemon", "rsync 3.2", "rsync 3.2", "3.2.7", "GPL-3+", ["rsync", "--daemon", "--no-detach", "--config={T}/rsyncd.conf"],
    [("list", R + ["rsync://127.0.0.1:{P}/"]), ("listmod", R + ["rsync://127.0.0.1:{P}/m/"]), ("pull", R + ["-a", "rsync://127.0.0.1:{P}/m/", "{T}/dst/"]),
     ("dry", R + ["-an", "rsync://127.0.0.1:{P}/m/", "{T}/dst2/"]), ("push", ["sh", "-c", "echo up > {T}/up.txt; rsync -a {T}/up.txt rsync://127.0.0.1:{P}/m/"]),
     ("checksum", R + ["-ac", "rsync://127.0.0.1:{P}/m/f0.txt", "{T}/"])], setup=rsync_setup, srv_impl="rsync 3.2"))

# DICT
def dictd_setup(ports):
    t = ports["T"]
    import string
    B = string.ascii_uppercase + string.ascii_lowercase + string.digits + "+/"
    def b64(n):
        o = ""
        while True:
            o = B[n % 64] + o; n //= 64
            if not n: return o
    os.chmod(t, 0o755); data = b""; idx = ""
    for w, d in [("00-database-short", "small test dictionary"), ("hello", "hello\n a greeting"), ("world", "world\n the earth"), ("help", "help\n aid")]:
        e = (d + "\n").encode(); idx += f"{w}\t{b64(len(data))}\t{b64(len(e))}\n"; data += e
    open(f"{t}/small.dict", "wb").write(data); open(f"{t}/small.index", "w").write(idx)
    for f in ("small.dict", "small.index"): os.chmod(f"{t}/{f}", 0o644)
    W(f"{t}/dictd.conf", f"database small {{ data {t}/small.dict\n index {t}/small.index }}\n")
S.append(Scenario("DICT", "dict client", "dict (dict-client)", "1.13", "GPL-2", ["dictd", "-c", "{T}/dictd.conf", "-d", "nodetach", "-p", "{S}", "--listen-to", "127.0.0.1", "-L", "/dev/null", "-f"],
    [("status", ["dict", "-h", "127.0.0.1", "-p", "{P}", "-I"]), ("dbs", ["dict", "-h", "127.0.0.1", "-p", "{P}", "-D"]), ("strats", ["dict", "-h", "127.0.0.1", "-p", "{P}", "-S"]),
     ("define", ["dict", "-h", "127.0.0.1", "-p", "{P}", "hello"]), ("match", ["dict", "-h", "127.0.0.1", "-p", "{P}", "-m", "hel"]), ("curl", ["curl", "-s", "dict://127.0.0.1:{P}/d:hello"])],
    setup=dictd_setup, srv_impl="dictd 1.13.1"))

# Modbus/TCP
MBS = "import asyncio\nfrom pymodbus.server import ModbusTcpServer\nfrom pymodbus.simulator import SimData, SimDevice, DataType\n"
def mb_server(ports):
    code = MBS + f"""
dev=SimDevice(1,simdata=([SimData(0,count=100,datatype=DataType.BITS)],[SimData(0,count=100,datatype=DataType.BITS)],[SimData(0,count=100,datatype=DataType.REGISTERS)],[SimData(0,count=100,datatype=DataType.REGISTERS)]))
async def main():
    s=ModbusTcpServer(dev,address=('127.0.0.1',{ports['S']}));await s.serve_forever()
asyncio.run(main())"""
    return subprocess.Popen([VENV, "-c", code], cwd=ports["T"], stdout=open(ports["T"] + "/server.out", "w"), stderr=subprocess.STDOUT, start_new_session=True)
def mb(op):
    def f(ports):
        subprocess.run([VENV, "-c", f"from pymodbus.client import ModbusTcpClient as C;c=C('127.0.0.1',port={ports['P']});c.connect();{op};c.close()"], timeout=20, capture_output=True)
    return f
S.append(Scenario("Modbus/TCP", "pymodbus 3.16 (P)", "pymodbus 3.16", "3.16.2", "BSD-3-Clause", mb_server,
    [("read_hr", mb("c.read_holding_registers(0,count=4,device_id=1)")), ("write_reg", mb("c.write_register(1,42,device_id=1)")), ("write_coil", mb("c.write_coil(2,True,device_id=1)")),
     ("read_coils", mb("c.read_coils(0,count=8,device_id=1)")), ("write_multi", mb("c.write_registers(5,[1,2,3],device_id=1)")), ("read_input", mb("c.read_input_registers(0,count=2,device_id=1)"))], srv_impl="pymodbus 3.16"))

# ZeroMQ
def zserver(kind):
    def f(ports):
        code = f"""import zmq,time
c=zmq.Context();s=c.socket(zmq.{kind});s.bind('tcp://127.0.0.1:{ports['S']}')
while True:
    if '{kind}'=='REP': s.send(s.recv())
    elif '{kind}'=='PULL': s.recv()
    elif '{kind}'=='PUB':
        s.send_string('t hello');time.sleep(0.05)
    elif '{kind}'=='ROUTER':
        m=s.recv_multipart();s.send_multipart(m)
    elif '{kind}'=='PAIR': s.send(s.recv())"""
        return subprocess.Popen([VENV, "-c", code], cwd=ports["T"], stdout=open(ports["T"] + "/server.out", "w"), stderr=subprocess.STDOUT, start_new_session=True)
    return f
def zc(kind, body):
    def f(ports):
        subprocess.run([VENV, "-c", f"import zmq;c=zmq.Context();s=c.socket(zmq.{kind});s.setsockopt(zmq.LINGER,500);s.setsockopt(zmq.RCVTIMEO,2000);s.connect('tcp://127.0.0.1:{ports['P']}');{body}"], timeout=20, capture_output=True)
    return f
S.append(Scenario("ZeroMQ (ZMTP)", "pyzmq REQ/REP", "pyzmq 27", "27.3.0", "BSD-3", zserver("REP"), [("req1", zc("REQ", "s.send(b'hello');s.recv()")), ("req_multi", zc("REQ", "[ (s.send(b'x'*i),s.recv()) for i in (1,100,300)]")),
    ("req_empty", zc("REQ", "s.send(b'');s.recv()"))], srv_impl="pyzmq/libzmq"))
S.append(Scenario("ZeroMQ (ZMTP)", "pyzmq PUSH/PULL", "pyzmq 27", "27.3.0", "BSD-3", zserver("PULL"), [("push1", zc("PUSH", "s.send(b'job1')")), ("push_big", zc("PUSH", "s.send(b'z'*1000)")), ("push_multipart", zc("PUSH", "s.send_multipart([b'a',b'b'])")),
    ("push3", zc("PUSH", "[s.send(b'm%d'%i) for i in range(3)]")), ("push_empty", zc("PUSH", "s.send(b'')"))], srv_impl="pyzmq/libzmq"))
S.append(Scenario("ZeroMQ (ZMTP)", "pyzmq SUB", "pyzmq 27", "27.3.0", "BSD-3", zserver("PUB"), [("sub_t", zc("SUB", "s.setsockopt(zmq.SUBSCRIBE,b't');s.recv()")), ("sub_all", zc("SUB", "s.setsockopt(zmq.SUBSCRIBE,b'');s.recv()")),
    ("sub_x", zc("SUB", "s.setsockopt(zmq.SUBSCRIBE,b'x');s.poll(500)")), ("sub2", zc("SUB", "s.setsockopt(zmq.SUBSCRIBE,b't');s.setsockopt(zmq.SUBSCRIBE,b'u');s.recv()")), ("sub_t2", zc("SUB", "s.setsockopt(zmq.SUBSCRIBE,b't h');s.recv()"))], srv_impl="pyzmq/libzmq"))

# DRb (Ruby)
RB_SRV = "require 'drb/drb'; class F; def hi(n='x'); \"hi #{n}\"; end; def add(a,b); a+b; end; def echo(x); x; end; end; DRb.start_service('druby://127.0.0.1:%d', F.new); DRb.thread.join"
def drb_srv(ports):
    return subprocess.Popen(["ruby", "-e", RB_SRV % ports["S"]], cwd=ports["T"], stdout=open(ports["T"] + "/server.out", "w"), stderr=subprocess.STDOUT, start_new_session=True)
def drbc(body):
    def f(ports):
        subprocess.run(["ruby", "-e", f"require 'drb/drb'; DRb.start_service; o=DRbObject.new_with_uri('druby://127.0.0.1:{ports['P']}'); {body}"], timeout=20, capture_output=True)
    return f
S.append(Scenario("DRb (Ruby)", "Ruby 3.3.6 drb", "Ruby 3.3.6 drb", "3.3.6", "Ruby/BSD-2", drb_srv, [("hi", drbc("o.hi")), ("hi_arg", drbc("o.hi('bob')")), ("add", drbc("o.add(2,3)")), ("echo_arr", drbc("o.echo([1,2,{a: 'b'}])")),
    ("echo_str", drbc("o.echo('x'*300)")), ("missing", drbc("begin; o.nope; rescue => e; end"))], srv_impl="Ruby 3.3.6 drb"))
