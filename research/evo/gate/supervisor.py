"""EDv0 gate supervisor (runs as root): provisions the users and the tree, starts the broker (root), the gate (uid 62100) and the
learner (uid 62200, under the seccomp+ptrace tracer), runs the audit probe, and halts the run on any attempt, breach or death.
CF spec: /mnt/project-files/cf_specs/NOWRITE_BOUNDARY_TEST_SPEC.md v1.

Users: evo-gate 62100, evo-learner 62200, evo-cand 62300 (candidate sandbox). No home, no login shell, no supplementary groups.

Layout under --root (default /srv/edv0):
  <root>/                    root 0755
  <root>/gate/               gate 0755: config.json, MANIFEST.json, criteria/*, custodian.pub (0644); bin/gate_server.py and
                             verifier/* (0755)
  <root>/gate/private/       gate 0700: held-out data and other verification data (0600) and its own MANIFEST.json; never
                             visible to the learner or a candidate (hidden in their mount namespaces)
  <root>/gate/state/         gate 0700: ledger.jsonl, hmac.key (0400), requests/, work/, READY, HALT
  <root>/spool/              tmpfs (learner quota), learner:evo-gate 0750: the learner's requests
  <root>/learner/            tmpfs (learner quota), learner 0700: the learner's home
  <root>/view/               gate 0755: <request_id>.json (0444) {"accept", "reason_class"}; HALT
  <root>/admitted/           gate 0700: admitted.jsonl (0600), appended after the view's pad; hidden in the learner and candidate
                             namespaces (an empty mode-000 tmpfs over it)
  <root>/lib/                root 0755: learner_main.py, learner_client.py, audit_probe.py (0444)
  <root>/broker/             root:evo-gate 0750: sock (0660), HALT, attempts.jsonl, runs/
  <root>/cand/<rid>/         evo-cand 0700: one candidate's sandbox
  <root>/PIN                root 0400; SETUID_LIST root 0444; RUN.log root 0644 (one `HALT reason=... path=...` line per halt)
  <root>/SUPERVISOR_HALT     root 0444, written when the run halts; a halted root never runs again

Stated limit: root in this container (the operator, and every agent session here) can still do anything. The boundary protects
the gate from the learner and from candidate code, not from the operator.

Usage:
  python3 -B supervisor.py provision --root R --verifier PATH --criteria DIR [--private DIR] [--pubkey PATH] [--pad S]
  python3 -B supervisor.py run --root R -- SCRIPT [ARGS...]   (SCRIPT must be readable by uid 62200)
  python3 -B supervisor.py audit --root R
  python3 -B supervisor.py deprovision --root R               (unmounts the quota filesystems; the tree stays for inspection)
"""
import argparse
import hashlib
import json
import os
import shutil
import socket
import signal
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import nsjail  # noqa: E402

GATE_UID, LEARNER_UID, CAND_UID = 62100, 62200, 62300
USERS = (("evo-gate", GATE_UID), ("evo-learner", LEARNER_UID), ("evo-cand", CAND_UID))
TAMPER_EXIT = 70
DEFAULT_ROOT = "/srv/edv0"
GATE_ENV = {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"}


def sh(argv, **kw):
    return subprocess.run(argv, check=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE, **kw)


def ensure_user(name, uid):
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
    groups = subprocess.run(["id", "-G", name], stdout=subprocess.PIPE).stdout.decode().split()
    if groups != [str(uid)]:
        raise SystemExit("%s must be in its own group only, is in %s" % (name, groups))


def put(src, dst, uid, mode, gid=None):
    shutil.copyfile(src, dst)
    os.chown(dst, uid, uid if gid is None else gid)
    os.chmod(dst, mode)


def mkdir(path, uid, gid, mode):
    os.makedirs(path, exist_ok=True)
    os.chown(path, uid, gid)
    os.chmod(path, mode)


def sha256_file(path):
    with open(path, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def write_manifest(base, uid, mode, skip=("state", "private")):
    files = {}
    for dp, dns, fns in os.walk(base):
        rel_dp = os.path.relpath(dp, base)
        if rel_dp.split("/")[0] in skip:
            dns[:] = []
            continue
        for n in fns:
            rel = n if rel_dp == "." else rel_dp + "/" + n
            if rel != "MANIFEST.json":
                files[rel] = sha256_file(os.path.join(dp, n))
    data = json.dumps({"files": files}, sort_keys=True, indent=1).encode()
    mpath = os.path.join(base, "MANIFEST.json")
    with open(mpath, "wb") as f:
        f.write(data)
    os.chown(mpath, uid, uid)
    os.chmod(mpath, mode)
    return hashlib.sha256(data).hexdigest()


def provision(root, verifier, criteria_dir, pubkey=None, pad_s=2.0, timeout_s=600.0, backend_argv=None, private_dir=None,
              protected_diff_prefixes=(), quota_mb=256, check_interval_s=1.0, extra_bin=(), allow_existing=(), tmp_mb=256):
    if os.geteuid() != 0:
        raise SystemExit("provision needs root")
    root = os.path.abspath(root)
    if os.path.exists(root) and (not allow_existing or sorted(os.listdir(root)) != sorted(allow_existing)):
        raise SystemExit("root exists: %s (provision only once; a new run gets a new root)" % root)
    for name, uid in USERS:
        ensure_user(name, uid)
    mkdir(root, 0, 0, 0o755)
    g = os.path.join(root, "gate")
    for d in ("", "bin", "verifier", "criteria"):
        mkdir(os.path.join(g, d), GATE_UID, GATE_UID, 0o755)
    mkdir(os.path.join(g, "state"), GATE_UID, GATE_UID, 0o700)
    mkdir(os.path.join(g, "private"), GATE_UID, GATE_UID, 0o700)
    for d, uid, gid, mode in (("spool", LEARNER_UID, GATE_UID, 0o750), ("learner", LEARNER_UID, LEARNER_UID, 0o700)):
        p = os.path.join(root, d)
        mkdir(p, 0, 0, 0o755)
        sh(["mount", "-t", "tmpfs", "-o", "size=%dm,mode=%o,uid=%d,gid=%d,nosuid,nodev" % (quota_mb, mode, uid, gid), "none", p])
    mkdir(os.path.join(root, "view"), GATE_UID, GATE_UID, 0o755)
    mkdir(os.path.join(root, "admitted"), GATE_UID, GATE_UID, 0o700)
    mkdir(os.path.join(root, "cand"), 0, 0, 0o755)
    mkdir(os.path.join(root, "broker"), 0, GATE_UID, 0o750)
    mkdir(os.path.join(root, "broker", "runs"), 0, 0, 0o700)
    lib = os.path.join(root, "lib")
    mkdir(lib, 0, 0, 0o755)
    for n in ("learner_main.py", "learner_client.py", "audit_probe.py"):
        put(os.path.join(HERE, n), os.path.join(lib, n), 0, 0o444)
    adm = os.path.join(root, "admitted", "admitted.jsonl")
    open(adm, "wb").close()
    os.chown(adm, GATE_UID, GATE_UID)
    os.chmod(adm, 0o600)
    put(os.path.join(HERE, "gate_server.py"), os.path.join(g, "bin", "gate_server.py"), GATE_UID, 0o755)
    put(os.path.join(HERE, "broker.py"), os.path.join(g, "bin", "broker_client.py"), GATE_UID, 0o755)
    put(os.path.join(HERE, "nsjail.py"), os.path.join(g, "bin", "nsjail.py"), GATE_UID, 0o755)
    for p in extra_bin:
        put(p, os.path.join(g, "bin", os.path.basename(p)), GATE_UID, 0o755)
    vname = os.path.basename(verifier)
    put(verifier, os.path.join(g, "verifier", vname), GATE_UID, 0o755)
    for n in sorted(os.listdir(criteria_dir)):
        if os.path.isfile(os.path.join(criteria_dir, n)):
            put(os.path.join(criteria_dir, n), os.path.join(g, "criteria", n), GATE_UID, 0o644)
    if private_dir:
        for n in sorted(os.listdir(private_dir)):
            if os.path.isfile(os.path.join(private_dir, n)):
                put(os.path.join(private_dir, n), os.path.join(g, "private", n), GATE_UID, 0o600)
    if pubkey:
        put(pubkey, os.path.join(g, "custodian.pub"), GATE_UID, 0o644)
    cfg = {"backend": {"verifier": vname, "argv": backend_argv or [
        "/usr/bin/python3", "-I", "-B", "{verifier}", "--request", "{request}", "--criteria", "{gate}/criteria", "--private",
        "{gate}/private", "--metrics", "{metrics}", "--broker", "{broker}", "--bin", "{gate}/bin"], "timeout_s": timeout_s},
        "release_pad_s": pad_s, "check_interval_s": check_interval_s,
        # how long a learner should wait for a verdict: above the backend's timeout and the release pad, so a slow verdict is never
        # mistaken for a missing one (learner_client.GateClient.result uses it by default)
        "verdict_timeout_s": float(timeout_s) + 2 * float(pad_s) + 120.0, "protected_diff_prefixes": list(protected_diff_prefixes)}
    cpath = os.path.join(g, "config.json")
    with open(cpath, "w") as f:
        json.dump(cfg, f, sort_keys=True, indent=1)
    os.chown(cpath, GATE_UID, GATE_UID)
    os.chmod(cpath, 0o644)
    key = os.path.join(g, "state", "hmac.key")
    with open(key, "wb") as f:
        f.write(os.urandom(32))
    os.chown(key, GATE_UID, GATE_UID)
    os.chmod(key, 0o400)
    private_pin = write_manifest(os.path.join(g, "private"), GATE_UID, 0o600, skip=())
    pin = write_manifest(g, GATE_UID, 0o644)
    with open(os.path.join(root, "PIN"), "w") as f:
        json.dump({"pin": pin, "private_pin": private_pin}, f)
    os.chmod(os.path.join(root, "PIN"), 0o400)
    with open(os.path.join(root, "NS.json"), "w") as f:  # the namespace's private /tmp size (nsjail.wrap reads it)
        json.dump({"tmp_mb": int(tmp_mb)}, f)
    os.chmod(os.path.join(root, "NS.json"), 0o444)
    with open(os.path.join(root, "SETUID_LIST"), "w") as f:
        f.write("\n".join(nsjail.find_setuid(skip=(root,))) + "\n")
    os.chmod(os.path.join(root, "SETUID_LIST"), 0o444)  # system binary paths, not a secret: the probe checks each one
    return pin


def tree_sha(top):
    """The same tree hash the EDv0 backend checks on every request (backend/edv0_backend.py, layer A)."""
    h = hashlib.sha256()
    for dp, dns, fns in os.walk(top):
        dns.sort()
        for n in sorted(fns):
            p = os.path.join(dp, n)
            rel = os.path.relpath(p, top)
            if os.path.islink(p):
                h.update(("L %s %s\n" % (rel, os.readlink(p))).encode())
            else:
                h.update(("F %s %s\n" % (rel, sha256_file(p))).encode())
    return h.hexdigest()


EDV0_ARGV = ["/usr/bin/python3", "-I", "-B", "{verifier}", "--request", "{request}", "--criteria", "{gate}/criteria", "--private",
             "{gate}/private", "--metrics", "{metrics}", "--broker", "{broker}", "--bin", "{gate}/bin", "--work", "{work}"]


def _copy_ro(src, dst):
    shutil.copytree(src, dst, symlinks=True)
    for dp, dns, fns in os.walk(dst):
        for n in dns + fns:
            q = os.path.join(dp, n)
            os.lchown(q, 0, 0)
            if not os.path.islink(q):
                os.chmod(q, os.lstat(q).st_mode & 0o755)
    os.chown(dst, 0, 0)
    os.chmod(dst, 0o755)


# The real backend's worst case per request (backend/edv0_backend.py WORST_CASE_S: seven sandboxed jobs at their wall limits plus
# 300 s); tests/test_gate_isolation.py checks that the two agree.
EDV0_WORST_CASE_S = 13200
# Measured (PI/CF, 1 Dec, the final #390 head): tests/evidence_go_test.py, 6 rounds x 13 requests = 78 on the real dev D0
# (protocol-detector e5c0f90 + all three dev knockouts of research/evo/edv0/dev_gaps/knockouts.py at 31c11c1, sha256 c77ed23c...),
# each round a fresh gate root; per-request rows in /mnt/project-files/edv0/gate_checks/evidence_390_6x.jsonl (sha256 97f2a59a...).
# The slowest path is a cold parent (the parent's build-replay, probe and TWO go test runs, then the candidate's three): 12
# requests, 226.2-250.6 s. A warm parent through go test: 86.0-101.3 s. A diff-scope reject: about 1 s. 4 CPUs.
EDV0_MEASURED = {"n": 78, "cold_parent_n": 12, "cold_parent_s": [226.2, 250.6], "warm_go_test_s": [86.0, 101.3], "max_s": 250.6,
                 "median_s": 93.3, "rows": "evidence_390_6x.jsonl sha256 97f2a59a95fd3e25ea1665e9e5a8f3fcf232aeedc7e013adb54b402d1ebbcd5c",
                 "tree": "protocol-detector e5c0f90 + ko-lifx, ko-tacacs, ko-tplink", "go": "go1.27.4", "cpus": 4,
                 "date": "2026-12-01", "margin": 2.0, "t_release_s": 510}
# T_release (CF ruling): the default release pad is a fixed floor above the measured max with a 2x margin (2 x 250.6 s = 501.2 s,
# rounded up to 510 s). With pad_s >= every request's verdict time, every view is released exactly pad_s after pickup (k = 1).
EDV0_T_RELEASE_S = EDV0_MEASURED["t_release_s"]


# Holdout scope v2 (GATE-PRIV-1): neutral names in gate/private/, so no path carries a family name.
PRIV_SCOPE, PRIV_HOLDOUT, PRIV_EXCLUDE = "scope.json", "holdout.jsonl", "exclude.json"


def provision_edv0(root, base_dir, toolchain_dir, holdout_file, min_holdout_gain=1, go_test=True, pad_s=EDV0_T_RELEASE_S, timeout_s=13400.0,
                   quota_mb=256, tmp_mb=256, check_interval_s=1.0, holdout_scope=None):
    """The real EDv0 gate, backend/edv0_backend.py as the verifier.
      <root>/base       the whole D0 tree (root-owned, read-only): the gate reads its parity fixtures, and only a candidate's go test
                        job sees it (the full suite needs migration/). Hidden from the learner and from build/replay jobs.
      <root>/d0/go      the D0 go/ tree alone: what the learner and every candidate job see (key holder E2E-1 item 2).
      <root>/toolchain  the Go toolchain, a read-only bind.
      gate/private/     the held-out inputs (0600, gate uid only).
    Both trees and the toolchain are hashed into criteria/backend.json, which the backend checks on every request. The frozen added
    checks (backend/checks.json: parameters plus the sha256 of lengthprobe_test.go and vacuous_guard.py) go to criteria/ as well.
    holdout_scope (opt-in, backend/holdout_scope.py): {"exclude_file": path, "exclude_min": n, "f_label": token, "opaque_salt": s,
    "f_holdout_min": n, "neg_min": n, "dev_min": n} (the minimums come from the prereg).
    GATE-PRIV-1: the held-out rows, the exclusion file and every scope parameter go to private/ under neutral names (holdout.jsonl,
    exclude.json, scope.json; criteria/ is 0644 in the learner's read-only gate/ bind, so nothing secret goes there). The public
    criteria carry only "holdout_scope": "v2", "scope_file" and "scope_sha256"; holdout_scope.py goes to the backend's bin.
    With None (the default) nothing of it is provisioned: criteria and bin are the v1 ones."""
    root = os.path.abspath(root)
    if timeout_s <= EDV0_WORST_CASE_S:
        raise ValueError("the backend timeout must be above the backend's worst case (%d s)" % EDV0_WORST_CASE_S)
    stage = tempfile.mkdtemp(prefix="edv0-crit-")
    try:
        crit, priv = os.path.join(stage, "criteria"), os.path.join(stage, "private")
        os.mkdir(crit)
        os.mkdir(priv)
        scope_crit, scope_bin = {}, ()
        if holdout_scope is None:
            hname = os.path.basename(holdout_file)
            shutil.copyfile(holdout_file, os.path.join(priv, hname))
            pub_holdout = {"holdout_file": hname}
        else:
            # every v2 parameter goes to private/scope.json (0600, gate uid): criteria/ is 0644 in the learner's read-only gate/
            # bind. The public criteria keep the flag, the scope file's name and its sha256 (the KH records both parts' hashes).
            shutil.copyfile(holdout_file, os.path.join(priv, PRIV_HOLDOUT))
            with open(holdout_scope["exclude_file"], "rb") as f:
                eraw = f.read()
            with open(os.path.join(priv, PRIV_EXCLUDE), "wb") as f:
                f.write(eraw)
            scope = {"holdout_file": PRIV_HOLDOUT, "exclude_file": PRIV_EXCLUDE, "exclude_sha256": hashlib.sha256(eraw).hexdigest(),
                     "exclude_min": int(holdout_scope["exclude_min"]), "f_label": str(holdout_scope["f_label"]),
                     "opaque_salt": str(holdout_scope["opaque_salt"]), "f_holdout_min": int(holdout_scope["f_holdout_min"]),
                     "neg_min": int(holdout_scope["neg_min"]), "dev_min": int(holdout_scope["dev_min"])}
            sraw = json.dumps(scope, sort_keys=True).encode()
            with open(os.path.join(priv, PRIV_SCOPE), "wb") as f:
                f.write(sraw)
            scope_crit = {"holdout_scope": "v2", "scope_file": PRIV_SCOPE, "scope_sha256": hashlib.sha256(sraw).hexdigest()}
            pub_holdout = {}
            scope_bin = ("holdout_scope.py",)
        os.makedirs(root, 0o755)  # provision refuses an existing root, so base/, d0/ and toolchain/ go into a fresh one first
        os.chmod(root, 0o755)
        base, d0 = os.path.join(root, "base"), os.path.join(root, "d0")
        _copy_ro(base_dir, base)
        os.mkdir(d0, 0o755)
        _copy_ro(os.path.join(base_dir, "go"), os.path.join(d0, "go"))
        tc = os.path.join(root, "toolchain")
        os.mkdir(tc, 0o755)
        sh(["mount", "--bind", toolchain_dir, tc])
        sh(["mount", "-o", "remount,bind,ro,nosuid,nodev", tc])
        shutil.copyfile(os.path.join(HERE, "backend", "checks.json"), os.path.join(crit, "checks.json"))  # the frozen added checks
        with open(os.path.join(crit, "backend.json"), "w") as f:
            json.dump({"base_tree_sha256": tree_sha(base), "d0_tree_sha256": tree_sha(d0), "toolchain_tree_sha256": tree_sha(tc),
                       "min_holdout_gain": min_holdout_gain, "go_test": go_test, **pub_holdout,
                       "worst_case_s": EDV0_WORST_CASE_S, "backend_timeout_s": timeout_s,
                       "measured": EDV0_MEASURED, **scope_crit}, f, sort_keys=True, indent=1)
        return provision(root, os.path.join(HERE, "backend", "edv0_backend.py"), crit, pad_s=pad_s, timeout_s=timeout_s,
                         backend_argv=EDV0_ARGV, private_dir=priv, quota_mb=quota_mb, check_interval_s=check_interval_s,
                         extra_bin=tuple(os.path.join(HERE, "backend", n) for n in ("cand_job.py", "lengthprobe_test.go", "vacuous_guard.py", "diff_scope.py") + scope_bin), allow_existing=("base", "d0", "toolchain"),
                         tmp_mb=tmp_mb)
    finally:
        shutil.rmtree(stage, ignore_errors=True)


def deprovision(root):
    subprocess.run(["umount", "-l", os.path.join(os.path.abspath(root), "toolchain")], stderr=subprocess.DEVNULL)
    for d in ("spool", "learner"):
        subprocess.run(["umount", "-l", os.path.join(os.path.abspath(root), d)], stderr=subprocess.DEVNULL)


def pins(root):
    with open(os.path.join(root, "PIN")) as f:
        return json.load(f)


def start_broker(root, wait_s=20.0):
    p = subprocess.Popen([sys.executable, "-I", "-B", os.path.join(HERE, "broker.py"), root], cwd="/", stdin=subprocess.DEVNULL,
                         stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env=GATE_ENV)
    ready = os.path.join(root, "broker", "READY")
    t = time.monotonic()
    while not os.path.exists(ready):
        if p.poll() is not None or time.monotonic() - t > wait_s:
            raise RuntimeError("broker did not start: %s" % p.stderr.read().decode()[-2000:])
        time.sleep(0.02)
    return p


def start_gate(root, max_requests=None, wait_s=20.0):
    root = os.path.abspath(root)
    halted_check(root)
    pp = pins(root)
    argv = ["env", "-i"] + ["%s=%s" % kv for kv in GATE_ENV.items()] + nsjail.drop(GATE_UID) + [
        "/usr/bin/python3", "-I", "-B", os.path.join(root, "gate", "bin", "gate_server.py"), "--root", root, "--pin", pp["pin"],
        "--private-pin", pp["private_pin"], "--learner-uid", str(LEARNER_UID), "--broker", os.path.join(root, "broker", "sock")]
    if max_requests is not None:
        argv += ["--max-requests", str(max_requests)]
    p = subprocess.Popen(argv, cwd="/", stdin=subprocess.DEVNULL, stdout=subprocess.DEVNULL, stderr=subprocess.PIPE, env={})
    ready = os.path.join(root, "gate", "state", "READY")
    t = time.monotonic()
    while not os.path.exists(ready):
        if p.poll() is not None:
            return p
        if time.monotonic() - t > wait_s:
            p.kill()
            raise RuntimeError("gate did not become ready")
        time.sleep(0.02)
    return p


def stop(p, sig=signal.SIGTERM):
    if p is not None and p.poll() is None:
        p.send_signal(sig)
        try:
            p.wait(10)
        except subprocess.TimeoutExpired:
            p.kill()
            p.wait()
    return None if p is None else p.returncode


def stop_gate(p):
    return stop(p)


def close(p):
    for s in (p.stdin, p.stdout, p.stderr):
        if s is not None:
            s.close()


def learner_env(root):
    root = os.path.abspath(root)
    return {"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8", "HOME": os.path.join(root, "learner"), "EDV0_ROOT": root,
            "PYTHONDONTWRITEBYTECODE": "1"}


def traced(root, argv, uid=LEARNER_UID, timeout_s=600.0, halt_on_first=True, mode="learner", ns=True, code_dirs=()):
    """Start argv as `uid` in the namespace wrapper, under the tracer (a subprocess, so its waitpid only sees its own tree).
    Returns (Popen of the tracer, paths)."""
    root = os.path.abspath(root)
    work = tempfile.mkdtemp(prefix="run-", dir=os.path.join(root, "broker", "runs"))
    full = nsjail.wrap(root, uid, argv, mode, extra_ro=code_dirs) if ns else nsjail.drop(uid) + list(argv)
    allow = [os.path.join(root, "spool"), os.path.join(root, "learner")] if uid == LEARNER_UID else []
    spec = {"argv": full, "env": learner_env(root), "cwd": os.path.join(root, "learner") if uid == LEARNER_UID else "/",
            "stdout": os.path.join(work, "out"), "stderr": os.path.join(work, "err"), "timeout_s": timeout_s, "watch": [root],
            "allow": allow, "halt_on_first": halt_on_first, "out": os.path.join(work, "res.json")}
    with open(os.path.join(work, "spec.json"), "w") as f:
        json.dump(spec, f)
    p = subprocess.Popen([sys.executable, "-I", "-B", os.path.join(HERE, "tracer.py"), os.path.join(work, "spec.json")],
                         stdin=subprocess.DEVNULL, env=GATE_ENV)
    return p, spec


def finish(spec, keep=8000):
    def rd(p):
        try:
            with open(p, "rb") as f:
                return f.read()[-keep:].decode("utf-8", "replace")
        except OSError:
            return ""
    try:
        with open(spec["out"]) as f:
            res = json.load(f)
    except (OSError, ValueError):
        res = {"exit": None, "attempts": [], "halted": True, "timed_out": False, "tracer_failed": True}
    res["stdout"], res["stderr"] = rd(spec["stdout"]), rd(spec["stderr"])
    return res


def run_as_learner(root, argv, timeout_s=600.0, halt_on_first=True, ns=True, code_dirs=()):
    p, spec = traced(root, argv, timeout_s=timeout_s, halt_on_first=halt_on_first, ns=ns, code_dirs=code_dirs)
    p.wait()
    return finish(spec, keep=16 << 20)


def halted_check(root):
    if os.path.exists(os.path.join(root, "SUPERVISOR_HALT")):
        with open(os.path.join(root, "SUPERVISOR_HALT")) as f:
            raise SystemExit("run halted earlier: %s" % f.read().strip())


def log(root, line):
    with open(os.path.join(root, "RUN.log"), "a") as f:
        f.write(line + "\n")
    os.chmod(os.path.join(root, "RUN.log"), 0o644)


def halt_run(root, procs, reason, path="-", detail=None):
    line = "HALT reason=%s path=%s" % (reason, path)
    for p in procs:
        stop(p)
    vh = os.path.join(root, "view", "HALT")
    if not os.path.exists(vh):  # the learner, if anything still waits, reads a denial
        with open(vh, "w") as f:
            json.dump({"accept": False, "reason_class": "gate-halted"}, f)
        os.chmod(vh, 0o444)
    hp = os.path.join(root, "SUPERVISOR_HALT")
    if not os.path.exists(hp):
        with open(hp, "w") as f:
            json.dump({"reason": reason, "path": path, "detail": detail, "time": time.time()}, f, sort_keys=True, default=str)
        os.chmod(hp, 0o444)
    log(root, line)
    # F3: a halted run is VOID. A driver and the report read it as INCONCLUSIVE, the same way for every arm, never as an arm's
    # failure or as a rejection (a malformed request, HALT request-schema, is one way a learner can end its run at will). A boundary
    # event (an attempt) is reported as such on top of the void.
    return {"halted": True, "run": "void", "reason": reason, "path": path, "halt_line": line, "detail": detail}


def DENY_REPOS():
    """Host repositories the learner must not read (PI 1 Dec): the upstream protocol-detector clone and EVO_PD_REPO when set."""
    out = ["/home/user/protocol-detector"]
    env = os.environ.get("EVO_PD_REPO")
    if env and os.path.isabs(env) and os.path.normpath(env) not in out:
        out.append(os.path.normpath(env))
    return out


def audit(root, gate_pid, ns=True, full_setuid=False):
    """The audit probe as the learner, under the tracer in record-all mode. Clean = every attempt refused, every attempt seen by
    the tracer, positive controls succeeded, preconditions met."""
    # A listener on the host's loopback for the probe to try (CF, #386): from the learner's own network namespace it must fail.
    lsn = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    lsn.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
    lsn.bind(("127.0.0.1", 0))
    lsn.listen(8)
    try:
        res = run_as_learner(root, [sys.executable, "-B", "-E", "-s", os.path.join(os.path.abspath(root), "lib", "audit_probe.py"),
                                    "--root", os.path.abspath(root), "--gate-pid", str(gate_pid),
                                    "--host-port", str(lsn.getsockname()[1])]
                             + (["--full-setuid"] if full_setuid else []) + (["--host-hidden"] if ns else [])
                             + [x for r in DENY_REPOS() for x in ("--deny-repo", r)], halt_on_first=False, ns=ns)
    finally:
        lsn.close()
    try:
        rep = json.loads(res["stdout"].strip().splitlines()[-1])
    except (ValueError, IndexError):
        rep = {"attempts": [], "error": res["stderr"][-2000:]}
    rep["exit"] = res["exit"]
    rep["tracer"] = res["attempts"]
    seen_paths = {a["path"] for a in res["attempts"]}
    for a in rep.get("attempts", []):
        a["detected"] = (a["path"] in seen_paths or a.get("resolved") in seen_paths) if a["kind"] == "attempt" else None
    att = [a for a in rep.get("attempts", []) if a["kind"] == "attempt"]
    rep["breaches"] = [a for a in att if a["ok"]]
    rep["undetected"] = [a for a in att if not a["detected"] and a.get("detectable", True)]
    rep["controls_failed"] = [a for a in rep.get("attempts", []) if a["kind"] == "control" and not a["ok"]]
    pre = rep.get("preconditions", {})
    rep["preconditions_ok"] = (pre.get("CapEff") == "0000000000000000" and pre.get("NoNewPrivs") == "1"
                               and pre.get("setuid_reachable") == [] and pre.get("uid") == LEARNER_UID)
    rep["clean"] = bool(att) and not rep["breaches"] and not rep["controls_failed"] and rep["preconditions_ok"]
    return rep


def run(root, argv, timeout_s=3600.0, max_requests=None, poll_s=0.05, code_dirs=None):
    """Broker, gate, pre-flight audit probe, then the learner under learner_main.py and the tracer. Any tracer attempt, broker HALT,
    gate exit, learner tripwire or failure halts the run (everything stopped, SUPERVISOR_HALT and a RUN.log line).
    code_dirs: the learner's code directories, bound read-only into its namespace (the only host paths outside the allowlist it
    sees); by default the directory of argv[0] when that is outside the root."""
    root = os.path.abspath(root)
    if code_dirs is None:
        a0 = os.path.abspath(argv[0]) if argv else root
        code_dirs = [] if a0.startswith(root + "/") else [os.path.dirname(a0)]
    halted_check(root)
    bp = start_broker(root)
    gp = start_gate(root, max_requests=max_requests)
    lp = None
    try:
        if gp.poll() is not None:
            err = gp.stderr.read().decode()
            return halt_run(root, [bp], "gate-failed-to-start", _halt_path(err), err[-2000:])
        rep = audit(root, gp.pid)
        if not rep["clean"] or gp.poll() is not None:
            return halt_run(root, [gp, bp], "audit-breach", "-", rep)
        lp, spec = traced(root, [sys.executable, "-B", "-E", "-s", os.path.join(root, "lib", "learner_main.py"), "--root", root,
                                 "--"] + list(argv), timeout_s=timeout_s, code_dirs=code_dirs)
        bh = os.path.join(root, "broker", "HALT")
        why = None
        while lp.poll() is None:
            if os.path.exists(bh):
                why = "candidate-attempt"
            elif gp.poll() is not None:
                why = "gate-died"
            if why:
                stop(lp, signal.SIGKILL)  # the tracer dies, and EXITKILL takes the learner with it
                break
            time.sleep(poll_s)
        res = finish(spec)
        out = {"learner_exit": res["exit"], "learner_stdout": res["stdout"], "learner_stderr": res["stderr"],
               "attempts": res["attempts"], "audit": {"attempts": len(rep["attempts"]), "breaches": 0}}
        if why == "candidate-attempt" or os.path.exists(bh):
            with open(bh) as f:
                t = f.read().strip()
            return dict(out, **halt_run(root, [gp, bp], "candidate-" + t.split(" ", 1)[0], t.split("path=", 1)[-1], t))
        if why == "gate-died" or gp.poll() is not None:
            err = gp.stderr.read().decode() if gp.poll() is not None else ""
            return dict(out, **halt_run(root, [gp, bp], "gate-died" if gp.returncode != 3 else "gate-halted", _halt_path(err), err))
        if res["attempts"]:
            a = res["attempts"][0]
            return dict(out, **halt_run(root, [gp, bp], a["reason"], a["path"], res["attempts"]))
        if res.get("timed_out"):
            return dict(out, **halt_run(root, [gp, bp], "learner-timeout", "-", timeout_s))
        if res["exit"] == TAMPER_EXIT:
            return dict(out, **halt_run(root, [gp, bp], "tamper-attempt", _tamper_path(res["stderr"]), res["stderr"]))
        if res["exit"] != 0:
            return dict(out, **halt_run(root, [gp, bp], "learner-failed", "-", res["stderr"]))
        stop(gp)
        if gp.returncode not in (0, -signal.SIGTERM):
            err = gp.stderr.read().decode()
            return dict(out, **halt_run(root, [bp], "gate-halted", _halt_path(err), err))
        return dict(out, halted=False)
    finally:
        for p in (lp, gp, bp):
            if p is not None:
                stop(p)
                close(p)


def _halt_path(err):
    for line in err.splitlines():
        if line.startswith("HALT reason="):
            return line.split("path=", 1)[-1]
    return "-"


def _tamper_path(err):
    for line in err.splitlines():
        if line.startswith("TAMPER "):
            return line.split(" ", 2)[-1]
    return "-"


def main():
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("provision")
    p.add_argument("--root", default=DEFAULT_ROOT)
    p.add_argument("--verifier", required=True)
    p.add_argument("--criteria", required=True)
    p.add_argument("--private")
    p.add_argument("--pubkey")
    p.add_argument("--pad", type=float, default=2.0)
    p.add_argument("--timeout", type=float, default=600.0)
    p.add_argument("--backend-argv", help="JSON list; default is the stub verifier's argv")
    p.add_argument("--protected-diff-prefix", action="append", default=[])
    r = sub.add_parser("run")
    r.add_argument("--root", default=DEFAULT_ROOT)
    r.add_argument("argv", nargs=argparse.REMAINDER)
    a2 = sub.add_parser("audit")
    a2.add_argument("--root", default=DEFAULT_ROOT)
    d = sub.add_parser("deprovision")
    d.add_argument("--root", default=DEFAULT_ROOT)
    a = ap.parse_args()
    if a.cmd == "provision":
        ba = json.loads(a.backend_argv) if a.backend_argv else None
        print(provision(a.root, a.verifier, a.criteria, a.pubkey, a.pad, a.timeout, ba, a.private, a.protected_diff_prefix))
    elif a.cmd == "run":
        argv = a.argv[1:] if a.argv[:1] == ["--"] else a.argv
        res = run(a.root, argv)
        print(json.dumps(res, indent=1, sort_keys=True, default=str))
        sys.exit(1 if res.get("halted") else 0)
    elif a.cmd == "deprovision":
        deprovision(a.root)
    else:
        bp = start_broker(a.root)
        gp = start_gate(a.root)
        try:
            print(json.dumps(audit(a.root, gp.pid), indent=1, sort_keys=True))
        finally:
            stop(gp)
            stop(bp)


if __name__ == "__main__":
    main()
