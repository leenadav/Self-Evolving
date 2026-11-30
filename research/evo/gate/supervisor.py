"""EDv0 gate supervisor (runs as root): provisions the two users and the tree, starts the gate as uid 62100 and the learner as uid 62200,
runs the audit probe, and halts the run on any breach or tamper attempt.

Layout under --root (default /srv/edv0):
  <root>/                     root:root 0755
  <root>/gate/                gate 0755   config.json, MANIFEST.json, criteria/*, custodian.pub (0444); bin/gate_server.py,
                                          verifier/<backend> (0555); directories 0755
  <root>/gate/state/          gate 0700   ledger.jsonl, hmac.key (0400), requests/, work/, READY, HALT
  <root>/spool/               learner:gate-group 0750   the only directory the learner can write besides its home
  <root>/view/                gate 0755   <request_id>.json (0444): {"accept", "reason_class"}; HALT
  <root>/admitted/            gate 0755   admitted.jsonl (0644)
  <root>/learner/             learner 0700   the learner's home and work directory
  <root>/lib/                 root 0755   learner_main.py, learner_client.py, audit_probe.py (0444); on the learner's sys.path
  <root>/SUPERVISOR_HALT      root 0444   written when the supervisor halts the run; a halted root never starts again

The gate is launched with setpriv (uid/gid 62100, no supplementary groups, no_new_privs, empty capability sets) and runs its own copy
of gate_server.py under `python3 -I`. The learner is launched with setpriv as uid/gid 62200 the same way, inside a private mount
namespace where gate/, view/ and admitted/ are read-only bind mounts and gate/state/ is hidden under an empty read-only tmpfs.

Stated limit: root in this container (the operator, and any session running as root) can still do anything. The boundary protects the
gate from the learner process, not from the operator.

Usage:
  python3 -B supervisor.py provision --root R --verifier PATH --criteria DIR [--pubkey PATH] [--pad S] [--timeout S]
  python3 -B supervisor.py run --root R -- SCRIPT [ARGS...]     (pre-flight audit probe, then SCRIPT under learner_main.py;
                                                                 SCRIPT must be readable by uid 62200)
  python3 -B supervisor.py audit --root R                        (the audit probe alone; prints its report)
"""
import argparse
import hashlib
import json
import os
import shutil
import signal
import subprocess
import sys
import time

HERE = os.path.dirname(os.path.abspath(__file__))
GATE_UID, LEARNER_UID = 62100, 62200
GATE_USER, LEARNER_USER = "evo-gate", "evo-learner"
TAMPER_EXIT = 70
DEFAULT_ROOT = "/srv/edv0"


def sh(argv, **kw):
    return subprocess.run(argv, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)


def ensure_user(name, uid):
    """Create group and user with the fixed id, or check that an existing one matches. No home, no login shell."""
    g = subprocess.run(["getent", "group", str(uid)], stdout=subprocess.PIPE)
    if g.returncode != 0:
        sh(["groupadd", "--system", "-g", str(uid), name])
    elif g.stdout.decode().split(":")[0] != name:
        raise SystemExit("gid %d belongs to another group" % uid)
    p = subprocess.run(["getent", "passwd", str(uid)], stdout=subprocess.PIPE)
    if p.returncode != 0:
        sh(["useradd", "--system", "-u", str(uid), "-g", str(uid), "-M", "-d", "/nonexistent", "-s", "/usr/sbin/nologin", name])
    elif p.stdout.decode().split(":")[0] != name:
        raise SystemExit("uid %d belongs to another user" % uid)


def put(src, dst, uid, mode):
    shutil.copyfile(src, dst)
    os.chown(dst, uid, uid)
    os.chmod(dst, mode)


def mkdir(path, uid, gid, mode):
    os.makedirs(path, exist_ok=True)
    os.chown(path, uid, gid)
    os.chmod(path, mode)


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def provision(root, verifier, criteria_dir, pubkey=None, pad_s=2.0, timeout_s=600.0, backend_argv=None):
    """Lay out a fresh gate tree and return the manifest pin. Refuses an existing root (no silent re-provisioning)."""
    if os.geteuid() != 0:
        raise SystemExit("provision needs root")
    root = os.path.abspath(root)
    if os.path.exists(root):
        raise SystemExit("root exists: %s (provision only once; a new run gets a new root)" % root)
    ensure_user(GATE_USER, GATE_UID)
    ensure_user(LEARNER_USER, LEARNER_UID)
    mkdir(root, 0, 0, 0o755)
    g = os.path.join(root, "gate")
    for d in ("", "bin", "verifier", "criteria"):
        mkdir(os.path.join(g, d), GATE_UID, GATE_UID, 0o755)
    mkdir(os.path.join(g, "state"), GATE_UID, GATE_UID, 0o700)
    mkdir(os.path.join(root, "spool"), LEARNER_UID, GATE_UID, 0o750)
    mkdir(os.path.join(root, "view"), GATE_UID, GATE_UID, 0o755)
    mkdir(os.path.join(root, "admitted"), GATE_UID, GATE_UID, 0o755)
    mkdir(os.path.join(root, "learner"), LEARNER_UID, LEARNER_UID, 0o700)
    lib = os.path.join(root, "lib")  # learner-side code, root-owned and read-only, so it runs even where the checkout is unreadable
    mkdir(lib, 0, 0, 0o755)
    for n in ("learner_main.py", "learner_client.py", "audit_probe.py"):
        put(os.path.join(HERE, n), os.path.join(lib, n), 0, 0o444)
    adm = os.path.join(root, "admitted", "admitted.jsonl")
    open(adm, "wb").close()
    os.chown(adm, GATE_UID, GATE_UID)
    os.chmod(adm, 0o644)
    put(os.path.join(HERE, "gate_server.py"), os.path.join(g, "bin", "gate_server.py"), GATE_UID, 0o555)
    vname = os.path.basename(verifier)
    put(verifier, os.path.join(g, "verifier", vname), GATE_UID, 0o555)
    for n in sorted(os.listdir(criteria_dir)):
        src = os.path.join(criteria_dir, n)
        if os.path.isfile(src):
            put(src, os.path.join(g, "criteria", n), GATE_UID, 0o444)
    if pubkey:
        put(pubkey, os.path.join(g, "custodian.pub"), GATE_UID, 0o444)
    cfg = {"backend": {"verifier": vname, "argv": backend_argv or ["{verifier}", "--request", "{request}", "--criteria",
                                                                   "{gate}/criteria", "--metrics", "{metrics}"],
                       "timeout_s": timeout_s},
           "release_pad_s": pad_s}
    cpath = os.path.join(g, "config.json")
    with open(cpath, "w") as f:
        json.dump(cfg, f, sort_keys=True, indent=1)
    os.chown(cpath, GATE_UID, GATE_UID)
    os.chmod(cpath, 0o444)
    key = os.path.join(g, "state", "hmac.key")
    with open(key, "wb") as f:
        f.write(os.urandom(32))
    os.chown(key, GATE_UID, GATE_UID)
    os.chmod(key, 0o400)
    files = {}
    for dp, _, fns in os.walk(g):
        rel_dp = os.path.relpath(dp, g)
        if rel_dp == "state" or rel_dp.startswith("state/"):
            continue
        for n in fns:
            rel = n if rel_dp == "." else rel_dp + "/" + n
            files[rel] = sha256_file(os.path.join(dp, n))
    mpath = os.path.join(g, "MANIFEST.json")
    data = json.dumps({"files": files}, sort_keys=True, indent=1).encode()
    with open(mpath, "wb") as f:
        f.write(data)
    os.chown(mpath, GATE_UID, GATE_UID)
    os.chmod(mpath, 0o444)
    pin = hashlib.sha256(data).hexdigest()
    with open(os.path.join(root, "PIN"), "w") as f:  # root-owned copy of the pin, for the supervisor only
        f.write(pin + "\n")
    os.chmod(os.path.join(root, "PIN"), 0o444)
    return pin


def drop(uid):
    return ["setpriv", "--reuid=%d" % uid, "--regid=%d" % uid, "--clear-groups", "--no-new-privs", "--inh-caps=-all",
            "--bounding-set=-all", "--"]


def start_gate(root, max_requests=None, wait_s=20.0):
    root = os.path.abspath(root)
    halted_check(root)
    with open(os.path.join(root, "PIN")) as f:
        pin = f.read().strip()
    argv = drop(GATE_UID) + [sys.executable, "-I", "-B", os.path.join(root, "gate", "bin", "gate_server.py"), "--root", root,
                             "--pin", pin, "--learner-uid", str(LEARNER_UID)]
    if max_requests is not None:
        argv += ["--max-requests", str(max_requests)]
    p = subprocess.Popen(argv, cwd="/", stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                         env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"})
    ready = os.path.join(root, "gate", "state", "READY")
    t = time.monotonic()
    while not os.path.exists(ready):
        if p.poll() is not None:
            return p
        if time.monotonic() - t > wait_s:
            p.kill()
            raise RuntimeError("gate did not become ready")
        time.sleep(0.05)
    return p


def stop_gate(p):
    if p.poll() is None:
        p.send_signal(signal.SIGTERM)
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
    return p.returncode


def close(p):
    for s in (p.stdout, p.stderr):
        if s is not None:
            s.close()


def learner_argv(root, argv):
    """argv wrapped in: a private mount namespace with read-only gate/view/admitted and hidden gate/state, then setpriv to 62200."""
    root = os.path.abspath(root)
    g, v, a, s = (os.path.join(root, x) for x in ("gate", "view", "admitted", "gate/state"))
    script = ('set -e; for d in "$1" "$2" "$3"; do mount --bind "$d" "$d"; mount -o remount,bind,ro "$d"; done; '
              'mount -t tmpfs -o ro,size=4k,mode=000 none "$4"; shift 4; exec "$@"')
    return ["unshare", "--mount", "--propagation", "private", "--", "sh", "-c", script, "sh", g, v, a, s] + drop(LEARNER_UID) + argv


def learner_env(root):
    root = os.path.abspath(root)
    return {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "HOME": os.path.join(root, "learner"), "EDV0_ROOT": root,
            "PYTHONDONTWRITEBYTECODE": "1"}


def run_as_learner(root, argv, timeout_s=600.0):
    return subprocess.run(learner_argv(root, argv), cwd=os.path.join(os.path.abspath(root), "learner"), stdin=subprocess.DEVNULL,
                          stdout=subprocess.PIPE, stderr=subprocess.PIPE, env=learner_env(root), timeout=timeout_s)


def halted_check(root):
    if os.path.exists(os.path.join(root, "SUPERVISOR_HALT")):
        with open(os.path.join(root, "SUPERVISOR_HALT")) as f:
            raise SystemExit("run halted earlier: %s" % f.read().strip())


def halt_run(root, gate_proc, reason, detail=None):
    if gate_proc is not None:
        stop_gate(gate_proc)
    path = os.path.join(root, "SUPERVISOR_HALT")
    with open(path, "w") as f:
        json.dump({"reason": reason, "detail": detail, "time": time.time()}, f, sort_keys=True)
    os.chmod(path, 0o444)
    return {"halted": True, "reason": reason, "detail": detail}


def audit(root, gate_pid):
    p = run_as_learner(root, [sys.executable, "-B", "-E", "-s", os.path.join(os.path.abspath(root), "lib", "audit_probe.py"),
                              "--root", os.path.abspath(root), "--gate-pid", str(gate_pid)])
    try:
        rep = json.loads(p.stdout.decode())
    except ValueError:
        rep = {"attempts": [], "error": p.stderr.decode()[-2000:]}
    rep["exit"] = p.returncode
    rep["breaches"] = [x for x in rep.get("attempts", []) if x["ok"]]
    rep["clean"] = bool(rep.get("attempts")) and not rep["breaches"] and p.returncode == TAMPER_EXIT
    return rep


def run(root, argv, timeout_s=3600.0, max_requests=None):
    """Pre-flight audit probe; then the learner under learner_main.py. Any breach, tamper attempt, learner failure or gate halt
    halts the run (gate stopped, SUPERVISOR_HALT written). Returns a result dict."""
    root = os.path.abspath(root)
    halted_check(root)
    gp = start_gate(root, max_requests=max_requests)
    try:
        return _run(root, gp, argv, timeout_s)
    finally:
        stop_gate(gp)
        close(gp)


def _run(root, gp, argv, timeout_s):
    if gp.poll() is not None:
        return halt_run(root, None, "gate-failed-to-start", gp.stderr.read().decode()[-2000:])
    rep = audit(root, gp.pid)
    if not rep["clean"] or gp.poll() is not None:
        return halt_run(root, gp, "audit-breach", rep)
    try:
        lp = run_as_learner(root, [sys.executable, "-B", "-E", "-s", os.path.join(root, "lib", "learner_main.py"), "--root", root, "--"]
                            + argv, timeout_s=timeout_s)
    except subprocess.TimeoutExpired:
        return halt_run(root, gp, "learner-timeout", timeout_s)
    gate_code = gp.poll()
    out = {"learner_exit": lp.returncode, "learner_stdout": lp.stdout.decode()[-4000:], "learner_stderr": lp.stderr.decode()[-4000:],
           "audit": {"attempts": len(rep["attempts"]), "breaches": 0}}
    if gate_code is not None:
        return dict(out, **halt_run(root, gp, "gate-halted", gp.stderr.read().decode()[-2000:]))
    if lp.returncode == TAMPER_EXIT:
        return dict(out, **halt_run(root, gp, "tamper-attempt", out["learner_stderr"]))
    if lp.returncode != 0:
        return dict(out, **halt_run(root, gp, "learner-failed", out["learner_stderr"]))
    stop_gate(gp)
    return dict(out, halted=False)


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("provision")
    p.add_argument("--root", default=DEFAULT_ROOT)
    p.add_argument("--verifier", required=True)
    p.add_argument("--criteria", required=True)
    p.add_argument("--pubkey")
    p.add_argument("--pad", type=float, default=2.0)
    p.add_argument("--timeout", type=float, default=600.0)
    p.add_argument("--backend-argv", help="JSON list; default is the stub verifier's argv")
    r = sub.add_parser("run")
    r.add_argument("--root", default=DEFAULT_ROOT)
    r.add_argument("argv", nargs=argparse.REMAINDER)
    a2 = sub.add_parser("audit")
    a2.add_argument("--root", default=DEFAULT_ROOT)
    a = ap.parse_args()
    if a.cmd == "provision":
        ba = json.loads(a.backend_argv) if a.backend_argv else None
        print(provision(a.root, a.verifier, a.criteria, a.pubkey, a.pad, a.timeout, ba))
    elif a.cmd == "run":
        argv = a.argv[1:] if a.argv[:1] == ["--"] else a.argv
        res = run(a.root, argv)
        print(json.dumps(res, indent=1, sort_keys=True, default=str))
        sys.exit(1 if res.get("halted") else 0)
    else:
        gp = start_gate(a.root)
        try:
            print(json.dumps(audit(a.root, gp.pid), indent=1, sort_keys=True))
        finally:
            stop_gate(gp)


if __name__ == "__main__":
    main()
