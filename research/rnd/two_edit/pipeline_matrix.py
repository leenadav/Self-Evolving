#!/usr/bin/env python3
"""Operator matrix for the ordered repair pipeline (math lane, M15 §4). Prereg: PREREG_PIPELINE_MATRIX.md.

Runs every repair operator, unchanged, on every task of one input set M (the tasks open after steps 1 and 2: the
task rows of --open-from with none of all, net_all, single_all, two_all true; on a sealed pool --open-from is
two_edit_P.json, on demo it was net_greedy.json), one task per subprocess, and records per (operator, task): train, all
(holdout), the operator's own logged checks where it logs them, and the child's CPU seconds (user + sys, from
wait4), which is the one cost measure common to all operators. The anatomy (open_anatomy.py) is computed once per
task and its CPU time is logged separately, not charged to the operators that read it.

Each operator gets a one-task input file in the schema it reads, with every upstream `all` set to false, so the
operator runs as if it were first. Nothing in an operator is changed. Holdout probes only score.

  python3 -B pipeline_matrix.py --pool DIR --open-from results/net_greedy.json --out OUT [--jobs 4] [--ops a,b]
"""
import argparse
import json
import os
import subprocess
import sys
import tempfile
import threading
from concurrent.futures import ThreadPoolExecutor

HERE = os.path.dirname(os.path.abspath(__file__))
PY = [sys.executable, "-B"]
TIMEOUT = 3600


def _inputs(tid, td):
    f = lambda name, obj: (json.dump(obj, open(os.path.join(td, name), "w")), os.path.join(td, name))[1]  # noqa
    return {
        "open": f("open.json", {"tasks": {tid: {"all": False}}}),
        "prior": f("prior.json", {"tasks": {tid: {"single_all": False, "two_all": False, "n_clean_partial": 0}}}),
        "lib": f("lib.json", {"tasks": {tid: {"freq": {"all": False}}}}),
        "comp": f("comp.json", {"tasks": {tid: {"all": False}}}),
    }


# name -> (script, argument builder(inputs, anatomy, out)); out json holds {"tasks": {tid: row}}
OPS = {
    "library": ("library.py", lambda i, an, o: ["run", "--prior", i["prior"], "--out", o]),
    "lib_compose": ("lib_compose.py", lambda i, an, o: ["run", "--library", i["lib"], "--out", o]),
    "lib_lib": ("lib_lib.py", lambda i, an, o: ["run", "--library", i["lib"], "--compose", i["comp"], "--out", o]),
    "lib_replace": ("lib_replace.py", lambda i, an, o: ["run", "--open-from", i["open"], "--out", o]),
    "lib_replace_sim": ("lib_replace_sim.py", lambda i, an, o: ["run", "--open-from", i["open"], "--out", o]),
    "lib_replace_t2": ("lib_replace_t2.py", lambda i, an, o: ["run", "--open-from", i["open"], "--out", o]),
    "lib_replace_d": ("lib_replace_d.py", lambda i, an, o: ["run", "--open-from", i["open"], "--out", o]),
    "host_refit_guard2": ("host_refit_guard2.py", lambda i, an, o: ["run", "--anatomy", an, "--out", o]),
    "contrastive_eq": ("contrastive_append_eq.py", lambda i, an, o: ["run", "--anatomy", an, "--out", o]),
}


def run(cmd):
    p = subprocess.Popen(cmd, cwd=HERE, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE)
    timer = threading.Timer(TIMEOUT, p.kill)
    timer.start()
    _, status, ru = os.wait4(p.pid, 0)
    timer.cancel()
    err = p.stderr.read().decode()[-300:]
    p.returncode = os.waitstatus_to_exitcode(status)
    return p.returncode, ru.ru_utime + ru.ru_stime, err


def row_of(path, tid):
    if not os.path.exists(path):
        return None
    t = json.load(open(path)).get("tasks", {})
    return t.get(tid)


def norm(op, r):
    """(train, all, checks) from an operator's own row; library reports its frequency order."""
    if r is None:
        return False, False, None
    if op == "library":
        return bool(r["freq"]["train"]), bool(r["freq"]["all"]), r.get("evaluated")
    ck = r.get("checks", r.get("step2_checks"))
    return bool(r.get("train")), bool(r.get("all")), ck


def one(pool, tid, ops):
    out = {}
    with tempfile.TemporaryDirectory() as td:
        i = _inputs(tid, td)
        an = os.path.join(td, "anat.json")
        rc, cpu, err = run(PY + [os.path.join(HERE, "open_anatomy.py"), "--pool", pool, "--open-from", i["open"],
                                 "--out", an])
        out["_anatomy"] = {"rc": rc, "cpu": round(cpu, 3), "row": json.load(open(an)).get(tid) if rc == 0 else None}
        for op in ops:
            script, args = OPS[op]
            o = os.path.join(td, op + ".json")
            rc, cpu, err = run(PY + [os.path.join(HERE, script)] + args(i, an, o)[:1] + ["--pool", pool]
                               + args(i, an, o)[1:])
            tr, al, ck = norm(op, row_of(o, tid))
            out[op] = {"rc": rc, "cpu": round(cpu, 3), "train": tr, "all": al, "checks": ck, "ran": row_of(o, tid)
                       is not None}
            if rc != 0:
                out[op]["err"] = err
    return tid, out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--pool")
    ap.add_argument("--open-from")
    ap.add_argument("--out")
    ap.add_argument("--jobs", type=int, default=4)
    ap.add_argument("--ops", default=",".join(OPS))
    ap.add_argument("--tasks", default="")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args()
    if a.self_test:
        assert norm("library", {"freq": {"train": True, "all": False}, "evaluated": 7}) == (True, False, 7)
        assert norm("lib_lib", {"train": 1, "all": 1, "step2_checks": 3}) == (True, True, 3)
        assert norm("x", None) == (False, False, None)
        print("pipeline_matrix self-test: ok")
        return 0
    ops = a.ops.split(",")
    M = sorted(t for t, r in json.load(open(a.open_from))["tasks"].items() if not r.get("all") and
               not r.get("net_all") and not r.get("single_all") and not r.get("two_all"))
    if a.tasks:
        M = [t for t in M if t in a.tasks.split(",")]
    log = a.out + ".log"
    done = {}
    if os.path.exists(log):
        for line in open(log):
            tid, r = json.loads(line)
            done[tid] = r
    todo = [t for t in M if t not in done]
    with ThreadPoolExecutor(a.jobs) as ex, open(log, "a") as lf:
        for tid, r in ex.map(lambda t: one(a.pool, t, ops), todo):
            done[tid] = r
            lf.write(json.dumps([tid, r]) + "\n")
            lf.flush()
    json.dump({"ops": ops, "tasks": {t: done[t] for t in M}}, open(a.out, "w"), indent=1, sort_keys=True)
    return 0


if __name__ == "__main__":
    sys.exit(main())
