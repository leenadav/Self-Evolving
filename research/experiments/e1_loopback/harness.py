"""E1 loopback harness: real server, real client, recording relay in between. IPv4 loopback only.
Writes session bytes under CORPUS (outside the repository) and a manifest (sha256 per session) that is committed."""
import os, sys, json, time, socket, hashlib, base64, subprocess, tempfile, shutil, datetime, threading, signal
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from relay import TcpRelay, UdpRelay, Recorder, LOOP

CORPUS = os.environ.get("E1_CORPUS", "/tmp/e1/corpus")
MAXTURNS = 4
ENV = dict(os.environ, LD_LIBRARY_PATH="/opt/e1alt/root/usr/lib:/opt/e1alt/root/usr/lib/x86_64-linux-gnu:" + os.environ.get("LD_LIBRARY_PATH", ""))
VENV = "/tmp/e1/venv/bin/python3"

def free_port(kind=socket.SOCK_STREAM):
    s = socket.socket(socket.AF_INET, kind); s.bind((LOOP, 0)); p = s.getsockname()[1]; s.close(); return p

def wait_tcp(port, timeout=20):
    t = time.time() + timeout
    while time.time() < t:
        try: socket.create_connection((LOOP, port), timeout=0.5).close(); return True
        except OSError: time.sleep(0.2)
    return False

def turns_of(events):
    out = []
    for t, d, b in events:
        if out and out[-1]["dir"] == d: out[-1]["bytes"] += b
        else: out.append(dict(dir=d, t_ns=t, bytes=bytearray(b)))
    return out

class Scenario:
    """One (cluster, server implementation, client implementation) with a list of client operations.
    server: list of argv or callable(ports)->Popen; ops: list of (name, argv-with-{P} or callable(P)); udp: bool."""
    def __init__(self, cluster, impl, client_impl, version, licence, server, ops, udp=False, setup=None, ready=True, srv_impl="", env=None, settle=0.4, tcp_ready_port=None, ready_timeout=20, fixed=None, target_host=LOOP):
        self.__dict__.update(locals())

def run(sc, results, log):
    tmp = tempfile.mkdtemp(prefix="e1_")
    kind = socket.SOCK_DGRAM if sc.udp else socket.SOCK_STREAM
    ports = dict(S=free_port(kind), P=free_port(kind), T=tmp)
    ports["S2"] = free_port(); ports["S3"] = free_port()
    if sc.fixed: ports["P"], ports["S"] = sc.fixed
    proc = None; rec = Recorder(); relay = None
    try:
        if sc.setup: sc.setup(ports)
        sargs = lambda a: [x.format(**ports) if isinstance(x, str) else x for x in a]
        if callable(sc.server): proc = sc.server(ports)
        elif sc.server: proc = subprocess.Popen(sargs(sc.server), cwd=tmp, env=dict(ENV, **(sc.env or {})), stdout=open(f"{tmp}/server.out", "w"), stderr=subprocess.STDOUT, start_new_session=True)
        if not sc.udp and sc.ready:
            if not wait_tcp(ports["S"], sc.ready_timeout):
                log(f"  server not ready on {ports['S']}: {open(tmp+'/server.out').read()[-300:] if os.path.exists(tmp+'/server.out') else ''}"); return 0
        else: time.sleep(1.0)
        relay = (UdpRelay if sc.udp else TcpRelay)(ports["P"], ports["S"], rec, sc.target_host); relay.start()
        n = 0
        for name, cmd in sc.ops:
            if sc.udp: relay.cl = {}
            rec.drain()
            try:
                if callable(cmd): cmd(ports)
                else: subprocess.run(sargs(cmd), cwd=tmp, env=dict(ENV, **(sc.env or {})), capture_output=True, timeout=25, stdin=subprocess.DEVNULL)
            except Exception as e: log(f"  op {name}: {type(e).__name__}")
            time.sleep(sc.settle)
            sessions = relay.drain_sessions() if sc.udp else rec.drain()
            for s in sessions:
                if not s["events"]: continue
                n += save(sc, name, s, results)
        return n
    finally:
        if relay: relay.close()
        if proc:
            try: os.killpg(proc.pid, signal.SIGTERM)
            except Exception: pass
            time.sleep(0.3)
            try: os.killpg(proc.pid, signal.SIGKILL)
            except Exception: pass
        shutil.rmtree(tmp, ignore_errors=True)

def save(sc, op, s, results):
    ev = s["events"]; tr = turns_of(ev); full = len(tr)
    tr = tr[:MAXTURNS]
    first = {}
    for t in tr:
        first.setdefault(t["dir"], len(t["bytes"]))
    h = hashlib.sha256()
    for t in tr: h.update(f"{t['dir']}|{len(t['bytes'])}|".encode()); h.update(bytes(t["bytes"]))
    sha = h.hexdigest()
    row = dict(cluster=sc.cluster, impl=sc.impl, client=sc.client_impl, server=sc.srv_impl or sc.impl, version=sc.version, licence=sc.licence, peer="real",
               operation=op, conn=s["conn"], transport=s["transport"], turns=full, turns_kept=len(tr), first_c2s=first.get("c2s", 0), first_s2c=first.get("s2c", 0),
               bytes=sum(len(t["bytes"]) for t in tr), t_capture=datetime.datetime.utcnow().isoformat() + "Z", sha256=sha)
    d = f"{CORPUS}/{sc.cluster.replace('/', '_').replace(' ', '_')}"
    os.makedirs(d, exist_ok=True)
    fn = f"{d}/{sc.impl.replace('/', '_').replace(' ', '_')}__{op.replace('/', '_').replace(' ', '_')}__{s['conn']}.json"
    json.dump(dict(row=row, turns=[dict(dir=t["dir"], t_ns=t["t_ns"], b64=base64.b64encode(bytes(t["bytes"])).decode()) for t in tr]), open(fn, "w"))
    results.append(row)
    return 1

def main(scs, out="manifest.jsonl", only=None):
    results = []
    def log(m): print(m, flush=True)
    for sc in scs:
        if only and sc.cluster not in only: continue
        log(f"{sc.cluster} / {sc.impl}")
        try: n = run(sc, results, log)
        except Exception as e: log(f"  ERROR {type(e).__name__}: {e}"); n = 0
        log(f"  sessions: {n}")
    with open(out, "a") as f:
        for r in results: f.write(json.dumps(r) + "\n")
    return results
