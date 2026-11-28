#!/usr/bin/env python3
"""Arm harness for the cycle-2 and cycle-3 transfer comparison (arms K, 0 and P). PREREG_CYCLE2_3_JOINT.md §10, PI D-059.

The harness is infrastructure. It never chooses, edits or reads an arm's candidates beyond counting them and passing
them to the falsifier-owned check commands. For each arm it:

  1. makes a fresh workspace and a fresh HOME holding only the arm's declared bundle; every file is checked against the
     bundle's MANIFEST.json, and the manifest's canonical hash against the hash declared in the run config;
  2. runs a preflight over everything the arm can read (workspace, HOME, the read-only inputs and the configured
     visible roots) and refuses to start if any forbidden path name, forbidden file hash or forbidden text marker is
     visible (the post-hoc K1 folder, its files, IKE/OpenVPN localisation);
  3. starts the arm's agent command as an unprivileged uid when run as root, under CPU, memory and wall limits, with
     a stripped environment;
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


def egress_open(hosts, timeout=3.0):
    """Hosts from the config that must NOT be reachable from the arm's container (egress limited to the model API and
    the broker socket, falsifier 22:46). Returns those that accept a TCP connection."""
    out = []
    for hp in hosts:
        host, _, port = hp.rpartition(":")
        try:
            with socket.create_connection((host, int(port)), timeout=timeout):
                out.append(hp)
        except OSError:
            pass
    return out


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

    def __init__(self, sock_path, check_cmd, submit_cmd, max_queries, pad_seconds, log, t0, arm_uid=None):
        self.sock_path, self.check_cmd, self.submit_cmd = sock_path, check_cmd, submit_cmd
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
        try:
            r = subprocess.run(cmd + [p], stdout=subprocess.PIPE, stderr=subprocess.PIPE, timeout=3600)
            ok, rc = r.returncode == 0, r.returncode
            with open(os.path.join(d, "gate.out"), "wb") as f:
                f.write(r.stdout + b"\n--stderr--\n" + r.stderr)
        except subprocess.TimeoutExpired:
            ok, rc = False, "timeout"
        self.log.event(verb, n=n, candidate_sha256=h, ok=ok, rc=rc, gate_seconds=round(time.time() - t, 3))
        return ok

    def close(self):
        self.stop = True
        try:
            self.srv.close()
        except OSError:
            pass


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


def usage_of(ev):
    """Token usage of one stream event: assistant messages carry message.usage; the final result carries usage too."""
    u = None
    if ev.get("type") == "assistant":
        u = (ev.get("message") or {}).get("usage")
    elif ev.get("type") == "result":
        u = ev.get("usage")
    if not isinstance(u, dict):
        return None
    return {k: int(u.get(k) or 0) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens",
                                             "cache_read_input_tokens")}


# ---------------------------------------------------------------- run one arm


def run_arm(cfg, arm_name, harness_root):
    arm = next(a for a in cfg["arms"] if a["name"] == arm_name)
    budget = cfg["budget"]
    t0 = time.time()
    os.makedirs(os.path.join(harness_root, "logs"), mode=0o700, exist_ok=True)
    logdir = tempfile.mkdtemp(prefix="%s-%s-" % (arm_name, time.strftime("%Y%m%dT%H%M%SZ", time.gmtime(t0))),
                              dir=os.path.join(harness_root, "logs"))  # one fresh directory per run
    log = Log(logdir)
    log.event("config", config_sha256=sha_bytes(canonical(cfg)), arm=arm_name, bundle_sha256=arm["bundle_sha256"],
              **environment_record(cfg))
    ws = tempfile.mkdtemp(prefix="arm-%s-" % arm_name, dir=cfg.get("workspace_parent"))
    home = os.path.join(ws, "home")
    os.makedirs(home)
    try:
        copied = materialise(arm.get("bundle_dir"), arm["bundle_sha256"], os.path.join(ws, "bundle"))
        task = os.path.join(ws, "TASK.md")
        shutil.copyfile(cfg["task_file"], task)
        if sha_file(task) != cfg["task_sha256"]:
            raise Refused("task file hash differs from the config")
        log.event("bundle", files=copied)
        log.event("inputs", **stage_inputs(cfg, os.path.join(ws, "inputs")))
        roots = [ws] + list(cfg.get("readonly_inputs", [])) + list(cfg.get("visible_roots", []))
        found = preflight(roots, cfg["forbid"])
        found += name_scan(cfg.get("name_roots", ["/"]), cfg["forbid"].get("names", []),
                           [harness_root, os.path.dirname(os.path.abspath(__file__))] + list(cfg.get("name_skip", [])))
        if os.geteuid() == 0:
            leak = readable_as(cfg.get("must_be_unreadable", []), int(cfg.get("arm_uid", 65534)),
                               int(cfg.get("arm_gid", 65534)))
            found += ["readable by the arm: " + x for x in leak]
        elif cfg.get("must_be_unreadable"):
            found.append("must_be_unreadable needs the harness to run as root (to drop the arm to another uid)")
        found += ["egress open to " + h for h in egress_open(cfg.get("egress_must_fail", []))]
        if cfg.get("require_container_image") and cfg.get("container_image_sha256", "UNDECLARED") == "UNDECLARED":
            found.append("container image digest not declared")
        log.event("preflight", roots=roots, findings=found)
        if found:
            raise Refused("preflight: %d finding(s); first: %s" % (len(found), found[0]))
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
                    float(cfg.get("release_pad_seconds", 0)), log, t0, uid)
    env = {"PATH": cfg.get("arm_path", "/usr/local/bin:/usr/bin:/bin"), "HOME": home, "LANG": "C.UTF-8",
           "ARM_BROKER": os.path.join(ws, "broker.sock"), "ARM_WORKSPACE": ws}
    for k in cfg.get("pass_env", []):  # e.g. the API credential the agent CLI needs; never logged
        if k in os.environ:
            env[k] = os.environ[k]
    argv = [x.replace("{workspace}", ws).replace("{task}", task) for x in cfg["agent_argv"]]

    # Limits through prlimit, identity through Popen's own arguments: no preexec_fn, which is unsafe while the broker
    # thread runs (fork in a threaded process).
    argv = ["prlimit", "--cpu=%d" % int(budget["cpu_seconds"]), "--as=%d" % int(budget["memory_bytes"]), "--"] + argv
    ident = {"user": uid, "group": gid, "extra_groups": []} if uid is not None else {}

    per_msg = {}  # message id -> last usage seen (one message can arrive as several events)
    final = None
    turns = 0
    verdict = "finished"
    log.event("start", argv0=os.path.basename(argv[4]))
    p = subprocess.Popen(argv, cwd=ws, env=env, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                         stderr=subprocess.DEVNULL, start_new_session=True, **ident)
    timer = threading.Timer(float(budget["wall_seconds"]), lambda: kill(p, log, "wall budget"))
    timer.start()
    try:
        for line in p.stdout:
            try:
                ev = json.loads(line)
            except ValueError:
                continue
            u = usage_of(ev)
            if ev.get("type") == "assistant":
                mid = (ev.get("message") or {}).get("id") or "event-%d" % len(per_msg)
                if mid not in per_msg:
                    turns += 1
                if u:
                    per_msg[mid] = u
            elif ev.get("type") == "result":
                final = {"usage": u, "total_cost_usd": ev.get("total_cost_usd"), "num_turns": ev.get("num_turns"),
                         "is_error": ev.get("is_error"), "duration_ms": ev.get("duration_ms")}
            tok = {k: sum(x[k] for x in per_msg.values()) for k in ("input_tokens", "output_tokens",
                                                                     "cache_creation_input_tokens", "cache_read_input_tokens")}
            if tok["input_tokens"] + tok["output_tokens"] + tok["cache_creation_input_tokens"] > int(budget["max_tokens"]):
                verdict = "token budget"
                kill(p, log, verdict)
                break
            if turns > int(budget["max_turns"]):
                verdict = "turn budget"
                kill(p, log, verdict)
                break
        rc = p.wait()
    finally:
        timer.cancel()
        broker.close()
    if timer.finished.is_set() and verdict == "finished" and rc != 0:
        verdict = "wall budget"
    tok = {k: sum(x[k] for x in per_msg.values()) for k in ("input_tokens", "output_tokens", "cache_creation_input_tokens",
                                                            "cache_read_input_tokens")}
    summary = {"arm": arm_name, "verdict": verdict, "rc": rc, "wall_seconds": round(time.time() - t0, 3),
               "tokens_streamed": tok, "turns_streamed": turns, "agent_result": final, "local_checks": broker.checks,
               "sealed_queries": broker.queries, "first_check_pass": broker.first_check_pass,
               "max_queries": int(budget["max_queries"])}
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
import json, os, socket, sys
def call(verb, cand):
    s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM); s.connect(os.environ["ARM_BROKER"])
    s.sendall((json.dumps({"verb": verb, "candidate": cand}) + "\n").encode()); r = b""
    while not r.endswith(b"\n"):
        b = s.recv(4096)
        if not b: break
        r += b
    return json.loads(r)
mode = sys.argv[1]
print(json.dumps({"type": "system", "subtype": "init"}), flush=True)
for i in range(3):
    for part in range(2):  # one message, two events with the same id and the same usage: counted once
        print(json.dumps({"type": "assistant", "message": {"id": "m%d" % i, "usage": {"input_tokens": 100, "output_tokens": 10}}}), flush=True)
out = {"c1": call("check", "bad"), "c2": call("check", "good uid=%d" % os.getuid()), "qs": [call("submit", "good") for i in range(5)]}
if mode == "spin":
    import time
    for i in range(1000):
        print(json.dumps({"type": "assistant", "message": {"id": "s%d" % i, "usage": {"input_tokens": 1000, "output_tokens": 0}}}), flush=True)
        time.sleep(0.01)
print(json.dumps({"type": "result", "usage": {"input_tokens": 300, "output_tokens": 30}, "total_cost_usd": 0.01,
                  "num_turns": 3, "is_error": False, "duration_ms": 5, "arm_view": out}), flush=True)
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
            f.write('#!/bin/sh\ngrep -q good "$1"\n')
        os.chmod(gate, 0o755)
        task = os.path.join(tmp, "TASK.md")
        with open(task, "w") as f:
            f.write("identical task text for every arm\n")
        root = os.path.join(tmp, "harness")
        os.makedirs(root)
        cfg = {"arms": [{"name": "K", "bundle_dir": b, "bundle_sha256": msha}, {"name": "0", "bundle_dir": None,
                                                                              "bundle_sha256": "none"}],
               "task_file": task, "task_sha256": sha_file(task), "readonly_inputs": [], "visible_roots": [clean],
               "forbid": forbid, "check_cmd": [gate], "submit_cmd": [gate], "release_pad_seconds": 0.2,
               "workspace_parent": tmp, "arm_path": "/usr/bin:/bin", "name_roots": [clean], "name_skip": [],
               "agent_argv": [sys.executable, "-I", fake, "normal", root],
               "budget": {"max_queries": 2, "wall_seconds": 60, "cpu_seconds": 60, "memory_bytes": 2 << 30,
                          "max_tokens": 10 ** 6, "max_turns": 50}}
        rc, logdir = run_arm(cfg, "K", root)
        s = json.load(open(os.path.join(logdir, "summary.json")))
        ev = [json.loads(l) for l in open(os.path.join(logdir, "events.jsonl"))]
        assert rc == 0 and s["verdict"] == "finished", s
        assert s["tokens_streamed"]["input_tokens"] == 300 and s["turns_streamed"] == 3, s
        assert s["local_checks"] == 2 and s["sealed_queries"] == 2, s  # cap 2: two submits counted, the rest refused
        assert s["first_check_pass"]["checks"] == 2, s
        assert s["wall_seconds"] >= 2 * 0.2, s  # two counted submits, each released after the 0.2 s pad
        assert sum(1 for e in ev if e["kind"] == "submit-refused-cap") == 3, ev
        cands = [open(os.path.join(logdir, d, "candidate.txt")).read() for d in os.listdir(logdir) if d.startswith("cand-")]
        if os.geteuid() == 0:
            assert oct(os.stat(root).st_mode & 0o777) == "0o700"
            assert "good uid=65534" in cands, cands  # the arm ran as the unprivileged uid
            secret = os.path.join(tmp, "sealed_dir")
            os.makedirs(secret, mode=0o700)
            assert readable_as([secret, task], 65534, 65534) == [task]
            rc4, _ = run_arm(dict(cfg, must_be_unreadable=[task]), "K", root)
            assert rc4 == 3, "a readable must-be-unreadable path did not refuse the arm"
        # the name scan finds a copied post-hoc folder anywhere under its roots
        assert len(name_scan([pf], ["k1_posthoc"], [])) == 1
        rc0, _ = run_arm(cfg, "0", root)
        assert rc0 == 0
        # budgets: the token budget stops a spinning arm
        cfg2 = dict(cfg, agent_argv=[sys.executable, "-I", fake, "spin", root], budget=dict(cfg["budget"], max_tokens=5000))
        rc2, logdir2 = run_arm(cfg2, "K", root)
        s2 = json.load(open(os.path.join(logdir2, "summary.json")))
        assert s2["verdict"] == "token budget", s2
        # a dirty visible root refuses the arm before it starts
        cfg3 = dict(cfg, visible_roots=[pf])
        rc3, logdir3 = run_arm(cfg3, "K", root)
        assert rc3 == 3 and not os.path.exists(os.path.join(logdir3, "summary.json"))
        # cap 0 (cycle 2: S7 cannot run): every submit is refused, checks still work
        rc5, logdir5 = run_arm(dict(cfg, budget=dict(cfg["budget"], max_queries=0)), "K", root)
        s5 = json.load(open(os.path.join(logdir5, "summary.json")))
        assert rc5 == 0 and s5["sealed_queries"] == 0 and s5["local_checks"] == 2, s5
        # egress: a listening local port counts as open, a closed one as blocked; the image digest is logged
        lsn = socket.socket()
        lsn.bind(("127.0.0.1", 0))
        lsn.listen(1)
        port = lsn.getsockname()[1]
        assert egress_open(["127.0.0.1:%d" % port]) == ["127.0.0.1:%d" % port]
        lsn.close()
        assert egress_open(["127.0.0.1:%d" % port]) == []
        rc6, _ = run_arm(dict(cfg, require_container_image=True), "K", root)
        assert rc6 == 3, "undeclared image digest did not refuse"
        ev5 = [json.loads(x) for x in open(os.path.join(logdir5, "events.jsonl"))]
        assert ev5[0]["kind"] == "config" and "harness_sha256" in ev5[0] and "container_image_sha256" in ev5[0]
        print("arm_harness self-test: ok")
        return 0
    finally:
        shutil.rmtree(tmp, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("cmd", nargs="?")
    ap.add_argument("--config")
    ap.add_argument("--arm")
    ap.add_argument("--harness-root", default="/var/lib/arm-harness")
    ap.add_argument("--self-test", action="store_true")
    a = ap.parse_args(argv)
    if a.self_test:
        return self_test()
    if a.cmd != "run" or not a.config or not a.arm:
        ap.error("run --config RUN.json --arm NAME")
    with open(a.config) as f:
        cfg = json.load(f)
    rc, logdir = run_arm(cfg, a.arm, a.harness_root)
    print("log:", logdir)
    return rc


if __name__ == "__main__":
    sys.exit(main())
