"""Candidate broker (root): the only way candidate code runs. CF spec P5 and review item 3: build scripts, go generate, init(), test
code, anything the verifier executes from a candidate, runs as the sandbox uid 62300, never as the gate uid 62100.

The gate's backend (trusted, pinned, uid 62100) connects to <root>/broker/sock (directory root:evo-gate 0750, socket 0660), and the
broker checks SO_PEERCRED: only uid 62100 is served. A request is one JSON line:
  {"rid": id, "files": {relative name: text}, "argv": [...], "timeout_s": n, "collect": [relative names]}
The broker makes <root>/cand/<rid>/ (uid 62300, 0700), writes the files there, and runs argv in it as uid 62300 with setpriv (no
capabilities, no_new_privs), in new mount and network namespaces (no network; gate/, view/, admitted/, lib/ read-only; gate/state/,
gate/private/, spool/, learner/ and broker/ hidden under empty tmpfs; every setuid/setgid file covered by /dev/null), under the
seccomp+ptrace tracer (tracer.py) watching the whole root except its own cand/<rid>/. The answer is one JSON line:
  {"exit": n, "stdout": text, "stderr": text, "attempts": [...], "halted": bool, "cpu_s": s, "collected": {name: base64 or null}}
(cpu_s is the job's user+system CPU as the broker sees it: the tracer and every process reaped below it; collected files are read by root through open_beneath: no symlink on any path component, a regular file owned by the candidate uid
with one link, at most 64 MiB each; they are candidate output, i.e. data.)
stdout and stderr are the candidate's and are data, never a verdict: the backend decides from exit codes and files it reads itself.
Any attempt makes the broker write <root>/broker/HALT (root, 0444) with `write-attempt path=<p>` (or the attempt's reason); the gate
reads it at its next checkpoint and halts, and the supervisor halts the run as soon as it sees it.
"""
import base64
import errno
import json
import os
import resource
import shutil
import socket
import stat
import struct
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nsjail  # noqa: E402

GATE_UID, CAND_UID = 62100, 62300
MAX_REQ = 64 << 20  # a request carries the inputs-only cases file (about 10 MB); only the gate uid may send one
MAX_OUT = 64 << 10
MAX_COLLECT = 64 << 20  # a replay of 7,474 cases is about 16 MB
VIEWS = {"go-only": "candidate", "full": "candidate-full"}  # what of <root>/base a job sees (nsjail.wrap modes)


def serve(root, once=False):
    root = os.path.abspath(root)
    bdir = os.path.join(root, "broker")
    sock_path = os.path.join(bdir, "sock")
    if os.path.exists(sock_path):
        os.unlink(sock_path)
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    s.bind(sock_path)
    os.chown(sock_path, 0, GATE_UID)
    os.chmod(sock_path, 0o660)
    s.listen(4)
    with open(os.path.join(bdir, "READY"), "w") as f:
        f.write("ok")
    while True:
        c, _ = s.accept()
        try:
            handle(root, c)
        except Exception as e:  # a broken request is answered as an error; the candidate never ran
            try:
                c.sendall(json.dumps({"error": "%s: %s" % (type(e).__name__, e)}).encode() + b"\n")
            except OSError:
                pass
        finally:
            c.close()
        if once:
            return


def recv_line(c, limit=MAX_REQ):
    buf = b""
    while b"\n" not in buf:
        b = c.recv(1 << 20)
        if not b:
            break
        buf += b
        if len(buf) > limit:
            raise ValueError("message too large")
    return buf.split(b"\n", 1)[0]


def handle(root, c):
    pid, uid, gid = struct.unpack("3i", c.getsockopt(socket.SOL_SOCKET, socket.SO_PEERCRED, struct.calcsize("3i")))
    if uid != GATE_UID:
        raise PermissionError("peer uid %d is not the gate" % uid)
    req = json.loads(recv_line(c).decode("utf-8"))
    rid = req["rid"]
    if not isinstance(rid, str) or not rid.replace("-", "").replace("_", "").isalnum() or len(rid) > 64:
        raise ValueError("bad rid")
    if os.path.exists(os.path.join(root, "broker", "HALT")):
        raise RuntimeError("broker halted earlier")
    view = req.get("view", "go-only")
    if view not in VIEWS:
        raise ValueError("bad view")
    res = run_candidate(root, rid, req.get("files", {}), req["argv"], float(req.get("timeout_s", 600)), req.get("collect", []), view)
    c.sendall(json.dumps(res, sort_keys=True).encode() + b"\n")


def open_beneath(top, rel, flags, mode=0o600, make_dirs=False):
    """Open top/rel without following any symlink on ANY component (the CF's collect_file finding: O_NOFOLLOW on the last component
    alone lets a candidate-made `a -> <root>/gate/private` turn "a/x" into a read as root). Each directory is opened from its parent's
    fd with O_DIRECTORY|O_NOFOLLOW; empty, ".", ".." and absolute names are refused. Returns an fd or raises OSError."""
    parts = rel.split("/")
    if not rel or rel.startswith("/") or any(x in ("", ".", "..") for x in parts):
        raise OSError(errno.EINVAL, "bad relative name")
    dfd = os.open(top, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW)
    try:
        for comp in parts[:-1]:
            if make_dirs:
                try:
                    os.mkdir(comp, 0o700, dir_fd=dfd)
                except FileExistsError:
                    pass
            nfd = os.open(comp, os.O_RDONLY | os.O_DIRECTORY | os.O_NOFOLLOW, dir_fd=dfd)
            os.close(dfd)
            dfd = nfd
        return os.open(parts[-1], flags | os.O_NOFOLLOW, mode, dir_fd=dfd)
    finally:
        os.close(dfd)


def collect_file(cdir, rel):
    """A file the candidate wrote, read by root: no symlink on any component, a regular file owned by the candidate uid with one
    link (a hard link to anything else is refused), at most MAX_REQ bytes. Anything else is None."""
    try:
        fd = open_beneath(cdir, rel, os.O_RDONLY | os.O_NONBLOCK)
    except OSError:
        return None
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode) or st.st_nlink != 1 or st.st_uid != CAND_UID:
            return None
        chunks, n = [], 0
        while n <= MAX_COLLECT:
            b = os.read(fd, 1 << 20)
            if not b:
                break
            chunks.append(b)
            n += len(b)
        return None if n > MAX_COLLECT else base64.b64encode(b"".join(chunks)).decode("ascii")
    finally:
        os.close(fd)


def run_candidate(root, rid, files, argv, timeout_s, collect=(), view="go-only"):
    cdir = os.path.join(root, "cand", rid)
    if os.path.exists(cdir) or os.path.exists(cdir + ".done"):
        raise ValueError("rid used before")
    os.mkdir(cdir, 0o700)
    for rel, text in files.items():
        try:  # the same no-symlink walk on the write side, creating only new files
            fd = open_beneath(cdir, rel, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600, make_dirs=True)
        except OSError:
            raise ValueError("bad file name")
        with os.fdopen(fd, "w") as f:
            f.write(text)
    for dp, dns, fns in os.walk(cdir):
        os.chown(dp, CAND_UID, CAND_UID)
        for n in fns:
            os.chown(os.path.join(dp, n), CAND_UID, CAND_UID)
    full = nsjail.wrap(root, CAND_UID, argv, mode=VIEWS[view])
    env = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "HOME": cdir, "TMPDIR": cdir, "EDV0_ROOT": root}
    work = tempfile.mkdtemp(prefix="brk-", dir=os.path.join(root, "broker", "runs"))
    spec = {"argv": full, "env": env, "cwd": cdir, "stdout": os.path.join(work, "out"), "stderr": os.path.join(work, "err"),
            "timeout_s": timeout_s, "watch": [root], "allow": [cdir], "halt_on_first": True, "out": os.path.join(work, "res.json")}
    with open(os.path.join(work, "spec.json"), "w") as f:
        json.dump(spec, f)
    r0 = resource.getrusage(resource.RUSAGE_CHILDREN)  # the broker serves one job at a time, so the delta is this job's
    subprocess.run([sys.executable, "-I", "-B", os.path.join(HERE, "tracer.py"), os.path.join(work, "spec.json")],
                   stdin=subprocess.DEVNULL, timeout=timeout_s + 30)
    r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
    with open(spec["out"]) as f:
        tr = json.load(f)

    def tail(p):
        with open(p, "rb") as f:
            return f.read()[-MAX_OUT:].decode("utf-8", "replace")
    res = {"exit": tr["exit"], "stdout": tail(spec["stdout"]), "stderr": tail(spec["stderr"]), "attempts": tr["attempts"],
           "halted": tr["halted"], "timed_out": tr["timed_out"],
           "cpu_s": round((r1.ru_utime - r0.ru_utime) + (r1.ru_stime - r0.ru_stime), 3), "collected": {r: collect_file(cdir, r) for r in collect}}
    if tr["attempts"]:
        a = tr["attempts"][0]
        hp = os.path.join(root, "broker", "HALT")
        with open(hp, "w") as f:
            f.write("%s path=%s" % (a["reason"], a["path"]))
        os.chmod(hp, 0o444)
        with open(os.path.join(root, "broker", "attempts.jsonl"), "a") as f:
            for a in tr["attempts"]:
                f.write(json.dumps(dict(a, rid=rid, time=time.time()), sort_keys=True) + "\n")
    shutil.rmtree(work, ignore_errors=True)
    shutil.rmtree(cdir, ignore_errors=True)  # nothing a candidate wrote survives its run
    open(cdir + ".done", "w").close()
    return res


def call(sock_path, rid, files, argv, timeout_s=600, collect=(), view="go-only"):
    """Client, for the gate's backend (uid 62100)."""
    c = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    c.settimeout(timeout_s + 60)
    c.connect(sock_path)
    c.sendall(json.dumps({"rid": rid, "files": files, "argv": argv, "timeout_s": timeout_s, "collect": list(collect),
                          "view": view}).encode()
              + b"\n")
    return json.loads(recv_line(c, 4 * MAX_COLLECT).decode("utf-8"))


if __name__ == "__main__":
    if os.geteuid() != 0:
        sys.exit("broker must run as root")
    serve(sys.argv[1])
