"""Recording relay for E1 loopback sessions (IPv4 loopback only; Python 3 stdlib).
It sits between a real client and a real server, forwards every byte unchanged and records (timestamp, direction, bytes) in arrival order.
It never alters, delays on purpose, or injects bytes. One TCP connection = one session record; for UDP one client address = one session."""
import socket, threading, time, select

LOOP = "127.0.0.1"

class Recorder:
    def __init__(self): self.lock = threading.Lock(); self.sessions = []
    def add(self, s):
        with self.lock: self.sessions.append(s)
    def drain(self):
        with self.lock: out, self.sessions = self.sessions, []
        return out

def _bind(kind, port):
    s = socket.socket(socket.AF_INET, kind); s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1); s.bind((LOOP, port)); return s

class TcpRelay(threading.Thread):
    def __init__(self, listen_port, target_port, rec, target_host=LOOP):
        super().__init__(daemon=True); self.lp, self.tp, self.th, self.rec = listen_port, target_port, target_host, rec
        self.srv = _bind(socket.SOCK_STREAM, listen_port); self.srv.listen(64); self.stop_flag = False; self.n = 0
    def run(self):
        self.srv.settimeout(0.2)
        while not self.stop_flag:
            try: c, _ = self.srv.accept()
            except socket.timeout: continue
            except OSError: return
            self.n += 1; threading.Thread(target=self.conn, args=(c, self.n), daemon=True).start()
    def conn(self, c, idx):
        ev = []; t0 = time.time_ns()
        try: s = socket.create_connection((self.th, self.tp), timeout=5)
        except OSError: c.close(); return
        socks = {c: "c2s", s: "s2c"}; other = {c: s, s: c}; open_ = {c, s}
        try:
            while open_:
                r, _, _ = select.select(list(open_), [], [], 8)
                if not r: break
                for x in r:
                    try: d = x.recv(65536)
                    except OSError: d = b""
                    if not d:
                        open_.discard(x)
                        try: other[x].shutdown(socket.SHUT_WR)
                        except OSError: pass
                        continue
                    ev.append((time.time_ns() - t0, socks[x], d))
                    try: other[x].sendall(d)
                    except OSError: open_.discard(x)
        finally:
            c.close(); s.close()
            self.rec.add(dict(conn=idx, transport="tcp", events=ev))
    def close(self): self.stop_flag = True; self.srv.close()

class UdpRelay(threading.Thread):
    def __init__(self, listen_port, target_port, rec, target_host=LOOP):
        super().__init__(daemon=True); self.rec = rec; self.tp, self.th = target_port, target_host
        self.srv = _bind(socket.SOCK_DGRAM, listen_port); self.stop_flag = False; self.cl = {}; self.t0 = time.time_ns(); self.peer = {}
    def run(self):
        self.srv.settimeout(0.2); ups = {}
        while not self.stop_flag:
            rl = [self.srv] + list(ups.values())
            try: r, _, _ = select.select(rl, [], [], 0.2)
            except (OSError, ValueError): return
            for x in r:
                if x is self.srv:
                    try: d, a = self.srv.recvfrom(65535)
                    except OSError: return
                    if a not in ups:
                        u = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); u.bind((LOOP, 0)); ups[a] = u
                    if a not in self.cl:
                        self.cl[a] = dict(conn=len(self.cl) + 1, transport="udp", events=[])
                    self.cl[a]["events"].append((time.time_ns() - self.t0, "c2s", d)); ups[a].sendto(d, self.peer.get(a, (self.th, self.tp)))
                else:
                    a = next(k for k, v in ups.items() if v is x)
                    try: d, src = x.recvfrom(65535)
                    except OSError: continue
                    if src != (self.th, self.tp): self.peer[a] = src  # follow a server that answers from a new port (TFTP transfer id)
                    if a not in self.cl: self.cl[a] = dict(conn=len(self.cl) + 1, transport="udp", events=[])
                    self.cl[a]["events"].append((time.time_ns() - self.t0, "s2c", d)); self.srv.sendto(d, a)
    def drain_sessions(self):
        out = list(self.cl.values()); self.cl = {}
        return out
    def close(self): self.stop_flag = True; self.srv.close()
