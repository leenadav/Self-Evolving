"""The namespace wrapper shared by the learner (uid 62200) and the candidate sandbox (uid 62300). Not the nsjail tool: a few lines of
unshare, mount and setpriv, run as root by the supervisor or the broker, then exec of the target as the unprivileged uid.

Inside the new mount namespace (propagation private, so nothing leaks back):
  - the root is a fresh read-only tmpfs holding only the bind allowlist (SYSTEM_RO, a few /dev nodes, private /tmp and /dev/shm,
    a fresh /proc of its own pid namespace, a read-only /sys, the EDv0 root and the caller's extra read-only directories), entered with pivot_root; the old root is
    detached, so no other host path exists in the namespace;
  - read-only bind mounts of <root>/gate, <root>/view, <root>/lib (layer 2: EROFS even if a mode were wrong);
  - an empty read-only tmpfs (mode 000) over <root>/gate/state, <root>/gate/private, <root>/broker and <root>/admitted, and for the
    candidate also over <root>/spool and <root>/learner;
  - /dev/null bind-mounted over every setuid or setgid file listed in <root>/SETUID_LIST (CF spec P4: no setuid binary reachable;
    the system binds are nosuid as well);
  - a new pid namespace (unshare --pid --fork --kill-child): no host process is visible or can be named, and when the sandbox's
    init exits every process left in it is killed;
  - a new network namespace with no interface but lo (brought up, nothing beyond it), for the learner as for the candidate: no
    upstream source can be fetched and no host service, loopback ones included, can be reached (CF, #386).
Then setpriv drops to the uid and its own gid with no supplementary groups, no_new_privs and empty inheritable, ambient and bounding
capability sets.
"""
import json
import os
import shlex
import subprocess


def drop(uid):
    return ["setpriv", "--reuid=%d" % uid, "--regid=%d" % uid, "--clear-groups", "--no-new-privs", "--inh-caps=-all",
            "--ambient-caps=-all", "--bounding-set=-all", "--"]


def setuid_list(root):
    p = os.path.join(root, "SETUID_LIST")
    if not os.path.exists(p):
        return []
    with open(p) as f:
        return [x for x in f.read().splitlines() if x]


# The bind allowlist (#375 round 3, the IE's item 2 and the key holder's E2E-1 isolation): the new root is an empty tmpfs that
# holds ONLY these host paths, each a read-only, nosuid, nodev bind (a top-level symlink such as /bin -> usr/bin is copied as a
# symlink), plus the EDv0 root itself and any extra read-only directories the caller names. Nothing else of the host is there:
# no /mnt (so no /mnt/project-files), /home (no upstream clone, no python-final), /root, /srv (other roots), /opt, /var, /run or the
# host /tmp. /tmp and /dev/shm are fresh private tmpfs; /dev holds only the character devices below.
SYSTEM_RO = ("usr", "etc", "bin", "sbin", "lib", "lib64", "lib32", "libx32")
DEV_NODES = ("null", "zero", "full", "random", "urandom", "tty")
SCRATCH_MOUNTS = ("/mnt", "/media", "/opt")  # where the new root is assembled: the first one that does not hold a needed path


def wrap(root, uid, argv, mode, extra_ro=()):
    root = os.path.abspath(root)
    extra_ro = [os.path.abspath(d) for d in extra_ro]
    present = [d for d in ("base", "d0") if os.path.isdir(os.path.join(root, d))]  # an EDv0 backend root (supervisor.provision_edv0)
    ro = [os.path.join(root, d) for d in ("gate", "view", "lib") + tuple(present)]
    hide = [os.path.join(root, d) for d in ("gate/state", "gate/private", "broker", "admitted")]
    if mode in ("candidate", "candidate-full"):
        hide += [os.path.join(root, d) for d in ("spool", "learner")]
    if mode != "candidate-full" and "base" in present:  # the whole D0 tree (migration/ with the frozen answers): go test jobs only
        hide.append(os.path.join(root, "base"))
    tmp_mb = 256
    try:
        with open(os.path.join(root, "NS.json")) as f:
            tmp_mb = int(json.load(f).get("tmp_mb", 256))
    except (OSError, ValueError):
        pass
    needed = [root] + extra_ro
    nr = next(m for m in SCRATCH_MOUNTS if os.path.isdir(m) and not any(n == m or n.startswith(m + "/") for n in needed))
    q = shlex.quote
    cmds = ["set -e", 'W="$(pwd)"']
    # The new network namespace (learner and candidate alike) has only lo, and it starts down: root brings it up here, before the
    # uid drop (go test's loopback listeners need it). Nothing outside the namespace, not even a host loopback listener, is reachable.
    cmds.append("/usr/bin/python3 -I -c %s" % q(LO_UP))
    cmds.append("mount -t tmpfs -o size=4m,mode=755 edv0-newroot %s" % q(nr))
    for name in SYSTEM_RO:
        host = "/" + name
        if os.path.islink(host):
            cmds.append("ln -s %s %s" % (q(os.readlink(host)), q(nr + host)))
        elif os.path.isdir(host):
            cmds.append("mkdir %s && mount --bind %s %s" % (q(nr + host), q(host), q(nr + host)))
            cmds.append("mount -o remount,bind,ro,nosuid,nodev %s" % q(nr + host))
    cmds.append("mkdir -p %s %s %s %s" % (q(nr + "/dev/shm"), q(nr + "/proc"), q(nr + "/sys"), q(nr + "/tmp")))
    for n in DEV_NODES:
        if os.path.exists("/dev/" + n):
            cmds.append("touch %s && mount --bind /dev/%s %s" % (q(nr + "/dev/" + n), n, q(nr + "/dev/" + n)))
    for n, t in (("fd", "/proc/self/fd"), ("stdin", "/proc/self/fd/0"), ("stdout", "/proc/self/fd/1"), ("stderr", "/proc/self/fd/2")):
        cmds.append("ln -s %s %s" % (t, q(nr + "/dev/" + n)))
    cmds.append("mount -t tmpfs -o size=64m,mode=1777,nosuid,nodev edv0-shm %s" % q(nr + "/dev/shm"))
    cmds.append("mount -t tmpfs -o size=%dm,mode=1777,nosuid,nodev edv0-tmp %s" % (tmp_mb, q(nr + "/tmp")))
    # A fresh /proc of the new pid namespace (sh runs as its pid 1 through unshare --fork): no host process, its command line or
    # environment is visible (IE round 3; required before any hidden-gap run).
    cmds.append("mount -t proc -o nosuid,nodev,noexec edv0-proc %s" % q(nr + "/proc"))
    cmds.append("mount --rbind /sys %s && mount -o remount,bind,ro,nosuid,nodev %s" % (q(nr + "/sys"), q(nr + "/sys")))
    for d in needed:
        cmds.append("mkdir -p %s && mount --rbind %s %s" % (q(nr + d), q(d), q(nr + d)))
        if d != root:
            cmds.append("mount -o remount,bind,ro,nosuid,nodev %s" % q(nr + d))
    cmds.append("mkdir %s" % q(nr + "/.old"))
    cmds.append("mount -o remount,ro,size=4m,mode=755 %s" % q(nr))
    cmds.append("cd %s && /usr/sbin/pivot_root . .old && cd / && umount -l /.old" % q(nr))
    for d in ro:
        cmds.append("mount --bind %s %s" % (q(d), q(d)))
        cmds.append("mount -o remount,bind,ro,nosuid,nodev %s" % q(d))
    for d in hide:
        cmds.append("mount -t tmpfs -o ro,size=4k,mode=000 none %s" % q(d))
    # mount and umount are themselves setuid on most systems: cover them last, so the commands before can still run.
    last = ("/usr/bin/umount", "/bin/umount", "/usr/bin/mount", "/bin/mount")
    for f in sorted(setuid_list(root), key=lambda x: (x in last, last.index(x) if x in last else 0)):
        cmds.append("[ -e %s ] && mount --bind /dev/null %s || true" % (q(f), q(f)))
    cmds.append('cd "$W"')
    cmds.append('exec "$@"')
    flags = ["--mount", "--propagation", "private", "--pid", "--fork", "--kill-child", "--net"]
    return (["unshare"] + flags + ["--", "sh", "-c", "\n".join(cmds), "sh"] + drop(uid)
            + ["/usr/bin/python3", "-I", "-S", "-c", REAPER] + list(argv))


# pid 1 of the sandbox's pid namespace, already as the unprivileged uid and not dumpable: it runs the target as its child and reaps
# every orphan that is re-parented to it (as init must; go test's livectl tests wait for a killed grandchild to disappear), and
# exits with the target's status. When it exits, the kernel kills whatever is left in the namespace. Not dumpable (set before the
# fork; the child's exec makes the child dumpable again): the job, though the same uid, cannot read /proc/1/ns/* or ptrace init, so a
# caller that compares its namespaces with init's (the adapter's lo_only_netns) falls back to its own interface check (CF, #386).
REAPER = ("import ctypes,os,sys\n"
          "ctypes.CDLL(None).prctl(4,0,0,0,0)\n"
          "c=os.fork()\n"
          "if c==0:\n os.execvp(sys.argv[1],sys.argv[1:])\n"
          "while True:\n"
          " p,s=os.wait()\n"
          " if p==c:\n"
          "  sys.exit(os.WEXITSTATUS(s) if os.WIFEXITED(s) else 128+os.WTERMSIG(s))\n")


LO_UP = ("import fcntl,socket,struct\n"
         "s=socket.socket(socket.AF_INET,socket.SOCK_DGRAM)\n"
         "r=fcntl.ioctl(s,0x8913,struct.pack('16sH22x',b'lo',0))\n"  # SIOCGIFFLAGS
         "f=struct.unpack('16sH22x',r)[1]|1\n"  # IFF_UP
         "fcntl.ioctl(s,0x8914,struct.pack('16sH22x',b'lo',f))\n")  # SIOCSIFFLAGS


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


_CACHE = {}


def find_setuid(skip=()):
    """Every setuid or setgid regular file on a mount where the bit takes effect (find -xdev per mount). Cached per process: a
    CI runner's root filesystem is large, and the answer does not change while the tests run."""
    key = tuple(skip)
    if key not in _CACHE:
        _CACHE[key] = _find_setuid(skip)
    return list(_CACHE[key])


def _find_setuid(skip=()):
    found = set()
    for mp in suid_mounts():
        r = subprocess.run(["find", mp, "-xdev", "-type", "f", "-perm", "/6000", "-print"], stdout=subprocess.PIPE,
                           stderr=subprocess.DEVNULL)
        for p in r.stdout.decode("utf-8", "surrogateescape").splitlines():
            if not any(p == s or p.startswith(s + "/") for s in skip):
                found.add(p)
    return sorted(found)
