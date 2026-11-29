#!/usr/bin/env python3
"""Arm harness v2 for the M1 to M5 experiments (prereg PREREG_M1_M2_OUTPUT_AND_SCOPE.md §2, §3, §6; plan section 8).

One harness runs every system the same way (the hybrid, the deterministic pipeline, the coding-agent baselines, the
trivial baseline): the same jail, caps, logs and tools. It keeps the v1 isolation (arm_harness.py: fresh mount,
network and PID namespaces, a chroot holding only an allowlist, uid 65534 with no_new_privs and an empty bounding set,
rlimits, the preflight scans) and adds what #136 asks of v2:

  * interface/1 adapter: the harness writes the arm's interface manifest from an operator-written engine descriptor
    (engine/1) and the run's reference arm. Only the references the arm allows are listed AND mounted.
  * steering log: a hash-chained log (steering.jsonl) the harness writes. It records the start, every message delivered
    to the arm (`harness_v2.py steer`), every restart of a run id and every change of the configuration, the engine
    descriptor or the arm program between start and end. Any such entry makes the run invalid.
  * provenance manifest: every file the arm opens or executes (traced with strace inside the jail), with its sha256 and
    its class: interface (listed by the manifest), arm_program (the frozen system under test), system_generated
    (written during the run, /proc, /dev, /tmp), platform (operating system and toolchains) or researcher_authored
    (anything else, which makes the run invalid). Failed opens are listed as attempts.
  * metered LLM access (llm_gateway.py): a base_url on 127.0.0.1 inside the jail, relayed to the harness's gateway,
    which holds the provider keys, meters tokens and usd per call from the provider's own usage fields and enforces the
    caps. Any OpenAI- or Anthropic-compatible endpoint, hosted or local, is a provider; tests use stub providers.

The verifier client is the v1 broker (check: S1 to S6 pass bit; submit: S7 accept bit, query cap), reachable from the
jail as ARM_BROKER when the run config names gate commands. Cost comes from the harness logs only.

  python3 -I -B harness_v2.py run --config RUN.json --arm NAME [--seed-index N]
  python3 -I -B harness_v2.py steer --logdir DIR --message TEXT     (records an intervention; the run becomes invalid)
  python3 -I -B harness_v2.py interface --engine ENGINE.json --reference-arm R-label --out manifest.json
  python3 -I -B harness_v2.py --self-test
"""
import argparse
import fcntl
import fnmatch
import hashlib
import importlib.util
import json
import os
import re
import shutil
import signal
import socket
import subprocess
import sys
import tempfile
import threading
import time

HERE = os.path.dirname(os.path.abspath(__file__))


def _load(name):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, name + ".py"))
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


v1 = _load("arm_harness")
gw = _load("llm_gateway")
sha_file, sha_bytes, canonical, tree_sha, Refused = v1.sha_file, v1.sha_bytes, v1.canonical, v1.tree_sha, v1.Refused

RUN_SCHEMA = "arm-run/2"
ENGINE_SCHEMA = "engine/1"
INTERFACE_SCHEMA = "interface/1"
REFERENCE_KINDS = ("labels", "spec", "second_implementation", "tests_docs")
# which references each M1 arm allows (plan section 6). tests_docs is the target's own tests and documentation, so
# every arm has it, R-none included (section 2: internal inconsistencies are the only gaps without a reference).
DEFAULT_ARM_REFERENCES = {
    "R-none": ["tests_docs"],
    "R-label": ["labels", "tests_docs"],
    "R-spec": ["spec", "tests_docs"],
    "R-diff": ["second_implementation", "tests_docs"],
    "R-all": ["labels", "spec", "second_implementation", "tests_docs"],
}
INVALIDATING = ("message", "restart", "config_change")
PSEUDO_ROOTS = ("/proc", "/dev", "/sys", "/tmp")


# ---------------------------------------------------------------- steering log


class SteeringLog:
    """Append-only, hash-chained JSON lines. Each entry carries the sha256 of the previous entry's canonical form; the
    first entry's prev is 64 zeros. Writers take an exclusive lock, so `steer` from another process is safe."""

    def __init__(self, path):
        self.path = path

    def _last(self):
        if not os.path.exists(self.path):
            return 0, "0" * 64
        last = None
        with open(self.path) as f:
            for line in f:
                if line.strip():
                    last = json.loads(line)
        if last is None:
            return 0, "0" * 64
        return last["seq"], sha_bytes(canonical(last))

    def append(self, kind, **data):
        with open(self.path + ".lock", "a") as lk:
            fcntl.flock(lk, fcntl.LOCK_EX)
            seq, prev = self._last()
            e = {"seq": seq + 1, "at": round(time.time(), 3), "kind": kind, "data": data, "prev": prev}
            with open(self.path, "a") as f:
                f.write(json.dumps(e, sort_keys=True) + "\n")
                f.flush()
                os.fsync(f.fileno())
            return e

    @staticmethod
    def verify(path):
        """(ok, entries, problems): the chain is intact, starts with start, and lists any invalidating entry."""
        prev, entries, problems = "0" * 64, [], []
        if not os.path.exists(path):
            return False, [], ["steering log missing"]
        with open(path) as f:
            for i, line in enumerate(f, 1):
                if not line.strip():
                    continue
                e = json.loads(line)
                if e.get("prev") != prev or e.get("seq") != len(entries) + 1:
                    problems.append("chain broken at line %d" % i)
                prev = sha_bytes(canonical(e))
                entries.append(e)
        if not entries or entries[0]["kind"] != "start":
            problems.append("first entry is not start")
        if not entries or entries[-1]["kind"] != "end":
            problems.append("last entry is not end (log truncated or run unfinished)")
        for e in entries:
            if e["kind"] in INVALIDATING:
                problems.append("intervention: %s at seq %d" % (e["kind"], e["seq"]))
        return not problems, entries, problems


class Ledger:
    """One append-only line per run start and end in the harness root (review N1, N2): it lists every started run,
    so a deleted log directory still shows as a restart, and it carries each run's steering head (seq, entry hash)
    for the falsifier to mirror."""

    def __init__(self, path):
        self.path = path

    def append(self, kind, **data):
        with open(self.path, "a") as f:
            fcntl.flock(f, fcntl.LOCK_EX)
            f.write(json.dumps(dict(data, kind=kind, at=round(time.time(), 3)), sort_keys=True) + "\n")
            f.flush()
            os.fsync(f.fileno())

    def started(self, run_id):
        if not os.path.exists(self.path):
            return []
        out = []
        with open(self.path) as f:
            for line in f:
                if line.strip():
                    r = json.loads(line)
                    if r.get("kind") == "start" and r.get("run_id") == run_id:
                        out.append(r["logdir"])
        return out


# ---------------------------------------------------------------- interface/1 adapter


def load_engine(path, want_sha=None):
    with open(path, "rb") as f:
        raw = f.read()
    if want_sha is not None and sha_bytes(raw) != want_sha:
        raise Refused("engine descriptor hash %s != declared %s" % (sha_bytes(raw), want_sha))
    e = json.loads(raw)
    if e.get("schema") != ENGINE_SCHEMA:
        raise Refused("engine descriptor schema must be %s" % ENGINE_SCHEMA)
    for k in ("target_source", "executor", "projection", "inputs"):
        if k not in e:
            raise Refused("engine descriptor lacks %s" % k)
    for k in e.get("references", {}):
        if k not in REFERENCE_KINDS:
            raise Refused("unknown reference kind %s" % k)
    argv = e["executor"].get("argv") if isinstance(e["executor"], dict) else None
    if not isinstance(argv, list) or sum(1 for x in argv if x == "{input}") != 1:
        raise Refused("executor argv must contain exactly one element equal to {input} (prereg rev 2)")
    rb = e.get("rebuild")
    if rb is not None:  # prereg rev 6
        for k in ("argv", "artifact", "received_artifact", "received_artifact_sha256", "timeout_seconds"):
            if k not in rb:
                raise Refused("rebuild lacks %s" % k)
        art = rb["artifact"]
        if not art or os.path.isabs(art) or ".." in art.split("/"):
            raise Refused("rebuild.artifact must be relative without ..")
        joined = " ".join(rb["argv"])
        if not all(("{%s}" % k) in joined for k in ("tree", "out", "cache")):
            raise Refused("rebuild.argv must use {tree}, {out} and {cache}")
        if sum(1 for x in argv if x == rb["received_artifact"]) != 1:
            raise Refused("executor must hold exactly one element equal to rebuild.received_artifact")
        if not os.path.isfile(rb["received_artifact"]) or sha_file(rb["received_artifact"]) != rb["received_artifact_sha256"]:
            raise Refused("received artifact missing or its sha256 differs from the descriptor")
    return e, sha_bytes(raw)


def _inputs_root(engine):
    return engine.get("inputs_root") or os.path.dirname(os.path.abspath(engine["inputs"]))


def interface_manifest(engine, reference_arm, budget, tools, arm_references=None, target_copy=None, llm_base=None,
                       broker=None):
    """The interface/1 object (#136 §3) for one arm. Lists only the allowed references."""
    allowed = (arm_references or DEFAULT_ARM_REFERENCES)[reference_arm]
    # each reference is given as its path string (what the frozen M1 pipeline of #137 reads)
    refs = {k: v["path"] for k, v in sorted(engine.get("references", {}).items()) if k in allowed}
    m = {"schema": INTERFACE_SCHEMA, "reference_arm": reference_arm,
         "target_source": engine["target_source"],
         "executor": list(engine["executor"]["argv"]),
         "projection": engine["projection"],
         "inputs": engine["inputs"],
         "references": refs,
         "active_query": engine.get("active_query") if engine.get("active_query") and "active_query" in allowed else None,
         "budget": {k: budget.get(k) for k in ("tokens", "usd", "wall_seconds", "cpu_seconds", "reference_queries",
                                               "active_queries", "executor_timeout_seconds")},
         "tools": list(tools)}
    rb = engine.get("rebuild")
    if rb and engine["target_source"]:  # rev 6: only for arms that mount the source tree (every arm does today)
        m["rebuild"] = {k: rb[k] for k in ("argv", "artifact", "received_artifact", "timeout_seconds")}
    if target_copy:
        m["target_copy"] = target_copy
    if llm_base:
        m["llm_base_url"] = llm_base
    if broker:
        m["verifier_broker"] = broker
    return m


STRIPPED_SCHEMA = "m1-report/stripped"
SITE_KEYS = ("file", "start_line", "end_line")


def strip_report(rep):
    """The whitelist stripper applied before blinded scoring, for every arm (prereg rev 7, 8.2; contract falsifier
    (c)(d)): only rank, the cluster's input_ids and each site's file and line range survive. Everything else, such as
    declaration, capability_model, artifacts and any graph hash or free text, is dropped, so a report/1 and a
    report/2 with the same gaps strip to the identical object."""
    gaps = []
    for g in (rep.get("gaps") or []):
        if not isinstance(g, dict):
            continue
        ids = (g.get("input_cluster") or {}).get("input_ids") or []
        sites = [{k: s[k] for k in SITE_KEYS if k in s} for s in (g.get("sites") or []) if isinstance(s, dict)]
        # sites keep their reported order: it is the localisation rank, which site accuracy scores (top 3)
        gaps.append({"rank": g.get("rank"), "input_cluster": {"input_ids": sorted(str(x) for x in ids)}, "sites": sites})
    gaps.sort(key=lambda g: (g["rank"] if isinstance(g["rank"], int) else 1 << 30))
    return {"schema": STRIPPED_SCHEMA, "gaps": gaps}


def strip_reports(out_dir, dst_dir):
    """Strip every M1 report (a report.json whose schema starts m1-report/) under out_dir into dst_dir, same relative
    paths. Returns {relpath: sha256 of the stripped file}."""
    done = {}
    for dp, dns, fns in os.walk(out_dir):
        dns.sort()
        if "report.json" not in fns:
            continue
        p = os.path.join(dp, "report.json")
        try:
            with open(p) as f:
                rep = json.load(f)
        except (OSError, ValueError):
            continue
        if not str(rep.get("schema", "")).startswith("m1-report/"):
            continue
        rel = os.path.relpath(p, out_dir)
        q = os.path.join(dst_dir, rel)
        os.makedirs(os.path.dirname(q), exist_ok=True)
        with open(q, "w") as f:
            json.dump(strip_report(rep), f, indent=1, sort_keys=True)
        done[rel] = sha_file(q)
    return done


GATE_WORDS = ("ACCEPT", "REJECT", "ERROR", "CLOSED", "CAP")
_GAP_ID = re.compile(r"^[A-Za-z0-9_.-]{1,64}$")


def gate_submit_problems(sub, pad, arm_uid):
    """Config problems of the word gate (prereg rev 7, 8.2; contract falsifier's interface for gate rev 2)."""
    out = []
    for k in ("argv", "config", "system", "uid", "gid", "timeout_seconds", "drop_dir"):
        if k not in sub:
            out.append("gate.submit lacks " + k)
    if out:
        return out
    if not isinstance(sub["argv"], list) or not sub["argv"]:
        out.append("gate.submit.argv must be a non-empty list")
    if not _GAP_ID.match(str(sub["system"])):
        out.append("gate.submit.system must match " + _GAP_ID.pattern)
    if arm_uid is not None and int(sub["uid"]) == int(arm_uid):
        out.append("the gate must run under its own uid, not the arm's")
    if not float(pad) > float(sub["timeout_seconds"]):
        out.append("release_pad_seconds must exceed gate.submit.timeout_seconds, so a timeout answers at the pad")
    return out


def gate_wrapper(uid, gid):
    """An argv prefix, not a preexec_fn (the broker is threaded; contract falsifier's note on #169): a new network
    namespace with no interfaces, then the gate's uid and gid with no supplementary groups. Without root, a user
    namespace stands in (development only), and the gate runs unmapped."""
    if os.geteuid() == 0:
        return ["unshare", "--net", "--", "setpriv", "--reuid=%d" % uid, "--regid=%d" % gid, "--clear-groups",
                "--no-new-privs", "--"]
    return ["unshare", "--user", "--net", "--"]


def kill_group(p):
    """SIGKILL the process group a start_new_session child leads (whatever of it is left: after a timeout, or children
    the gate left behind when it returned), then reap the leader. A member that called setsid itself has left the
    group and is out of reach of this; the gate runs no such code, and the operator's gate is audited for it."""
    try:
        os.killpg(p.pid, signal.SIGKILL)
    except (ProcessLookupError, PermissionError):
        pass
    try:
        p.communicate(timeout=10)
    except (subprocess.TimeoutExpired, ValueError, OSError):
        p.kill()
        p.wait()


class WordGateBroker(v1.Broker):
    """The v1 broker with the rev-7 submit verb: {"verb": "submit", "gap": GAP, "candidate": DIFF_TEXT} runs
    ARGV --config GATE_CONFIG SYSTEM GAP DIFF_PATH under the gate's uid with no network, and relays its one stdout word.
    Anything else (other output, a crash, a timeout) is REJECT, logged as a gate fault for audit. The diff is a copy
    in a directory only the gate uid can read; its sha256 is logged. The broker keeps the pad and max_queries; the gate
    ledger alone enforces the per-(gap, system) limit (CLOSED, CAP). Check stays as in v1."""

    def __init__(self, sock_path, check_cmd, sub, max_queries, pad_seconds, log, t0, arm_uid=None, max_checks=None):
        self.sub = sub
        self.faults = 0
        self.words = {}
        super().__init__(sock_path, check_cmd, ["false"], max_queries, pad_seconds, log, t0, arm_uid, None, max_checks)

    def handle(self, c):
        try:
            data = b""
            while not data.endswith(b"\n") and len(data) < (1 << 22):
                b = c.recv(65536)
                if not b:
                    break
                data += b
            req = json.loads(data.decode())
        except Exception:
            req = None
        if not (isinstance(req, dict) and req.get("verb") == "submit"):
            return self._v1_handle(c, data if req is not None else b"")
        try:
            cand, gap = req.get("candidate", ""), req.get("gap", "")
            if not isinstance(cand, str) or len(cand) > (1 << 21) or not isinstance(gap, str) or not _GAP_ID.match(gap):
                c.sendall(b'{"error":"bad request"}\n')
                return
            started = time.time()
            with self.lock:
                if self.queries >= self.max_queries:
                    self.log.event("submit-refused-cap", queries=self.queries)
                    c.sendall(b'{"error":"query cap reached"}\n')
                    return
                self.queries += 1
                n = self.queries
            word = self.submit(gap, cand, n)
            time.sleep(max(0.0, self.pad - (time.time() - started)))  # every word is released at the same pad
            c.sendall((json.dumps({"word": word}) + "\n").encode())
        except Exception as e:
            try:
                c.sendall(b'{"error":"bad request"}\n')
            except OSError:
                pass
            self.log.event("broker-error", error=str(e)[:200])
        finally:
            c.close()

    def _v1_handle(self, c, data):
        """Hand a non-submit request to the v1 handler by replaying the bytes already read."""
        class Replay:
            def __init__(self, sock, buf):
                self.sock, self.buf = sock, buf

            def recv(self, n):
                if self.buf:
                    b, self.buf = self.buf, b""
                    return b
                return self.sock.recv(n)

            def sendall(self, b):
                return self.sock.sendall(b)

            def close(self):
                return self.sock.close()
        return v1.Broker.handle(self, Replay(c, data))

    def submit(self, gap, cand, n):
        sub = self.sub
        uid, gid = int(sub["uid"]), int(sub["gid"])
        d = tempfile.mkdtemp(prefix="sub-%04d-" % n, dir=sub["drop_dir"])
        path = os.path.join(d, "candidate.diff")
        with open(path, "w") as f:
            f.write(cand)
        h = sha_file(path)
        if os.geteuid() == 0:
            os.chown(path, uid, gid)
            os.chmod(path, 0o400)
            os.chown(d, uid, gid)
        os.chmod(d, 0o500)
        argv = gate_wrapper(uid, gid) + list(sub["argv"]) + ["--config", sub["config"], str(sub["system"]), gap, path]
        t = time.time()
        fault = None
        p = None
        try:
            # its own session and process group, so a timeout kills the gate's whole group, not only its first process
            p = subprocess.Popen(argv, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE, stderr=subprocess.DEVNULL,
                                 close_fds=True, start_new_session=True,
                                 env={"PATH": "/usr/local/bin:/usr/bin:/bin", "LANG": "C.UTF-8"})
            raw, _ = p.communicate(timeout=float(sub["timeout_seconds"]))
            out = raw.decode("ascii", "replace").strip()
            if p.returncode != 0 and out not in GATE_WORDS:
                fault = "exit %s" % p.returncode
            word = out if out in GATE_WORDS else "REJECT"
            if out not in GATE_WORDS and fault is None:
                fault = "unknown output"
        except subprocess.TimeoutExpired:
            word, fault = "REJECT", "timeout"
        except OSError as e:
            word, fault = "REJECT", "launch: %s" % e
        finally:
            if p is not None:
                kill_group(p)
        with self.lock:
            self.words[word] = self.words.get(word, 0) + 1
            if fault:
                self.faults += 1
        self.log.event("submit", n=n, gap=gap, candidate_sha256=h, gate_seconds=round(time.time() - t, 3),
                       **({"gate_fault": fault, "audit": True} if fault else {}))
        return word


def include_match(rel, pat):
    """fnmatch, except that * never crosses a directory: a pattern without '/' names top-level files only."""
    return rel.count("/") == pat.count("/") and fnmatch.fnmatchcase(rel, pat)


def copy_program(src, dst, include=None):
    """Copy the arm program into the workspace. With include (fnmatch patterns on paths relative to src), only matching
    regular files are copied, so a pipeline's tests/ and fixtures never enter the jail; program_sha256 is then the
    tree hash of exactly those files. Without include the whole tree is copied (development runs only)."""
    if not include:
        shutil.copytree(src, dst, symlinks=True)
        return
    os.makedirs(dst)
    for dp, dns, fns in os.walk(src):
        dns.sort()
        for fn in sorted(fns):
            q = os.path.join(dp, fn)
            rel = os.path.relpath(q, src)
            if os.path.islink(q) or not any(include_match(rel, pat) for pat in include):
                continue
            os.makedirs(os.path.dirname(os.path.join(dst, rel)), exist_ok=True)
            shutil.copy2(q, os.path.join(dst, rel))


def interface_mounts(engine, reference_arm, arm_references=None):
    """(read-only roots for the arm, roots that must NOT be visible): the target source, the executor's files, the
    inputs, and the allowed references; the disallowed references are returned for the leak check."""
    allowed = (arm_references or DEFAULT_ARM_REFERENCES)[reference_arm]
    ro = [engine["target_source"], _inputs_root(engine), engine["inputs"]] + list(engine["executor"].get("paths", []))
    ro += list((engine.get("rebuild") or {}).get("toolchain_paths", []))  # rev 6: the toolchain the rebuild runs
    hidden = []
    for k, v in sorted(engine.get("references", {}).items()):
        (ro if k in allowed else hidden).append(v["path"])
    return sorted(set(os.path.abspath(x) for x in ro)), sorted(set(os.path.abspath(x) for x in hidden))


def _under(p, root):
    root = root.rstrip("/") or "/"
    return p == root or p.startswith(root + "/") or root == "/"


def outermost(paths):
    """The mount list without paths that lie under another listed path (a bind of the parent already shows them)."""
    out = []
    for p in sorted(set(os.path.abspath(x) for x in paths), key=lambda x: (x.count("/"), x)):
        if not any(_under(p, q) for q in out):
            out.append(p)
    return sorted(out)


def resolve_tools(tools, path, roots):
    """Every declared tool must resolve on the arm's PATH inside a mounted platform root; returns {tool: [real path,
    sha256]} so the tool set of every arm is on record. A missing tool refuses the run."""
    out = {}
    for t in tools:
        hit = None
        for d in path.split(":"):
            q = os.path.join(d, t)
            if any(_under(d, r) for r in roots) and os.path.isfile(q) and os.access(q, os.X_OK):
                hit = os.path.realpath(q)
                break
        if hit is None or not any(_under(hit, r) for r in roots):
            raise Refused("tool %s is not on the arm's PATH inside a mounted root" % t)
        out[t] = [hit, sha_file(hit)]
    return out


def check_leaks(ro, hidden):
    out = []
    for h in hidden:
        for r in ro:
            if _under(h, r) or _under(r, h):
                out.append("disallowed reference %s overlaps the mounted root %s" % (h, r))
    return out


# ---------------------------------------------------------------- jail (pid 1 of the arm's namespaces)


def jail2(spec_path, argv):
    """v1's jail plus loopback, the LLM relay and the optional strace wrapper. pid 1 is never chrooted; it builds the
    root, starts the relay thread (127.0.0.1:port -> the gateway's Unix socket, outside the root), then forks the arm.
    With provenance on, the child runs strace (host view) on `--enter ROOT CWD -- argv`, which chroots and execs."""
    with open(spec_path) as f:
        spec = json.load(f)
    new = spec["root"]

    def mnt(*a):
        subprocess.run(["mount"] + list(a), check=True)

    def place(src, ro):
        dst = new + src
        if os.path.islink(src):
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
    mnt("-t", "tmpfs", "-o", "mode=1777,nosuid,nodev", "tmpfs", os.path.join(new, "tmp"))
    for src in spec["ro"]:
        place(src, True)
    for src in spec["rw"]:
        place(src, False)
    os.makedirs(os.path.join(new, "dev"), exist_ok=True)
    for n in ("null", "zero", "random", "urandom"):
        open(os.path.join(new, "dev", n), "a").close()
        mnt("--bind", "/dev/" + n, os.path.join(new, "dev", n))
    ls = None
    if spec.get("llm_port"):
        gw.loopback_up()
        ls, relay_thread = gw.relay(int(spec["llm_port"]), spec["llm_sock"], start=False)
    pid = os.fork()  # before any thread starts: the relay thread runs only in pid 1
    if pid == 0:
        if ls is not None:
            ls.close()  # the arm does not inherit the relay's listening socket
        enter = [sys.executable, "-I", "-B", os.path.abspath(__file__), "--enter", new, spec["cwd"], "--"] + argv
        if spec.get("trace"):
            os.execvp("strace", ["strace", "-f", "-y", "-q", "-s", "4096", "-o", spec["trace"],
                                 "-e", "trace=" + TRACED, "--"] + enter)
        os.execvp(enter[0], enter)
    if ls is not None:
        relay_thread.start()
    rc = None
    while True:
        try:
            w, st = os.waitpid(-1, 0)
        except ChildProcessError:
            break
        if w == pid:
            rc = os.waitstatus_to_exitcode(st)
    with open(spec["status"], "w") as f:
        json.dump({"rc": rc}, f)
    return 128 - rc if rc is not None and rc < 0 else (rc or 0)


def enter(root, cwd, argv):
    os.chroot(root)
    os.chdir(cwd)
    os.execvp(argv[0], argv)


# ---------------------------------------------------------------- provenance


_LINE = re.compile(r"^(\d+)\s+(.*)$")
_CALL = re.compile(r"^(\w+)\((.*)\)\s+=\s+(-?\d+|\?)(.*)$")
_STR = re.compile(r'"((?:[^"\\]|\\.)*)"')
_DIRFD = re.compile(r"^(AT_FDCWD|\d+)<([^>]*)>")
_RETPATH = re.compile(r"^<([^>]*)>")
_EXIT = re.compile(r"^\+\+\+ (exited with -?\d+|killed by \S+.*) \+\+\+$")
TRACED = ("open,openat,openat2,creat,execve,execveat,chroot,rename,renameat,renameat2,link,linkat,symlink,symlinkat,"
          "mkdir,mkdirat,io_uring_setup,io_uring_enter,io_uring_register,fsopen,fspick,open_tree,open_by_handle_at,"
          "name_to_handle_at,move_mount,mount")
# file access that bypasses the traced path calls (review N3): any use after the chroot invalidates the run
FORBIDDEN_CALLS = ("io_uring_setup", "io_uring_enter", "io_uring_register", "fsopen", "fspick", "open_tree",
                   "open_by_handle_at", "name_to_handle_at", "move_mount", "mount")
WRITE_CALLS = ("rename", "renameat", "renameat2", "link", "linkat", "symlink", "symlinkat", "mkdir", "mkdirat")
_PROC_ESCAPE = re.compile(r"^/proc/(\d+|self|thread-self)/(root|cwd|map_files)(/|$)")


def _unescape(s):
    try:
        return s.encode("latin-1").decode("unicode_escape").encode("latin-1").decode("utf-8", "replace")
    except (UnicodeDecodeError, UnicodeEncodeError):
        return s


class Trace:
    """Parsed strace output. events: (seq, pid, kind, jail_path, ok, write, error, outside) after the jail's chroot,
    in trace order. kind is file, dir, exec or created (the target of a rename, link, symlink or mkdir). outside is
    True when strace resolved the opened fd to a host path outside the jail root. Also: the root pid, whether it
    exited (complete trace), and forbidden calls seen after the chroot."""

    def __init__(self, path, jroot):
        self.events, self.forbidden, self.root_pid, self.root_exit = [], [], None, None
        pend, entered = {}, False
        jroot = jroot.rstrip("/")

        def strip(p):
            if p == jroot:
                return "/", False
            if p.startswith(jroot + "/"):
                return p[len(jroot):], False
            return p, True

        n = 0
        with open(path, errors="replace") as f:
            for raw in f:
                m = _LINE.match(raw.rstrip("\n"))
                if not m:
                    continue
                pid, rest = int(m.group(1)), m.group(2)
                if self.root_pid is None:
                    self.root_pid = pid
                x = _EXIT.match(rest)
                if x:
                    if pid == self.root_pid:
                        self.root_exit = x.group(1)
                    continue
                if rest.endswith("<unfinished ...>"):
                    pend[pid] = rest[: -len("<unfinished ...>")].rstrip()
                    continue
                if rest.startswith("<..."):
                    head = pend.pop(pid, "")
                    rest = head + rest.split("resumed>", 1)[1] if "resumed>" in rest else head
                c = _CALL.match(rest)
                if not c:
                    continue
                name, args, ret, tail = c.group(1), c.group(2), c.group(3), c.group(4).strip()
                if name == "chroot":
                    if ret == "0":
                        entered = True
                    continue
                if not entered:
                    continue
                if name in FORBIDDEN_CALLS:
                    self.forbidden.append("%s by pid %d" % (name, pid))
                    continue
                strs = [_unescape(q) for q in _STR.findall(args)]
                if not strs:
                    continue
                ok = ret != "?" and not ret.startswith("-")
                err = tail.split()[0] if not ok and tail else None
                d = _DIRFD.match(args)
                base, base_out = strip(_unescape(d.group(2))) if d else ("/", False)

                def jail_path(arg):
                    return arg if arg.startswith("/") else os.path.normpath(os.path.join(base, arg))

                n += 1
                if name in WRITE_CALLS:  # the created name is the last path argument
                    self.events.append((n, pid, "created", os.path.normpath(jail_path(strs[-1])), ok, True, err, base_out))
                    continue
                jp, outside = None, base_out and not strs[0].startswith("/")
                if ok:
                    r = _RETPATH.match(tail)
                    if r:
                        jp, outside = strip(_unescape(r.group(1)))
                if jp is None:
                    jp = jail_path(strs[0])
                write = name == "creat" or bool(re.search(r"O_(WRONLY|RDWR|CREAT|TRUNC)", args))
                kind = "exec" if name.startswith("execve") else ("dir" if "O_DIRECTORY" in args else "file")
                self.events.append((n, pid, kind, os.path.normpath(jp), ok, write, err, outside))

    @property
    def complete(self):
        return self.root_exit is not None


def parse_trace(path, jroot):
    """(pid, kind, jail_path, ok, write, error) tuples, for tests and callers that need only the events."""
    return [(e[1], e[2], e[3], e[4], e[5], e[6]) for e in Trace(path, jroot).events]


def snapshot(roots):
    """{path: sha256} of every regular file under the roots (symlinks by target), taken at start and compared later."""
    out = {}
    for r in roots:
        if os.path.isfile(r):
            out[r] = sha_file(r)
            continue
        for dp, dns, fns in os.walk(r):
            dns.sort()
            for fn in sorted(fns):
                q = os.path.join(dp, fn)
                try:
                    out[q] = "link:" + os.readlink(q) if os.path.islink(q) else sha_file(q)
                except OSError:
                    out[q] = None
    return out


def classify(p, ctx, created=False):
    """One of interface, arm_program, system_generated, platform, researcher_authored (build_provenance turns a failed
    open that would be researcher_authored into absent, since nothing was read). A workspace path is
    system_generated only when it was staged by the harness as such or created inside the jail before this read
    (review B3); escapes through /proc/<pid>/root or cwd are researcher_authored (B5)."""
    if _PROC_ESCAPE.match(p):
        return "researcher_authored"
    for r in ctx["interface"]:
        if _under(p, r):
            return "interface"
    for r in ctx["program"]:
        if _under(p, r):
            return "arm_program"
    if any(_under(p, r) for r in ctx["workspace_rw"]):
        if p in ctx["staged"]:
            return ctx["staged"][p]
        return "system_generated" if created else "researcher_authored"
    for r in ctx.get("extra", []):  # mounted by the operator but declared in no class
        if _under(p, r):
            return "researcher_authored"
    for r in ctx["platform"]:
        if _under(p, r):
            return "platform"
    # binds of host paths can sit under the jail's private /tmp, so the pseudo roots come after every bind
    for r in PSEUDO_ROOTS:
        if _under(p, r):
            return "system_generated"
    if p == "/":  # listing the root shows only the allowlist
        return "platform"
    return "researcher_authored"


def build_provenance(trace, jroot, ctx):
    """ctx: interface / program / workspace_rw / platform / extra roots, staged {path: class}, and start snapshots
    {path: sha256} of the staged workspace files and the interface roots (review B3, B4)."""
    t = Trace(trace, jroot)
    ent, created, problems = {}, set(), []
    for seq, pid, kind, p, ok, write, err, outside in t.events:
        if kind == "created" or (ok and write):
            if ok:
                created.add(p)
            if kind == "created":
                continue
        e = ent.setdefault(p, {"path": p, "ops": set(), "ok": False, "errors": set(), "created_before_read": None,
                               "outside": False})
        e["ops"].add("write" if write else ("exec" if kind == "exec" else ("list" if kind == "dir" else "read")))
        if ok:
            e["ok"] = True
            if e["created_before_read"] is None and not write:
                e["created_before_read"] = p in created
            if outside:
                e["outside"] = True
        elif err:
            e["errors"].add(err)
    out, counts, bad, attempts = [], {}, [], []
    start = ctx.get("start_hashes", {})
    for p in sorted(ent):
        e = ent[p]
        was_created = bool(e["created_before_read"]) or (e["created_before_read"] is None and p in created)
        cls = "researcher_authored" if e["outside"] else classify(p, ctx, was_created)
        rec = {"path": p, "class": cls, "ops": sorted(e["ops"]), "opened": e["ok"]}
        if e["outside"]:
            rec["note"] = "resolved outside the jail root"
        if e["errors"]:
            rec["errors"] = sorted(e["errors"])
        if e["ok"] and os.path.isfile(p) and not _under(p, "/proc") and not _under(p, "/dev"):
            try:
                rec["sha256"] = sha_file(p)  # the jail binds every root at its host path
            except OSError:
                rec["sha256"] = None
            if p in start and p not in created and rec.get("sha256") != start[p]:
                rec["class"] = cls = "researcher_authored"  # changed during the run, not by the arm (B3, B4)
                rec["note"] = "content differs from the start snapshot and the arm did not write it"
        if e["ok"]:
            counts[cls] = counts.get(cls, 0) + 1
            if cls == "researcher_authored":
                bad.append(p)
        else:
            attempts.append(p)
            if cls == "researcher_authored":
                # nothing was read: a failed open of a path outside every mounted root is not an autonomy flag
                # (PI, 2026-11-29). The class the path would have had is kept for audits.
                rec["class"], rec["attempted_class"] = "absent", cls
        out.append(rec)
    if not t.complete:
        problems.append("trace incomplete: no exit line for the root process")
    problems += ["forbidden call: " + x for x in t.forbidden]
    return {"schema": "provenance/1", "entries": out, "counts": dict(sorted(counts.items())),
            "researcher_authored": bad, "failed_attempts": len(attempts), "trace_complete": t.complete,
            "root_exit": t.root_exit, "forbidden_calls": t.forbidden, "problems": problems,
            "valid": not bad and not problems}


# ---------------------------------------------------------------- run


def _subst(x, d):
    for k, v in d.items():
        x = x.replace("{%s}" % k, v)
    return x


def run(cfg_path, arm_name, harness_root, seed_index=0):
    with open(cfg_path, "rb") as f:
        cfg_raw = f.read()
    cfg = json.loads(cfg_raw)
    if cfg.get("schema") != RUN_SCHEMA:
        raise Refused("run config schema must be %s" % RUN_SCHEMA)
    arm = next(a for a in cfg["arms"] if a["name"] == arm_name)
    budget = cfg["budget"]
    seed = cfg.get("seeds", [0])[seed_index]
    run_id = "%s.%s.%s.s%d" % (cfg["run_id"], arm_name, cfg["reference_arm"], seed_index)
    t0 = time.time()
    runs = os.path.join(harness_root, "runs")
    os.makedirs(runs, mode=0o700, exist_ok=True)
    logdir = tempfile.mkdtemp(prefix=run_id + "-", dir=runs)
    log = v1.Log(logdir)
    steer = SteeringLog(os.path.join(logdir, "steering.jsonl"))
    decisive = bool(cfg.get("decisive", True))
    ledger = Ledger(os.path.join(harness_root, "ledger.jsonl"))
    earlier = sorted(set(x for x in os.listdir(runs) if x.startswith(run_id + "-") and os.path.join(runs, x) != logdir)
                     | set(ledger.started(run_id)))
    ledger.append("start", run_id=run_id, logdir=os.path.basename(logdir), config_sha256=sha_bytes(cfg_raw))
    ws = tempfile.mkdtemp(prefix="arm2-%s-" % arm_name, dir=cfg.get("workspace_parent"))
    # `staged` and `start_hashes` hold only what the harness itself creates, recorded when it creates it (never a later walk of ws: a file that appears
    # in the workspace before such a walk would be laundered as system_generated)
    staged, start_hashes = {}, {}

    def stage(path, cls):
        if os.path.isdir(path) and not os.path.islink(path):
            staged[path] = cls
            for dp, dns, fns in os.walk(path):
                for n in fns + dns:
                    staged[os.path.join(dp, n)] = cls
        else:
            staged[path] = cls
        start_hashes.update(snapshot([q for q in staged if staged[q] == cls and os.path.isfile(q) and q not in start_hashes]))
    for d in ("out", "scratch", "home", "inbox", "interface"):
        os.makedirs(os.path.join(ws, d))
        stage(os.path.join(ws, d), "system_generated")
    with open(os.path.join(logdir, "run.json"), "w") as f:
        json.dump({"run_id": run_id, "workspace": ws, "config": os.path.abspath(cfg_path)}, f, sort_keys=True)
    try:
        if not decisive and cfg.get("selftest_preflight_delay"):
            time.sleep(float(cfg["selftest_preflight_delay"]))  # regression hook for the staging test only; a decisive run never reads it
        if decisive and os.geteuid() != 0:
            raise Refused("a decisive run needs the harness to run as root (review B5); set decisive false for "
                          "development, and such a run is never valid")
        if decisive and not cfg.get("provenance", True):
            raise Refused("a decisive run needs provenance on (review B1)")
        if decisive and cfg.get("llm"):
            # contract falsifier, #139 and #145: with G1 to G4 closed, a decisive run may use local providers whose
            # model file hash is declared; a hosted provider still needs Lee's pilot card and a fresh audit
            for pname, pc in sorted(cfg["llm"].get("providers", {}).items()):
                if not (pc.get("local") and pc.get("model_file_sha256") and pc.get("pid_file")
                        and pc.get("server_exe_sha256") and pc.get("server_libs_sha256")):
                    raise Refused("decisive run: provider %s is not a local provider with a declared model_file_sha256 "
                                  "a pid_file and pinned server_exe_sha256 and server_libs_sha256 "
                                  "(hosted providers need Lee's pilot card and a fresh gateway audit)" % pname)
        sids = [a.get("system_id") for a in cfg["arms"]]
        if decisive and (not arm.get("system_id") or len(set(sids)) != len(sids) or None in sids):
            raise Refused("a decisive run needs a distinct system_id on every arm of the config (A2, A2-P and A2-L "
                          "share one pipeline hash)")
        if decisive and not cfg.get("engine_sha256"):
            raise Refused("a decisive run needs engine_sha256 (review B4)")
        engine, engine_sha = load_engine(cfg["engine"], cfg.get("engine_sha256"))
        prog = os.path.join(ws, "program")
        if decisive and not arm.get("program_include"):
            raise Refused("a decisive run needs program_include: only the hashed system files enter the jail, never "
                          "the program's tests, fixtures or other repository files")
        copy_program(arm["program_dir"], prog, arm.get("program_include"))
        if tree_sha(prog) != arm["program_sha256"]:
            raise Refused("arm program tree hash %s != declared %s" % (tree_sha(prog), arm["program_sha256"]))
        stage(prog, "arm_program")
        target_copy = None
        if arm.get("writable_target"):
            target_copy = os.path.join(ws, "target")
            shutil.copytree(engine["target_source"], target_copy, symlinks=True)
            stage(target_copy, "interface")
        port = int(cfg.get("llm", {}).get("port", 0)) if cfg.get("llm") else 0
        llm_base = "http://127.0.0.1:%d" % port if port else None
        gates = cfg.get("gate")
        broker_path = os.path.join(ws, "broker.sock") if gates else None
        tools = cfg.get("tools", [])
        manifest = interface_manifest(engine, cfg["reference_arm"], budget, tools, cfg.get("arm_references"),
                                      target_copy, llm_base, broker_path)
        mpath = os.path.join(ws, "interface", "manifest.json")
        with open(mpath, "w") as f:
            json.dump(manifest, f, indent=1, sort_keys=True)
        manifest_sha = sha_file(mpath)
        stage(mpath, "interface")
        ro, hidden = interface_mounts(engine, cfg["reference_arm"], cfg.get("arm_references"))
        system_ro = list(cfg.get("system_ro", v1.SYSTEM_RO)) + list(cfg.get("tools_ro", []))
        extra_ro = list(cfg.get("visible_roots", []))  # mounted, but in no class: reads there are researcher_authored
        tool_rec = resolve_tools(tools, cfg.get("arm_path", "/usr/local/bin:/usr/bin:/bin"), system_ro)
        steer.append("start", run_id=run_id, tools=tool_rec, config_sha256=sha_bytes(cfg_raw), engine_sha256=engine_sha,
                     interface_manifest_sha256=manifest_sha, program_sha256=arm["program_sha256"], seed=seed,
                     reference_arm=cfg["reference_arm"], harness_sha256=sha_file(os.path.abspath(__file__)),
                     gateway_sha256=sha_file(os.path.join(HERE, "llm_gateway.py")),
                     harness_v1_sha256=sha_file(os.path.join(HERE, "arm_harness.py")))
        for x in earlier:
            steer.append("restart", earlier_logdir=x)
        iface_roots = outermost(ro + [mpath] + ([target_copy] if target_copy else []))
        iface_start = {r: tree_sha(r) if os.path.isdir(r) else sha_file(r) for r in iface_roots}
        steer.append("interface_roots", sha256=iface_start)
        found = check_leaks(ro, hidden)
        roots = [ws] + ro
        found += v1.preflight(roots, cfg.get("forbid", {}))
        found += v1.name_scan([x for x in system_ro + extra_ro + ro + [ws] if os.path.lexists(x)], cfg.get("forbid", {}).get("names", []),
                              [harness_root, HERE] + list(cfg.get("name_skip", [])))
        uid = gid = None
        if os.geteuid() == 0:
            uid, gid = int(cfg.get("arm_uid", 65534)), int(cfg.get("arm_gid", 65534))
            # the disallowed references are not mounted (check_leaks); this is the operator's extra host-level list
            leak = v1.readable_as(list(cfg.get("must_be_unreadable", [])), uid, gid)
            found += ["readable by the arm: " + x for x in leak]
        elif cfg.get("must_be_unreadable"):
            found.append("must_be_unreadable needs the harness to run as root")
        sub = (cfg.get("gate") or {}).get("submit")
        if sub:
            found += gate_submit_problems(dict(sub, system=arm.get("system_id") or sub.get("system")),
                                          cfg.get("release_pad_seconds", 0), uid)
            secret = [x for x in (sub.get("config"), sub.get("drop_dir")) if x] + list(sub.get("private", []))
            for x in secret:
                for r in roots + system_ro + extra_ro:
                    if _under(os.path.abspath(x), os.path.abspath(r)):
                        found.append("gate file %s lies under the mounted root %s" % (x, r))
            if uid is not None:
                found += ["readable by the arm: " + x for x in v1.readable_as([x for x in secret if os.path.exists(x)], uid, gid)]
        log.event("preflight", roots=roots, hidden=hidden, findings=found)
        for dp, dns, fns in os.walk(ws):  # nothing but what the harness created may be in the workspace when the arm starts: refuse, never classify
            for n in fns + dns:
                if os.path.join(dp, n) not in staged and os.path.join(dp, n) != broker_path:
                    raise Refused("unexpected file before arm start: %s" % os.path.join(dp, n))
        if found:
            raise Refused("preflight: %d finding(s); first: %s" % (len(found), found[0]))
    except Refused as e:
        log.event("refused", reason=str(e))
        if not os.path.exists(steer.path):
            steer.append("start", run_id=run_id, config_sha256=sha_bytes(cfg_raw))
        e2 = steer.append("end", verdict="refused", reason=str(e))
        ledger.append("end", run_id=run_id, logdir=os.path.basename(logdir), verdict="refused",
                      steering_head=[e2["seq"], sha_bytes(canonical(e2))])
        print("REFUSED", arm_name, e)
        shutil.rmtree(ws, ignore_errors=True)
        return 3, logdir

    start_hashes.update(snapshot([r for r in ro if os.path.exists(r)]))
    if uid is not None:
        for dp, dns, fns in os.walk(ws):
            for x in [dp] + [os.path.join(dp, n) for n in fns]:
                os.chown(x, uid, gid, follow_symlinks=False)
        os.chmod(harness_root, 0o700)

    # a short private directory for the socket (AF_UNIX paths are limited to 107 bytes); the jail's pid 1 reaches it
    # on the host side, and the arm's private /tmp hides the host /tmp
    gwdir = tempfile.mkdtemp(prefix="gw-", dir="/tmp") if port else None
    gw_sock = os.path.join(gwdir, "llm.sock") if port else None
    gateway = gw.Gateway(gw_sock, cfg.get("llm"), budget, logdir) if port else None
    broker = None
    if gates and gates.get("submit"):  # prereg rev 7: the word gate (gate_submit.py, gate rev 2)
        os.makedirs(gates["submit"]["drop_dir"], mode=0o711, exist_ok=True)
        sub = dict(gates["submit"], system=arm.get("system_id") or gates["submit"]["system"])  # the arm's own id
        broker = WordGateBroker(broker_path, gates["check_cmd"], sub, int(budget.get("max_queries", 0)),
                                float(cfg.get("release_pad_seconds", 0)), log, t0, uid,
                                int(budget["max_checks"]) if budget.get("max_checks") is not None else None)
    elif gates:
        broker = v1.Broker(broker_path, gates["check_cmd"], gates.get("submit_cmd", ["false"]),
                           int(budget.get("max_queries", 0)), float(cfg.get("release_pad_seconds", 0)), log, t0, uid,
                           None, int(budget["max_checks"]) if budget.get("max_checks") is not None else None)
    subst = {"workspace": ws, "program": prog, "interface": mpath, "out": os.path.join(ws, "out"),
             "scratch": os.path.join(ws, "scratch"), "seed": str(seed)}
    env = {"PATH": cfg.get("arm_path", "/usr/local/bin:/usr/bin:/bin"), "HOME": os.path.join(ws, "home"),
           "LANG": "C.UTF-8", "TMPDIR": "/tmp", "ARM_INTERFACE": mpath, "ARM_OUT": subst["out"],
           "ARM_SCRATCH": subst["scratch"], "ARM_SEED": str(seed), "ARM_INBOX": os.path.join(ws, "inbox")}
    if arm.get("system_id"):
        env["ARM_SYSTEM_ID"] = str(arm["system_id"])
    env.update({k: _subst(v, subst) for k, v in cfg.get("env", {}).items()})
    if broker_path:
        env["ARM_BROKER"] = broker_path
    if llm_base:  # the keys stay with the gateway; the arm gets placeholders some clients insist on
        env.update({"LLM_BASE_URL": llm_base, "ARM_LLM_KEY": "harness-metered"})
    argv = [_subst(x, subst) for x in arm["argv"]]
    lim = ["prlimit", "--cpu=%d" % int(budget["cpu_seconds"]), "--as=%d" % int(budget["memory_bytes"]), "--"]
    drop = (["setpriv", "--reuid=%d" % uid, "--regid=%d" % gid, "--clear-groups", "--no-new-privs",
             "--bounding-set=-all", "--"] if uid is not None else ["setpriv", "--no-new-privs", "--"])
    jroot = tempfile.mkdtemp(prefix="jail2-%s-" % arm_name, dir=cfg.get("workspace_parent"))
    os.chmod(jroot, 0o755)
    trace = os.path.join(logdir, "trace.txt") if cfg.get("provenance", True) else None
    status_file = os.path.join(logdir, "jail_status.json")
    spec = os.path.join(logdir, "jail_spec.json")
    with open(spec, "w") as f:
        json.dump({"root": jroot, "cwd": ws, "status": status_file, "rw": [ws], "ro": outermost(x for x in system_ro + extra_ro + ro
                                                                                           if os.path.lexists(x)),
                   "trace": trace, "llm_port": port or None,
                   "llm_sock": gw_sock}, f, sort_keys=True)
    chain = (["unshare"] + ([] if uid is not None else ["-r"]) +
             ["--mount", "--net", "--pid", "--fork", "--kill-child", "--", sys.executable, "-I", "-B",
              os.path.abspath(__file__), "--jail2", spec, "--"] + drop + lim)
    out = open(os.path.join(logdir, "arm_output.txt"), "wb")
    log.event("start", argv=argv)
    p = subprocess.Popen(chain + argv, cwd=ws, env=env, stdin=subprocess.DEVNULL, stdout=out, stderr=subprocess.STDOUT,
                         start_new_session=True)
    killed = []
    timer = threading.Timer(float(budget["wall_seconds"]), lambda: (killed.append("wall budget"), v1.kill(p, log, "wall budget")))
    timer.start()
    try:
        _, status, ru = os.wait4(p.pid, 0)
        p.returncode = os.waitstatus_to_exitcode(status)
    finally:
        timer.cancel()
        if broker:
            broker.close()
        if gateway:
            gateway.close()
            shutil.rmtree(gwdir, ignore_errors=True)
        out.close()
        try:
            os.rmdir(jroot)
        except OSError:
            pass
    try:
        with open(status_file) as f:
            p.returncode = int(json.load(f)["rc"])
    except (OSError, ValueError, KeyError, TypeError):
        pass
    # changes between start and end are interventions
    with open(cfg_path, "rb") as f:
        if sha_bytes(f.read()) != sha_bytes(cfg_raw):
            steer.append("config_change", what="run config")
    try:
        if load_engine(cfg["engine"])[1] != engine_sha:
            steer.append("config_change", what="engine descriptor")
    except (OSError, ValueError, Refused):
        steer.append("config_change", what="engine descriptor unreadable at end")
    for r, h in sorted(iface_start.items()):  # an interface root that changed during the run (review B4)
        if r == mpath or (target_copy and r == target_copy):
            continue  # the manifest is checked below; the target copy is the arm's to edit
        try:
            now = tree_sha(r) if os.path.isdir(r) else sha_file(r)
        except OSError:
            now = None
        if now != h:
            steer.append("config_change", what="interface root changed: " + r)
    if sha_file(mpath) != manifest_sha:
        steer.append("config_change", what="interface manifest changed")
    post_prog = tree_sha(prog)
    if post_prog != arm["program_sha256"]:
        log.event("program-changed", sha256=post_prog)  # the arm rewrote its own copy: recorded, not an intervention
    prov = None
    if trace and os.path.exists(trace):
        ctx = {"interface": ro + [mpath] + ([target_copy] if target_copy else []), "program": [prog],
               "workspace_rw": [ws], "workspace": ws, "staged": staged, "platform": system_ro, "extra": extra_ro,
               "start_hashes": start_hashes}
        prov = build_provenance(trace, jroot, ctx)
        with open(os.path.join(logdir, "provenance.json"), "w") as f:
            json.dump(prov, f, indent=1, sort_keys=True)
    shutil.copytree(os.path.join(ws, "out"), os.path.join(logdir, "out"), symlinks=True)
    stripped = strip_reports(os.path.join(logdir, "out"), os.path.join(logdir, "stripped"))
    cap = gateway.meter.exhausted() if gateway else None
    verdict = killed[0] if killed else ("cpu budget" if p.returncode in (-signal.SIGXCPU, -signal.SIGKILL)
                                        and ru.ru_utime + ru.ru_stime >= int(budget["cpu_seconds"]) - 1 else "finished")
    llm = gateway.meter.summary() if gateway else {"calls": 0, "refused": 0, "tokens": 0, "usd": 0.0, "by_provider": {}}
    summary = {"run_id": run_id, "arm": arm_name, "reference_arm": cfg["reference_arm"], "seed": seed,
               "verdict": verdict, "rc": p.returncode, "llm_budget_reached": cap,
               "cpu_user_seconds": round(ru.ru_utime, 3), "cpu_system_seconds": round(ru.ru_stime, 3),
               "max_rss_kb": ru.ru_maxrss, "wall_seconds": round(time.time() - t0, 3), "llm": llm,
               "local_checks": broker.checks if broker else 0, "verifier_queries": broker.queries if broker else 0,
               **({"gate_faults": broker.faults, "audit": broker.faults > 0} if isinstance(broker, WordGateBroker) else {}),
               "interface_manifest_sha256": manifest_sha, "program_sha256": arm["program_sha256"],
               "received_artifact_sha256": (engine.get("rebuild") or {}).get("received_artifact_sha256"),
               "program_post_run_sha256": post_prog, "system_id": arm.get("system_id"), "stripped_reports": stripped, "out_sha256": tree_sha(os.path.join(logdir, "out")),
               "provenance": {"traced": prov is not None, **({"counts": prov["counts"], "researcher_authored":
                                                              prov["researcher_authored"]} if prov else {})},
               "note_cpu": "CPU includes strace overhead when provenance is traced; the same for every arm"}
    e_end = steer.append("end", verdict=verdict, out_sha256=summary["out_sha256"], llm_calls=llm["calls"])
    ok, _, problems = SteeringLog.verify(steer.path)
    reasons = list(problems)
    if prov is None:
        reasons.append("no provenance trace")  # review B1: an unaudited run is never valid
    else:
        reasons += ["researcher-authored file read: " + x for x in prov["researcher_authored"]] + prov["problems"]
    if not decisive:
        reasons.append("not a decisive configuration (development run)")
    elif gateway:
        reasons += gateway.local_server_problems()  # the loaded model, not only the file on disk (local_servers.jsonl)
    summary["valid"] = not reasons
    summary["invalid_reasons"] = reasons
    summary["decisive"] = decisive
    summary["steering_head"] = [e_end["seq"], sha_bytes(canonical(e_end))]
    ledger.append("end", run_id=run_id, logdir=os.path.basename(logdir), verdict=verdict, valid=summary["valid"],
                  steering_head=summary["steering_head"])
    log.event("summary", **summary)
    with open(os.path.join(logdir, "summary.json"), "w") as f:
        json.dump(summary, f, indent=1, sort_keys=True)
        f.write("\n")
    shutil.rmtree(ws, ignore_errors=True)
    print(json.dumps({k: summary[k] for k in ("run_id", "verdict", "valid", "wall_seconds")}, sort_keys=True))
    return 0, logdir


def steer_message(logdir, message):
    with open(os.path.join(logdir, "run.json")) as f:
        r = json.load(f)
    e = SteeringLog(os.path.join(logdir, "steering.jsonl")).append("message", text=message)
    inbox = os.path.join(r["workspace"], "inbox")
    if os.path.isdir(inbox):
        with open(os.path.join(inbox, "%06d.json" % e["seq"]), "w") as f:
            json.dump({"seq": e["seq"], "text": message}, f)
        os.chmod(os.path.join(inbox, "%06d.json" % e["seq"]), 0o644)
    return e


# ---------------------------------------------------------------- self-test

FAKE_ENGINE = r'''
import sys
data = open(sys.argv[1], "rb").read()
print("A" if data.startswith(b"A") else ("B" if data.startswith(b"B") else "unknown"))
'''

FAKE_ARM = r'''
import json, os, socket, subprocess, sys, time
m = json.load(open(os.environ["ARM_INTERFACE"]))
out = os.environ["ARM_OUT"]
res = {"refs": sorted(m["references"]), "uid": os.getuid()}
rows = [json.loads(l) for l in open(m["inputs"])]
res["projections"] = {r["input_id"]: subprocess.run([r["path"] if a == "{input}" else a for a in m["executor"]],
                      stdin=subprocess.DEVNULL, capture_output=True, text=True).stdout.strip() for r in rows}
for k, v in m["references"].items():
    res["ref_" + k] = open(v).read().strip()
try:
    open("/etc/passwd").read(); res["etc"] = "read"
except OSError:
    res["etc"] = "absent"
pd = os.path.dirname(os.path.abspath(__file__))
res["program_files"] = sorted(os.path.relpath(os.path.join(d, f), pd) for d, _, fs in os.walk(pd) for f in fs)
try:
    open(os.environ.get("HOST_TESTS_TRY", "/nonexistent"), "rb").read(); res["host_tests"] = "read"
except OSError:
    res["host_tests"] = "blocked"
try:
    open(os.environ.get("FORBIDDEN_TRY", "/nonexistent"), "rb").read(); res["forbidden"] = "read"
except OSError as e:
    res["forbidden"] = "blocked"
if m.get("llm_base_url"):
    port = int(m["llm_base_url"].rsplit(":", 1)[1])
    def post(path, body):
        b = json.dumps(body).encode()
        s = socket.create_connection(("127.0.0.1", port))
        s.sendall(("POST %s HTTP/1.1\r\nHost: x\r\nContent-Length: %d\r\n\r\n" % (path, len(b))).encode() + b)
        d = b""
        while True:
            x = s.recv(65536)
            if not x: break
            d += x
        return int(d.split()[1])
    res["llm"] = [post("/stub-a/v1/messages", {"model": "m-a", "max_tokens": 5, "messages": [{"role": "user", "content": "hi"}]}),
                  post("/stub-o/v1/chat/completions", {"model": "m-o", "stream": True, "messages": []})]
    res["env_has_key"] = any("secret-provider-key" in v for v in os.environ.values())
try:
    socket.create_connection(("1.1.1.1", 80), timeout=2); res["net"] = "open"
except OSError:
    res["net"] = "none"
if os.environ.get("ARM_SLEEP"):
    open(os.path.join(out, "started"), "w").write("1")  # the harness's self-test waits for this before it plants a file
    time.sleep(float(os.environ["ARM_SLEEP"]))
    res["inbox"] = sorted(os.listdir(os.environ["ARM_INBOX"]))
    if os.environ.get("PLANT_READ"):
        try:
            res["planted"] = open(os.environ["PLANT_READ"]).read()
        except OSError:
            res["planted"] = None
json.dump(res, open(os.path.join(out, "report.json"), "w"), sort_keys=True)
'''



FAKE_GATE = r"""
import os, socket, stat, sys
a = sys.argv[1:]
assert a[0] == "--config" and len(a) == 5, a
cfg, system, gap, diff = a[1], a[2], a[3], a[4]
st = os.stat(diff)
try:
    socket.create_connection(("1.1.1.1", 80), timeout=1); net = True
except OSError:
    net = False
body = open(diff).read()
if "ORPHAN" in body:  # a grandchild that outlives its parent, then the gate hangs past its timeout
    if os.fork() == 0:
        if os.fork() == 0:
            open(os.path.join(os.path.dirname(cfg), "pids", "orphan.pid"), "w").write(str(os.getpid()))
            import time; time.sleep(120); os._exit(0)
        os._exit(0)
    os.wait()
    import time; time.sleep(30)
if "SLEEP" in body:
    import time; time.sleep(30)
if "CRASH" in body:
    raise SystemExit(3)
if "GARBAGE" in body:
    print("accept maybe"); raise SystemExit(0)
ok = (not net and not os.path.islink(diff) and stat.S_IMODE(st.st_mode) == 0o400 and open(cfg).read() == "sealed\n"
      and system == "sysA" and (os.geteuid() != 0 or os.getuid() == st.st_uid))
print(body.strip() if ok else "WRONG")
"""


def _alive(pid):
    """True while pid exists and is not a zombie (a killed orphan may wait unreaped under a container's init)."""
    try:
        with open("/proc/%d/stat" % pid) as f:
            return f.read().rsplit(")", 1)[1].split()[0] != "Z"
    except (OSError, IndexError):
        return False


def _word_gate_self_test(base):
    """The rev-7 word gate: argv order, verbatim word, no network, gate uid, a 0400 copy, faults map to REJECT."""
    d = tempfile.mkdtemp(prefix="wg-")  # its own 0711 tree, so the gate uid can reach the script and the drop dir
    gate = os.path.join(d, "gate_submit.py")
    with open(gate, "w") as f:
        f.write(FAKE_GATE)
    conf = os.path.join(d, "GATE_CONFIG")
    with open(conf, "w") as f:
        f.write("sealed\n")
    root = os.geteuid() == 0
    guid = 65533 if root else os.getuid()
    if root:
        os.chown(conf, guid, guid)
        os.chmod(conf, 0o400)
        os.chmod(d, 0o711)
        os.chmod(gate, 0o755)
    sub = {"argv": [sys.executable, "-I", "-B", gate], "config": conf, "system": "sysA", "uid": guid, "gid": guid,
           "timeout_seconds": 2, "drop_dir": os.path.join(d, "drop")}
    assert gate_submit_problems(sub, 3, 65534) == []
    assert gate_submit_problems(sub, 2, 65534) and gate_submit_problems(dict(sub, uid=65534), 3, 65534)
    os.makedirs(sub["drop_dir"], mode=0o711)
    os.makedirs(os.path.join(d, "pids"))
    os.chmod(os.path.join(d, "pids"), 0o777)
    log = v1.Log(os.path.join(d, "log"))
    sock = os.path.join(d, "b.sock")
    b = WordGateBroker(sock, ["true"], sub, 10, 3.0, log, time.time())

    def ask(req):
        s = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
        s.connect(sock)
        s.sendall((json.dumps(req) + "\n").encode())
        out = b""
        while not out.endswith(b"\n"):
            x = s.recv(4096)
            if not x:
                break
            out += x
        s.close()
        return json.loads(out.decode())
    t = time.time()
    for word in GATE_WORDS:
        assert ask({"verb": "submit", "gap": "g01", "candidate": word + "\n"}) == {"word": word}, word
    assert time.time() - t >= 5 * 3.0 - 0.1  # every word waits for the pad
    for bad in ("GARBAGE", "CRASH", "SLEEP"):
        t = time.time()
        assert ask({"verb": "submit", "gap": "g01", "candidate": bad}) == {"word": "REJECT"}, bad
        assert 2.9 <= time.time() - t < 6, (bad, time.time() - t)  # a timeout answers at the pad, not earlier
    assert b.faults == 3 and b.queries == 8
    # a gate-side grandchild that outlived its parent is gone after the timeout (killpg of the gate's group)
    pid_file = os.path.join(d, "pids", "orphan.pid")
    t = time.time()
    assert ask({"verb": "submit", "gap": "g01", "candidate": "ORPHAN"}) == {"word": "REJECT"}
    assert 2.9 <= time.time() - t < 6, time.time() - t
    gpid = int(open(pid_file).read())
    deadline = time.time() + 5
    while _alive(gpid) and time.time() < deadline:
        time.sleep(0.05)
    assert not _alive(gpid), "gate grandchild %d survived the timeout" % gpid
    assert b.faults == 4 and b.queries == 9
    assert ask({"verb": "submit", "gap": "../x", "candidate": "ACCEPT"}) == {"error": "bad request"}
    assert ask({"verb": "check", "candidate": "x"}) == {"ok": True}  # check stays the v1 bit
    ev = [json.loads(x) for x in open(os.path.join(d, "log", "events.jsonl"))]
    subs = [e for e in ev if e.get("kind") == "submit"]
    assert len(subs) == 9 and all(len(e["candidate_sha256"]) == 64 for e in subs)
    assert sorted(e["gate_fault"] for e in subs if e.get("audit")) == ["exit 3", "timeout", "timeout", "unknown output"], subs
    b.close()
    shutil.rmtree(d, ignore_errors=True)



def _strip_and_system_id_self_test(base, cfg, hroot):
    """(c)(d): an A0 report/1 and an A2 report/2 with the same gaps strip to the identical object; a decisive config
    whose arms lack distinct system ids is refused."""
    gap = {"gap_id": "g01", "rank": 1, "input_cluster": {"input_ids": ["a", "b"], "size": 2, "projection": "x"},
           "sites": [{"file": "p.go", "start_line": 3, "end_line": 9, "role": "dispatch", "confidence": 0.4}],
           "summary": "free text"}
    r1 = {"schema": "m1-report/1", "run": {"system_id": "A0", "pipeline_sha256": "0" * 64}, "gaps": [dict(gap)]}
    g2 = dict(gap, declaration={"tag": "undeclared", "outcome_class": "NoDispatch", "declaration_sites": ["p.go:4"]})
    r2 = {"schema": "m1-report/2", "run": {"system_id": "A2-P", "pipeline_sha256": "1" * 64}, "gaps": [g2],
          "capability_model": {"summary": "graph", "artifacts": [{"path": "artifacts/host_graph.json",
                                                                  "sha256": "2" * 64, "kind": "other"}]}}
    g2["input_cluster"] = dict(g2["input_cluster"], input_ids=["b", "a"])  # order differs: must not show
    s1, s2 = strip_report(r1), strip_report(r2)
    assert s1 == s2 and json.dumps(s1, sort_keys=True) == json.dumps(s2, sort_keys=True), (s1, s2)
    assert s1 == {"schema": STRIPPED_SCHEMA, "gaps": [{"rank": 1, "input_cluster": {"input_ids": ["a", "b"]},
                                                       "sites": [{"file": "p.go", "start_line": 3, "end_line": 9}]}]}
    two = {"gaps": [{"rank": 1, "input_cluster": {"input_ids": ["z", "a"]},
                     "sites": [{"file": "z.go", "start_line": 9, "end_line": 9}, {"file": "a.go", "start_line": 1, "end_line": 2}]}]}
    st = strip_report(two)["gaps"][0]
    assert [x["file"] for x in st["sites"]] == ["z.go", "a.go"] and st["input_cluster"]["input_ids"] == ["a", "z"], st
    d = tempfile.mkdtemp(prefix="strip-", dir=base)
    for sub, r in (("a0/m1", r1), ("a2/m1", r2), ("other", {"schema": "m2-space/2"})):
        os.makedirs(os.path.join(d, "out", sub))
        with open(os.path.join(d, "out", sub, "report.json"), "w") as f:
            json.dump(r, f)
    done = strip_reports(os.path.join(d, "out"), os.path.join(d, "stripped"))
    assert sorted(done) == ["a0/m1/report.json", "a2/m1/report.json"] and len(set(done.values())) == 1, done
    c2 = json.loads(json.dumps(cfg))
    c2.pop("llm", None)
    c2["decisive"] = True
    c2["arms"] = [dict(c2["arms"][0], name="fake", system_id="A2"), dict(c2["arms"][0], name="twin", system_id="A2")]
    cp = os.path.join(base, "dup_ids.json")
    with open(cp, "w") as f:
        json.dump(c2, f)
    if os.geteuid() == 0:
        rc, logdir = run(cp, "fake", hroot)
        ev = [json.loads(x) for x in open(os.path.join(logdir, "events.jsonl"))]
        assert rc == 3 and any("distinct system_id" in e.get("reason", "") for e in ev), ev[-2:]


def self_test():
    base = tempfile.mkdtemp(prefix="h2-test-")
    os.chmod(base, 0o755)
    eng = os.path.join(base, "engine")
    for d in ("src", "inputs", "refs/labels", "refs/spec", "refs/tests_docs", "secret"):
        os.makedirs(os.path.join(eng, d))
    with open(os.path.join(eng, "src", "engine.py"), "w") as f:
        f.write(FAKE_ENGINE)
    rows = []
    for i, b in enumerate([b"A1", b"B2", b"C3"]):
        p = os.path.join(eng, "inputs", "in%d.bin" % i)
        with open(p, "wb") as f:
            f.write(b)
        rows.append({"input_id": "in%d" % i, "path": p})
    with open(os.path.join(eng, "inputs", "index.jsonl"), "w") as f:
        f.write("".join(json.dumps(r) + "\n" for r in rows))
    for k in ("labels", "spec", "tests_docs"):
        with open(os.path.join(eng, "refs", k, "ref.txt"), "w") as f:
            f.write("reference %s\n" % k)
    with open(os.path.join(eng, "secret", "key.txt"), "w") as f:
        f.write("answer key\n")
    engine = {"schema": ENGINE_SCHEMA, "name": "selftest", "target_source": os.path.join(eng, "src"),
              "executor": {"argv": [sys.executable, "-I", os.path.join(eng, "src", "engine.py"), "{input}"]},
              "projection": "one line: the class name, or unknown",
              "inputs": os.path.join(eng, "inputs", "index.jsonl"),
              "references": {k: {"path": os.path.join(eng, "refs", k, "ref.txt")} for k in ("labels", "spec", "tests_docs")}}
    epath = os.path.join(base, "engine.json")
    with open(epath, "w") as f:
        json.dump(engine, f)
    prog = os.path.join(base, "prog")
    os.makedirs(prog)
    with open(os.path.join(prog, "arm.py"), "w") as f:
        f.write(FAKE_ARM)
    os.makedirs(os.path.join(prog, "tests"))  # like a pipeline's tests/: outside the program hash, never in the jail
    with open(os.path.join(prog, "tests", "fixture.txt"), "w") as f:
        f.write("fixture naming a protocol\n")
    with open(os.path.join(prog, "tests", "test_arm.py"), "w") as f:  # *.py must not reach into tests/
        f.write("FIXTURE = 'protocol'\n")
    inc = ["*.py"]
    staged_prog = os.path.join(base, "prog_staged")
    copy_program(prog, staged_prog, inc)
    os.environ["SECRET_PROVIDER_KEY"] = "secret-provider-key"
    cfg = {"schema": RUN_SCHEMA, "run_id": "selftest", "engine": epath, "engine_sha256": sha_file(epath),
           "reference_arm": "R-label", "seeds": [7],
           "arms": [{"name": "fake", "system_id": "fake-sys", "program_dir": prog, "program_sha256": tree_sha(staged_prog), "program_include": inc,
                     "argv": [sys.executable, "-I", "-B", "{program}/arm.py"]}],
           "budget": {"wall_seconds": 60, "cpu_seconds": 60, "memory_bytes": 2 << 30, "tokens": 100000, "usd": 1.0,
                      "reference_queries": 0},
           "llm": {"port": 18089, "providers": {
               "stub-a": {"kind": "stub", "shape": "anthropic", "key_env": "SECRET_PROVIDER_KEY",
                          "models": {"m-a": {"in_per_mtok": 3.0, "out_per_mtok": 15.0}}},
               "stub-o": {"kind": "stub", "shape": "openai", "models": {"m-o": {"in_per_mtok": 1.0, "out_per_mtok": 2.0}}}}},
           "tools": ["python3", "sh", "grep"], "system_ro": list(v1.SYSTEM_RO) + [os.path.dirname(os.path.dirname(os.path.realpath(sys.executable)))],
           "env": {"FORBIDDEN_TRY": os.path.join(eng, "secret", "key.txt"),
                   "HOST_TESTS_TRY": os.path.join(prog, "tests", "fixture.txt")},
           "arm_path": os.path.dirname(sys.executable) + ":/usr/local/bin:/usr/bin:/bin",
           "forbid": {"names": ["k1_posthoc"]}, "workspace_parent": base, "provenance": True,
           "decisive": False}
    root = os.geteuid() == 0
    cpath = os.path.join(base, "run.json")
    with open(cpath, "w") as f:
        json.dump(cfg, f)
    hroot = os.path.join(base, "harness")
    os.makedirs(hroot)

    # 1. interface adapter: R-label lists labels and tests_docs, never spec; the spec is not mounted
    m = interface_manifest(engine, "R-label", cfg["budget"], ["python3"])
    assert sorted(m["references"]) == ["labels", "tests_docs"], m["references"]
    ro, hidden = interface_mounts(engine, "R-label")
    assert os.path.join(eng, "refs", "spec", "ref.txt") in hidden and not check_leaks(ro, hidden)
    assert check_leaks([eng], hidden)  # a root that contains a disallowed reference is a leak
    assert sorted(interface_manifest(engine, "R-none", cfg["budget"], [])["references"]) == ["tests_docs"]

    # 2. a full run
    rc, logdir = run(cpath, "fake", hroot)
    s = json.load(open(os.path.join(logdir, "summary.json")))
    rep = json.load(open(os.path.join(logdir, "out", "report.json")))
    assert rc == 0 and s["verdict"] == "finished" and s["rc"] == 0, (s, open(os.path.join(logdir, "arm_output.txt")).read())
    assert rep["refs"] == ["labels", "tests_docs"] and rep["ref_labels"] == "reference labels"
    assert rep["projections"] == {"in0": "A", "in1": "B", "in2": "unknown"}, rep
    assert rep["forbidden"] == "blocked" and rep["net"] == "none", rep  # not mounted; no network
    # the program's tests/ is neither copied into the jail nor readable at its host path (the repository is not mounted)
    assert rep["program_files"] == ["arm.py"] and rep["host_tests"] == "blocked", rep
    assert include_match("m1.py", "*.py") and not include_match("tests/test_m1.py", "*.py")
    assert include_match("tests/test_m1.py", "tests/*.py") and not include_match("LOCK.txt.bak", "LOCK.txt")
    assert rep["llm"] == [200, 200] and rep["env_has_key"] is False, rep
    assert s["llm"]["calls"] == 2 and set(s["llm"]["by_provider"]) == {"stub-a", "stub-o"}
    calls = [json.loads(x) for x in open(os.path.join(logdir, "llm_calls.jsonl"))]
    assert all(c["model_returned"].endswith("-stub-20261129") for c in calls) and calls[1]["stream_options_injected"]
    if os.geteuid() == 0:
        assert rep["uid"] == 65534, rep
    ok, entries, problems = SteeringLog.verify(os.path.join(logdir, "steering.jsonl"))
    assert ok and [e["kind"] for e in entries] == ["start", "interface_roots", "end"], problems
    assert sorted(entries[0]["data"]["tools"]) == ["grep", "python3", "sh"]
    prov = json.load(open(os.path.join(logdir, "provenance.json")))
    by = {e["path"]: e for e in prov["entries"]}
    for r in rows:
        assert by[r["path"]]["class"] == "interface" and by[r["path"]]["sha256"] == sha_file(r["path"]), r
    assert by[os.path.join(eng, "refs", "labels", "ref.txt")]["class"] == "interface"
    assert any(e["class"] == "arm_program" and e["path"].endswith("/program/arm.py") for e in prov["entries"])
    assert any(e["class"] == "system_generated" and e["path"].endswith("/out/report.json") and "write" in e["ops"]
               for e in prov["entries"])
    assert by[os.path.join(eng, "secret", "key.txt")]["opened"] is False  # attempted, failed: listed, not valid-breaking
    ab = by["/etc/passwd"]  # /etc is not mounted: a failed open there is absent, not a researcher_authored flag
    assert ab["opened"] is False and ab["class"] == "absent" and ab["attempted_class"] == "researcher_authored", ab
    assert not any(e["class"] == "researcher_authored" and not e["opened"] for e in prov["entries"])
    assert prov["valid"] and prov["trace_complete"], prov["problems"]
    assert s["invalid_reasons"] == ["not a decisive configuration (development run)"], s["invalid_reasons"]
    # the same run, decisive and without the llm section, is valid (as root); with the llm section it is refused
    if root:
        cfg_d = dict(cfg, run_id="selftest-decisive", decisive=True)
        cfg_d.pop("llm")
        cd = os.path.join(base, "run_d.json")
        json.dump(cfg_d, open(cd, "w"))
        rcd, logdir_d = run(cd, "fake", hroot)
        sd = json.load(open(os.path.join(logdir_d, "summary.json")))
        assert rcd == 0 and sd["valid"], sd["invalid_reasons"]
        cfg_l = dict(cfg, run_id="selftest-decisive-llm", decisive=True)
        cl = os.path.join(base, "run_l.json")
        json.dump(cfg_l, open(cl, "w"))
        assert run(cl, "fake", hroot)[0] == 3
    led = [json.loads(x) for x in open(os.path.join(hroot, "ledger.jsonl"))]
    assert [x["kind"] for x in led[:2]] == ["start", "end"] and led[1]["steering_head"] == s["steering_head"]

    # 3. a file the arm reads from a root that is mounted but neither interface nor platform is researcher_authored,
    #    and the run is invalid
    cfg2 = dict(cfg, run_id="selftest-prov", visible_roots=[os.path.join(eng, "secret")])
    c2 = os.path.join(base, "run2.json")
    json.dump(cfg2, open(c2, "w"))
    rc, logdir2 = run(c2, "fake", hroot)
    s2 = json.load(open(os.path.join(logdir2, "summary.json")))
    rep2 = json.load(open(os.path.join(logdir2, "out", "report.json")))
    assert rep2["forbidden"] == "read" and not s2["valid"], s2
    assert s2["provenance"]["researcher_authored"] == [os.path.join(eng, "secret", "key.txt")], s2["provenance"]

    # 3b. a file planted in the workspace during the run (not written by the arm) is researcher_authored (B3). The plant waits for the fake arm's own start signal: no sleep.
    cfg_p = dict(cfg, run_id="selftest-plant", env=dict(cfg["env"], ARM_SLEEP="3", PLANT_READ="{workspace}/scratch/planted.txt"))
    cp = os.path.join(base, "run_p.json")
    json.dump(cfg_p, open(cp, "w"))
    resp = {}
    thp = threading.Thread(target=lambda: resp.update(r=run(cp, "fake", hroot)))
    thp.start()

    def workspace_of(prefix):
        deadline = time.time() + 60
        while time.time() < deadline:
            for x in os.listdir(os.path.join(hroot, "runs")):
                rj = os.path.join(hroot, "runs", x, "run.json")
                if x.startswith(prefix) and os.path.exists(rj):
                    return json.load(open(rj))["workspace"]
            time.sleep(0.05)
        raise AssertionError("no run.json for " + prefix)
    wsp = workspace_of("selftest-plant")
    started = os.path.join(wsp, "out", "started")
    deadline = time.time() + 120
    while not os.path.exists(started) and time.time() < deadline:
        time.sleep(0.05)
    assert os.path.exists(started), "the fake arm never signalled that it started"
    with open(os.path.join(wsp, "scratch", "planted.txt"), "w") as f:
        f.write("planted")
    os.chmod(os.path.join(wsp, "scratch", "planted.txt"), 0o644)
    thp.join()
    sp = json.load(open(os.path.join(resp["r"][1], "summary.json")))
    repp = json.load(open(os.path.join(resp["r"][1], "out", "report.json")))
    assert repp["planted"] == "planted" and not sp["valid"], sp
    assert sp["provenance"]["researcher_authored"] == [os.path.join(wsp, "scratch", "planted.txt")], sp["provenance"]

    # 3c. a file that appears in the workspace before the arm starts is refused, not classified (preflight delayed so the plant lands first; the plant waits only for run.json)
    cfg_e = dict(cfg, run_id="selftest-early", selftest_preflight_delay=2)
    ce = os.path.join(base, "run_e.json")
    json.dump(cfg_e, open(ce, "w"))
    rese = {}
    the = threading.Thread(target=lambda: rese.update(r=run(ce, "fake", hroot)))
    the.start()
    wse = workspace_of("selftest-early")
    with open(os.path.join(wse, "scratch", "early.txt"), "w") as f:
        f.write("early")
    the.join()
    assert rese["r"][0] == 3, rese
    assert "unexpected file before arm start" in open(os.path.join(rese["r"][1], "events.jsonl")).read()

    # 4. a steering message during the run, and a restart of the same run id, both invalidate
    cfg3 = dict(cfg, run_id="selftest-steer", env=dict(cfg["env"], ARM_SLEEP="3"))
    c3 = os.path.join(base, "run3.json")
    json.dump(cfg3, open(c3, "w"))
    res = {}
    th = threading.Thread(target=lambda: res.update(r=run(c3, "fake", hroot)))
    th.start()
    deadline = time.time() + 20
    target = None
    while time.time() < deadline and target is None:
        for x in os.listdir(os.path.join(hroot, "runs")):
            if x.startswith("selftest-steer") and os.path.exists(os.path.join(hroot, "runs", x, "steering.jsonl")):
                target = os.path.join(hroot, "runs", x)
        time.sleep(0.1)
    time.sleep(1.0)
    steer_message(target, "please look at file X")
    th.join()
    s3 = json.load(open(os.path.join(res["r"][1], "summary.json")))
    rep3 = json.load(open(os.path.join(res["r"][1], "out", "report.json")))
    assert not s3["valid"] and any("intervention: message" in x for x in s3["invalid_reasons"]), s3
    assert rep3["inbox"] == ["000003.json"], rep3  # seq 1 start, 2 interface_roots, 3 the message
    rc, logdir4 = run(c3, "fake", hroot)  # the same run id again
    s4 = json.load(open(os.path.join(logdir4, "summary.json")))
    assert not s4["valid"] and any("restart" in x for x in s4["invalid_reasons"]), s4["invalid_reasons"]

    # 5. preflight refuses a run whose disallowed reference sits inside a mounted root
    eng2 = dict(engine, inputs_root=eng)
    e2 = os.path.join(base, "engine2.json")
    json.dump(eng2, open(e2, "w"))
    cfg5 = dict(cfg, run_id="selftest-leak", engine=e2, engine_sha256=sha_file(e2))
    c5 = os.path.join(base, "run5.json")
    json.dump(cfg5, open(c5, "w"))
    rc5, _ = run(c5, "fake", hroot)
    assert rc5 == 3

    # 6. the trace parser on hand-written lines (resumed calls, relative paths, the pre-chroot part skipped)
    tp = os.path.join(base, "t.txt")
    with open(tp, "w") as f:
        f.write('10 openat(AT_FDCWD</h>, "/etc/host-only", O_RDONLY) = 3</etc/host-only>\n'
                '10 chroot("/J") = 0\n'
                '10 openat(AT_FDCWD</J/w>, "rel.txt", O_RDONLY <unfinished ...>\n'
                '11 execve("/usr/bin/x", ["x"], 0x1 /* 1 vars */) = 0\n'
                '10 <... openat resumed>) = 4</J/w/rel.txt>\n'
                '11 openat(AT_FDCWD</J/w>, "missing", O_RDONLY) = -1 ENOENT (No such file or directory)\n'
                '11 openat(AT_FDCWD</J/w>, "o.txt", O_WRONLY|O_CREAT|O_TRUNC, 0644) = 5</J/w/o.txt>\n')
    ev = parse_trace(tp, "/J")
    assert [(e[1], e[2], e[3], e[4]) for e in ev] == [("exec", "/usr/bin/x", True, False), ("file", "/w/rel.txt", True, False),
                                                      ("file", "/w/missing", False, False), ("file", "/w/o.txt", True, True)], ev
    t = Trace(tp, "/J")
    assert not t.complete  # no exit line for the root pid: incomplete (B2)
    with open(tp, "a") as f:
        f.write('11 io_uring_setup(8, 0x7ff) = 3\n'
                '12 openat(AT_FDCWD</J/w>, "/proc/1/root/etc/shadow", O_RDONLY) = 3</etc/shadow>\n'
                '10 +++ exited with 0 +++\n')
    t = Trace(tp, "/J")
    assert t.complete and t.forbidden == ["io_uring_setup by pid 11"]
    assert t.events[-1][2:4] == ("file", "/etc/shadow") and t.events[-1][7] is True  # resolved outside the root
    ctx = {"interface": [], "program": [], "workspace_rw": ["/w"], "staged": {}, "platform": ["/usr"], "extra": []}
    assert classify("/proc/1/root/etc/passwd", ctx) == "researcher_authored"
    assert classify("/proc/self/status", ctx) == "system_generated"
    assert classify("/w/new.txt", ctx) == "researcher_authored" and classify("/w/new.txt", ctx, created=True) == "system_generated"
    _word_gate_self_test(base)
    _strip_and_system_id_self_test(base, cfg, hroot)
    print("harness v2 self-test: ok (adapter, run as uid %s, LLM relay, provenance, steering, restart, leak check, "
          "word gate, stripper, system ids)"
          % ("65534" if os.geteuid() == 0 else os.geteuid()))
    if not os.environ.get("H2_KEEP"):
        shutil.rmtree(base, ignore_errors=True)
    return 0


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["--jail2"]:
        return jail2(argv[1], argv[3:])
    if argv[:1] == ["--enter"]:
        return enter(argv[1], argv[2], argv[4:])
    if argv[:1] == ["--self-test"]:
        return self_test()
    ap = argparse.ArgumentParser()
    sub = ap.add_subparsers(dest="cmd", required=True)
    r = sub.add_parser("run")
    r.add_argument("--config", required=True)
    r.add_argument("--arm", required=True)
    r.add_argument("--seed-index", type=int, default=0)
    r.add_argument("--harness-root", default=os.environ.get("HARNESS_ROOT", "/var/lib/arm-harness"))
    s = sub.add_parser("steer")
    s.add_argument("--logdir", required=True)
    s.add_argument("--message", required=True)
    i = sub.add_parser("interface")
    i.add_argument("--engine", required=True)
    i.add_argument("--reference-arm", required=True, choices=sorted(DEFAULT_ARM_REFERENCES))
    i.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    if a.cmd == "run":
        os.makedirs(a.harness_root, mode=0o700, exist_ok=True)
        return run(a.config, a.arm, a.harness_root, a.seed_index)[0]
    if a.cmd == "steer":
        print(json.dumps(steer_message(a.logdir, a.message), sort_keys=True))
        return 0
    if a.cmd == "interface":
        e, _ = load_engine(a.engine)
        with open(a.out, "w") as f:
            json.dump(interface_manifest(e, a.reference_arm, {}, e.get("tools", [])), f, indent=1, sort_keys=True)
        return 0
    return 2


if __name__ == "__main__":
    sys.exit(main())
