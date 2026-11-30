#!/usr/bin/env python3
"""L5 fixed-policy acquisition arm (independently agent-authored). Python 3.9, standard library only, no LLM.
Interface: the ACQ-1 loopback oracle (one JSON line {"hex": ...} per TCP connection on 127.0.0.1, reply {"label": L|null, "n": calls} or {"error": "cap"}; 1 cost unit per answered query).
The arm sees only: the bundle directory (engine.py = T, inputs/traffic.jsonl lines {"id","hex"}), the oracle's port file, and a cap. It never sees a generator, key or hidden file.
Policies (fixed, declared before any counted run; the same order of sources and the same per-source budget for every task):
  L   labels only: oracle queries on the traffic inputs in file order                                  (passive labels, cost 1 each)
  A   active only: oracle queries on the traffic inputs where T abstains (T returns None) first, then the rest, each group in file order
  M   mixed: the first KL queries as in L, then as in A for the rest of the cap (skipping inputs already asked); KL = 16 by default
Stop: at the first oracle disagreement with T (a label different from T's output) the arm reports the site: the line of the LAST comparison that T evaluated on that input
(first-failure tracing, rebuilt here; static reads and T runs are free and are not counted). Cap 64 calls; the report is
{"schema": "acq1-report/1", "budget": cap, "found": {"call": n, "line": engine.py line} | null, "policy": ..., "calls_log": [...]}."""
import argparse, ast, json, os, socket, sys


class _Probe(ast.NodeTransformer):
    def visit_Compare(self, node):
        self.generic_visit(node)
        call = ast.Call(func=ast.Name(id="__p", ctx=ast.Load()), args=[ast.Constant(node.lineno), node], keywords=[])
        return ast.copy_location(call, node)


def load_T(src):
    """(classify, tracer): tracer(x) -> (label, [(line, result), ...]) for T's comparisons in evaluation order."""
    tree = ast.fix_missing_locations(_Probe().visit(ast.parse(src)))
    trace = []

    def p(line, val):
        trace.append((line, bool(val)))
        return val
    ns = {"__p": p}
    exec(compile(tree, "<T>", "exec"), ns)
    fn = ns["classify"]

    def run(x):
        trace.clear()
        try:
            out = fn(x)
        except Exception:
            out = "__error__"
        return out, list(trace)
    return run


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


def order_inputs(policy, inputs, outs, kl):
    idx = list(range(len(inputs)))
    absent = [i for i in idx if outs[i] is None]
    rest = [i for i in idx if outs[i] is not None]
    if policy == "L":
        return idx
    if policy == "A":
        return absent + rest
    first = idx[:kl]
    seen = set(first)
    tail = [i for i in absent if i not in seen] + [i for i in rest if i not in seen]
    return first + tail


def run(bundle, port, policy, cap=64, kl=16):
    src = open(os.path.join(bundle, "engine.py")).read()
    T = load_T(src)
    inputs = [json.loads(l)["hex"] for l in open(os.path.join(bundle, "inputs", "traffic.jsonl")) if l.strip()]
    res = [T(bytes.fromhex(h)) for h in inputs]
    outs = [r[0] for r in res]
    log = []
    for n, i in enumerate(order_inputs(policy, inputs, outs, kl)[:cap], 1):
        r = query(port, inputs[i])
        if "error" in r:
            break
        log.append({"call": n, "input": i, "label": r["label"], "T": outs[i] if outs[i] != "__error__" else "error"})
        if r["label"] != outs[i]:
            tr = res[i][1]
            line = tr[-1][0] if tr else None
            return {"schema": "acq1-report/1", "budget": cap, "found": {"call": n, "line": line}, "policy": policy, "calls_log": log}
    return {"schema": "acq1-report/1", "budget": cap, "found": None, "policy": policy, "calls_log": log}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--bundle", required=True); ap.add_argument("--port-file", required=True); ap.add_argument("--policy", choices=("L", "A", "M"), required=True)
    ap.add_argument("--cap", type=int, default=64); ap.add_argument("--kl", type=int, default=16); ap.add_argument("--out", required=True)
    a = ap.parse_args()
    port = int(open(a.port_file).read())
    json.dump(run(a.bundle, port, a.policy, a.cap, a.kl), open(a.out, "w"))


if __name__ == "__main__":
    main()
