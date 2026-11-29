#!/usr/bin/env python3
"""Development driver for the L5 arm on PUBLIC development seeds (not the counted run; the custody scorer is run by the key holder). For each task it writes a bundle
(engine.py, inputs/traffic.jsonl = the task's iid labels sample without labels), starts the ACQ-1 loopback oracle (cap 64), runs each policy and scores it with a stand-in
for the custody scorer: the report is correct if its line is within 3 lines of the decisive comparison T evaluates on the gap inputs (mode over the first 20 gap inputs)."""
import argparse, collections, json, os, subprocess, sys, tempfile, time
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
ENG = os.path.join(HERE, "..", "..", "..", "..", "engineering", "m3_generator")
sys.path.insert(0, ENG)
import generate as G
import l5_arm as ARM


def decisive_line(task):
    T = ARM.load_T(task.srcT)
    c = collections.Counter()
    for x in task.comp_pos[:20]:
        tr = T(x)[1]
        if tr:
            c[tr[-1][0]] += 1
    return c.most_common(1)[0][0] if c else None


def run_task(oracle, cond, stage, idx, seed, policies, kl):
    t = G.draw(cond, stage, idx, seed, "D")
    if t.beta_est < 0.01 or t.beta_est > 0.05:
        raise ValueError("Infeasible-beta: the ACQ-1 task range is beta in [1e-2, 5e-2]")
    d = tempfile.mkdtemp()
    os.makedirs(os.path.join(d, "inputs"))
    open(os.path.join(d, "engine.py"), "w").write(t.srcT)
    open(os.path.join(d, "inputs", "traffic.jsonl"), "w").write("\n".join(json.dumps({"id": "t%04d" % i, "hex": x.hex()}) for i, x in enumerate(t.labels_sample)) + "\n")
    truth = decisive_line(t)
    out = {"index": idx, "key": t.key, "beta_est": t.beta_est, "truth_line": truth, "policies": {}}
    for pol in policies:
        pf = os.path.join(d, "port_" + pol)
        p = subprocess.Popen([sys.executable, "-B", oracle, "--condition", cond, "--stage", str(stage), "--index", str(idx), "--seed", str(seed), "--cap", "64",
                              "--log", os.path.join(d, "calls_%s.jsonl" % pol), "--port-file", pf], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
        for _ in range(200):
            if os.path.exists(pf):
                break
            time.sleep(0.05)
        try:
            rep = ARM.run(d, int(open(pf).read()), pol, 64, kl)
        finally:
            try:
                ARM.query  # keep import used
                import socket
                c = socket.create_connection(("127.0.0.1", int(open(pf).read())), timeout=5); c.sendall(b'{"verb":"stop"}\n'); c.recv(10); c.close()
            except Exception:
                p.kill()
            p.wait(timeout=10)
        f = rep["found"]
        correct = bool(f and f["line"] is not None and truth is not None and abs(f["line"] - truth) <= 3)
        out["policies"][pol] = {"calls": f["call"] if f else None, "line": f["line"] if f else None, "correct": correct, "calls_to_correct": f["call"] if correct else None,
                                "queries_used": len(rep["calls_log"])}
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--oracle", required=True); ap.add_argument("--seed", type=int, default=5); ap.add_argument("--tasks", type=int, default=20)
    ap.add_argument("--kl", type=int, default=16); ap.add_argument("--out", required=True); ap.add_argument("--condition", default="E1")
    a = ap.parse_args()
    rows, idx = [], 0
    while len(rows) < a.tasks and idx < 12 * a.tasks:
        idx += 1
        try:
            rows.append(run_task(a.oracle, a.condition, 1, idx, a.seed, ("L", "A", "M"), a.kl))
        except Exception as e:
            if "Infeasible" in type(e).__name__ or "Infeasible-beta" in str(e):
                continue
            raise
        print(idx, rows[-1]["key"], round(rows[-1]["beta_est"], 4), {k: v["calls_to_correct"] for k, v in rows[-1]["policies"].items()}, flush=True)
    json.dump({"schema": "l5-dev/1", "seed": a.seed, "rows": rows}, open(a.out, "w"), indent=1)


if __name__ == "__main__":
    main()
