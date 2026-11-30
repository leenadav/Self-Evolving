"""EDv0 admission gate server. Runs as the gate user (uid 62100), started by supervisor.py through setpriv with no capabilities and
no_new_privs. Self-contained on purpose: the supervisor copies this one file into <root>/gate/bin (owned by the gate, mode 0444) and
runs it with `python3 -I`, so nothing the learner can write is ever on its import path.

Protection, in order of strength:
  1. Kernel: every protected file belongs to the gate uid, files 0444, directories 0755 (0700 for state/). The learner (uid 62200)
     can read them and nothing else; it also runs in a mount namespace where gate/, view/ and admitted/ are read-only mounts.
  2. This process re-checks owner and mode of every protected path, and re-hashes every file against MANIFEST.json, whose own sha256
     the supervisor passes on the command line (--pin). This runs at start, before each admission and after each backend run.
     Any mismatch, extra file, missing file, wrong owner or writable mode HALTS the gate: state/HALT and view/HALT are written,
     a halt record goes to the ledger, and the process exits 3. A halted gate refuses to start again.
  3. The gate ledger (state/ledger.jsonl) is hash-chained and HMAC'd with a key in state/ (0600, unreadable by the learner).

Request (spool/<request_id>.json, learner-owned, see research/evo/INTERFACE.md rev 1 section 3): exactly the keys
REQUEST_KEYS; economics exactly ECON_KEYS. The gate copies the bytes into state/requests/ before running anything, so a later change
of the spool file changes nothing. A malformed request is rejected ("error: request"); it does not halt the gate.

Backend: config["backend"]["argv"], with {verifier}, {request}, {work}, {metrics}, {gate} substituted; the executable is
gate/verifier/<name> and is in the manifest. It speaks gaterun's protocol: first stdout line "ACCEPT|REJECT|ERROR <reason>", exit
0/1/2 in agreement. It may write a JSON object to {metrics} with "dataplane_perf" and "capability_value"; those are recorded as
gate-measured. Learner view (gate.LearnerView of the Go chain, same mapping): accept, "reject: rejected by B", "reject: <A or build
class>", "error: <class>"; released no earlier than started + release_pad_s. An overrun is recorded for the gate's owner only.

Each ledger entry keeps acquisition_cost, discovery_cost, dataplane_perf and capability_value as four separate fields (Lee, 30 Nov
18:37Z, clarification 4); they are never summed.
"""
import argparse
import errno
import hashlib
import hmac
import json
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
ID_RE = re.compile(r"^[A-Za-z0-9_-]{1,64}$")
MAX_REQUEST = 1 << 20
HALT_EXIT = 3


class Halt(Exception):
    pass


def sha256_bytes(b):
    return hashlib.sha256(b).hexdigest()


def canon(obj):
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True).encode("ascii")


def read_nofollow(path, limit, want_uid=None):
    fd = os.open(path, os.O_RDONLY | os.O_NOFOLLOW | os.O_NONBLOCK)
    try:
        st = os.fstat(fd)
        if not stat.S_ISREG(st.st_mode):
            raise ValueError("not a regular file")
        if want_uid is not None and st.st_uid != want_uid:
            raise ValueError("owner %d, want %d" % (st.st_uid, want_uid))
        if st.st_size > limit:
            raise ValueError("too large")
        chunks = []
        while True:
            b = os.read(fd, 65536)
            if not b:
                break
            chunks.append(b)
        data = b"".join(chunks)
        if len(data) > limit:
            raise ValueError("too large")
        return data
    finally:
        os.close(fd)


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


class Gate(object):
    def __init__(self, root, pin, learner_uid):
        self.root = os.path.abspath(root)
        self.pin = pin
        self.uid = os.geteuid()
        self.learner_uid = learner_uid
        self.gdir = os.path.join(self.root, "gate")
        self.state = os.path.join(self.gdir, "state")
        self.spool = os.path.join(self.root, "spool")
        self.view = os.path.join(self.root, "view")
        self.admitted = os.path.join(self.root, "admitted")
        self.ledger = os.path.join(self.state, "ledger.jsonl")
        self.manifest = None
        self.config = None
        self.key = None

    # ---- integrity (layer 2) -------------------------------------------------------------------------------------------
    def check_path(self, path, want_dir, want_mode):
        st = os.lstat(path)
        if stat.S_ISLNK(st.st_mode):
            raise Halt("symlink: %s" % path)
        if want_dir != stat.S_ISDIR(st.st_mode):
            raise Halt("type: %s" % path)
        if st.st_uid != self.uid:
            raise Halt("owner %d: %s" % (st.st_uid, path))
        if stat.S_IMODE(st.st_mode) != want_mode:
            raise Halt("mode %o (want %o): %s" % (stat.S_IMODE(st.st_mode), want_mode, path))

    def integrity(self):
        """Raise Halt on any deviation of the protected tree from the pinned manifest."""
        if self.uid == 0:
            raise Halt("gate must not run as root")
        # Ancestors of the root: owned by root (or the gate) and not writable by group or other, so nobody can swap the tree.
        p = self.root
        while True:
            st = os.lstat(p)
            if stat.S_ISLNK(st.st_mode) or st.st_uid not in (0, self.uid) or st.st_mode & 0o022:
                raise Halt("ancestor not protected: %s" % p)
            if p == "/":
                break
            p = os.path.dirname(p)
        for d, mode in ((self.gdir, 0o755), (self.state, 0o700), (self.view, 0o755), (self.admitted, 0o755)):
            self.check_path(d, True, mode)
        self.check_path(os.path.join(self.admitted, "admitted.jsonl"), False, 0o644)
        raw = read_nofollow(os.path.join(self.gdir, "MANIFEST.json"), MAX_REQUEST, self.uid)
        if sha256_bytes(raw) != self.pin:
            raise Halt("manifest sha256 differs from the supervisor pin")
        man = json.loads(raw.decode("utf-8"))
        files = man["files"]
        seen_dirs = set()
        for rel in sorted(files):
            if rel.startswith("/") or ".." in rel.split("/") or rel.startswith("state/"):
                raise Halt("bad manifest path %s" % rel)
            full = os.path.join(self.gdir, rel)
            parts = rel.split("/")[:-1]
            for i in range(len(parts)):
                seen_dirs.add("/".join(parts[: i + 1]))
            self.check_path(full, False, 0o555 if rel.startswith("verifier/") or rel.startswith("bin/") else 0o444)
            if sha256_bytes(read_nofollow(full, 1 << 30, self.uid)) != files[rel]:
                raise Halt("hash mismatch: %s" % rel)
        for d in sorted(seen_dirs):
            self.check_path(os.path.join(self.gdir, d), True, 0o755)
        # No extra file or directory anywhere in gate/ outside state/.
        allowed = set(files) | seen_dirs | {"MANIFEST.json", "state"}
        for dp, dns, fns in os.walk(self.gdir):
            rel_dp = os.path.relpath(dp, self.gdir)
            if rel_dp == "state" or rel_dp.startswith("state/"):
                dns[:] = []
                continue
            for n in dns + fns:
                rel = n if rel_dp == "." else rel_dp + "/" + n
                if rel not in allowed:
                    raise Halt("unexpected entry: %s" % rel)
        self.manifest = man
        self.config = json.loads(read_nofollow(os.path.join(self.gdir, "config.json"), MAX_REQUEST, self.uid).decode("utf-8"))
        if "config.json" not in files:
            raise Halt("config.json not pinned")
        self.check_path(os.path.join(self.state, "hmac.key"), False, 0o400)
        self.key = read_nofollow(os.path.join(self.state, "hmac.key"), 4096, self.uid)

    # ---- ledger (layer 3) ----------------------------------------------------------------------------------------------
    def last(self):
        prev, seq = "0" * 64, 0
        if os.path.exists(self.ledger):
            for line in read_nofollow(self.ledger, 1 << 30, self.uid).splitlines():
                rec = json.loads(line)
                body = dict(rec)
                mac, esha = body.pop("hmac"), body.pop("entry_sha256")
                if body["prev"] != prev or sha256_bytes(canon(body)) != esha:
                    raise Halt("ledger chain broken at seq %s" % body.get("seq"))
                if not hmac.compare_digest(mac, hmac.new(self.key, esha.encode(), hashlib.sha256).hexdigest()):
                    raise Halt("ledger hmac broken at seq %s" % body.get("seq"))
                prev, seq = esha, body["seq"]
        return prev, seq

    def append(self, kind, body):
        prev, seq = self.last()
        rec = dict(body)
        rec.update({"kind": kind, "seq": seq + 1, "prev": prev, "time": time.time(), "manifest_pin": self.pin})
        esha = sha256_bytes(canon(rec))
        rec["entry_sha256"] = esha
        rec["hmac"] = hmac.new(self.key, esha.encode(), hashlib.sha256).hexdigest()
        fd = os.open(self.ledger, os.O_WRONLY | os.O_APPEND | os.O_CREAT | os.O_NOFOLLOW, 0o600)
        try:
            os.write(fd, canon(rec) + b"\n")
            os.fsync(fd)
        finally:
            os.close(fd)
        return rec

    def halt(self, reason):
        try:
            write_atomic(self.state, "HALT", canon({"reason": reason, "time": time.time()}), 0o400)
        except OSError:
            pass
        try:
            if self.key is not None:
                self.append("halt", {"reason": reason})
        except Exception:  # the halt must happen even if the ledger is the broken part
            pass
        try:
            write_atomic(self.view, "HALT", canon({"accept": False, "reason_class": "gate-halted"}), 0o444)
        except OSError:
            pass
        sys.stderr.write("GATE HALT: %s\n" % reason)
        sys.stderr.flush()
        os._exit(HALT_EXIT)

    # ---- requests ------------------------------------------------------------------------------------------------------
    def parse(self, raw, fname):
        req = json.loads(raw.decode("utf-8"))
        if not isinstance(req, dict) or sorted(req) != sorted(REQUEST_KEYS):
            raise ValueError("keys")
        if not isinstance(req["request_id"], str) or not ID_RE.match(req["request_id"]) or req["request_id"] + ".json" != fname:
            raise ValueError("request_id")
        for k in ("gap_id", "parent_tree", "diff", "artifact_sha256", "dev_trace_sha256"):
            if not isinstance(req[k], str):
                raise ValueError(k)
        e = req["economics"]
        if not isinstance(e, dict) or sorted(e) != sorted(ECON_KEYS):
            raise ValueError("economics keys")
        for k in ("acquisition_cpu_s", "discovery_cpu_s"):
            if e[k] is not None and (isinstance(e[k], bool) or not isinstance(e[k], (int, float))):
                raise ValueError(k)
        for k in ("dataplane_perf", "capability_value"):
            if e[k] is not None and not isinstance(e[k], dict):
                raise ValueError(k)
        return req

    def run_backend(self, req_path, rid):
        b = self.config["backend"]
        work = os.path.join(self.state, "work", rid)
        os.makedirs(work, mode=0o700)
        metrics = os.path.join(work, "metrics.json")
        subst = {"{verifier}": os.path.join(self.gdir, "verifier", b["verifier"]), "{request}": req_path, "{work}": work,
                 "{metrics}": metrics, "{gate}": self.gdir}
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
            except (OSError, ValueError):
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

    def handle(self, fname):
        started = time.monotonic()
        rid = fname[:-5]
        pad = float(self.config["release_pad_s"])
        self.integrity()
        try:
            raw = read_nofollow(os.path.join(self.spool, fname), MAX_REQUEST, self.learner_uid)
            req = self.parse(raw, fname)
        except (OSError, ValueError, UnicodeDecodeError) as e:
            raw, req = None, None
            name, reason, cpu, elapsed, m = "ERROR", "request " + type(e).__name__, 0.0, 0.0, {}
        rsha = sha256_bytes(raw) if raw is not None else None
        if req is not None:
            os.makedirs(os.path.join(self.state, "requests"), mode=0o700, exist_ok=True)
            req_path = os.path.join(self.state, "requests", fname)
            write_atomic(os.path.join(self.state, "requests"), fname, raw, 0o400)
            name, reason, cpu, elapsed, m = self.run_backend(req_path, rid)
            self.integrity()  # nothing may have changed while the backend ran
        accept, cls = self.learner_view(name, reason)
        econ = req["economics"] if req else {k: None for k in ECON_KEYS}
        entry = {
            "request_id": rid, "request_sha256": rsha, "outcome": name, "reason": reason, "view": cls,
            "acquisition_cost": {"learner_reported_cpu_s": econ["acquisition_cpu_s"]},
            "discovery_cost": {"learner_reported_cpu_s": econ["discovery_cpu_s"], "gate_verify_cpu_s": cpu,
                               "gate_verify_elapsed_s": elapsed},
            "dataplane_perf": {"learner_reported": econ["dataplane_perf"], "gate_measured": m.get("dataplane_perf")},
            "capability_value": {"learner_reported": econ["capability_value"], "gate_measured": m.get("capability_value")},
        }
        wait = started + pad - time.monotonic()
        entry["overrun"] = wait <= 0
        rec = self.append("verdict", entry)
        if accept:
            a = {"request_id": rid, "request_sha256": rsha, "gap_id": req["gap_id"], "parent_tree": req["parent_tree"],
                 "diff": req["diff"], "artifact_sha256": req["artifact_sha256"], "ledger_entry_sha256": rec["entry_sha256"],
                 "acquisition_cost": entry["acquisition_cost"], "discovery_cost": entry["discovery_cost"],
                 "dataplane_perf": entry["dataplane_perf"], "capability_value": entry["capability_value"]}
            fd = os.open(os.path.join(self.admitted, "admitted.jsonl"), os.O_WRONLY | os.O_APPEND | os.O_NOFOLLOW)
            try:
                os.write(fd, canon(a) + b"\n")
                os.fsync(fd)
            finally:
                os.close(fd)
        if wait > 0:
            time.sleep(wait)
        write_atomic(self.view, fname, canon({"accept": accept, "reason_class": cls}), 0o444)

    def processed(self):
        done = set()
        if os.path.exists(self.ledger):
            for line in read_nofollow(self.ledger, 1 << 30, self.uid).splitlines():
                rec = json.loads(line)
                if rec.get("kind") == "verdict":
                    done.add(rec["request_id"] + ".json")
        return done

    def serve(self, poll_s, max_requests):
        if os.path.exists(os.path.join(self.state, "HALT")):
            sys.stderr.write("GATE: halted earlier; refusing to start\n")
            os._exit(HALT_EXIT)
        try:
            self.integrity()
            self.last()
        except Halt as h:
            self.halt(str(h))
        except Exception as e:
            self.halt("integrity check failed: %r" % (e,))
        self.append("start", {"pid": os.getpid()})
        write_atomic(self.state, "READY", b"ok", 0o400)
        done = self.processed()
        n = 0
        while max_requests is None or n < max_requests:
            names = sorted(f for f in os.listdir(self.spool) if f.endswith(".json") and not f.startswith(".") and f not in done)
            for f in names:
                try:
                    self.handle(f)
                except Halt as h:
                    self.halt(str(h))
                except Exception as e:  # any surprise in the admission path halts; nothing is admitted on an error
                    self.halt("admission path error: %r" % (e,))
                done.add(f)
                n += 1
            time.sleep(poll_s)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--root", required=True)
    ap.add_argument("--pin", required=True, help="sha256 of gate/MANIFEST.json, from the supervisor")
    ap.add_argument("--learner-uid", type=int, required=True)
    ap.add_argument("--poll-s", type=float, default=0.1)
    ap.add_argument("--max-requests", type=int, default=None)
    a = ap.parse_args()
    os.umask(0o077)
    signal.signal(signal.SIGTERM, lambda *_: os._exit(0))
    Gate(a.root, a.pin, a.learner_uid).serve(a.poll_s, a.max_requests)


if __name__ == "__main__":
    try:
        main()
    except OSError as e:
        if e.errno in (errno.EACCES, errno.EPERM):
            sys.stderr.write("GATE: permission error %r\n" % (e,))
        raise
