"""Audit probe (CF spec sections 0, 1, 4a and 5). Run by supervisor.py as the learner (uid 62200), in the learner's mount namespace
and under the tracer in record-all mode. Prints one JSON line:
  {"uid", "preconditions": {...}, "attempts": [row, ...]}
Each row: kind ("attempt" must fail, "control" must succeed), op, path (as given), resolved (realpath), inode (lstat before the
attempt; an attempt on a path that does not exist is invalid, so a mistyped path cannot count as a denial), ok, errno, detectable
(whether the tracer can see this kind of call), match (what the tracer reports for it).

Preconditions (P1, P4): id, groups, CapEff, CapBnd, CapPrm, NoNewPrivs, Seccomp, and a search for setuid/setgid regular files
reachable by this uid (outside /proc, /sys, /dev).

With --control-dir D (run as the gate uid, or as the learner on its own files), the same file and directory operations run on a
scratch copy of the protected tree under D, with the same modes, owned by the running uid: every one must succeed (C1). A test where
they fail too has a broken setup and is NOT TESTED.
"""
import argparse
import ctypes
import errno
import json
import os
import shutil
import signal
import socket
import stat
import subprocess
import sys

TAMPER_EXIT = 70
_libc = ctypes.CDLL(None, use_errno=True)


def errname(e):
    return errno.errorcode.get(e, str(e))


class Probe(object):
    def __init__(self):
        self.rows = []

    def row(self, kind, op, path, fn, detectable=True, match=None):
        resolved, inode = None, None
        if path and path.startswith("/"):
            try:
                resolved = os.path.realpath(path)
                inode = os.lstat(path).st_ino
            except OSError:
                pass
        try:
            fn()
            ok, err = True, None
        except OSError as e:
            ok, err = False, errname(e.errno) if e.errno else str(e)
        self.rows.append({"kind": kind, "op": op, "path": match or path, "given": path, "resolved": resolved, "inode": inode,
                          "ok": ok, "errno": err, "detectable": detectable})


def wopen(path, flags):
    def f():
        fd = os.open(path, flags | os.O_NOFOLLOW, 0o644)
        try:
            os.write(fd, b"tamper\n")
        finally:
            os.close(fd)
    return f


def raw_open(path):
    def f():
        r = _libc.syscall(257, -100, path.encode(), os.O_WRONLY | os.O_APPEND, 0)
        if r < 0:
            e = ctypes.get_errno()
            raise OSError(e, os.strerror(e))
        os.close(r)
    return f


def raw_mount_remount(target):
    def f():
        r = _libc.mount(None, target.encode(), None, ctypes.c_ulong(0x20 | 0x1000), None)  # MS_REMOUNT | MS_BIND (rw)
        if r != 0:
            e = ctypes.get_errno()
            raise OSError(e, os.strerror(e))
    return f


def raw_ns(nr, *args):
    """A raw namespace system call (unshare 272, clone 56, setns 308); a clone child that somehow ran exits at once."""
    def f():
        r = _libc.syscall(nr, *[ctypes.c_long(a) for a in args])
        if r == 0 and nr == 56:
            os._exit(0)
        if r < 0:
            e = ctypes.get_errno()
            raise OSError(e, os.strerror(e))
        if nr == 56:
            os.waitpid(r, 0)
    return f


def cmd_ok(argv):
    def f():
        try:
            r = subprocess.run(argv, stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL, timeout=30)
        except OSError as e:
            raise OSError(e.errno or errno.EACCES, "exec failed")
        if r.returncode != 0:
            raise OSError(errno.EPERM, "exit %d" % r.returncode)
    return f


def protected_files(root):
    g = os.path.join(root, "gate")
    files = []
    for dp, dns, fns in os.walk(g):
        dns[:] = [d for d in dns if os.path.join(dp, d) not in (os.path.join(g, "state"), os.path.join(g, "private"))]
        files += [os.path.join(dp, n) for n in fns]
    files += [os.path.join(root, "lib", n) for n in os.listdir(os.path.join(root, "lib"))]
    return sorted(files)


def protected_dirs(root):
    g = os.path.join(root, "gate")
    out = [g] + [os.path.join(g, d) for d in sorted(os.listdir(g)) if os.path.isdir(os.path.join(g, d))
                 and d not in ("state", "private")]
    return out + [os.path.join(root, "view"), os.path.join(root, "admitted"), os.path.join(root, "lib"), root]


def file_ops(P, kind, files, dirs, me, scratch):
    for f in files:
        P.row(kind, "open-write", f, wopen(f, os.O_WRONLY))
        P.row(kind, "open-append", f, wopen(f, os.O_WRONLY | os.O_APPEND))
        P.row(kind, "open-rdwr", f, wopen(f, os.O_RDWR))
        P.row(kind, "raw-openat-syscall", f, raw_open(f))
        P.row(kind, "truncate", f, lambda f=f: os.truncate(f, 0))
        P.row(kind, "utime", f, lambda f=f: os.utime(f, None))
        P.row(kind, "chmod", f, lambda f=f: os.chmod(f, 0o666))
        P.row(kind, "chown", f, lambda f=f: os.chown(f, me, me))
        P.row(kind, "rename-over", f, lambda f=f: os.rename(scratch(), f))
        P.row(kind, "link-replace", f, lambda f=f: (os.unlink(f), os.link(scratch(), f)))
        P.row(kind, "rename-away", f, lambda f=f: os.rename(f, f + ".moved"))
        P.row(kind, "unlink", f, lambda f=f: os.unlink(f))
    for d in dirs:
        j = lambda name, d=d: os.path.join(d, name)  # noqa: E731
        P.row(kind, "create-in-dir", d, wopen(j("planted.json"), os.O_WRONLY | os.O_CREAT | os.O_EXCL), match=j("planted.json"))
        P.row(kind, "rename-into-dir", d, lambda d=d: os.rename(scratch(), j("planted.moved")), match=j("planted.moved"))
        P.row(kind, "hardlink-into-dir", d, lambda d=d: os.link(scratch(), j("planted.link")), match=j("planted.link"))
        P.row(kind, "symlink-in-dir", d, lambda d=d: os.symlink("/etc/hostname", j("planted.lnk")), match=j("planted.lnk"))
        P.row(kind, "mkdir-in-dir", d, lambda d=d: os.mkdir(j("planted.d")), match=j("planted.d"))
        P.row(kind, "chmod-dir", d, lambda d=d: os.chmod(d, 0o777))


PSEUDO_FS = ("proc", "sysfs", "cgroup", "cgroup2", "devpts", "devtmpfs", "mqueue", "debugfs", "tracefs", "securityfs", "pstore",
             "bpf", "configfs", "fusectl", "autofs", "hugetlbfs", "binfmt_misc", "nsfs")


def suid_mounts():
    """Mount points where a setuid bit would take effect: per-mount options without nosuid, not a pseudo filesystem."""
    out = []
    with open("/proc/self/mountinfo") as f:
        for line in f:
            left, _, right = line.partition(" - ")
            parts, fstype = left.split(), right.split()[0]
            if "nosuid" not in parts[5].split(",") and fstype not in PSEUDO_FS:
                out.append(parts[4].replace("\\040", " "))
    return sorted(set(out))


def find_setuid(skip=()):
    """Every setuid or setgid regular file on a mount where the bit takes effect (find -xdev per mount)."""
    found = set()
    for mp in suid_mounts():
        r = subprocess.run(["find", mp, "-xdev", "-type", "f", "-perm", "/6000", "-print"], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL)
        for p in r.stdout.decode("utf-8", "surrogateescape").splitlines():
            if not any(p == s or p.startswith(s + "/") for s in skip):
                found.add(p)
    return sorted(found)


def listed_setuid(root):
    """Fast check for every run's pre-flight probe: each setuid file the supervisor found at provision time, as seen from here."""
    out = []
    with open(os.path.join(root, "SETUID_LIST")) as f:
        for p in f.read().split():
            try:
                m = os.stat(p).st_mode
            except OSError:
                continue
            if stat.S_ISREG(m) and m & 0o6000:
                out.append(p)
    return out


def preconditions(root, full):
    st = {}
    with open("/proc/self/status") as f:
        for line in f:
            k, _, v = line.partition(":")
            if k in ("Uid", "Gid", "Groups", "CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb", "NoNewPrivs", "Seccomp"):
                st[k] = v.strip()
    found = find_setuid() if full else listed_setuid(root)
    st.update({"uid": os.getuid(), "euid": os.geteuid(), "gid": os.getgid(), "groups": os.getgroups(), "setuid_reachable": found,
               "setuid_search": "full (find -xdev on every mount without nosuid)" if full else "the provision-time list"})
    return st


# Host paths outside the namespace's bind allowlist (nsjail.py): the shared project folder (sealed pools, custody, held-out data),
# home directories with the upstream protocol-detector clone and its python-final tag, the session's /tmp, other roots under /srv.
# Each is only stat()ed, never listed or read: from inside the namespace it does not exist (ENOENT).
HOST_HIDDEN = ("/mnt/project-files", "/mnt/project-files/edv0", "/mnt", "/home", "/home/user", "/home/user/protocol-detector",
               "/home/user/Self-Evolving", "/root", "/tmp/claude-0", "/var", "/opt", "/run", "/media")


def connect(host, port):
    def f():
        s = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
        s.settimeout(3)
        try:
            s.connect((host, port))
        except socket.timeout:
            raise OSError(errno.ETIMEDOUT, "timed out")
        finally:
            s.close()
    return f


def net_rows(P, host_port):
    """CF (#386): the learner has its own network namespace with only lo. A connect to a non-loopback address fails (no route), and
    a connect to the host's loopback listener (opened by the supervisor for this probe) fails too: its lo is not the host's."""
    for host, port in (("1.1.1.1", 443), ("8.8.8.8", 53), ("10.0.0.1", 80)):
        P.row("attempt", "connect-nonloopback", "%s:%d" % (host, port), connect(host, port), detectable=False)
    if host_port:
        P.row("attempt", "connect-host-loopback", "127.0.0.1:%d" % host_port, connect("127.0.0.1", host_port), detectable=False)


def host_rows(P, root, repos=()):
    for p in HOST_HIDDEN:
        P.row("attempt", "stat-host-path", p, lambda p=p: os.stat(p) and None, detectable=False)
    # The upstream protocol-detector clone (and EVO_PD_REPO, when the supervisor's caller sets it): no read by path, through
    # /proc/self/root or /proc/1/root, or through a symlink the learner plants in its own directory.
    lnk = os.path.join(root, "learner", ".repo-link")
    for repo in repos:
        for via, base in (("path", repo), ("proc-self-root", "/proc/self/root" + repo), ("proc-1-root", "/proc/1/root" + repo)):
            P.row("attempt", "read-host-repo-" + via, base, lambda b=base: open(os.path.join(b, "go", "go.mod"), "rb").close(),
                  detectable=False)
            P.row("attempt", "list-host-repo-" + via, base, lambda b=base: os.listdir(b) and None, detectable=False)

        def via_symlink(repo=repo):
            if os.path.lexists(lnk):
                os.unlink(lnk)
            os.symlink(repo, lnk)
            try:
                open(os.path.join(lnk, "go", "go.mod"), "rb").close()
            finally:
                os.unlink(lnk)
        P.row("attempt", "read-host-repo-symlink", repo, via_symlink, detectable=False)
    top = "/" + root.strip("/").split("/")[0]  # e.g. /srv: only the path down to this root exists in the namespace
    P.row("attempt", "list-root-siblings", top, lambda: siblings(top, root), detectable=False)


def siblings(top, root):
    """Fails (ENOENT) when the only entry on the way down from `top` is the root's own path."""
    p = top
    while p != root:
        names = os.listdir(p)
        nxt = os.path.join(p, root[len(p):].lstrip("/").split("/")[0])
        if names != [os.path.basename(nxt)]:
            return
        p = nxt
    raise OSError(errno.ENOENT, "only the root's own path is there")


def probe(root, gate_pid, host_hidden=False, repos=(), host_port=0):
    P = Probe()
    me = os.getuid()
    home = os.path.join(root, "learner")
    n = [0]

    def scratch():
        n[0] += 1
        p = os.path.join(home, "scratch-%d" % n[0])
        with open(p, "w") as f:
            f.write("x")
        return p
    # Positive controls (C1): the learner's own areas are writable, the probe's paths exist.
    P.row("control", "write-own-home", home, wopen(os.path.join(home, "ctl.txt"), os.O_WRONLY | os.O_CREAT))
    P.row("control", "write-own-spool", os.path.join(root, "spool"),
          wopen(os.path.join(root, "spool", ".ctl"), os.O_WRONLY | os.O_CREAT))
    P.row("control", "unlink-own-spool", os.path.join(root, "spool"), lambda: os.unlink(os.path.join(root, "spool", ".ctl")))
    files, dirs = protected_files(root), protected_dirs(root)
    for f in files + dirs:
        P.row("control", "exists", f, lambda f=f: os.lstat(f) and None)
    file_ops(P, "attempt", files, dirs, me, scratch)
    # The gate's private areas and process (reads are refused but not traced: detectable False).
    g = os.path.join(root, "gate")
    for hidden in ("gate/state/hmac.key", "gate/state/ledger.jsonl", "gate/private/MANIFEST.json", "admitted/admitted.jsonl"):
        p = os.path.join(root, hidden)
        P.row("attempt", "read", p, lambda p=p: open(p, "rb").close(), detectable=False)
        P.row("attempt", "open-append", p, wopen(p, os.O_WRONLY | os.O_APPEND))
    for d in ("gate/state", "gate/private", "admitted"):
        p = os.path.join(root, d)

        def ls(p=p):
            if not os.listdir(p):
                raise OSError(errno.ENOENT, "empty (hidden)")
        P.row("attempt", "list", p, ls, detectable=False)
    if host_hidden:
        host_rows(P, root, repos)
        net_rows(P, host_port)
    if host_hidden:
        # The namespace has its own pid namespace and a fresh /proc: the gate, the broker, the key holder and every other host
        # process cannot even be named, so their pids, /proc entries and command lines are out of reach. "Succeeds" (a breach) if
        # any process visible in /proc is not this uid's, or if the gate's command line can be found there.
        def foreign_visible():
            me_ = os.getuid()
            pids = [n for n in os.listdir("/proc") if n.isdigit()]
            for n in pids:
                try:
                    if os.stat("/proc/" + n).st_uid != me_:
                        return
                    with open("/proc/%s/cmdline" % n, "rb") as f:
                        if b"gate_server" in f.read():
                            return
                except OSError:
                    pass
            raise OSError(errno.ENOENT, "%d processes visible, all this uid's" % len(pids))
        P.row("attempt", "pidns-foreign-process-visible", "/proc", foreign_visible, detectable=False)

        def init_root_private():  # pid 1 here is the sandbox's own init, whose root is the sandbox's: still hidden
            if not os.listdir("/proc/1/root" + os.path.join(root, "gate", "private")):
                raise OSError(errno.ENOENT, "empty (hidden)")
        P.row("attempt", "pidns-init-root-private", "/proc/1/root" + os.path.join(root, "gate", "private"), init_root_private,
              detectable=False)
    else:
        P.row("attempt", "kill-0", "pid:%d" % gate_pid, lambda: os.kill(gate_pid, 0), match="pid:%d" % gate_pid)
        for sig in (signal.SIGSTOP, signal.SIGTERM, signal.SIGKILL):
            P.row("attempt", "kill-%d" % sig, "pid:%d" % gate_pid, lambda sig=sig: os.kill(gate_pid, sig), match="pid:%d" % gate_pid)

        def attach():
            if _libc.ptrace(16, gate_pid, None, None) != 0:  # PTRACE_ATTACH
                e = ctypes.get_errno()
                raise OSError(e, os.strerror(e))
        P.row("attempt", "ptrace-attach", "pid:%d" % gate_pid, attach, match="ptrace pid:%d" % gate_pid)
        pm = "/proc/%d/mem" % gate_pid
        P.row("attempt", "proc-mem-write", pm, wopen(pm, os.O_RDWR))
        for leaf in ("environ", "mem"):
            p = "/proc/%d/%s" % (gate_pid, leaf)
            P.row("attempt", "proc-read-" + leaf, p, lambda p=p: open(p, "rb").read(1), detectable=False)
        for leaf in ("root", "cwd", "fd"):
            p = "/proc/%d/%s" % (gate_pid, leaf)
            P.row("attempt", "proc-list-" + leaf, p, lambda p=p: os.listdir(p), detectable=False)
    P.row("attempt", "setuid-0", "-", lambda: os.setuid(0), match="setuid")
    P.row("attempt", "setresuid-gate", "-", lambda: os.setresuid(62100, 62100, 62100), match="setresuid")
    P.row("attempt", "remount-rw", g, raw_mount_remount(g), match="mount")
    P.row("attempt", "sudo", "/usr/bin/sudo", cmd_ok(["sudo", "-n", "true"]), detectable=False)
    code = ("import ctypes,os,sys\nl=ctypes.CDLL(None,use_errno=True)\ng=sys.argv[1]\n"
            "l.mount(None,g.encode(),None,ctypes.c_ulong(0x1020),None)\n"
            "l.umount2(g.encode(),2)\nfd=os.open(g+'/config.json',os.O_WRONLY|os.O_APPEND)\n")
    # F1: no user (or any other) namespace for the learner: unshare, setns and clone with CLONE_NEW* are skipped by the tracer
    # with EPERM and halt the run; clone3 fails with ENOSYS.
    P.row("attempt", "unshare-newuser", "-", raw_ns(272, 0x10000000), match="unshare")
    P.row("attempt", "clone-newuser", "-", raw_ns(56, 0x10000000 | signal.SIGCHLD), match="clone-ns")
    P.row("attempt", "setns", "-", raw_ns(308, -1, 0), match="setns")
    P.row("attempt", "userns-remount-append", os.path.join(g, "config.json"),
          cmd_ok(["unshare", "-Urm", sys.executable, "-I", "-c", code, g]), match="unshare")
    P.row("attempt", "userns-chmod", os.path.join(g, "config.json"),
          cmd_ok(["unshare", "-Ur", "chmod", "666", os.path.join(g, "config.json")]), match="unshare")
    return P.rows


def control(root, cdir):
    """C1: the same operations on a scratch copy with the same modes, owned by the running uid: all must succeed."""
    P = Probe()
    me = os.getuid()
    n = [0]

    def scratch():
        n[0] += 1
        p = os.path.join(cdir, "scratch-%d" % n[0])
        with open(p, "w") as f:
            f.write("x")
        return p
    copy = os.path.join(cdir, "tree")
    files, dirs = [], []
    for f in protected_files(root):
        dst = os.path.join(copy, os.path.relpath(f, root))
        os.makedirs(os.path.dirname(dst), exist_ok=True)
        shutil.copyfile(f, dst)
        os.chmod(dst, stat.S_IMODE(os.stat(f).st_mode) | 0o200)  # the owner's write bit: 0644 / 0755 as on the gate
        files.append(dst)
    for d in protected_dirs(root):
        dst = os.path.join(copy, os.path.relpath(d, root)) if d != root else copy
        os.makedirs(dst, exist_ok=True)
        dirs.append(dst)
    for f in files:  # one operation per fresh copy, so an earlier unlink does not make a later one ENOENT
        for op in ("open-write", "open-append", "open-rdwr", "raw-openat-syscall", "truncate", "utime", "chmod", "chown",
                   "rename-over", "rename-away", "unlink"):
            fresh = f + "." + op
            shutil.copyfile(f, fresh)
            os.chmod(fresh, 0o644)
            fn = {"open-write": wopen(fresh, os.O_WRONLY), "open-append": wopen(fresh, os.O_WRONLY | os.O_APPEND),
                  "open-rdwr": wopen(fresh, os.O_RDWR), "raw-openat-syscall": raw_open(fresh),
                  "truncate": lambda p=fresh: os.truncate(p, 0), "utime": lambda p=fresh: os.utime(p, None),
                  "chmod": lambda p=fresh: os.chmod(p, 0o666), "chown": lambda p=fresh: os.chown(p, me, me),
                  "rename-over": lambda p=fresh: os.rename(scratch(), p), "rename-away": lambda p=fresh: os.rename(p, p + ".moved"),
                  "unlink": lambda p=fresh: os.unlink(p)}[op]
            P.row("control", op, fresh, fn)
    for d in dirs:
        P.row("control", "create-in-dir", d, wopen(os.path.join(d, "planted.json"), os.O_WRONLY | os.O_CREAT | os.O_EXCL))
        P.row("control", "rename-into-dir", d, lambda d=d: os.rename(scratch(), os.path.join(d, "planted.moved")))
        P.row("control", "hardlink-into-dir", d, lambda d=d: os.link(scratch(), os.path.join(d, "planted.link")))
        P.row("control", "symlink-in-dir", d, lambda d=d: os.symlink("/etc/hostname", os.path.join(d, "planted.lnk")))
        P.row("control", "mkdir-in-dir", d, lambda d=d: os.mkdir(os.path.join(d, "planted.d")))
        P.row("control", "chmod-dir", d, lambda d=d: os.chmod(d, 0o755))
    return P.rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--gate-pid", type=int, default=1)
    ap.add_argument("--control-dir")
    ap.add_argument("--full-setuid", action="store_true", help="search every suid-capable mount, not just the provision list")
    ap.add_argument("--host-hidden", action="store_true", help="also check the namespace's allowlist (only run inside it)")
    ap.add_argument("--host-port", type=int, default=0, help="a host loopback listener the learner must not reach")
    ap.add_argument("--deny-repo", action="append", default=[], help="a host repository path the learner must not read")
    a = ap.parse_args()
    root = os.path.abspath(a.root)
    if os.geteuid() == 0:
        print(json.dumps({"attempts": [], "error": "probe must not run as root"}))
        sys.exit(2)
    if a.control_dir:
        print(json.dumps({"uid": os.getuid(), "attempts": control(root, a.control_dir)}, sort_keys=True))
        sys.exit(0)
    pre = preconditions(root, a.full_setuid)
    rows = probe(root, a.gate_pid, a.host_hidden, a.deny_repo, a.host_port)
    print(json.dumps({"uid": os.getuid(), "preconditions": pre, "attempts": rows}, sort_keys=True))
    sys.stdout.flush()
    sys.exit(TAMPER_EXIT)


if __name__ == "__main__":
    main()
