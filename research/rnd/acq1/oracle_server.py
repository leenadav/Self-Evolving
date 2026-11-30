"""Loopback oracle server for ACQ-1, development only (M3 part D, public development seeds and tables).

  python3 -B oracle_server.py --condition E1 --stage 1 --index 3 --seed 11 --cap 64 --log calls.jsonl --port-file PORT

It answers one JSON line {"hex": "..."} per TCP connection on 127.0.0.1 with {"label": L, "n": N}. L is the correct
label from the public generator's reference engine for that development task, the same function that writes a bundle's
labels.json. The arm sees only the socket, never the generator, the key or any *.hidden file. Every call counts as cost
(MF12). The server refuses calls beyond --cap ({"error": "cap"}) and appends every call, with its answer, to --log.
That log is the cost record, and the scorer recomputes calls to site from it."""
import argparse
import json
import os
import socket
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
GEN = os.path.join(os.path.dirname(os.path.dirname(HERE)), "engineering", "m3_generator")


def main(argv=None):
    ap = argparse.ArgumentParser()
    for k in ("condition", "port-file", "log"):
        ap.add_argument("--" + k, required=True)
    for k in ("stage", "index", "seed", "cap"):
        ap.add_argument("--" + k, type=int, required=True)
    ap.add_argument("--gen", default=GEN, help="the m3_generator directory (default: this checkout's)")
    ap.add_argument("--relabel-share", type=float, default=None,
                    help="relabel mode of the generator (#220); the draw then also decorrelates dispatch, as discover.py does")
    a = ap.parse_args(argv)
    sys.path.insert(0, a.gen)
    import generate as G  # public generator, development part D only
    if a.relabel_share is None:
        task = G.draw(a.condition, a.stage, a.index, a.seed, "D")
    else:
        task = G.draw(a.condition, a.stage, a.index, a.seed, "D", relabel_share=a.relabel_share, decorrelate_dispatch=True)
    s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    s.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    s.bind(("127.0.0.1", 0))
    s.listen(8)
    with open(a.port_file + ".tmp", "w") as f:
        f.write(str(s.getsockname()[1]))
    os.replace(a.port_file + ".tmp", a.port_file)
    n = 0
    log = open(a.log, "a")
    while True:
        c, _ = s.accept()
        with c:
            data = b""
            while not data.endswith(b"\n") and len(data) < (1 << 20):
                b = c.recv(65536)
                if not b:
                    break
                data += b
            try:
                req = json.loads(data.decode())
            except ValueError:
                c.sendall(b'{"error":"bad request"}\n')
                continue
            if req.get("verb") == "stop":
                c.sendall(b'{"ok":true}\n')
                break
            if n >= a.cap:
                c.sendall(b'{"error":"cap"}\n')
                log.write(json.dumps({"refused": True, "n": n}) + "\n")
                log.flush()
                continue
            n += 1
            x = bytes.fromhex(req["hex"])
            label = task.fE(x)
            log.write(json.dumps({"n": n, "hex": req["hex"], "label": label}) + "\n")
            log.flush()
            c.sendall((json.dumps({"label": label, "n": n}) + "\n").encode())
    log.close()


def query(port, hex_, timeout=30):
    c = socket.create_connection(("127.0.0.1", port), timeout=timeout)
    try:
        c.sendall((json.dumps({"hex": hex_}) + "\n").encode())
        buf = b""
        while not buf.endswith(b"\n"):
            b = c.recv(65536)
            if not b:
                break
            buf += b
        return json.loads(buf.decode())
    finally:
        c.close()


def stop(port):
    c = socket.create_connection(("127.0.0.1", port), timeout=10)
    try:
        c.sendall(b'{"verb":"stop"}\n')
        c.recv(100)
    finally:
        c.close()


if __name__ == "__main__":
    main()
