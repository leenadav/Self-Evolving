"""The namespace wrapper shared by the learner (uid 62200) and the candidate sandbox (uid 62300). Not the nsjail tool: a few lines of
unshare, mount and setpriv, run as root by the supervisor or the broker, then exec of the target as the unprivileged uid.

Inside the new mount namespace (propagation private, so nothing leaks back):
  - read-only bind mounts of <root>/gate, <root>/view, <root>/admitted, <root>/lib (layer 2: EROFS even if a mode were wrong);
  - an empty read-only tmpfs (mode 000) over <root>/gate/state, <root>/gate/private and <root>/broker, and for the candidate also
    over <root>/spool and <root>/learner;
  - /dev/null bind-mounted over every setuid or setgid file listed in <root>/SETUID_LIST (CF spec P4: no setuid binary reachable);
  - for the candidate, a new network namespace with no interface but lo (down).
Then setpriv drops to the uid and its own gid with no supplementary groups, no_new_privs and empty inheritable, ambient and bounding
capability sets.
"""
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


def wrap(root, uid, argv, mode):
    root = os.path.abspath(root)
    ro = [os.path.join(root, d) for d in ("gate", "view", "admitted", "lib")]
    hide = [os.path.join(root, d) for d in ("gate/state", "gate/private", "broker")]
    if mode == "candidate":
        hide += [os.path.join(root, d) for d in ("spool", "learner")]
    cmds = ["set -e"]
    for d in ro:
        cmds.append("mount --bind %s %s" % (shlex.quote(d), shlex.quote(d)))
        cmds.append("mount -o remount,bind,ro,nosuid,nodev %s" % shlex.quote(d))
    for d in hide:
        cmds.append("mount -t tmpfs -o ro,size=4k,mode=000 none %s" % shlex.quote(d))
    # mount and umount are themselves setuid on most systems: cover them last, so the commands before can still run.
    last = ("/usr/bin/umount", "/bin/umount", "/usr/bin/mount", "/bin/mount")
    for f in sorted(setuid_list(root), key=lambda x: (x in last, last.index(x) if x in last else 0)):
        cmds.append("[ -e %s ] && mount --bind /dev/null %s || true" % (shlex.quote(f), shlex.quote(f)))
    cmds.append('exec "$@"')
    flags = ["--mount", "--propagation", "private"] + (["--net"] if mode == "candidate" else [])
    return ["unshare"] + flags + ["--", "sh", "-c", "\n".join(cmds), "sh"] + drop(uid) + list(argv)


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
