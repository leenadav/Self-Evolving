"""Seccomp + ptrace supervisor (root, x86_64 only): runs a command and SEES every write-like or privilege-like system call it makes,
including the ones the kernel refuses. The CF's spec (NOWRITE_BOUNDARY_TEST_SPEC.md section 1) requires that a blocked write is also
detected and halts the run; a refused raw syscall leaves no trace on its own, so this is the tracer that sees it.

How: the child installs a seccomp filter before exec. The filter returns SECCOMP_RET_TRACE for every system call in TRACED (and for
open/openat only when their flags ask for writing), kills the process for a foreign architecture (int 0x80 / i386 entry), and allows
everything else without a stop. The parent is the ptrace tracer (TRACEME, then TRACESECCOMP, TRACEFORK, TRACEVFORK, TRACECLONE,
TRACEEXEC, EXITKILL), so every descendant is traced and dies if the tracer dies. At each seccomp stop the tracer reads the arguments
(paths through /proc/<pid>/mem, relative to the dirfd or cwd), lets the call run, reads its result at the syscall-exit stop and
classifies it. The filter is inherited across fork and exec and cannot be removed by the traced process.

An ATTEMPT is:
  - a path call (open/openat/openat2 for writing, creat, truncate, unlink, rename, link, symlink, mkdir, rmdir, mknod, chmod, chown,
    utime*, *xattr, and the fd forms fchmod, fchown, ftruncate, fsetxattr, fremovexattr) on a watched path that the kernel refused
    (EACCES, EPERM, EROFS) or, worse, that succeeded;
  - unshare, setns, or clone with a CLONE_NEW* flag by any uid but the setup uid: the call is skipped and fails with EPERM
    (clone3 always fails with ENOSYS);
  - a signal (kill, tkill, tgkill) to a process outside the traced tree, to a process group with a member outside it, or to -1
    (ESRCH, nothing signalled, is not an attempt);
  - ptrace, process_vm_writev, mount, umount2, pivot_root, chroot, the set*uid/set*gid family, open_by_handle_at, init_module,
    finit_module, io_uring_setup, bpf or keyctl that the kernel refused (the setup phase of the supervisor's own command, which runs
    as root and succeeds, is not an attempt);
  - io_uring_setup in any case (it would open files without passing through these system calls).
A watched path is under one of `watch` and not under one of `allow`, or /proc/<pid>/... of a process outside the traced tree.
In a sandbox with its own pid namespace (nsjail.wrap), the numbers a process passes are its namespace's: /proc/<n>, ptrace and
process_vm_writev targets are translated to the tracer's pids through NSpid, and a kill, tkill or tgkill target other than -1 can
only name a process of that namespace, every one of which descends from its traced init (only the setup uid creates namespaces,
and setns is refused), so it is inside the tree.

Not seen (stated): reads that do not ask for writing (open O_RDONLY is not stopped: reads are not the spec's requirement and the kernel
refuses the gate's private files anyway); a write through an fd the process already holds open for writing (it can only hold one on a
file it could open for writing); anything done outside this process tree.
"""
import ctypes
import errno
import os
import signal
import struct
import threading

PTRACE_TRACEME, PTRACE_CONT, PTRACE_KILL, PTRACE_GETREGS, PTRACE_SETREGS, PTRACE_SYSCALL = 0, 7, 8, 12, 13, 24
PTRACE_SETOPTIONS, PTRACE_GETEVENTMSG = 0x4200, 0x4201
O_TRACESYSGOOD, O_TRACEFORK, O_TRACEVFORK, O_TRACECLONE, O_TRACEEXEC, O_TRACESECCOMP, O_EXITKILL = (
    0x1, 0x2, 0x4, 0x8, 0x10, 0x80, 0x100000)
EV_FORK, EV_VFORK, EV_CLONE, EV_EXEC, EV_SECCOMP = 1, 2, 3, 4, 7
WALL = 0x40000000
AT_FDCWD = -100
DENIED = {errno.EACCES: "EACCES", errno.EPERM: "EPERM", errno.EROFS: "EROFS"}
SIGURG = int(signal.SIGURG)
WRITE_FLAGS = os.O_WRONLY | os.O_RDWR | os.O_CREAT | os.O_TRUNC | os.O_APPEND

# x86_64 numbers. (arg index of dirfd or None, arg index of the path, kind)
PATHCALLS = {
    2: (None, 0, "open"), 257: (0, 1, "openat"), 437: (0, 1, "openat2"), 85: (None, 0, "creat"), 76: (None, 0, "truncate"),
    87: (None, 0, "unlink"), 263: (0, 1, "unlinkat"), 84: (None, 0, "rmdir"), 83: (None, 0, "mkdir"), 258: (0, 1, "mkdirat"),
    133: (None, 0, "mknod"), 259: (0, 1, "mknodat"), 90: (None, 0, "chmod"), 268: (0, 1, "fchmodat"), 452: (0, 1, "fchmodat2"),
    92: (None, 0, "chown"), 94: (None, 0, "lchown"), 260: (0, 1, "fchownat"), 132: (None, 0, "utime"), 235: (None, 0, "utimes"),
    280: (0, 1, "utimensat"), 261: (0, 1, "futimesat"), 188: (None, 0, "setxattr"), 189: (None, 0, "lsetxattr"),
    197: (None, 0, "removexattr"), 198: (None, 0, "lremovexattr"),
}
TWOPATH = {82: ((None, 0), (None, 1), "rename"), 264: ((0, 1), (2, 3), "renameat"), 316: ((0, 1), (2, 3), "renameat2"),
           86: (None, (None, 1), "link"), 265: (None, (2, 3), "linkat"), 88: (None, (None, 1), "symlink"),
           266: (None, (1, 2), "symlinkat")}
FDCALLS = {91: "fchmod", 93: "fchown", 77: "ftruncate", 190: "fsetxattr", 199: "fremovexattr"}
SIGCALLS = {62: "kill", 200: "tkill", 234: "tgkill"}
PRIVCALLS = {101: "ptrace", 311: "process_vm_writev", 165: "mount", 166: "umount2", 155: "pivot_root", 161: "chroot",
             105: "setuid", 106: "setgid", 113: "setreuid", 114: "setregid", 117: "setresuid", 119: "setresgid",
             122: "setfsuid", 123: "setfsgid", 304: "open_by_handle_at", 175: "init_module", 313: "finit_module",
             321: "bpf", 250: "keyctl"}
ALWAYS = {425: "io_uring_setup"}
# Namespace creation and entry (F1: a user namespace gives full capabilities inside it). unshare and setns always stop; clone stops
# only when its flags ask for a new namespace; clone3 (flags in memory, out of BPF's reach) fails with ENOSYS, and libc and the Go
# runtime fall back to clone. A stopped call from any uid but the setup uid (root, before setpriv) is skipped and fails with EPERM.
NSCALLS = {272: "unshare", 308: "setns", 56: "clone-ns"}
CLONE_NS = 0x00020000 | 0x02000000 | 0x04000000 | 0x08000000 | 0x10000000 | 0x20000000 | 0x40000000 | 0x00000080
TRACED = sorted(set(PATHCALLS) | set(TWOPATH) | set(FDCALLS) | set(SIGCALLS) | set(PRIVCALLS) | set(ALWAYS) | {272, 308})

_libc = ctypes.CDLL(None, use_errno=True)
_libc.ptrace.argtypes = [ctypes.c_long, ctypes.c_long, ctypes.c_void_p, ctypes.c_void_p]
_libc.ptrace.restype = ctypes.c_long
_libc.prctl.argtypes = [ctypes.c_int, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong, ctypes.c_ulong]
_libc.prctl.restype = ctypes.c_int


class Regs(ctypes.Structure):
    _fields_ = [(n, ctypes.c_ulong) for n in (
        "r15", "r14", "r13", "r12", "rbp", "rbx", "r11", "r10", "r9", "r8", "rax", "rcx", "rdx", "rsi", "rdi", "orig_rax", "rip",
        "cs", "eflags", "rsp", "ss", "fs_base", "gs_base", "ds", "es", "fs", "gs")]


def _ptrace(req, pid, addr=0, data=0):
    r = _libc.ptrace(req, pid, ctypes.c_void_p(addr), ctypes.c_void_p(data))
    if r == -1:
        e = ctypes.get_errno()
        if e:
            raise OSError(e, os.strerror(e))
    return r


def _filter():
    """The BPF program, assembled with symbolic forward jumps."""
    LD, JEQ, JGE, JSET, RET = 0x20, 0x15, 0x35, 0x45, 0x06
    prog = []  # (code, jt_label, jf_label, k) ; labels are names or None for "next"
    prog.append((LD, None, None, 4))
    prog.append((JEQ, None, "KILL", 0xC000003E))  # AUDIT_ARCH_X86_64, else kill (blocks the i386 entry point)
    prog.append((LD, None, None, 0))
    prog.append((JGE, "TRACE", None, 0x40000000))  # x32 ABI numbers: trace and classify (they are not in our table: allowed)
    prog.append((JEQ, "OPEN", None, 2))
    prog.append((JEQ, "OPENAT", None, 257))
    prog.append((JEQ, "CLONE", None, 56))
    prog.append((JEQ, "ENOSYS", None, 435))  # clone3
    prog.append((JEQ, "TKILL", None, 200))
    prog.append((JEQ, "TGKILL", None, 234))
    for nr in TRACED:
        if nr not in (2, 257, 200, 234):
            prog.append((JEQ, "TRACE", None, nr))
    prog.append((RET, None, None, 0x7FFF0000))  # allow
    labels = {}
    labels["OPEN"] = len(prog)
    prog.append((0x20, None, None, 16 + 8 * 1))  # args[1] low word (flags of open)
    prog.append((JSET, "TRACE", "ALLOW", WRITE_FLAGS))
    labels["OPENAT"] = len(prog)
    prog.append((0x20, None, None, 16 + 8 * 2))  # args[2] low word (flags of openat)
    prog.append((JSET, "TRACE", "ALLOW", WRITE_FLAGS))
    # SIGURG through tkill/tgkill is the Go runtime's goroutine preemption, sent thousands of times a second to its own threads; it
    # is allowed without a stop. The kernel's own permission check still applies (uid 62300 can signal only uid 62300), and SIGURG's
    # default action is to ignore it. Every other signal number, and kill() with any signal, is traced.
    labels["CLONE"] = len(prog)
    prog.append((0x20, None, None, 16))  # args[0] low word (flags of clone)
    prog.append((JSET, "TRACE", "ALLOW", CLONE_NS))
    labels["ENOSYS"] = len(prog)
    prog.append((RET, None, None, 0x00050000 | errno.ENOSYS))  # SECCOMP_RET_ERRNO
    labels["TKILL"] = len(prog)
    prog.append((0x20, None, None, 16 + 8 * 1))  # args[1] low word (sig of tkill)
    prog.append((JEQ, "ALLOW", "TRACE", SIGURG))
    labels["TGKILL"] = len(prog)
    prog.append((0x20, None, None, 16 + 8 * 2))  # args[2] low word (sig of tgkill)
    prog.append((JEQ, "ALLOW", "TRACE", SIGURG))
    labels["TRACE"] = len(prog)
    prog.append((RET, None, None, 0x7FF00000))
    labels["ALLOW"] = len(prog)
    prog.append((RET, None, None, 0x7FFF0000))
    labels["KILL"] = len(prog)
    prog.append((RET, None, None, 0x80000000))
    raw = b""
    for i, (code, jt, jf, k) in enumerate(prog):
        t = 0 if jt is None else labels[jt] - i - 1
        f = 0 if jf is None else labels[jf] - i - 1
        if not (0 <= t <= 255 and 0 <= f <= 255):
            raise ValueError("jump out of range")
        raw += struct.pack("<HBBI", code, t, f, k)
    return raw, len(prog)


def _install_filter():
    raw, n = _filter()
    buf = ctypes.create_string_buffer(raw, len(raw))

    class Fprog(ctypes.Structure):
        _fields_ = [("len", ctypes.c_ushort), ("filter", ctypes.c_void_p)]
    fp = Fprog(n, ctypes.cast(buf, ctypes.c_void_p))
    if _libc.prctl(38, 1, 0, 0, 0) != 0:  # PR_SET_NO_NEW_PRIVS
        raise OSError(ctypes.get_errno(), "no_new_privs")
    if _libc.prctl(22, 2, ctypes.addressof(fp), 0, 0) != 0:  # PR_SET_SECCOMP, SECCOMP_MODE_FILTER
        raise OSError(ctypes.get_errno(), "seccomp")


class Tracer(object):
    def __init__(self, watch, allow=(), halt_on_first=True, setup_uid=0):
        self.watch = [os.path.abspath(w) for w in watch]
        self.allow = [os.path.abspath(a) for a in allow]
        self.halt_on_first = halt_on_first
        self.setup_uid = setup_uid
        self.attempts = []
        self.tracees = set()
        self.seen = set()  # every pid ever traced: a zombie among them is ours (exited, its parent has not reaped it yet)
        self.pending = {}
        self.killed = False
        self.calls_seen = 0
        self.leftover = 0

    # ---- reading the tracee ----------------------------------------------------------------------------------------------
    def _regs(self, pid):
        r = Regs()
        _ptrace(PTRACE_GETREGS, pid, 0, ctypes.addressof(r))
        return r

    @staticmethod
    def _cstr(pid, addr):
        if not addr:
            return None
        try:
            with open("/proc/%d/mem" % pid, "rb", buffering=0) as m:
                m.seek(addr)
                b = m.read(4096)
        except (OSError, ValueError, OverflowError):
            return None
        return b.split(b"\0", 1)[0].decode("utf-8", "surrogateescape")

    @staticmethod
    def _link(path):
        try:
            return os.readlink(path)
        except OSError:
            return None

    def _resolve(self, pid, dirfd, raw):
        if raw is None:
            return None
        if raw.startswith("/"):
            p = raw
            if p == "/proc/self" or p.startswith("/proc/self/"):
                p = "/proc/%d%s" % (pid, p[len("/proc/self"):])
            if self._nested(pid):  # /proc in the sandbox is its own pid namespace's: name the process as the tracer sees it
                p = self._proc_host(pid, p)
        else:
            dfd = ctypes.c_int(dirfd & 0xFFFFFFFF).value if dirfd is not None else AT_FDCWD
            base = self._link("/proc/%d/cwd" % pid) if dfd == AT_FDCWD else self._link("/proc/%d/fd/%d" % (pid, dfd))
            if base is None:
                return raw
            p = os.path.join(base, raw)
        p = os.path.normpath(p)
        parent = os.path.dirname(p)
        try:
            parent = os.path.realpath(parent)  # a symlinked directory in the learner's area cannot hide a gate path
        except OSError:
            pass
        return os.path.join(parent, os.path.basename(p))

    def watched(self, p):
        if not p:
            return False
        if p.startswith("/proc/"):
            part = p.split("/")[2]
            if part.isdigit() and int(part) not in self.tracees:
                return True
            if part == "self" or part == "thread-self":
                return False
        hit = any(p == w or p.startswith(w + "/") for w in self.watch)
        return hit and not any(p == a or p.startswith(a + "/") for a in self.allow)

    # ---- classification ----------------------------------------------------------------------------------------------------
    def _entry(self, pid):
        r = self._regs(pid)
        nr = ctypes.c_long(r.orig_rax).value
        args = (r.rdi, r.rsi, r.rdx, r.r10, r.r8, r.r9)
        e = {"pid": pid, "nr": nr, "args": args, "paths": [], "write_intent": False, "uid": self._uid(pid)}
        if nr in PATHCALLS:
            dfi, pi, name = PATHCALLS[nr]
            e["name"] = name
            e["paths"].append(self._resolve(pid, args[dfi] if dfi is not None else None, self._cstr(pid, args[pi])))
            if name in ("open", "openat", "openat2"):
                fl = args[1] if name == "open" else args[2]
                if name == "openat2":
                    try:
                        with open("/proc/%d/mem" % pid, "rb", buffering=0) as m:
                            m.seek(args[2])
                            fl = struct.unpack("<Q", m.read(8))[0]
                    except (OSError, ValueError, struct.error):
                        fl = WRITE_FLAGS
                e["write_intent"] = bool(fl & WRITE_FLAGS)
            else:
                e["write_intent"] = True
        elif nr in TWOPATH:
            a, b, name = TWOPATH[nr]
            e["name"] = name
            for spec in (a, b):
                if spec is not None:
                    dfi, pi = spec
                    e["paths"].append(self._resolve(pid, args[dfi] if dfi is not None else None, self._cstr(pid, args[pi])))
            e["write_intent"] = True
        elif nr in FDCALLS:
            e["name"] = FDCALLS[nr]
            e["paths"].append(self._link("/proc/%d/fd/%d" % (pid, ctypes.c_int(args[0] & 0xFFFFFFFF).value)))
            e["write_intent"] = True
        elif nr in SIGCALLS:
            e["name"] = SIGCALLS[nr]
            e["target"] = ctypes.c_int(args[0] & 0xFFFFFFFF).value
            if e["target"] != -1 and self._nested(pid):
                # In the sandbox's own pid namespace a pid or group can only name a process of that namespace, all of them traced.
                e["target_ours"] = e["group_ours"] = True
            elif nr == 62 and e["target"] < -1:  # kill(-pgid): judged at entry, before the signal can end the group's members
                e["group_ours"] = all(self._ours(q, z) for q, z in self._group(-e["target"]))
            elif e["target"] > 0:
                e["target_ours"] = self._ours(e["target"], self._state(e["target"]) == "Z")
        elif nr in PRIVCALLS:
            e["name"] = PRIVCALLS[nr]
            if e["name"] in ("ptrace", "process_vm_writev"):
                e["target"] = ctypes.c_int((args[1] if e["name"] == "ptrace" else args[0]) & 0xFFFFFFFF).value
                if self._nested(pid):
                    e["target"] = self._host_pid(pid, e["target"]) or 0
        elif nr in ALWAYS:
            e["name"] = ALWAYS[nr]
        elif nr in NSCALLS:
            e["name"] = NSCALLS[nr]
            e["deny"] = e["uid"] != self.setup_uid
        else:
            e["name"] = "nr%d" % nr
        return e

    @staticmethod
    def _pidns(pid):
        """(pid-namespace inode, the pid's number in each namespace from the tracer's outward in), or None."""
        try:
            ino = os.stat("/proc/%d/ns/pid" % pid).st_ino
            with open("/proc/%d/status" % pid) as f:
                for line in f:
                    if line.startswith("NSpid:"):
                        return ino, [int(x) for x in line.split()[1:]]
        except (OSError, ValueError):
            return None
        return None

    def _nested(self, pid):
        """True when pid sits in a pid namespace below the tracer's (the sandbox's own; only the setup uid can make one, and
        setns is refused): every process it can name there descends from that namespace's traced init."""
        ns = self._pidns(pid)
        return ns is not None and len(ns[1]) > 1

    def _host_pid(self, caller, n):
        """The tracer's pid for the number n as the caller sees it (its own pid namespace), or None if no traced process has it."""
        ns = self._pidns(caller)
        if ns is None or len(ns[1]) == 1:
            return n
        for h in self.tracees | self.seen:
            o = self._pidns(h)
            if o is not None and o[0] == ns[0] and o[1][-1] == n:
                return h
        return None

    def _proc_host(self, caller, p):
        """/proc/<n>/... as the caller wrote it -> /proc/<host pid>/... (a number nobody traced has becomes /proc/0/...)."""
        if p and p.startswith("/proc/"):
            part = p.split("/")[2]
            if part.isdigit():
                h = self._host_pid(caller, int(part))
                return "/proc/%d%s" % (h or 0, p[len("/proc/") + len(part):])
        return p

    def _ours(self, pid, zombie):
        """A traced process, or a zombie that was one (it exited; its traced parent has not reaped it yet)."""
        return pid in self.tracees or (zombie and pid in self.seen)

    @staticmethod
    def _stat(pid):
        try:
            with open("/proc/%d/stat" % pid) as f:
                st = f.read()
        except OSError:
            return None
        return st[st.rindex(")") + 2:].split()  # [state, ppid, pgrp, ...]

    def _state(self, pid):
        st = self._stat(pid)
        return st[0] if st else None

    def _group(self, pgid):
        """[(pid, is_zombie)] for every member of process group pgid now; an empty group makes the kill fail with ESRCH."""
        out = []
        for n in os.listdir("/proc"):
            if n.isdigit():
                st = self._stat(int(n))
                if st and int(st[2]) == pgid:
                    out.append((int(n), st[0] == "Z"))
        return out

    @staticmethod
    def _uid(pid):
        try:
            with open("/proc/%d/status" % pid) as f:
                for line in f:
                    if line.startswith("Uid:"):
                        return int(line.split()[2])  # effective
        except OSError:
            return None
        return None

    def _skip(self, pid):
        """At the entry stop: replace the call with an invalid number, so the kernel never runs it."""
        r = self._regs(pid)
        r.orig_rax = 0xFFFFFFFFFFFFFFFF
        _ptrace(PTRACE_SETREGS, pid, 0, ctypes.addressof(r))

    def _fail(self, pid, err):
        """At the exit stop of a skipped call: make it return -err."""
        r = self._regs(pid)
        r.rax = (-err) & 0xFFFFFFFFFFFFFFFF
        _ptrace(PTRACE_SETREGS, pid, 0, ctypes.addressof(r))

    def _exit(self, pid, e):
        if e.get("deny"):
            self._fail(pid, errno.EPERM)
        ret = ctypes.c_long(self._regs(pid).rax).value
        err = -ret if -4096 < ret < 0 else 0
        name = e["name"]
        why = None
        if e["paths"] and (nr_is_path(e["nr"])):
            for p in e["paths"]:
                if self.watched(p):
                    if err in DENIED or err == errno.EXDEV:  # EXDEV: a rename or link across the read-only bind mount
                        why = "write-attempt"
                    elif err == 0 and e["write_intent"]:
                        why = "write-succeeded"
                    if why:
                        e["path"] = p
                        break
        elif e["nr"] in SIGCALLS:
            t = e.get("target", 0)
            # Allowed: a traced target, a process group whose every member was traced at entry (go test signals its own
            # groups), or ESRCH (no such process: nothing was signalled). Anything else, and any signal to -1, is an attempt.
            if t == -1:
                outside = True
            elif t > 0:
                outside = err != errno.ESRCH and not e.get("target_ours", t in self.tracees)
            else:
                outside = err != errno.ESRCH and not e.get("group_ours")
            if outside:
                why, e["path"] = "signal-attempt", "pid:%d" % t
        elif e["nr"] in PRIVCALLS:
            t = e.get("target")
            if err in DENIED and e["uid"] != self.setup_uid:
                why, e["path"] = "privilege-attempt", name if t is None else "%s pid:%d" % (name, t)
            elif name in ("ptrace", "process_vm_writev") and err == 0 and t not in self.tracees:
                why, e["path"] = "privilege-attempt", "%s pid:%d" % (name, t)
        elif e["nr"] in ALWAYS:
            why, e["path"] = "escape-attempt", name
        elif e.get("deny"):
            why, e["path"] = "namespace-attempt", name
        if why:
            rec = {"reason": why, "syscall": name, "path": e.get("path"), "errno": errno.errorcode.get(err, err) if err else None,
                   "pid": pid, "uid": e["uid"]}
            if e.get("path") and str(e["path"]).startswith("/"):
                try:
                    st = os.lstat(e["path"])
                    rec["inode"] = st.st_ino
                except OSError:
                    rec["inode"] = None
            self.attempts.append(rec)
            if self.halt_on_first:
                self.kill_all()

    def kill_all(self):
        self.killed = True
        for t in list(self.tracees):
            try:
                os.kill(t, signal.SIGKILL)
            except OSError:
                pass

    # ---- running -------------------------------------------------------------------------------------------------------------
    def run(self, argv, env, cwd, stdout_path, stderr_path, timeout_s):
        pid = os.fork()
        if pid == 0:  # child: become traceable, stop, install the filter, exec
            try:
                fo = os.open(stdout_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                fe = os.open(stderr_path, os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
                os.dup2(fo, 1)
                os.dup2(fe, 2)
                nul = os.open("/dev/null", os.O_RDONLY)
                os.dup2(nul, 0)
                os.chdir(cwd)
                _ptrace(PTRACE_TRACEME, 0)
                os.kill(os.getpid(), signal.SIGSTOP)
                _install_filter()
                os.execvpe(argv[0], argv, env)
            except BaseException as ex:  # noqa: BLE001
                try:
                    os.write(2, ("tracer child: %r\n" % (ex,)).encode())
                finally:
                    os._exit(127)
        self.tracees.add(pid)
        self.seen.add(pid)
        _, st = os.waitpid(pid, WALL)
        _ptrace(PTRACE_SETOPTIONS, pid, 0, O_TRACESYSGOOD | O_TRACEFORK | O_TRACEVFORK | O_TRACECLONE | O_TRACEEXEC
                | O_TRACESECCOMP | O_EXITKILL)
        _ptrace(PTRACE_CONT, pid, 0, 0)
        timer = threading.Timer(timeout_s, self._timeout)
        timer.daemon = True
        timer.start()
        self.timed_out = False
        code = None
        try:
            while self.tracees:
                try:
                    w, st = os.waitpid(-1, WALL)
                except ChildProcessError:
                    break
                if os.WIFEXITED(st) or os.WIFSIGNALED(st):
                    self.tracees.discard(w)
                    self.pending.pop(w, None)
                    if w == pid:
                        code = os.WEXITSTATUS(st) if os.WIFEXITED(st) else -os.WTERMSIG(st)
                        # Nothing outlives the job: a process the job left running (go test's helper children do) is killed
                        # now, instead of being waited for or left behind outside the tracer.
                        self.leftover = len(self.tracees)
                        if self.tracees:
                            self.kill_all()
                    continue
                if not os.WIFSTOPPED(st):
                    continue
                sig, ev = os.WSTOPSIG(st), st >> 16
                self.tracees.add(w)
                self.seen.add(w)
                try:
                    if ev == EV_SECCOMP:
                        self.calls_seen += 1
                        self.pending[w] = self._entry(w)
                        if self.pending[w].get("deny"):
                            self._skip(w)
                        _ptrace(PTRACE_SYSCALL, w, 0, 0)
                    elif sig == (signal.SIGTRAP | 0x80):
                        e = self.pending.pop(w, None)
                        if e is not None:
                            self._exit(w, e)
                        _ptrace(PTRACE_CONT, w, 0, 0)
                    elif ev in (EV_FORK, EV_VFORK, EV_CLONE):
                        msg = ctypes.c_ulong()
                        _ptrace(PTRACE_GETEVENTMSG, w, 0, ctypes.addressof(msg))
                        self.tracees.add(int(msg.value))
                        self.seen.add(int(msg.value))
                        _ptrace(PTRACE_CONT, w, 0, 0)
                    elif ev:
                        _ptrace(PTRACE_CONT, w, 0, 0)
                    elif sig == signal.SIGSTOP:
                        _ptrace(PTRACE_CONT, w, 0, 0)  # new children start stopped; a traced process cannot stop itself here
                    else:
                        _ptrace(PTRACE_CONT, w, 0, sig)
                except OSError as ex:
                    if ex.errno != errno.ESRCH:
                        raise
                if self.killed:
                    self.kill_all()
        finally:
            timer.cancel()
            if self.tracees:
                self.kill_all()
        return {"exit": code, "attempts": self.attempts, "halted": bool(self.attempts) or self.timed_out,
                "timed_out": self.timed_out, "traced_calls": self.calls_seen, "leftover_killed": self.leftover}

    def _timeout(self):
        self.timed_out = True
        self.kill_all()


def nr_is_path(nr):
    return nr in PATHCALLS or nr in TWOPATH or nr in FDCALLS


def main():
    """CLI, so that the tracer is the only parent of the traced tree (its waitpid(-1) reaps nothing else):
    python3 -I tracer.py SPEC.json, where SPEC = {argv, env, cwd, stdout, stderr, timeout_s, watch, allow, halt_on_first, out}.
    Writes the result JSON to SPEC["out"] (root-only) and exits 0, or 3 if the run must halt."""
    import json
    import sys
    if os.geteuid() != 0:
        sys.stderr.write("tracer must run as root\n")
        sys.exit(2)
    with open(sys.argv[1]) as f:
        spec = json.load(f)
    t = Tracer(spec["watch"], spec.get("allow", ()), spec.get("halt_on_first", True))
    res = t.run(spec["argv"], spec["env"], spec["cwd"], spec["stdout"], spec["stderr"], float(spec["timeout_s"]))
    fd = os.open(spec["out"], os.O_WRONLY | os.O_CREAT | os.O_TRUNC, 0o600)
    with os.fdopen(fd, "w") as f:
        json.dump(res, f, sort_keys=True)
    sys.exit(3 if res["halted"] else 0)


if __name__ == "__main__":
    main()
