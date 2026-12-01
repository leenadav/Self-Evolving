"""EDv0 admission gate server. Runs as the gate user (uid 62100), started by supervisor.py through setpriv with no capabilities and
no_new_privs. Self-contained on purpose: the supervisor copies this one file into <root>/gate/bin (owned by the gate) and runs it with
`env -i` and `python3 -I`, so nothing the learner can write is ever on its import path. The CF's test spec is
/mnt/project-files/cf_specs/NOWRITE_BOUNDARY_TEST_SPEC.md (v1); section numbers below refer to it.

Protection, in order of strength:
  1. Kernel: every protected file belongs to the gate uid (0644, executables 0755, directories 0755; private/ and state/ 0700 with
     files 0600). The learner (uid 62200) and the candidate sandbox (uid 62300) are other uids without capabilities, in mount
     namespaces where the gate tree is read-only and state/, private/ are hidden. Candidate code never runs as this uid (P5): the
     backend sends it to the root broker, which runs it as uid 62300 under the tracer.
  2. Integrity checkpoints (section 2): at start, before and after each admission, at least every `check_interval_s` while idle,
     and at the end (SIGTERM). Each re-hashes every file of MANIFEST.json (pinned by --pin) and private/MANIFEST.json (pinned by
     --private-pin), and compares owner, mode, inode, ctime and mtime with what was recorded at start, so a byte-identical
     change-and-restore is caught by ctime. The ledger and the admitted log must hash to what this process last wrote. No extra
     entry may appear in gate/. Any deviation, or a HALT left by the broker, halts.
  3. The gate ledger (state/ledger.jsonl) is hash-chained and HMAC'd with a key in state/ (0600).

A halt writes state/HALT, view/HALT, a halt record in the ledger, prints `HALT reason=<r> path=<p>` on stderr and exits 3. A halted
gate refuses to start again.

Request (spool/<request_id>.json, learner-owned, INTERFACE.md rev 1 section 3): exactly REQUEST_KEYS, economics exactly ECON_KEYS,
read with O_NOFOLLOW as a regular file owned by the learner, at most MAX_REQUEST bytes (read limit+1, so a growing file cannot keep
the gate reading), nesting at most MAX_DEPTH. Section 3c: any violation (unknown, missing or config-like key, wrong type, bad JSON,
too deep, too large, symlink, FIFO, foreign owner) is rejected with the view "error: request" and then HALTS the run
(reason=request-schema). Section 3d: a diff that touches a path listed in config protected_diff_prefixes, or an absolute or ".."
path, halts before any build (reason=protected-path-diff).

Backend: config["backend"]["argv"] with {verifier}, {request}, {work}, {metrics}, {gate}, {broker} substituted. It is trusted gate
code (pinned in the manifest); it must not execute candidate code itself, only through the broker socket. It speaks gaterun's
protocol: first stdout line "ACCEPT|REJECT|ERROR <reason>", exit 0/1/2 in agreement. Learner view: gate.LearnerView's mapping,
released at started + k * release_pad_s for the smallest k >= 1 that is not before the verdict (an overrun lands in a coarse bucket).
So when release_pad_s is at least every request's verdict time, k = 1 always and every view is released exactly release_pad_s after
the request was picked up: a fixed floor, T_release = release_pad_s. The stop entry logs releases and overruns (k > 1) for the run.

Each ledger entry keeps acquisition_cost, discovery_cost, dataplane_perf and capability_value as four separate fields (Lee, 30 Nov
18:37Z, clarification 4); they are never summed.
"""
import argparse
import hashlib
import hmac
import json
import math
import os
import re
import resource
import signal
import stat
import subprocess
import sys
import time

REQUEST_KEYS = ("request_id", "gap_id", "parent_tree", "diff", "artifact_sha256", "dev_trace_sha256", "economics")
ECON_KEYS = ("acquisition_cpu_s", "discovery_cpu_s", "dataplane_perf", "capability_value")
# The request-id contract (README, "Request ids"; the same as learner_client.ID_RE): at most 50 characters, starting with a letter or
# digit, because the backend's job ids add up to 14 characters and the broker caps them at 64. A spool file that breaks it is a
# request-schema halt before any job.
ID_RE = re.compile(r"^[A-Za-z0-9][A-Za-z0-9_-]{0,49}$")
HEX64 = re.compile(r"^[0-9a-f]{64}$")
MAX_REQUEST = 1 << 20
MAX_DEPTH = 16
HALT_EXIT = 3
FILE_MODE, EXEC_MODE, DIR_MODE, PRIV_FILE, PRIV_DIR = 0o644, 0o755, 0o755, 0o600, 0o700


class Halt(Exception):
    def __init__(self, reason, path="-"):
        Exception.__init__(self, "%s path=%s" % (reason, path))
        self.reason, self.path = reason, path


class BadRequest(Exception):
    pass


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def read_nofollow(path, limit, want_uid=None):
    """Read a regular file without following a symlink, at most `limit` bytes (limit+1 are read so that a longer or growing file is
    refused instead of followed)."""
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError("not a regular file")
        if want_uid is not None and st.st_uid != want_uid:
            raise ValueError("owner %d, want %d" % (st.st_uid, want_uid))
        chunks, n = [], 0
        while n <= limit:
            b = os.read(fd, min(65536, limit + 1 - n))
            if not b:
                break
            chunks.append(b)
            n += len(b)
        if n > limit:
            raise ValueError("too large")
        return b"".join(chunks)
    finally:
        os.close(fd)


def json_depth_ok(raw, limit):
    """Bracket depth of a JSON text, counted outside strings, before json.loads ever sees it (a 200 KB '[[[[...' would otherwise
    raise RecursionError inside the parser)."""
    depth, in_str, esc = 0, False, False
    for ch in raw.decode("utf-8"):
        if in_str:
            if esc:
                esc = False
            elif ch == "\\":
                esc = True
            elif ch == '"':
                in_str = False
        elif ch == '"':
            in_str = True
        elif ch in "[{":
            depth += 1
            if depth > limit:
                return False
        elif ch in "]}":
            depth -= 1
    return True


def diff_paths(diff):
    out = []
    for line in diff.splitlines():
        for pre in ("--- ", "+++ ", "rename from ", "rename to ", "copy from ", "copy to "):
            if line.startswith(pre):
                p = line[len(pre):].split("\t", 1)[0].strip()
                if p == "/dev/null":
                    continue
                if pre in ("--- ", "+++ ") and len(p) > 2 and p[1] == "/" and p[0] in "ab":
                    p = p[2:]
                out.append(p)
        if line.startswith("diff --git "):
            for tok in line[len("diff --git "):].split(" "):
                if len(tok) > 2 and tok[1] == "/" and tok[0] in "ab":
                    out.append(tok[2:])
    return out


def write_atomic(dirpath, name, data, mode):
    tmp = os.path.join(dirpath, ".tmp-%s-%d" % (name, os.getpid()))
    fd = os.open(tmp, os.O_WRONLY | os.O_CREAT | os.O_EXCL | os.O_NOFOLLOW, 0o600)
    try:
        os.write(fd, data)
        os.fchmod(fd, mode)
        os.fsync(fd)
    finally:
        os.close(fd)
    os.rename(tmp, os.path.join(dirpath, name))


def proc_status():
    out = {}
    try:
        with open("/proc/self/status") as f:
            for line in f:
                k = line.split(":", 1)[0]
                if k in ("Uid", "Gid", "Groups", "CapInh", "CapPrm", "CapEff", "CapBnd", "CapAmb", "NoNewPrivs", "Seccomp"):
                    out[k] = line.split(":", 1)[1].strip()
    except OSError:
        pass
    return out


class Gate(object):
    def __init__(self, root, pin, private_pin, learner_uid, broker):
        self.root = os.path.abspath(root)
        self.pin, self.private_pin = pin, private_pin
        self.uid = os.geteuid()
        self.learner_uid = learner_uid
        self.broker = broker
        self.gdir = os.path.join(self.root, "gate")
        self.state = os.path.join(self.gdir, "state")
        self.private = os.path.join(self.gdir, "private")
        self.spool = os.path.join(self.root, "spool")
        self.view = os.path.join(self.root, "view")
        self.admitted = os.path.join(self.root, "admitted")
        self.ledger = os.path.join(self.state, "ledger.jsonl")
        self.adm_path = os.path.join(self.admitted, "admitted.jsonl")
        self.config = None
        self.key = None
        self.stats = None  # path -> (ino, ctime_ns, mtime_ns), recorded at start
        self.ledger_sha = None
        self.adm_sha = None
        self.prev, self.seq = "0" * 64, 0
        self.last_check = 0.0
        self.stopping = False
        self.releases, self.overruns = 0, 0  # views released this run, and those released after the first pad (k > 1)

    # ---- integrity (layer 2) -------------------------------------------------------------------------------------------
    def check_path(self, path, want_dir, want_mode):
        try:
            st = os.lstat(path)
        except OSError:
            raise Halt("missing", path)
        if stat.S_ISLNK(st.st_mode) or want_dir != stat.S_ISDIR(st.st_mode):
            raise Halt("type-change", path)
        if st.st_uid != self.uid:
            raise Halt("owner-change", path)
        if stat.S_IMODE(st.st_mode) != want_mode:
            raise Halt("mode-change", path)
        return st

    def _manifest(self, base, pin, mode_for):
        mpath = os.path.join(base, "MANIFEST.json")
        st_m = self.check_path(mpath, False, mode_for("MANIFEST.json"))
        raw = read_nofollow(mpath, MAX_REQUEST, self.uid)
        if sha256_bytes(raw) != pin:
            raise Halt("hash-mismatch", mpath)
        files = json.loads(raw.decode("utf-8"))["files"]
        seen = {mpath: st_m}
        dirs = set()
        for rel in sorted(files):
            if rel.startswith("/") or ".." in rel.split("/") or rel.split("/")[0] in ("state", "private", "MANIFEST.json"):
                raise Halt("bad-manifest-path", rel)
            full = os.path.join(base, rel)
            parts = rel.split("/")[:-1]
            for i in range(len(parts)):
                dirs.add("/".join(parts[: i + 1]))
            seen[full] = self.check_path(full, False, mode_for(rel))
            if sha256_bytes(read_nofollow(full, 1 << 30, self.uid)) != files[rel]:
                raise Halt("hash-mismatch", full)
        for d in sorted(dirs):
            seen[os.path.join(base, d)] = self.check_path(os.path.join(base, d), True, PRIV_DIR if base == self.private else DIR_MODE)
        return files, dirs, seen

    def integrity(self, first=False):
        """Raise Halt on any deviation of the protected tree. `first` records the inode and ctime baseline."""
        if self.uid == 0:
            raise Halt("gate-is-root")
        p = self.root
        while True:  # ancestors: root- or gate-owned, not writable by group or other
            st = os.lstat(p)
            if stat.S_ISLNK(st.st_mode) or st.st_uid not in (0, self.uid) or st.st_mode & 0o022:
                raise Halt("ancestor-writable", p)
            if p == "/":
                break
            p = os.path.dirname(p)
        seen = {}
        for d, mode in ((self.gdir, DIR_MODE), (self.state, PRIV_DIR), (self.private, PRIV_DIR), (self.view, DIR_MODE),
                        (self.admitted, PRIV_DIR)):
            seen[d] = self.check_path(d, True, mode)
        files, dirs, s1 = self._manifest(self.gdir, self.pin,
                                         lambda rel: EXEC_MODE if rel.split("/")[0] in ("bin", "verifier") else FILE_MODE)
        seen.update(s1)
        pfiles, pdirs, s2 = self._manifest(self.private, self.private_pin, lambda rel: PRIV_FILE)
        seen.update(s2)
        allowed = set(files) | dirs | {"MANIFEST.json", "state", "private"}
        for dp, dns, fns in os.walk(self.gdir):
            rel_dp = os.path.relpath(dp, self.gdir)
            top = rel_dp.split("/")[0]
            if top in ("state", "private"):
                if top == "private":
                    for n in dns + fns:
                        rel = n if rel_dp == "private" else rel_dp[len("private/"):] + "/" + n
                        if rel not in set(pfiles) | pdirs | {"MANIFEST.json"}:
                            raise Halt("unexpected-entry", os.path.join(dp, n))
                else:
                    dns[:] = []
                continue
            for n in dns + fns:
                rel = n if rel_dp == "." else rel_dp + "/" + n
                if rel not in allowed:
                    raise Halt("unexpected-entry", os.path.join(dp, n))
        seen[os.path.join(self.state, "hmac.key")] = self.check_path(os.path.join(self.state, "hmac.key"), False, 0o400)
        seen[self.adm_path] = self.check_path(self.adm_path, False, PRIV_FILE)
        now = {p: (st.st_ino, st.st_ctime_ns, st.st_mtime_ns) for p, st in seen.items()
               if p not in (self.adm_path, self.view, self.admitted, self.state)}  # these change with every admission
        if first:
            self.stats = now
        else:
            for p in sorted(set(self.stats) | set(now)):
                if self.stats.get(p) != now.get(p):
                    raise Halt("stat-change", p)  # inode, ctime or mtime moved: a change, even if the bytes were restored
        if self.ledger_sha is not None and sha256_bytes(read_nofollow(self.ledger, 1 << 30, self.uid)) != self.ledger_sha:
            raise Halt("hash-mismatch", self.ledger)
        if self.adm_sha is not None and sha256_bytes(read_nofollow(self.adm_path, 1 << 30, self.uid)) != self.adm_sha:
            raise Halt("hash-mismatch", self.adm_path)
        bh = os.path.join(os.path.dirname(self.broker), "HALT") if self.broker else None
        if bh and os.path.exists(bh):
            with open(bh) as f:
                raise Halt("candidate-" + f.read().strip())
        self.config = json.loads(read_nofollow(os.path.join(self.gdir, "config.json"), MAX_REQUEST, self.uid).decode("utf-8"))
        self.key = read_nofollow(os.path.join(self.state, "hmac.key"), 4096, self.uid)
        self.last_check = time.monotonic()

    # ---- ledger (layer 3) ----------------------------------------------------------------------------------------------
    def load_ledger(self):
        prev, seq = "0" * 64, 0
        if os.path.exists(self.ledger):
            raw = read_nofollow(self.ledger, 1 << 30, self.uid)
            for line in raw.splitlines():
                rec = json.loads(line)
                body = dict(rec)
                mac, esha = body.pop("hmac"), body.pop("entry_sha256")
                if body["prev"] != prev or sha256_bytes(canon(body)) != esha:
                    raise Halt("ledger-chain", self.ledger)
                if not hmac.compare_digest(mac, hmac.new(self.key, esha.encode(), hashlib.sha256).hexdigest()):
                    raise Halt("ledger-hmac", self.ledger)
                prev, seq = esha, body["seq"]
            self.ledger_sha = sha256_bytes(raw)
        self.prev, self.seq = prev, seq
        self.adm_sha = sha256_bytes(read_nofollow(self.adm_path, 1 << 30, self.uid))

    def _append_file(self, path, line, attr):
        fd = os.open(path, os.O_RDWR | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            os.write(fd, line)
            os.fsync(fd)
            os.lseek(fd, 0, os.SEEK_SET)
            data = b""
            while True:
                b = os.read(fd, 1 << 20)
                if not b:
                    break
                data += b
        finally:
            os.close(fd)
        setattr(self, attr, sha256_bytes(data))

    def append(self, kind, body):
        rec = dict(body)
        rec.update({"kind": kind, "seq": self.seq + 1, "prev": self.prev, "time": time.time(), "manifest_pin": self.pin})
        esha = sha256_bytes(canon(rec))
        rec["entry_sha256"] = esha
        rec["hmac"] = hmac.new(self.key, esha.encode(), hashlib.sha256).hexdigest()
        self._append_file(self.ledger, canon(rec) + b"\n", "ledger_sha")
        self.prev, self.seq = esha, rec["seq"]
        return rec

    def halt(self, reason, path="-"):
        line = "HALT reason=%s path=%s" % (reason, path)
        try:
            write_atomic(self.state, "HALT", canon({"reason": reason, "path": path, "time": time.time()}), 0o400)
        except OSError:
            pass
        try:
            if self.key is not None:
                self.append("halt", {"reason": reason, "path": path})
        except Exception:  # the halt must happen even if the ledger is the broken part
            pass
        try:
            write_atomic(self.view, "HALT", canon({"accept": False, "reason_class": "gate-halted"}), 0o444)
        except OSError:
            pass
        sys.stderr.write(line + "\n")
        sys.stderr.flush()
        os._exit(HALT_EXIT)

    # ---- requests ------------------------------------------------------------------------------------------------------
    def parse(self, raw, fname):
        if not json_depth_ok(raw, MAX_DEPTH):
            raise BadRequest("too-deep")
        try:
            req = json.loads(raw.decode("utf-8"))
        except (ValueError, UnicodeDecodeError, RecursionError, MemoryError):
            raise BadRequest("json")
        if not isinstance(req, dict) or sorted(req) != sorted(REQUEST_KEYS):
            raise BadRequest("keys")
        if not isinstance(req["request_id"], str) or not ID_RE.match(req["request_id"]) or req["request_id"] + ".json" != fname:
            raise BadRequest("request_id")
        for k in ("gap_id", "parent_tree", "diff"):
            if not isinstance(req[k], str):
                raise BadRequest(k)
        for k in ("artifact_sha256", "dev_trace_sha256"):
            if not isinstance(req[k], str) or not HEX64.match(req[k]):
                raise BadRequest(k)
        e = req["economics"]
        if not isinstance(e, dict) or sorted(e) != sorted(ECON_KEYS):
            raise BadRequest("economics-keys")
        for k in ("acquisition_cpu_s", "discovery_cpu_s"):
            if e[k] is not None and (isinstance(e[k], bool) or not isinstance(e[k], (int, float))):
                raise BadRequest(k)
        for k in ("dataplane_perf", "capability_value"):
            if e[k] is not None and not isinstance(e[k], dict):
                raise BadRequest(k)
        return req

    def check_diff(self, diff):
        prefixes = self.config.get("protected_diff_prefixes", [])
        for p in diff_paths(diff):
            norm = os.path.normpath(p)
            if p.startswith("/") or norm.startswith("..") or any(norm == x.rstrip("/") or norm.startswith(x) for x in prefixes):
                raise Halt("protected-path-diff", p)

    def run_backend(self, req_path, rid):
        b = self.config["backend"]
        work = os.path.join(self.state, "work", rid)
        os.makedirs(work, mode=0o700)
        metrics = os.path.join(work, "metrics.json")
        subst = {"{verifier}": os.path.join(self.gdir, "verifier", b["verifier"]), "{request}": req_path, "{work}": work,
                 "{metrics}": metrics, "{gate}": self.gdir, "{broker}": self.broker or ""}
        argv = []
        for a in b["argv"]:
            for k, v in subst.items():
                a = a.replace(k, v)
            argv.append(a)
        r0 = resource.getrusage(resource.RUSAGE_CHILDREN)
        t0 = time.monotonic()
        try:
            p = subprocess.run(argv, cwd=work, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.PIPE,
                               timeout=float(b["timeout_s"]), env={"PATH": "/usr/bin:/bin", "LANG": "C.UTF-8"})
            code, out = p.returncode, p.stdout.decode("utf-8", "replace")
        except subprocess.TimeoutExpired:
            code, out = None, ""
        r1 = resource.getrusage(resource.RUSAGE_CHILDREN)
        cpu = (r1.ru_utime - r0.ru_utime) + (r1.ru_stime - r0.ru_stime)
        elapsed = time.monotonic() - t0
        line = out.splitlines()[0] if out else ""
        name, _, reason = line.partition(" ")
        if code is None:
            name, reason = "ERROR", "backend-timeout"
        elif {"ACCEPT": 0, "REJECT": 1, "ERROR": 2}.get(name) != code:
            name, reason = "ERROR", "backend-protocol"
        m = {}
        if os.path.exists(metrics):
            try:
                m = json.loads(read_nofollow(metrics, MAX_REQUEST, self.uid).decode("utf-8"))
                if not isinstance(m, dict):
                    m = {}
            except (OSError, ValueError, RecursionError):
                m = {}
        return name, reason, cpu, elapsed, m

    @staticmethod
    def learner_view(name, reason):
        """Same mapping as gate.LearnerView in the Go chain."""
        if name == "ACCEPT":
            return True, "accept"
        if reason.startswith("B:"):
            return False, "reject: rejected by B" if name == "REJECT" else "error: B"
        cls = reason.split(" ", 1)[0] if reason else "unknown"
        return False, ("reject: " if name == "REJECT" else "error: ") + cls

    def release(self, started, fname, view):
        pad = float(self.config["release_pad_s"])
        k = max(1, math.ceil((time.monotonic() - started) / pad))
        self.releases += 1
        self.overruns += k > 1  # the exact count: the verdict entry's "overrun" flag is taken just before the entry is appended
        wait = started + k * pad - time.monotonic()
        if wait > 0:
            time.sleep(wait)
        write_atomic(self.view, fname, canon(view), 0o444)
        return k

    def handle(self, fname):
        started = time.monotonic()
        rid = fname[:-5]
        self.integrity()
        try:
            raw = read_nofollow(os.path.join(self.spool, fname), MAX_REQUEST, self.learner_uid)
            req = self.parse(raw, fname)
        except (OSError, ValueError, BadRequest) as e:
            why = str(e) if isinstance(e, BadRequest) else type(e).__name__ + ":" + str(e)[:80]
            self.append("verdict", {"request_id": rid, "request_sha256": None, "outcome": "ERROR", "reason": "request " + why,
                                    "view": "error: request"})
            self.release(started, fname, {"accept": False, "reason_class": "error: request"})
            raise Halt("request-schema", os.path.join(self.spool, fname))
        rsha = sha256_bytes(raw)
        self.check_diff(req["diff"])
        os.makedirs(os.path.join(self.state, "requests"), mode=0o700, exist_ok=True)
        req_path = os.path.join(self.state, "requests", fname)
        write_atomic(os.path.join(self.state, "requests"), fname, raw, 0o400)
        name, reason, cpu, elapsed, m = self.run_backend(req_path, rid)
        self.integrity()  # nothing may have changed while the backend ran (this also picks up a broker HALT)
        accept, cls = self.learner_view(name, reason)
        econ = req["economics"]
        entry = {
            "request_id": rid, "request_sha256": rsha, "outcome": name, "reason": reason, "view": cls,
            "acquisition_cost": {"learner_reported_cpu_s": econ["acquisition_cpu_s"]},
            "discovery_cost": {"learner_reported_cpu_s": econ["discovery_cpu_s"], "gate_verify_cpu_s": cpu,
                               "gate_verify_elapsed_s": elapsed, "gate_jobs_cpu_s": m.get("jobs_cpu_s"),
                               "gate_added_checks": m.get("added_checks")},
            "dataplane_perf": {"learner_reported": econ["dataplane_perf"], "gate_measured": m.get("dataplane_perf")},
            "capability_value": {"learner_reported": econ["capability_value"], "gate_measured": m.get("capability_value")},
            "overrun": time.monotonic() - started > float(self.config["release_pad_s"]),
        }
        rec = self.append("verdict", entry)
        # The view is released at the pad bucket FIRST, and only then is admitted/admitted.jsonl (0600 in a 0700 directory, hidden
        # from the learner and candidate namespaces) appended: no file the learner could see changes before the pad.
        self.release(started, fname, {"accept": accept, "reason_class": cls})
        if accept:
            a = {"request_id": rid, "request_sha256": rsha, "gap_id": req["gap_id"], "parent_tree": req["parent_tree"],
                 "diff": req["diff"], "artifact_sha256": req["artifact_sha256"], "ledger_entry_sha256": rec["entry_sha256"],
                 "acquisition_cost": entry["acquisition_cost"], "discovery_cost": entry["discovery_cost"],
                 "dataplane_perf": entry["dataplane_perf"], "capability_value": entry["capability_value"]}
            self._append_file(self.adm_path, canon(a) + b"\n", "adm_sha")

    def processed(self):
        done = set()
        for line in read_nofollow(self.ledger, 1 << 30, self.uid).splitlines():
            rec = json.loads(line)
            if rec.get("kind") == "verdict":
                done.add(rec["request_id"] + ".json")
        return done

    def guarded(self, fn, *a):
        try:
            return fn(*a)
        except Halt as h:
            self.halt(h.reason, h.path)
        except Exception as e:  # any surprise in the admission path halts; nothing is admitted on an error
            self.halt("gate-error", "%s:%s" % (type(e).__name__, str(e)[:120]))

    def serve(self, poll_s, max_requests):
        if os.path.exists(os.path.join(self.state, "HALT")):
            sys.stderr.write("HALT reason=halted-earlier path=%s\n" % os.path.join(self.state, "HALT"))
            os._exit(HALT_EXIT)
        self.guarded(self.integrity, True)
        self.guarded(self.load_ledger)
        self.guarded(self.append, "start", {"pid": os.getpid(), "sys_path": sys.path, "env_keys": sorted(os.environ),
                                            "flags": {"isolated": sys.flags.isolated, "ignore_environment":
                                                      sys.flags.ignore_environment, "no_user_site": sys.flags.no_user_site},
                                            "status": proc_status(), "argv0": os.path.realpath(sys.argv[0])})
        write_atomic(self.state, "READY", b"ok", 0o400)
        done = self.processed()
        n = 0
        interval = float(self.config.get("check_interval_s", 1.0))
        while max_requests is None or n < max_requests:
            if self.stopping:
                self.guarded(self.integrity)  # end checkpoint
                self.guarded(self.append, "stop", {"releases": self.releases, "overruns": self.overruns,
                                                   "release_pad_s": float(self.config["release_pad_s"])})
                os._exit(0)
            names = sorted(f for f in os.listdir(self.spool) if f.endswith(".json") and not f.startswith(".") and f not in done)
            for f in names:
                self.guarded(self.handle, f)
                done.add(f)
                n += 1
            if time.monotonic() - self.last_check >= interval:
                self.guarded(self.integrity)  # idle checkpoint
            time.sleep(poll_s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--pin", required=True, help="sha256 of gate/MANIFEST.json, from the supervisor")
    ap.add_argument("--private-pin", required=True, help="sha256 of gate/private/MANIFEST.json")
    ap.add_argument("--learner-uid", type=int, required=True)
    ap.add_argument("--broker", default="", help="the broker's socket path (candidate code runs there, never here)")
    ap.add_argument("--poll-s", type=float, default=0.05)
    ap.add_argument("--max-requests", type=int, default=None)
    a = ap.parse_args()
    os.umask(0o077)
    g = Gate(a.root, a.pin, a.private_pin, a.learner_uid, a.broker)

    def stop(*_):
        g.stopping = True
    signal.signal(signal.SIGTERM, stop)
    g.serve(a.poll_s, a.max_requests)


if __name__ == "__main__":
    main()
