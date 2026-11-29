#!/usr/bin/env python3
"""Runs inside netns lcli. Reads JSON lines, sends ONE request, writes JSON lines. Loopback lab only: dst must be 10.77.0.1."""
import sys, json, socket, time, binascii
ALLOWED = "10.77.0.1"
def query(q):
    dst = q.get("dst", ALLOWED)
    if dst != ALLOWED: return {"ok": False, "error": "refused: dst outside lab"}
    port = int(q["port"]); proto = q.get("proto", "udp"); to = float(q.get("timeout", 2.0))
    data = binascii.unhexlify(q["payload_hex"]); recv_max = int(q.get("recv_max", 4096))
    t0 = time.time(); resp = []
    try:
        if proto == "udp":
            s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM); s.settimeout(to)
            if q.get("src_port"): s.bind(("10.77.0.2", int(q["src_port"])))
            s.sendto(data, (dst, port))
            end = t0 + to
            while True:
                s.settimeout(max(0.01, end - time.time()))
                try: d, _ = s.recvfrom(recv_max)
                except socket.timeout: break
                resp.append(d.hex())
                if len(resp) >= int(q.get("max_replies", 1)) or time.time() >= end: break
        elif proto == "tcp":
            s = socket.create_connection((dst, port), timeout=to); s.settimeout(to)
            if data: s.sendall(data)
            try:
                d = s.recv(recv_max)
                if d: resp.append(d.hex())
            except socket.timeout: pass
            s.close()
        else: return {"ok": False, "error": "bad proto"}
    except Exception as e:
        return {"ok": False, "error": repr(e)[:120], "ms": round((time.time() - t0) * 1000, 1)}
    return {"ok": True, "replies_hex": resp, "n_replies": len(resp), "ms": round((time.time() - t0) * 1000, 1)}
for line in sys.stdin:
    line = line.strip()
    if not line: continue
    try: out = query(json.loads(line))
    except Exception as e: out = {"ok": False, "error": repr(e)[:120]}
    sys.stdout.write(json.dumps(out) + "\n"); sys.stdout.flush()
