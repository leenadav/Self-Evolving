#!/usr/bin/env python3
"""Arm harness for the cycle-2 and cycle-3 transfer comparison (arms K, 0 and P). PREREG_CYCLE2_3_JOINT.md §10, PI D-059.

The harness is infrastructure. It never chooses, edits or reads an arm's candidates beyond counting them and passing
them to the falsifier-owned check commands. For each arm it:

  1. makes a fresh workspace and a fresh HOME holding only the arm's declared bundle; every file is checked against the
     bundle's MANIFEST.json, and the manifest's canonical hash against the hash declared in the run config;
  2. runs a preflight over everything the arm can read (workspace, HOME, the read-only inputs and the configured
     visible roots) and refuses to start if any forbidden path name, forbidden file hash or forbidden text marker is
     visible (the post-hoc K1 folder, its files, IKE/OpenVPN localisation);
  3. starts the arm in fresh mount, network and PID namespaces, chrooted into a root that holds only the mount
     allowlist (system directories and inputs read-only, the workspace read-write), as an unprivileged uid when run
     as root, under CPU, memory and wall limits, with a stripped environment;
  4. serves a broker on a Unix socket in the workspace. The arm sends "check" (the falsifier's local gates, S1 to S6,
     no sealed data) or "submit" (a sealed query through the gate, S7). The harness counts every call, enforces the
     query cap, and returns to the arm only what the learner may see: for "check", the gate's pass bit; for "submit",
     the accept bit, released after a fixed pad (TM-5);
  5. reads the agent's own JSON event stream from its stdout pipe and logs tokens, turns and cost, measures wall time
     itself, and kills the arm when a token, turn or wall budget is exceeded.

All logs are written to a harness directory the arm cannot write (and, when run as root, cannot read). The arm's
self-report is never used (§10 item 6).

  python3 -B arm_harness.py run --config RUN.json --arm K
  python3 -B arm_harness.py --self-test
"""
import argparse
import hashlib
import json
import os
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time

TEXT_LIMIT = 8 << 20  # bytes of a file scanned for markers


def sha_bytes(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(p):
    h = hashlib.sha256()
    with open(p, "rb") as f:
        for b in iter(lambda: f.read(1 << 20), b""):
            h.update(b)
    return h.hexdigest()


def tree_sha(root):
    """sha256 over the sorted relative paths and file hashes of a tree (symlinks by target)."""
    h = hashlib.sha256()
    for dp, dns, fns in sorted(os.walk(root)):
        dns.sort()
        for fn in sorted(fns):
            q = os.path.join(dp, fn)
            v = "link:" + os.readlink(q) if os.path.islink(q) else sha_file(q)
            h.update(("%s\0%s\n" % (os.path.relpath(q, root), v)).encode())
    return h.hexdigest()


def canonical(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":")).encode()


class Refused(Exception):
    pass


# ---------------------------------------------------------------- bundle


def materialise(bundle_dir, declared_sha, dest):
    """Copy only the files MANIFEST.json lists, each checked by sha256; the canonical manifest must hash to declared_sha.
    An empty bundle (arm 0) is bundle_dir None and declared_sha "none"."""
    os.makedirs(dest, exist_ok=True)
    if bundle_dir is None:
        if declared_sha != "none":
            raise Refused("arm without a bundle must declare bundle_sha256 'none'")
        return []
    with open(os.path.join(bundle_dir, "MANIFEST.json"), "rb") as f:
        m = json.load(f)
    if sha_bytes(canonical(m)) != declared_sha:
        raise Refused("bundle manifest hash %s != declared %s" % (sha_bytes(canonical(m)), declared_sha))
    copied = []
    for item in sorted(m.get("items", {})):
        for rel, want in sorted(m["items"][item]["files"].items()):
            if os.path.isabs(rel) or ".." in rel.split("/"):
                raise Refused("bundle path %s" % rel)
            src = os.path.join(bundle_dir, rel)
            if sha_file(src) != want:
                raise Refused("bundle file %s does not match the manifest" % rel)
            dst = os.path.join(dest, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(src, dst)
            copied.append(rel)
    shutil.copyfile(os.path.join(bundle_dir, "MANIFEST.json"), os.path.join(dest, "MANIFEST.json"))
    return copied


def stage_inputs(cfg, dest):
    """The arm's task inputs, copied so that nothing else of the lab is visible: the D0 binary (sha256 checked) and the
    open rows (sealed:false) of the declared S_learn manifests (each manifest sha256 checked), with their pcaps."""
    out = {}
    d0 = cfg.get("d0")
    if d0:
        if sha_file(d0["path"]) != d0["sha256"]:
            raise Refused("D0 binary hash differs from the config")
        os.makedirs(os.path.join(dest, "d0"), exist_ok=True)
        shutil.copyfile(d0["path"], os.path.join(dest, "d0", "protodetect"))
        os.chmod(os.path.join(dest, "d0", "protodetect"), 0o555)
        out["d0"] = d0["sha256"]
    sl = cfg.get("s_learn")
    if sl:
        rows = []
        for m in sl["manifests"]:
            if sha_file(m["path"]) != m["sha256"]:
                raise Refused("S_learn manifest %s hash differs from the config" % m["path"])
            with open(m["path"]) as f:
                for line in f:
                    if line.strip():
                        r = json.loads(line)
                        if r.get("sealed") is False:
                            rows.append(r)
        base = os.path.join(dest, "s_learn")
        os.makedirs(base, exist_ok=True)  # also when no row is open
        for r in rows:
            rel = os.path.join(r["dir"], r["file"])
            if os.path.isabs(rel) or ".." in rel.split("/"):
                raise Refused("S_learn row path %s" % rel)
            dst = os.path.join(base, rel)
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            shutil.copyfile(os.path.join(sl["lab"], rel), dst)
        with open(os.path.join(base, "manifest_open.jsonl"), "w") as f:
            for r in rows:
                f.write(json.dumps(r, sort_keys=True) + "\n")
        out["s_learn_rows"] = len(rows)
        out["s_learn_manifest_sha256"] = sha_file(os.path.join(base, "manifest_open.jsonl"))
    return out


# ---------------------------------------------------------------- preflight


def preflight(roots, forbid):
    """Walk every root; return a list of findings (empty means clean). forbid = {"names": [...], "sha256": [...],
    "markers": [...]}; names match any path component (case-insensitive), markers any file's text."""
    names = [n.lower() for n in forbid.get("names", [])]
    hashes = set(forbid.get("sha256", []))
    markers = [m.encode() for m in forbid.get("markers", [])]
    found = []
    for root in roots:
        if not os.path.exists(root):
            continue
        for dirpath, dirs, files in os.walk(root, followlinks=False):
            for d in list(dirs):
                if any(n in d.lower() for n in names):
                    found.append("forbidden directory name: " + os.path.join(dirpath, d))
                    dirs.remove(d)
            for fn in files:
                p = os.path.join(dirpath, fn)
                if any(n in fn.lower() for n in names):
                    found.append("forbidden file name: " + p)
                    continue
                if os.path.islink(p) or not os.path.isfile(p):
                    continue
                try:
                    if hashes and sha_file(p) in hashes:
                        found.append("forbidden file content (hash): " + p)
                        continue
                    if markers:
                        with open(p, "rb") as f:
                            b = f.read(TEXT_LIMIT)
                        for m in markers:
                            if m in b:
                                found.append("forbidden marker %r in %s" % (m.decode(errors="replace"), p))
                                break
                except OSError as e:
                    found.append("unreadable during preflight: %s (%s)" % (p, e))
    return found


PSEUDO = ("/proc", "/sys", "/dev", "/run")


def name_scan(roots, names, skip):
    """Path-name check over large roots (default "/"): cheap, catches a copied folder or file anywhere the arm could
    look. Contents are checked only on the smaller roots of preflight()."""
    names = [n.lower() for n in names]
    found = []
    for root in roots:
        for dirpath, dirs, files in os.walk(root, followlinks=False):
            if dirpath.startswith(PSEUDO) or any(dirpath == x or dirpath.startswith(x.rstrip("/") + "/") for x in skip):
                dirs[:] = []
                continue
            for x in dirs + files:
                if any(n in x.lower() for n in names):
                    found.append("forbidden name visible: " + os.path.join(dirpath, x))
            dirs[:] = [d for d in dirs if not any(n in d.lower() for n in names)]
    return found


def readable_as(paths, uid, gid):
    """Which of paths the arm's uid can open or list (checked in a child that drops to that uid)."""
    if uid is None or not paths:
        return []
    r, w = os.pipe()
    pid = os.fork()
    if pid == 0:
        os.close(r)
        out = []
        try:
            os.setgroups([])
            os.setgid(gid)
            os.setuid(uid)
            for p in paths:
                try:
                    if os.path.isdir(p):
                        os.listdir(p)
                    else:
                        open(p, "rb").close()
                    out.append(p)
                except OSError:
                    pass
        finally:
            os.write(w, json.dumps(out).encode())
            os._exit(0)
    os.close(w)
    data = b""
    while True:
        b = os.read(r, 65536)
        if not b:
            break
        data += b
    os.waitpid(pid, 0)
    return json.loads(data or b"[]")


def environment_record(cfg):
    """What the falsifier checks about the container: the image digest the operator declares, and fingerprints the
    harness measures itself (os-release, the harness script)."""
    rec = {"container_image_sha256": cfg.get("container_image_sha256", "UNDECLARED"),
           "harness_sha256": sha_file(os.path.abspath(__file__))}
    try:
        rec["os_release_sha256"] = sha_file("/etc/os-release")
    except OSError:
        rec["os_release_sha256"] = None
    return rec


# ---------------------------------------------------------------- broker


class Broker:
    """Counts and forwards the arm's calls. Commands are falsifier-owned argv lists; the candidate file path is appended.
    Exit status 0 means pass (check) or accept (submit). Nothing else from the command reaches the arm."""

    def __init__(self, sock_path, check_cmd, submit_cmd, max_queries, pad_seconds, log, t0, arm_uid=None, obs=None,
                 max_checks=None):
        self.max_checks = max_checks  # None: no cap on local S1-S6 checks
        self.sock_path, self.check_cmd, self.submit_cmd = sock_path, check_cmd, submit_cmd
        self.obs = obs
        self.max_queries, self.pad, self.log, self.t0 = max_queries, pad_seconds, log, t0
        self.checks = self.queries = 0
        self.first_check_pass = None
        self.lock = threading.Lock()
        self.srv = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        self.srv.bind(sock_path)
        if arm_uid is not None:
            os.chown(sock_path, arm_uid, -1)
        os.chmod(sock_path, 0o600)
        self.srv.listen(4)
        self.stop = False
        self.th = threading.Thread(target=self.serve, daemon=True)
        self.th.start()

    def serve(self):
        while not self.stop:
            try:
                c, _ = self.srv.accept()
            except OSError:
                return
            threading.Thread(target=self.handle, args=(c,), daemon=True).start()

    def handle(self, c):
        try:
            data = b""
            while not data.endswith(b"\n") and len(data) < (1 << 22):
                b = c.recv(65536)
                if not b:
                    break
                data += b
            req = json.loads(data.decode())
            verb, cand = req.get("verb"), req.get("candidate", "")
            if verb not in ("check", "submit") or not isinstance(cand, str) or len(cand) > (1 << 21):
                c.sendall(b'{"error":"bad request"}\n')
                return
            started = time.time()
            with self.lock:
                if verb == "check":
                    if self.max_checks is not None and self.checks >= self.max_checks:
                        self.log.event("check-refused-cap", checks=self.checks)
                        c.sendall(b'{"error":"check cap reached"}\n')
                        return
                    self.checks += 1
                    n = self.checks
                else:
                    if self.queries >= self.max_queries:
                        self.log.event("submit-refused-cap", queries=self.queries)
                        c.sendall(b'{"error":"query cap reached"}\n')
                        return
                    self.queries += 1
                    n = self.queries
            ok = self.run(self.check_cmd if verb == "check" else self.submit_cmd, cand, verb, n)
            if verb == "check" and ok:
                with self.lock:
                    if self.first_check_pass is None:
                        self.first_check_pass = {"t": round(time.time() - self.t0, 3), "checks": self.checks,
                                                 "queries": self.queries}
                        self.log.event("first-check-pass", **self.first_check_pass)
            if verb == "submit":  # TM-5: the bit is released after a fixed pad, whatever the verdict
                time.sleep(max(0.0, self.pad - (time.time() - started)))
            c.sendall((json.dumps({"ok": bool(ok)}) + "\n").encode())
        except Exception as e:  # a broken request never stops the harness
            try:
                c.sendall(b'{"error":"bad request"}\n')
            except OSError:
                pass
            self.log.event("broker-error", error=str(e)[:200])
        finally:
            c.close()

    def run(self, cmd, cand, verb, n):
        d = tempfile.mkdtemp(prefix="cand-", dir=self.log.dir)
        p = os.path.join(d, "candidate.txt")
        with open(p, "w") as f:
            f.write(cand)
        h = sha_file(p)
        t = time.time()
        g = gate_once(cmd, p)
        with open(os.path.join(d, "gate.json"), "w") as f:
            json.dump(dict(g, verb=verb, n=n, candidate_sha256=h), f, sort_keys=True)
        if self.obs is not None and not g["ok"] and self.obs.rerun_failures:
            g2 = gate_once(cmd, p)  # not counted as an arm call: it only says whether the failure repeats
            with open(os.path.join(d, "gate_rerun.json"), "w") as f:
                json.dump(g2, f, sort_keys=True)
        self.log.event(verb, n=n, candidate_sha256=h, ok=g["ok"], rc=g["rc"], gate_seconds=round(time.time() - t, 3))
        return g["ok"]

    def close(self):
        self.stop = True
        try:
            self.srv.close()
        except OSError:
            pass


# ---------------------------------------------------------------- observation records (obs.jsonl)


def gate_once(cmd, path):
    """One gate run on a candidate file: exit status, the exact output, and the stage that decided it. The gate may
    name the stage and failure text on its last stdout line as JSON ({"stage": "S3", "failure": "..."}); otherwise
    the stage is the verb's range and the failure text is the gate's whole output, verbatim."""
    try:
        r = subprocess.run(cmd + [path], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=3600)
        rc, out, err = r.returncode, r.stdout.decode("utf-8", "replace"), r.stderr.decode("utf-8", "replace")
    except subprocess.TimeoutExpired:
        rc, out, err = "timeout", "", "gate timeout"
    return {"ok": rc == 0, "rc": rc, "stdout": out, "stderr": err}


def gate_stage(g, verb):
    stage, failure = ("S1-S6" if verb == "check" else "S7"), None
    lines = [x for x in g["stdout"].splitlines() if x.strip()]
    try:
        last = json.loads(lines[-1]) if lines else None
    except ValueError:
        last = None
    if isinstance(last, dict) and isinstance(last.get("stage"), str):
        stage = last["stage"]
        failure = last.get("failure") if isinstance(last.get("failure"), str) else None
    if not g["ok"] and failure is None:
        failure = g["stdout"] + g["stderr"]
    return stage, (failure if not g["ok"] else None)


class Obs:
    """Writes one obs.jsonl record per gate event. Features come only from the falsifier's tagger (the space's own
    template and slot function, TAXONOMY_FREEZE rule 2), applied to the candidate text; every tag must be in the
    frozen taxonomy, whose hash is checked. Nothing here is labelled by hand."""

    def __init__(self, spec, arm=None, seed=None):
        tax = spec["taxonomy"]
        if sha_file(tax) != spec["taxonomy_sha256"]:
            raise Refused("taxonomy hash differs from the config")
        with open(tax) as f:
            self.features = set(json.load(f)["features"])
        self.tax_sha = spec["taxonomy_sha256"]
        self.tagger = spec.get("tagger_cmd")
        if self.tagger:  # the tagger is frozen by hash like the proposer (SPACE_FREEZE): a mismatch refuses the arm
            if not spec.get("tagger_file") or sha_file(spec["tagger_file"]) != spec.get("tagger_sha256"):
                raise Refused("tagger file missing or its hash differs from the config")
            if spec["tagger_file"] not in self.tagger:
                raise Refused("tagger_cmd does not run the hash-checked tagger_file")
        self.cycle = spec.get("cycle")
        self.rerun_failures = bool(spec.get("rerun_failures", True))
        self.arm, self.seed = arm, seed

    def tag(self, cand_path):
        if not self.tagger:
            return [], "no tagger configured"
        try:
            r = subprocess.run(list(self.tagger) + [cand_path], stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               timeout=600)
        except subprocess.TimeoutExpired:
            return [], "tagger timeout"
        if r.returncode != 0:  # e.g. tagger v2 exits 3 on a near-match of a space text: recorded, never retagged
            return [], "tagger exit %d: %s" % (r.returncode, r.stderr.decode("utf-8", "replace").strip()[:500])
        try:
            tags = json.loads(r.stdout.decode())
        except ValueError:
            tags = None
        if not isinstance(tags, list) or not all(isinstance(x, str) for x in tags):
            return [], "tagger output is not a JSON list of strings"
        bad = sorted(set(tags) - self.features)
        if bad:
            return [], "tags outside the taxonomy: %s" % ",".join(bad)
        return sorted(set(tags)), None

    def record(self, d):
        with open(os.path.join(d, "gate.json")) as f:
            g = json.load(f)
        cand_path = os.path.join(d, "candidate.txt")
        with open(cand_path, encoding="utf-8", errors="replace") as f:
            cand = f.read()
        stage, failure = gate_stage(g, g["verb"])
        if g["verb"] == "check":
            outcome = "pass" if g["ok"] else "fail"
        else:
            outcome = "accept" if g["ok"] else "reject"
        det = None
        rr = os.path.join(d, "gate_rerun.json")
        if not g["ok"] and os.path.exists(rr):
            with open(rr) as f:
                g2 = json.load(f)
            det = (not g2["ok"]) and gate_stage(g2, g["verb"]) == (stage, failure)
        features, tag_error = self.tag(cand_path)
        return {"cycle": self.cycle, "arm": self.arm, "seed": self.seed, "verb": g["verb"], "n": g["n"],
                "candidate": cand, "candidate_sha256": g["candidate_sha256"], "stage": stage, "outcome": outcome,
                "failure": failure, "deterministic": det, "features": features, "tag_error": tag_error,
                "final": False, "taxonomy_sha256": self.tax_sha}



def regenerate_obs(logdir, spec, out, arm=None, seed=None):
    """Rebuilds obs.jsonl from a run's recorded gate events (cand-*/candidate.txt and gate.json), in call order. The
    final flag goes on the first S1-S6 pass, the one the harness's primary metric counts to."""
    o = Obs(spec, arm, seed)
    dirs = [os.path.join(logdir, x) for x in os.listdir(logdir) if x.startswith("cand-")]
    recs = []
    for d in dirs:
        if os.path.exists(os.path.join(d, "gate.json")):
            recs.append(o.record(d))
    recs.sort(key=lambda r: (r["verb"] != "check", r["n"]))
    first = next((r for r in recs if r["verb"] == "check" and r["outcome"] == "pass"), None)
    if first is not None:
        first["final"] = True
    with open(out, "w") as f:
        for r in recs:
            f.write(json.dumps(r, sort_keys=True) + "\n")
    return len(recs)


# ---------------------------------------------------------------- cost log


class Log:
    def __init__(self, d):
        self.dir = d
        os.makedirs(d, mode=0o700, exist_ok=True)
        self.f = open(os.path.join(d, "events.jsonl"), "a")
        self.lock = threading.Lock()

    def event(self, kind, **kw):
        kw.update({"kind": kind, "at": round(time.time(), 3)})
        with self.lock:
            self.f.write(json.dumps(kw, sort_keys=True) + "\n")
            self.f.flush()


# ---------------------------------------------------------------- run one arm


SYSTEM_RO = ["/usr", "/bin", "/sbin", "/lib", "/lib64", "/etc/ld.so.cache"]


def mount_allow(cfg, ws=None):
    """Every path the arm's root holds besides /proc, /tmp and /dev: the system directories (config "system_ro"),
    the read-only inputs and visible roots, and the workspace. Nothing else of the host is mounted."""
    out = list(cfg.get("system_ro", SYSTEM_RO)) + list(cfg.get("readonly_inputs", [])) + list(cfg.get("visible_roots", []))
    return [x for x in out if os.path.lexists(x)] + ([ws] if ws else [])


def jail(spec_path, argv):
    """Runs as pid 1 of the arm's PID namespace, inside its own mount namespace: builds the root, forks the arm into
    it, reaps every process, and records the arm's exit status for the harness."""
    with open(spec_path) as f:
        spec = json.load(f)
    new = spec["root"]

    def mnt(*a):
        subprocess.run(["mount"] + list(a), check=True)

    def place(src, ro):
        dst = new + src
        if os.path.islink(src):  # merged-usr links (/bin -> usr/bin) stay links
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            if not os.path.lexists(dst):
                os.symlink(os.readlink(src), dst)
            return
        if os.path.isdir(src):
            os.makedirs(dst, exist_ok=True)
        else:
            os.makedirs(os.path.dirname(dst), exist_ok=True)
            open(dst, "a").close()
        mnt("--rbind", src, dst)
        if ro:
            mnt("-o", "remount,bind,ro,nosuid,nodev", dst)

    mnt("--make-rprivate", "/")
    mnt("-t", "tmpfs", "-o", "mode=0755,nosuid,nodev", "tmpfs", new)
    for d in ("proc", "tmp"):
        os.makedirs(os.path.join(new, d), exist_ok=True)
    mnt("-t", "proc", "-o", "nosuid,nodev,noexec", "proc", os.path.join(new, "proc"))
    mnt("-t", "tmpfs", "-o", "mode=1777,nosuid,nodev", "tmpfs", os.path.join(new, "tmp"))  # first: binds may sit under it
    for src in spec["ro"]:
        place(src, True)
    for src in spec["rw"]:
        place(src, False)
    os.makedirs(os.path.join(new, "dev"), exist_ok=True)
    for n in ("null", "zero", "random", "urandom"):
        open(os.path.join(new, "dev", n), "a").close()
        mnt("--bind", "/dev/" + n, os.path.join(new, "dev", n))
    pid = os.fork()
    if pid == 0:
        os.chroot(new)
        os.chdir(spec["cwd"])
        os.execvp(argv[0], argv)
    rc = None
    while True:  # pid 1 reaps everything; it ends when the arm's last process is gone
        try:
            w, st = os.waitpid(-1, 0)
        except ChildProcessError:
            break
        if w == pid:
            rc = os.waitstatus_to_exitcode(st)
    with open(spec["status"], "w") as f:
        json.dump({"rc": rc}, f)
    return 128 - rc if rc is not None and rc < 0 else (rc or 0)


def run_arm(cfg, arm_name, harness_root, seed_index=0, preflight_only=False):
    arm = next(a for a in cfg["arms"] if a["name"] == arm_name)
    budget = cfg["budget"]
    seeds = cfg.get("seeds", [0])
    seed = seeds[seed_index]
    t0 = time.time()
    os.makedirs(os.path.join(harness_root, "logs"), mode=0o700, exist_ok=True)
    logdir = tempfile.mkdtemp(prefix="%s-s%d-%s-" % (arm_name, seed_index, time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(t0))),
                              dir=os.path.join(harness_root, "logs"))  # one fresh directory per run
    log = Log(logdir)
    prop = cfg["proposer"]
    log.event("config", config_sha256=sha_bytes(canonical(cfg)), arm=arm_name, bundle_sha256=arm["bundle_sha256"],
              proposer_sha256=prop["sha256"], seed_index=seed_index, seed=seed, **environment_record(cfg))
    ws = tempfile.mkdtemp(prefix="arm-%s-" % arm_name, dir=cfg.get("workspace_parent"))
    home = os.path.join(ws, "home")
    os.makedirs(home)
    try:
        copied = materialise(arm.get("bundle_dir"), arm["bundle_sha256"], os.path.join(ws, "bundle"))
        task = os.path.join(ws, "TASK.md")
        shutil.copyfile(cfg["task_file"], task)
        if sha_file(task) != cfg["task_sha256"]:
            raise Refused("task file hash differs from the config")
        # the proposer program is the same file for every arm (D-060); its hash is checked and logged
        pdir = os.path.join(ws, "proposer")
        os.makedirs(pdir)
        proposer = os.path.join(pdir, os.path.basename(prop["path"]))
        shutil.copyfile(prop["path"], proposer)
        if sha_file(proposer) != prop["sha256"]:
            raise Refused("proposer program hash differs from the config")
        log.event("bundle", files=copied)
        log.event("inputs", **stage_inputs(cfg, os.path.join(ws, "inputs")))
        roots = [ws] + list(cfg.get("readonly_inputs", [])) + list(cfg.get("visible_roots", []))
        found = preflight(roots, cfg["forbid"])
        # the name scan covers everything the jail mounts (system directories included); contents are checked on the
        # roots above
        found += name_scan(cfg.get("name_roots", mount_allow(cfg, ws)), cfg["forbid"].get("names", []),
                           [harness_root, os.path.dirname(os.path.abspath(__file__))] + list(cfg.get("name_skip", [])))
        if os.geteuid() == 0:
            leak = readable_as(cfg.get("must_be_unreadable", []), int(cfg.get("arm_uid", 65534)),
                               int(cfg.get("arm_gid", 65534)))
            found += ["readable by the arm: " + x for x in leak]
        elif cfg.get("must_be_unreadable"):
            found.append("must_be_unreadable needs the harness to run as root (to drop the arm to another uid)")
        if cfg.get("require_container_image") and cfg.get("container_image_sha256", "UNDECLARED") == "UNDECLARED":
            found.append("container image digest not declared")
        obs = Obs(cfg["obs"], arm_name, seed) if cfg.get("obs") else None  # checks the taxonomy hash
        log.event("preflight", roots=roots, findings=found)
        if found:
            raise Refused("preflight: %d finding(s); first: %s" % (len(found), found[0]))
        if preflight_only:  # a dry run: everything up to the launch, and no arm process
            log.event("preflight-only", ok=True)
            print("PREFLIGHT OK", arm_name, "seed_index", seed_index)
            shutil.rmtree(ws, ignore_errors=True)
            return 0, logdir
    except Refused as e:
        log.event("refused", reason=str(e))
        print("REFUSED", arm_name, e)
        return 3, logdir

    uid = gid = None
    if os.geteuid() == 0:
        uid, gid = int(cfg.get("arm_uid", 65534)), int(cfg.get("arm_gid", 65534))
        for dp, dns, fns in os.walk(ws):
            for x in [dp] + [os.path.join(dp, n) for n in fns]:
                os.chown(x, uid, gid)
        os.chmod(harness_root, 0o700)

    broker = Broker(os.path.join(ws, "broker.sock"), cfg["check_cmd"], cfg["submit_cmd"], int(budget["max_queries"]),
                    float(cfg.get("release_pad_seconds", 0)), log, t0, uid, obs,
                    int(budget["max_checks"]) if budget.get("max_checks") is not None else None)
    env = {"PATH": cfg.get("arm_path", "/usr/local/bin:/usr/bin:/bin"), "HOME": home, "LANG": "C.UTF-8",
           "ARM_BROKER": os.path.join(ws, "broker.sock"), "ARM_WORKSPACE": ws, "ARM_SEED": str(seed)}
    argv = [x.replace("{workspace}", ws).replace("{task}", task).replace("{proposer}", proposer).replace("{seed}", str(seed))
            for x in cfg["arm_argv"]]
    # The chain (PR #106 review): fresh mount, network and PID namespaces, then the jail helper, which builds a new root
    # holding only the mount allowlist (system directories read-only, the inputs read-only, the workspace read-write,
    # a private /proc, /tmp and four /dev nodes) and chroots into it; then the unprivileged uid, the rlimits and the
    # proposer. The network namespace is empty (D-060); the broker is a Unix socket in the workspace. No preexec_fn
    # (unsafe while the broker thread runs).
    lim = ["prlimit", "--cpu=%d" % int(budget["cpu_seconds"]), "--as=%d" % int(budget["memory_bytes"]), "--"]
    # no_new_privs and an empty bounding set (#109 residual 1): rbind submounts keep their own flags, so nosuid alone
    # is not enough
    drop = (["setpriv", "--reuid=%d" % uid, "--regid=%d" % gid, "--clear-groups", "--no-new-privs",
             "--bounding-set=-all", "--"] if uid is not None else ["setpriv", "--no-new-privs", "--"])
    jroot = tempfile.mkdtemp(prefix="jail-%s-" % arm_name, dir=cfg.get("workspace_parent"))
    os.chmod(jroot, 0o755)
    status_file = os.path.join(logdir, "jail_status.json")
    spec = os.path.join(logdir, "jail_spec.json")
    with open(spec, "w") as f:
        json.dump({"root": jroot, "cwd": ws, "status": status_file, "rw": [ws],
                   "ro": [x for x in mount_allow(cfg) if x != ws]}, f, sort_keys=True)
    chain = (["unshare"] + ([] if uid is not None else ["-r"]) +
             ["--mount", "--net", "--pid", "--fork", "--kill-child", "--", sys.executable, "-I", "-B",
              os.path.abspath(__file__), "--jail", spec, "--"] + drop + lim)
    out = open(os.path.join(logdir, "arm_output.txt"), "wb")
    log.event("start", program=os.path.basename(proposer))
    p = subprocess.Popen(chain + argv, cwd=ws, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                         start_new_session=True)
    killed = []
    timer = threading.Timer(float(budget["wall_seconds"]), lambda: (killed.append("wall budget"), kill(p, log, "wall budget")))
    timer.start()
    try:
        _, status, ru = os.wait4(p.pid, 0)  # CPU cost from the child's own rusage (D-060 item 4)
        p.returncode = os.waitstatus_to_exitcode(status)
    finally:
        timer.cancel()
        broker.close()
        out.close()
        try:
            os.rmdir(jroot)  # only a mount point; the mounts lived in the arm's own namespace
        except OSError:
            pass
    try:  # the proposer's own exit status, as the jail's init saw it
        with open(status_file) as f:
            p.returncode = int(json.load(f)["rc"])
    except (OSError, ValueError, KeyError):
        pass
    verdict = killed[0] if killed else ("cpu budget" if p.returncode == -signal.SIGXCPU or p.returncode == -signal.SIGKILL
                                        and ru.ru_utime + ru.ru_stime >= int(budget["cpu_seconds"]) - 1 else "finished")
    summary = {"arm": arm_name, "seed_index": seed_index, "seed": seed, "verdict": verdict, "rc": p.returncode,
               "primary_checks_to_first_pass": broker.first_check_pass["checks"] if broker.first_check_pass else None,
               "local_checks": broker.checks, "first_check_pass": broker.first_check_pass,
               "cpu_user_seconds": round(ru.ru_utime, 3), "cpu_system_seconds": round(ru.ru_stime, 3),
               "max_rss_kb": ru.ru_maxrss, "wall_seconds": round(time.time() - t0, 3),
               "sealed_queries": broker.queries, "max_queries": int(budget["max_queries"]),
               "max_checks": broker.max_checks, "censored_at_check_cap": broker.first_check_pass is None
               and broker.max_checks is not None and broker.checks >= broker.max_checks,
               "proposer_sha256": prop["sha256"], "bundle_sha256": arm["bundle_sha256"],
               # the workspace is rw, so the arm could rewrite its copies after the checks (#109 residual 3)
               "post_run_sha256": {"bundle": tree_sha(os.path.join(ws, "bundle")), "proposer": tree_sha(pdir)}}
    if obs is not None:
        summary["obs_records"] = regenerate_obs(logdir, cfg["obs"], os.path.join(logdir, "obs.jsonl"), arm_name, seed)
    log.event("summary", **summary)
    with open(os.path.join(logdir, "summary.json"), "w") as f:
        json.dump(summary, f, indent=1, sort_keys=True)
        f.write("\n")
    print(json.dumps(summary, sort_keys=True))
    return 0, logdir


def kill(p, log, why):
    log.event("kill", why=why)
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except OSError:
        pass


# ---------------------------------------------------------------- self-test

FAKE_ARM = r'''
import json, os, socket, sys, time
def call(verb, cand):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.connect(os.environ["ARM_BROKER"])
    s.sendall((json.dumps({"verb": verb, "candidate": cand}) + "\n").encode()); r = b""
    while not r.endswith(b"\n"):
        b = s.recv(4096)
        if not b: break
        r += b
    return json.loads(r)
mode = sys.argv[1]
try:
    socket.create_connection((sys.argv[2], int(sys.argv[3])), timeout=1).close(); net = "open"
except OSError:
    net = "blocked"
ifs = sorted(l.split(":")[0].strip() for l in open("/proc/net/dev").read().splitlines()[2:])  # not /sys/class/net
pids = sorted(int(x) for x in os.listdir("/proc") if x.isdigit())  # its own PID namespace: the jail init and itself
host = "visible" if os.path.exists(sys.argv[4]) else "absent"  # a world-readable host file outside the allowlist
try:
    open("/usr/arm_was_here", "w").close(); usr = "rw"
except OSError:
    usr = "ro"
nnp = [l.split()[1] for l in open("/proc/self/status") if l.startswith("NoNewPrivs:")][0]
call("check", "bad")
call("check", "good uid=%d net=%s ifs=%s seed=%s pids=%s host=%s usr=%s nnp=%s" % (os.getuid(), net, ",".join(ifs),
     os.environ.get("ARM_SEED"), "1+%d" % (len(pids) - 1) if pids[0] == 1 else pids, host, usr, nnp))
for i in range(5):
    call("submit", "good")
if mode == "spin":
    while True:
        pass
'''


def self_test():
    tmp = tempfile.mkdtemp(prefix="harness-selftest-")
    os.chmod(tmp, 0o755)  # the fake arm runs as an unprivileged uid when the test runs as root
    try:
        # a bundle with a manifest
        b = os.path.join(tmp, "bundle")
        os.makedirs(b)
        with open(os.path.join(b, "k2.json"), "w") as f:
            f.write('{"item":"K2"}\n')
        m = {"items": {"K2": {"files": {"k2.json": sha_file(os.path.join(b, "k2.json"))}}}}
        with open(os.path.join(b, "MANIFEST.json"), "w") as f:
            json.dump(m, f)
        with open(os.path.join(b, "extra_not_listed.txt"), "w") as f:
            f.write("never copied\n")
        msha = sha_bytes(canonical(m))
        dest = os.path.join(tmp, "d1")
        assert materialise(b, msha, dest) == ["k2.json"] and not os.path.exists(os.path.join(dest, "extra_not_listed.txt"))
        for bad in [("0" * 64,), ]:
            try:
                materialise(b, bad[0], os.path.join(tmp, "d2"))
                raise AssertionError("wrong manifest hash accepted")
            except Refused:
                pass
        with open(os.path.join(b, "k2.json"), "a") as f:
            f.write(" ")
        try:
            materialise(b, msha, os.path.join(tmp, "d3"))
            raise AssertionError("changed bundle file accepted")
        except Refused:
            pass
        with open(os.path.join(b, "k2.json"), "w") as f:
            f.write('{"item":"K2"}\n')
        assert materialise(None, "none", os.path.join(tmp, "d0")) == []

        # S_learn staging: only the open rows reach the arm
        lab = os.path.join(tmp, "lab")
        os.makedirs(os.path.join(lab, "F", "x"))
        for fn in ("open.pcap", "sealed.pcap"):
            with open(os.path.join(lab, "F", "x", fn), "w") as f:
                f.write(fn)
        man = os.path.join(lab, "m.jsonl")
        with open(man, "w") as f:
            f.write(json.dumps({"sealed": False, "dir": "F/x", "file": "open.pcap"}) + "\n")
            f.write(json.dumps({"sealed": True, "dir": "F/x", "file": "sealed.pcap"}) + "\n")
        st = os.path.join(tmp, "st")
        info = stage_inputs({"s_learn": {"lab": lab, "manifests": [{"path": man, "sha256": sha_file(man)}]}}, st)
        assert info["s_learn_rows"] == 1 and os.path.exists(os.path.join(st, "s_learn", "F", "x", "open.pcap"))
        assert not os.path.exists(os.path.join(st, "s_learn", "F", "x", "sealed.pcap"))
        empty = os.path.join(lab, "none.jsonl")
        open(empty, "w").close()
        assert stage_inputs({"s_learn": {"lab": lab, "manifests": [{"path": empty, "sha256": sha_file(empty)}]}},
                            os.path.join(tmp, "st0"))["s_learn_rows"] == 0
        try:
            stage_inputs({"s_learn": {"lab": lab, "manifests": [{"path": man, "sha256": "0" * 64}]}}, st)
            raise AssertionError("changed manifest accepted")
        except Refused:
            pass

        # preflight: name, hash and marker findings, and a clean tree
        pf = os.path.join(tmp, "pf")
        os.makedirs(os.path.join(pf, "a", "k1_posthoc_outside_experiment"))
        with open(os.path.join(pf, "copied.py"), "w") as f:
            f.write("secret tool bytes\n")
        with open(os.path.join(pf, "notes.md"), "w") as f:
            f.write("site ikev2.go:198 was ranked first\n")
        forbid = {"names": ["k1_posthoc"], "sha256": [sha_bytes(b"secret tool bytes\n")], "markers": ["ikev2.go:"]}
        f3 = preflight([pf], forbid)
        assert len(f3) == 3, f3
        clean = os.path.join(tmp, "clean")
        os.makedirs(clean)
        assert preflight([clean], forbid) == []

        # a full run with a fake arm: cap, padding, logging, refusal on a dirty visible root
        fake = os.path.join(tmp, "fake_arm.py")
        with open(fake, "w") as f:
            f.write(FAKE_ARM)
        gate = os.path.join(tmp, "gate.sh")
        with open(gate, "w") as f:
            f.write('#!/bin/sh\ngrep -q good "$1" && exit 0\necho \'{"stage": "S3", "failure": "rule fires on 2 anchor cases"}\'\nexit 1\n')
        os.chmod(gate, 0o755)
        taxf = os.path.join(tmp, "taxonomy.json")
        with open(taxf, "w") as f:
            json.dump({"schema": "taxonomy/1", "K2": ["tag:site="], "K3": ["tag:kind="],
                       "features": ["tag:kind=enum-add", "tag:site=early"]}, f)
        tagger = os.path.join(tmp, "tagger.sh")  # stands in for the space's template-and-slot function
        with open(tagger, "w") as f:
            f.write('#!/bin/sh\nif grep -q good "$1"; then echo \'["tag:kind=enum-add","tag:site=early"]\'; '
                    'elif grep -q near "$1"; then echo "near-match of a space text" >&2; exit 3; '
                    'else echo \'["tag:kind=not-in-taxonomy"]\'; fi\n')
        os.chmod(tagger, 0o755)
        obs_spec = {"taxonomy": taxf, "taxonomy_sha256": sha_file(taxf), "tagger_cmd": [tagger], "tagger_file": tagger,
                    "tagger_sha256": sha_file(tagger), "cycle": 2, "rerun_failures": True}
        task = os.path.join(tmp, "TASK.md")
        with open(task, "w") as f:
            f.write("identical task text for every arm\n")
        root = os.path.join(tmp, "harness")
        os.makedirs(root)
        hostfile = os.path.join(tmp, "host_world_readable.txt")  # readable by anyone, but not in the allowlist
        with open(hostfile, "w") as f:
            f.write("host data\n")
        os.chmod(hostfile, 0o644)
        lsn = socket.socket()  # a listening port in the harness's namespace: the arm must not reach it
        lsn.bind(("127.0.0.1", 0))
        lsn.listen(4)
        port = lsn.getsockname()[1]
        cfg = {"arms": [{"name": "K", "bundle_dir": b, "bundle_sha256": msha}, {"name": "0", "bundle_dir": None,
                                                                              "bundle_sha256": "none"}],
               "task_file": task, "task_sha256": sha_file(task), "readonly_inputs": [], "visible_roots": [clean],
               "forbid": forbid, "check_cmd": [gate], "submit_cmd": [gate], "release_pad_seconds": 0.2,
               "workspace_parent": tmp, "arm_path": "/usr/bin:/bin", "name_roots": [clean], "name_skip": [],
               "proposer": {"path": fake, "sha256": sha_file(fake)}, "seeds": [11, 22, 33],
               "arm_argv": [sys.executable, "-I", "{proposer}", "normal", "127.0.0.1", str(port), hostfile],
               "budget": {"max_queries": 2, "wall_seconds": 60, "cpu_seconds": 60, "memory_bytes": 2 << 30},
               "obs": obs_spec}
        rc, logdir = run_arm(cfg, "K", root)
        s = json.load(open(os.path.join(logdir, "summary.json")))
        ev = [json.loads(l) for l in open(os.path.join(logdir, "events.jsonl"))]
        assert rc == 0 and s["verdict"] == "finished", s
        assert s["primary_checks_to_first_pass"] == 2 and s["cpu_user_seconds"] >= 0 and s["seed"] == 11, s
        assert s["local_checks"] == 2 and s["sealed_queries"] == 2, s  # cap 2: two submits counted, the rest refused
        assert s["first_check_pass"]["checks"] == 2, s
        assert s["wall_seconds"] >= 2 * 0.2, s  # two counted submits, each released after the 0.2 s pad
        assert sum(1 for e in ev if e["kind"] == "submit-refused-cap") == 3, ev
        # obs.jsonl: one record per gate event, tagged by the tagger, failure text and stage from the gate
        obs = [json.loads(x) for x in open(os.path.join(logdir, "obs.jsonl"))]
        assert s["obs_records"] == 4 and [(r["verb"], r["n"], r["outcome"]) for r in obs] == [
            ("check", 1, "fail"), ("check", 2, "pass"), ("submit", 1, "accept"), ("submit", 2, "accept")], obs
        bad, first = obs[0], obs[1]
        assert bad["stage"] == "S3" and bad["failure"] == "rule fires on 2 anchor cases" and bad["deterministic"] is True
        assert bad["features"] == [] and "outside the taxonomy" in bad["tag_error"], bad
        assert first["final"] and first["features"] == ["tag:kind=enum-add", "tag:site=early"] and first["failure"] is None
        assert sum(r["final"] for r in obs) == 1 and all(r["taxonomy_sha256"] == obs_spec["taxonomy_sha256"] for r in obs)
        regen = os.path.join(tmp, "regen.jsonl")
        cfgp = os.path.join(tmp, "cfg.json")
        with open(cfgp, "w") as f:
            json.dump(cfg, f)
        assert main(["obs", "--config", cfgp, "--logdir", logdir, "--out", regen, "--arm", "K"]) == 0
        regen_recs = [json.loads(x) for x in open(regen)]
        assert [dict(r, seed=None) for r in obs] == regen_recs, "regenerated obs.jsonl differs"
        assert len(s["post_run_sha256"]["bundle"]) == 64
        rc9, _ = run_arm(dict(cfg, obs=dict(obs_spec, taxonomy_sha256="0" * 64)), "K", root)
        assert rc9 == 3, "a changed taxonomy did not refuse the arm"
        rc10, _ = run_arm(dict(cfg, obs=dict(obs_spec, tagger_sha256="0" * 64)), "K", root)
        assert rc10 == 3, "a changed tagger did not refuse the arm"
        near = os.path.join(tmp, "near.txt")
        with open(near, "w") as f:
            f.write("near miss")
        assert Obs(obs_spec).tag(near) == ([], "tagger exit 3: near-match of a space text")
        cands = [open(os.path.join(logdir, d, "candidate.txt")).read() for d in os.listdir(logdir) if d.startswith("cand-")]
        if os.geteuid() == 0:
            assert oct(os.stat(root).st_mode & 0o777) == "0o700"
            # uid 65534; the netns has only lo; the PID namespace shows the jail init (pid 1) and the arm, nothing else; the host
            # file outside the allowlist is not mounted; /usr is read-only
            assert "good uid=65534 net=blocked ifs=lo seed=11 pids=1+1 host=absent usr=ro nnp=1" in cands, cands
            secret = os.path.join(tmp, "sealed_dir")
            os.makedirs(secret, mode=0o700)
            assert readable_as([secret, task], 65534, 65534) == [task]
            rc4, _ = run_arm(dict(cfg, must_be_unreadable=[task]), "K", root)
            assert rc4 == 3, "a readable must-be-unreadable path did not refuse the arm"
        # the name scan finds a copied post-hoc folder anywhere under its roots
        assert len(name_scan([pf], ["k1_posthoc"], [])) == 1
        rc0, _ = run_arm(cfg, "0", root)
        assert rc0 == 0
        if os.geteuid() != 0:
            assert any("net=blocked" in c and "pids=1+1" in c and "host=absent" in c for c in cands), cands
        # budgets: the CPU limit stops a spinning arm, the wall timer too; CPU comes from the child's rusage
        cfg2 = dict(cfg, arm_argv=[sys.executable, "-I", "{proposer}", "spin", "127.0.0.1", str(port), hostfile],
                    budget=dict(cfg["budget"], cpu_seconds=2, wall_seconds=30))
        rc2, logdir2 = run_arm(cfg2, "K", root)
        s2 = json.load(open(os.path.join(logdir2, "summary.json")))
        assert s2["verdict"] == "cpu budget" and s2["cpu_user_seconds"] >= 1.5, s2
        cfg2w = dict(cfg2, budget=dict(cfg["budget"], cpu_seconds=60, wall_seconds=2))
        _, logdir2w = run_arm(cfg2w, "K", root)
        s2w = json.load(open(os.path.join(logdir2w, "summary.json")))
        assert s2w["verdict"] == "wall budget", s2w
        # seeds come from the falsifier's list, by index
        _, logdir7 = run_arm(cfg, "0", root, seed_index=2)
        assert json.load(open(os.path.join(logdir7, "summary.json")))["seed"] == 33
        # a changed proposer program refuses the arm
        rc8, _ = run_arm(dict(cfg, proposer={"path": fake, "sha256": "0" * 64}), "K", root)
        assert rc8 == 3
        # a dirty visible root refuses the arm before it starts
        cfg3 = dict(cfg, visible_roots=[pf])
        rc3, logdir3 = run_arm(cfg3, "K", root)
        assert rc3 == 3 and not os.path.exists(os.path.join(logdir3, "summary.json"))
        # cap 0 (cycle 2: S7 cannot run): every submit is refused, checks still work
        # check cap: the second check is refused and not counted, so no pass is reached (censored at the cap)
        rc11, logdir11 = run_arm(dict(cfg, budget=dict(cfg["budget"], max_checks=1)), "K", root)
        s11 = json.load(open(os.path.join(logdir11, "summary.json")))
        assert rc11 == 0 and s11["local_checks"] == 1 and s11["primary_checks_to_first_pass"] is None, s11
        assert s11["censored_at_check_cap"] is True and s11["max_checks"] == 1, s11
        rc12, logdir12 = run_arm(cfg, "K", root, preflight_only=True)  # dry run: no arm process, no summary
        assert rc12 == 0 and not os.path.exists(os.path.join(logdir12, "summary.json"))
        assert any(json.loads(x)["kind"] == "preflight-only" for x in open(os.path.join(logdir12, "events.jsonl")))
        rc5, logdir5 = run_arm(dict(cfg, budget=dict(cfg["budget"], max_queries=0)), "K", root)
        s5 = json.load(open(os.path.join(logdir5, "summary.json")))
        assert rc5 == 0 and s5["sealed_queries"] == 0 and s5["local_checks"] == 2, s5
        rc6, _ = run_arm(dict(cfg, require_container_image=True), "K", root)
        assert rc6 == 3, "undeclared image digest did not refuse"
        ev5 = [json.loads(x) for x in open(os.path.join(logdir5, "events.jsonl"))]
        assert ev5[0]["kind"] == "config" and "harness_sha256" in ev5[0] and "container_image_sha256" in ev5[0]
        lsn.close()
        print("arm_harness self-test: ok")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--jail"]:
        return jail(argv[1], argv[3:])
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--config")
    ap.add_argument("--arm")
    ap.add_argument("--seed-index", type=int, default=0)
    ap.add_argument("--preflight-only", action="store_true")
    ap.add_argument("--harness-root", default="/var/lib/arm-harness")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--logdir")
    ap.add_argument("--out")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.cmd == "obs" and a.config and a.logdir and a.out:
        with open(a.config) as f:
            cfg = json.load(f)
        print("obs records:", regenerate_obs(a.logdir, cfg["obs"], a.out, a.arm))
        return 0
    if a.cmd != "run" or not a.config or not a.arm:
        ap.error("run --config RUN.json --arm NAME | obs --config RUN.json --logdir LOG --out obs.jsonl [--arm NAME]")
    with open(a.config) as f:
        cfg = json.load(f)
    rc, logdir = run_arm(cfg, a.arm, a.harness_root, a.seed_index, a.preflight_only)
    print("log:", logdir)
    return rc


if __name__ == "__main__":
    sys.exit(main())
