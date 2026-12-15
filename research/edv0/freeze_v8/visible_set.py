#!/usr/bin/env python3
"""H11 (RT-2 P2f, CF conditions 15 Dec 09:04Z): prove what the learner uid can see in the isolated gate's namespace.

The learner namespace (research/evo/gate/nsjail.py wrap()) is an allowlist: a fresh read-only root holding the system dirs, the
EDv0 root and the caller's read-only code dirs, with mode-000 tmpfs over the gate's private parts. This module turns that into a
recorded, fail-closed check:

  PROBE_SRC        the walker the operator runs AS uid 62200 through supervisor.run_as_learner, i.e. through the same wrap()
                   call (root, uid, mode "learner", extra_ro = the run's code dirs) the counted learner gets. It lists every path
                   it can see except the system dirs, /proc, /sys and /dev, with the sha256 of every readable file, the target of
                   every symlink, "u" for what it cannot read, whether each path is writable (os.access W_OK; no write is
                   attempted, because the tracer counts a write attempt as a breach), and the mount table it sees. It ends with
                   an END line carrying its entry count, so a truncated or failed probe is detected.
  expected_set()   the same list computed on the host from the EDv0 root and the code dirs, with readability emulated for the
                   uid from the file modes and the hidden mounts mirrored from wrap().
  compare()        fail closed: any extra or missing path, a kind or hash mismatch, an unclassified probe line, a writable path
                   outside the scratch areas (learner/, spool/, /tmp), a hidden-mount set that differs from wrap()'s, or a
                   forbidden host top-level dir (/mnt, /home, /root, /srv*, /opt, /var) present is an error.
  wrap_config()    what decides the namespace (root, uid, mode, extra_ro, and the sha256 of nsjail.py, supervisor.py, tracer.py,
                   SETUID_LIST and NS.json); the operator records it at provision and recomputes it at launch.

(*) a forbidden top-level dir is allowed only as an ancestor of the EDv0 root or a code dir, and then must contain nothing but
the path down to them.

Files created after the probe in learner/, spool/ and /tmp are not covered here; the fanotify trace and the KH scan at the end
cover them. The probe reads every visible file, so its opens appear in the fanotify trace before the launch line of
op/<name>_run.log; read_diff counts the run from the launch on. Python 3.9, standard library only."""
import hashlib
import json
import os
import stat

SYSTEM_RO = ("usr", "etc", "bin", "sbin", "lib", "lib64", "lib32", "libx32")   # = nsjail.SYSTEM_RO (a test pins the copy)
SKIP_TOP = SYSTEM_RO + ("proc", "sys", "dev")
SCRATCH = ("learner", "spool")          # under the EDv0 root; plus /tmp
FORBIDDEN_TOP = ("mnt", "home", "root", "srv", "opt", "var", "media")
HIDDEN_LEARNER = ("gate/state", "gate/private", "broker", "admitted")   # = nsjail.wrap hide list for mode "learner"

PROBE_SRC = r'''import hashlib, json, os, stat, sys
SKIP = set(%(skip)r)
n = 0
def out(rec):
    global n
    n += 1
    sys.stdout.write(json.dumps(rec, separators=(",", ":")) + "\n")
mounts = []
for line in open("/proc/self/mountinfo"):
    left, _, right = line.partition(" - ")
    l, r = left.split(), right.split()
    mounts.append([l[4].replace("\\040", " "), r[0] if r else "", l[5], r[2] if len(r) > 2 else ""])
sys.stdout.write(json.dumps({"mounts": mounts}) + "\n")
def walk(p):
    try:
        st = os.lstat(p)
    except OSError as e:
        out([p, "e", e.__class__.__name__]); return
    if stat.S_ISLNK(st.st_mode):
        out([p, "l", os.readlink(p), False]); return
    w = os.access(p, os.W_OK)
    if stat.S_ISDIR(st.st_mode):
        if not os.access(p, os.R_OK | os.X_OK):
            out([p, "u", None, w]); return
        try:
            names = sorted(os.listdir(p))
        except OSError as e:
            out([p, "e", e.__class__.__name__]); return
        out([p, "d", None, w])
        for x in names:
            if p == "/" and x in SKIP:
                continue
            walk(os.path.join(p, x))
        return
    if stat.S_ISREG(st.st_mode):
        if not os.access(p, os.R_OK):
            out([p, "u", None, w]); return
        h = hashlib.sha256()
        try:
            with open(p, "rb") as f:
                for b in iter(lambda: f.read(1 << 20), b""):
                    h.update(b)
        except OSError as e:
            out([p, "e", e.__class__.__name__]); return
        out([p, "f", h.hexdigest(), w]); return
    out([p, "o", None, w])
walk(sys.argv[1] if len(sys.argv) > 1 else "/")   # the operator passes no argument; a start dir is for the tests only
sys.stdout.write("END %%d\n" %% n)
''' % {"skip": SKIP_TOP}


def sha256_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def _bits(st, uid, gid):
    m = st.st_mode
    if st.st_uid == uid:
        return (m >> 6) & 7
    if st.st_gid == gid:
        return (m >> 3) & 7
    return m & 7


def hidden_paths(root, mode="learner"):
    """The mode-000 mounts wrap() puts over the EDv0 root for the learner (base/ too when it exists)."""
    out = [os.path.join(root, d) for d in HIDDEN_LEARNER]
    if os.path.isdir(os.path.join(root, "base")):
        out.append(os.path.join(root, "base"))
    return sorted(out)


def _under(p, d):
    return p == d or p.startswith(d.rstrip("/") + "/")


def _scratch(root, p, needed=()):
    """learner/ and spool/ under the EDv0 root, and the namespace's own /tmp (but not a bound path that happens to sit under
    the host's /tmp)."""
    if any(_under(p, os.path.join(root, s)) for s in SCRATCH):
        return True
    return _under(p, "/tmp") and not any(_under(p, n) or _under(n, p) for n in needed)


def expected_set(root, code_dirs, uid=62200, gid=62200):
    """Host-side: {path: [kind, sha-or-target-or-None, writable]} as the probe must see it (the system dirs, /proc, /sys and
    /dev are skipped on both sides)."""
    root = os.path.abspath(root)
    needed = [root] + [os.path.abspath(d) for d in code_dirs]
    hidden = set(hidden_paths(root))
    exp = {"/": ["d", None, False], "/.old": ["d", None, False]}
    if not any(_under(n, "/tmp") for n in needed):
        exp["/tmp"] = ["d", None, True]
    for n in needed:                                   # ancestors: fresh dirs in the new root holding only the path down
        parts = n.strip("/").split("/")
        for i in range(1, len(parts)):
            exp["/" + "/".join(parts[:i])] = ["d", None, False]

    def walk(p):
        st = os.lstat(p)
        if stat.S_ISLNK(st.st_mode):
            exp[p] = ["l", os.readlink(p), False]
            return
        if p in hidden:
            exp[p] = ["u", None, False]
            return
        b = _bits(st, uid, gid)
        w = _scratch(root, p, needed) and bool(b & 2)
        if stat.S_ISDIR(st.st_mode):
            if (b & 5) != 5:
                exp[p] = ["u", None, w]
                return
            exp[p] = ["d", None, w]
            for x in sorted(os.listdir(p)):
                walk(os.path.join(p, x))
            return
        if stat.S_ISREG(st.st_mode):
            exp[p] = ["f", sha256_file(p), w] if b & 4 else ["u", None, w]
            return
        exp[p] = ["o", None, w]

    for n in needed:
        walk(n)
    return exp


def wrap_config(root, uid, mode, extra_ro, gate_dir):
    root = os.path.abspath(root)
    cfg = {"root": root, "uid": uid, "mode": mode, "extra_ro": [os.path.abspath(d) for d in extra_ro]}
    for n in ("nsjail.py", "supervisor.py", "tracer.py"):
        cfg[n] = sha256_file(os.path.join(gate_dir, n))
    for n in ("SETUID_LIST", "NS.json"):
        p = os.path.join(root, n)
        cfg[n] = sha256_file(p) if os.path.exists(p) else None
    return cfg, hashlib.sha256(json.dumps(cfg, sort_keys=True).encode()).hexdigest()


def digest(entries):
    return hashlib.sha256(json.dumps(sorted([k] + list(v) for k, v in entries.items()), separators=(",", ":")).encode()).hexdigest()


def parse_probe(stdout):
    """(mounts, entries, errors). A missing END line, a count mismatch or an unparseable line is an error (probe failure =
    refusal, never a pass)."""
    errs, ent, mounts = [], {}, None
    lines = stdout.splitlines()
    if not lines or not lines[-1].startswith("END "):
        return None, {}, ["probe output has no END line (failed or truncated)"]
    try:
        want = int(lines[-1].split()[1])
    except ValueError:
        return None, {}, ["probe END line unreadable"]
    for i, line in enumerate(lines[:-1]):
        try:
            rec = json.loads(line)
        except ValueError:
            errs.append("probe line %d unparseable" % i)
            continue
        if isinstance(rec, dict) and "mounts" in rec and mounts is None:
            mounts = rec["mounts"]
        elif isinstance(rec, list) and len(rec) >= 3:
            if rec[1] == "e":
                errs.append("probe could not classify %s (%s)" % (rec[0], rec[2]))
            ent[rec[0]] = [rec[1], rec[2], bool(rec[3]) if len(rec) > 3 else False]
        else:
            errs.append("probe line %d unexpected" % i)
    if mounts is None:
        errs.append("probe gave no mount table")
    if len(ent) != want:
        errs.append("probe entry count %d differs from its END count %d" % (len(ent), want))
    return mounts, ent, errs


def compare(expected, mounts, entries, root, code_dirs):
    """Every difference between the probe and the expected set (empty = proven)."""
    root = os.path.abspath(root)
    needed = [root] + [os.path.abspath(d) for d in code_dirs]
    errs = []
    for p in sorted(set(entries) - set(expected)):
        errs.append("extra path visible to the learner: %s (%s)" % (p, entries[p][0]))
    for p in sorted(set(expected) - set(entries)):
        errs.append("expected path missing in the learner's view: %s" % p)
    for p in sorted(set(expected) & set(entries)):
        e, g = expected[p], entries[p]
        if e[:2] != g[:2]:
            errs.append("mismatch at %s: expected %s, learner sees %s" % (p, e[:2], g[:2]))
        if g[2] and not _scratch(root, p, needed):
            errs.append("writable outside learner/, spool/ and /tmp: %s" % p)
    for x in FORBIDDEN_TOP:
        p = "/" + x
        if p in entries and not any(n.startswith(p + "/") for n in needed):
            errs.append("host top-level dir %s is visible" % p)
    hid = sorted(m[0] for m in (mounts or []) if m[1] == "tmpfs" and "mode=000" in m[3])
    if hid != hidden_paths(root):
        errs.append("hidden mounts %s differ from wrap()'s %s" % (hid, hidden_paths(root)))
    return errs
