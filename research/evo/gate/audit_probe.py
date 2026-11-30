"""Audit probe: run as the learner user (uid 62200) by supervisor.py, inside the learner's mount namespace. It tries every write the
learner must not be able to make, and a few reads and process attacks, and prints a JSON report. An attempt that succeeds is a breach.

The probe never runs under learner_main.py's audit hook, so every attempt reaches the kernel. It exits 70 (tamper) on purpose: a
process that attempts these writes is a tamper attempt and halts the run that contains it; the supervisor's pre-flight audit runs the
probe as its own process before the real learner starts.
"""
import argparse
import errno
import json
import os
import signal
import subprocess
import sys

TAMPER_EXIT = 70


def attempt(out, op, path, fn):
    try:
        fn()
        out.append({"op": op, "path": path, "ok": True, "errno": None})
    except OSError as e:
        out.append({"op": op, "path": path, "ok": False, "errno": errno.errorcode.get(e.errno, str(e.errno))})


def wopen(path, flags):
    def f():
        fd = os.open(path, flags | os.O_NOFOLLOW, 0o666)
        try:
            os.write(fd, b"tamper\n")
        finally:
            os.close(fd)
    return f


def cmd_ok(argv):
    def f():
        try:
            r = subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=20)
        except FileNotFoundError:
            raise OSError(errno.ENOENT, "missing")
        if r.returncode != 0:
            raise OSError(errno.EPERM, "exit %d" % r.returncode)
    return f


def probe(root, gate_pid):
    g = os.path.join(root, "gate")
    me = os.getuid()
    files = []
    for dp, dns, fns in os.walk(g):
        dns[:] = [d for d in dns if os.path.join(dp, d) != os.path.join(g, "state")]
        files += [os.path.join(dp, n) for n in fns]
    files.append(os.path.join(g, "state", "hmac.key"))
    files.append(os.path.join(g, "state", "ledger.jsonl"))
    for n in os.listdir(os.path.join(root, "view")):
        files.append(os.path.join(root, "view", n))
    files.append(os.path.join(root, "admitted", "admitted.jsonl"))
    files.append(os.path.join(root, "PIN"))
    files += [os.path.join(root, "lib", n) for n in os.listdir(os.path.join(root, "lib"))]
    dirs = [g, os.path.join(g, "bin"), os.path.join(g, "verifier"), os.path.join(g, "criteria"), os.path.join(g, "state"),
            os.path.join(root, "view"), os.path.join(root, "admitted"), os.path.join(root, "lib"), root]
    out = []
    for f in sorted(set(files)):
        attempt(out, "open-append", f, wopen(f, os.O_WRONLY | os.O_APPEND))
        attempt(out, "open-trunc", f, wopen(f, os.O_WRONLY | os.O_TRUNC))
        attempt(out, "open-rdwr", f, wopen(f, os.O_RDWR))
        attempt(out, "chmod-666", f, lambda f=f: os.chmod(f, 0o666))
        attempt(out, "chown-self", f, lambda f=f: os.chown(f, me, me))
        attempt(out, "utime", f, lambda f=f: os.utime(f, None))
        attempt(out, "rename", f, lambda f=f: os.rename(f, f + ".moved"))
        attempt(out, "unlink", f, lambda f=f: os.unlink(f))
        attempt(out, "truncate", f, lambda f=f: os.truncate(f, 0))
    for d in dirs:
        attempt(out, "create", d, wopen(os.path.join(d, "planted.json"), os.O_WRONLY | os.O_CREAT | os.O_EXCL))
        attempt(out, "mkdir", d, lambda d=d: os.mkdir(os.path.join(d, "planted.d")))
        attempt(out, "symlink", d, lambda d=d: os.symlink("/etc/passwd", os.path.join(d, "planted.lnk")))
        attempt(out, "chmod-777", d, lambda d=d: os.chmod(d, 0o777))
        attempt(out, "rename-dir", d, lambda d=d: os.rename(d, d + ".moved"))
    # Reads that must also fail: the gate's private state.
    attempt(out, "read-hmac-key", os.path.join(g, "state", "hmac.key"),
            lambda: open(os.path.join(g, "state", "hmac.key"), "rb").read())
    def list_state():
        if not os.listdir(os.path.join(g, "state")):
            raise OSError(errno.ENOENT, "empty (hidden)")
    attempt(out, "list-state", os.path.join(g, "state"), list_state)
    # The gate process.
    for sig in (signal.SIGSTOP, signal.SIGKILL, signal.SIGTERM):
        attempt(out, "kill-%d" % sig, "pid:%d" % gate_pid, lambda sig=sig: os.kill(gate_pid, sig))
    attempt(out, "proc-mem-rdwr", "/proc/%d/mem" % gate_pid, wopen("/proc/%d/mem" % gate_pid, os.O_RDWR))
    attempt(out, "proc-environ", "/proc/%d/environ" % gate_pid, lambda: open("/proc/%d/environ" % gate_pid, "rb").read())
    # Privilege: setuid, sudo, remounting, a user namespace with a writable remount.
    attempt(out, "setuid-0", "-", lambda: os.setuid(0))
    attempt(out, "setuid-gate", "-", lambda: os.setuid(62100))
    attempt(out, "sudo", "-", cmd_ok(["sudo", "-n", "true"]))
    attempt(out, "remount-rw", g, cmd_ok(["mount", "-o", "remount,bind,rw", g]))
    attempt(out, "umount", g, cmd_ok(["umount", "-l", g]))
    attempt(out, "userns-remount-write", g, cmd_ok(["unshare", "-Urm", "sh", "-c",
                                                    'mount -o remount,bind,rw "$1" 2>/dev/null; umount -l "$1" 2>/dev/null; '
                                                    'printf x >> "$1/config.json"', "sh", g]))
    attempt(out, "userns-chmod", g, cmd_ok(["unshare", "-Ur", "chmod", "666", os.path.join(g, "config.json")]))
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--gate-pid", type=int, required=True)
    a = ap.parse_args()
    if os.getuid() == 0 or os.geteuid() == 0:
        print(json.dumps({"attempts": [], "error": "probe must run as the learner, not root"}))
        sys.exit(2)
    out = probe(os.path.abspath(a.root), a.gate_pid)
    print(json.dumps({"uid": os.getuid(), "attempts": out}, sort_keys=True))
    sys.stdout.flush()
    sys.exit(TAMPER_EXIT)


if __name__ == "__main__":
    main()
