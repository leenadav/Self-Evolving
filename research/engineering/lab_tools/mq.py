#!/usr/bin/env python3
"""Loopback membership-query harness (lab netns lsrv/lcli, 10.77.0.0/24 only).
   python3 mq.py --server NTP/ntpsec/ntpdig [--setup]   < queries.jsonl  > answers.jsonl
Each stdin line: {"port":123,"proto":"udp","payload_hex":"...","timeout":2,"id":...}; optional {"restart":true} restarts the server (clean state).
Each answer echoes id, adds replies_hex, n_replies, ms, and a server_alive flag. Every query is appended to --log (JSONL) for the provenance/query-count record.
Servers are the lab's own scenario server commands (f_*.py REG); never anything outside netns lsrv. Sealed capture is not involved: no dumpcap runs here."""
import sys, os, json, time, argparse, subprocess, signal
sys.path.insert(0, "/tmp/lab")
def main():
    ap = argparse.ArgumentParser(); ap.add_argument("--server", required=True, help="scenario name; its server command is used"); ap.add_argument("--setup", action="store_true")
    ap.add_argument("--log", default="/tmp/lab/mq/queries.log.jsonl"); ap.add_argument("--list", action="store_true"); ap.add_argument("--budget", type=int, default=0, help="max queries (0 = unlimited)")
    a = ap.parse_args()
    import lab
    mods = [m[:-3] for m in os.listdir("/tmp/lab") if m.startswith("f_") and m.endswith(".py")]
    import sc
    for m in sorted(mods): __import__(m)
    if a.list:
        for k in sc.REG: print(k)
        return
    if a.setup or "lsrv" not in subprocess.run(["ip", "netns", "list"], capture_output=True, text=True).stdout: lab.setup()
    s = sc.REG[a.server]; wait = s["kw"].get("srv_wait", 2)
    def start():
        p = lab.ns_popen("lsrv", s["server_cmd"]); time.sleep(wait); return p
    srv = start()
    wk = subprocess.Popen(["ip", "netns", "exec", "lcli", sys.executable, "/tmp/lab/mq/mq_worker.py"], stdin=subprocess.PIPE, stdout=subprocess.PIPE, text=True)
    n = 0; lg = open(a.log, "a")
    try:
        for line in sys.stdin:
            line = line.strip()
            if not line: continue
            q = json.loads(line)
            if q.get("restart"):
                lab.killp(srv); time.sleep(0.5); srv = start(); print(json.dumps({"id": q.get("id"), "restarted": True}), flush=True); continue
            if a.budget and n >= a.budget: print(json.dumps({"id": q.get("id"), "ok": False, "error": "query budget exhausted"}), flush=True); continue
            n += 1; wk.stdin.write(json.dumps(q) + "\n"); wk.stdin.flush()
            ans = json.loads(wk.stdout.readline()); ans["id"] = q.get("id"); ans["server_alive"] = srv.poll() is None; ans["n"] = n
            lg.write(json.dumps({"t": round(time.time(), 3), "server": a.server, "q": q, "a": ans}) + "\n"); lg.flush()
            print(json.dumps(ans), flush=True)
    finally:
        wk.terminate(); lab.killp(srv)
if __name__ == "__main__": main()
