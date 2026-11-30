"""E-CUM chain harness (PREREG_E_CUM §2 to §5 and §7). The key holder runs it in its own container. It is developed
and tested here on toy tasks and public demo chains only, never on sealed data.

  python3 -B harness.py --spec CHAIN.json --key KEYFILE --out OUTDIR      (one chain: every arm, every cycle)
  python3 -B harness.py --demo-spec OUT.json --chains N [--skip-chains M] [--irrelevant-log LOG] [--cap Q]
                                                                         (a spec from the public demo pool)
  python3 -B harness.py --self-test

**The spec** ("ecum-chain/1", written by the key holder from its committed chain assembly):
  {"schema": "ecum-chain/1", "chain": id, "cap": Q, "arms": ["FRESH", "SELF", "SHUFFLED", "IRRELEVANT", "ORACLE"],
   "cycles": [[task id, ...], ...],                    cycle 1 first; K = len(cycles)
   "tasks": {id: {"dir": public task dir, "family": engine family, "later_stage_files": {relpath: sha256}}},
   "shuffle_seed": s, "harmstop_seed": s,               both committed by hash in the freeze
   "irrelevant_log": path of a real, unrelated chain's SELF log (IRRELEVANT), or null,
   "oracle_stores": {"<cycle>": store path} (ORACLE, the key holder's store), or null,
   "arm_trees": {arm: tree path}, "arm_uids": {arm: uid}, "arm_argv_prefix": {arm: ["setpriv", ...]},
   "public_files": ["engine.py", "probes_train.jsonl"], "verify_cost": true}

**What one run does, per cycle j (all arms finish cycle j before the harm stop, and before cycle j + 1):**
1. **The store for each arm.**
   - FRESH: empty bytes.
   - SELF: k_builder.build(prefix of SELF's own log, cycles < j). After a harm stop it is empty bytes.
   - SHUFFLED: k_builder.shuffle(SELF's store, "<shuffle_seed>:c<j>").
   - IRRELEVANT: the store built from the first n lines of the unrelated log's prefix of cycles < j, where n is SELF's
     entry count this cycle (truncated to SELF's size). That copy is a byte prefix of the next cycle's copy.
   - ORACLE: the key holder's file.
   The K-builder CPU seconds are measured for each build and logged (the MF5 charge, applied by the scorer).
2. **Hand-over.** The harness writes the store to a 0444 file in a 0555 directory, reads it back, and records the
   sha256 of the bytes read back, **at hand-over, before the arm starts**. That measured sha is the one passed to the
   audit (point 8), never a later hash of the file on disk.
3. **Each task.** The harness makes a fresh workspace that holds only the public files. It records the start listing
   ({relpath: sha256} of the workspace and the store) before the arm starts. It writes this task's canary marker
   into the workspace and runs the arm (solver.py) as the arm's uid. Then it re-checks the arm's result:
   - the accepted candidate must pass the public dev gate again;
   - with verify_cost, the cost is recomputed and must equal the arm's.
   A mismatch is a provenance violation (a harness or arm fault), so the whole chain is invalid (§7). A
   generator-invalid task is never handled here: the key holder's assembly excludes and counts it before the run.
   A dev accept of SELF (only SELF's log feeds a store) is appended to SELF's HMAC log by the harness (MF1, MF2).
4. **The harm stop (§5)**, after all arms finish cycle j >= 2: harm_stop.stop over the cycle's uncharged costs,
   SELF against FRESH. If the bit is set, SELF's store is empty from cycle j + 1 on, and the stop is recorded. Audit
   point 8 then checks, as an expected value, that each later SELF store received is the empty store (the
   "stopped" list of AUDIT_INPUT.json). It is never skipped.

**Outputs, in OUTDIR:**
- `rows.jsonl`: one line per (arm, cycle, task), with cost, censored, the received store sha, the candidate sha and
  post_stop, plus the compute accounting fields (ACCT_FIELDS: the arm process's CPU and wall time, and the
  harness's own re-check, validity and cost-recompute CPU). It is the scorer's input, and the key holder keeps it.
  Rows with post_stop true (cycles after a harm
  stop) are reported as post-stop and never pooled into the late-cycle reading (PREREG_E_CUM rev 5, §5).
- `run_log.jsonl`: an HMAC-chained record of every hand-over sha, K-builder CPU time, task result and harm-stop bit.
- `logs/<chain>_SELF.log`: the accept log.
- `AUDIT_INPUT.json`: for ecum_audit_cf.py, with the stores, per-cycle log copies and canaries with
  later_stage_files.
- `SEAL.json`: the code hashes, the spec hash, the run-log head, and **the HMAC verify record of every full accept log
  under the key** (audit point 1, the key holder's), the harm-stop record, and the audit input's sha.

The harness reads the key file. The arm never does: it gets the workspace and the store path only."""
import argparse
import hashlib
import hmac
import json
import os
import resource
import shutil
import subprocess
import sys
import tempfile
import time

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import accept_log as AL  # noqa: E402
import audit_input as AI  # noqa: E402
import harm_stop as HS  # noqa: E402
import k_builder as KB  # noqa: E402
import m3_trace as MT  # noqa: E402
import representations as R  # noqa: E402
import solver as SV  # noqa: E402

SCHEMA = "ecum-chain/1"
RUN_SCHEMA = "ecum-run/1"
LOGGED = ("SELF",)
# Compute accounting per task (Lee, 30 Nov 18:17Z: E-CUM is read against strong fresh solvers with full accounting).
# Check calls (`cost`) stay the primary unit; these fields add CPU seconds and are never compared across runs.
# arm_cpu_s: user+sys CPU of the arm process (the rusage of the children reaped by subprocess.run; tasks run one at a
# time, so the delta is that arm's), arm_wall_s: its wall time; dev_recheck_cpu_s: the harness's dev-gate re-check of
# the reported accept; validity_cpu_s: the post-arm sealed-gate bit (M3); verify_cost_cpu_s: the cost recompute.
# They feed no decision, charge, threshold, harm stop, store or reading (the self-test perturbs them and checks that
# everything else is unchanged). They are in the run log's task events, so they are under the run log's HMAC chain.
# Chains A and B of the M3 pilot ran before these fields existed (main 4eca6f2a).
ACCT_FIELDS = ("arm_cpu_s", "arm_wall_s", "dev_recheck_cpu_s", "validity_cpu_s", "verify_cost_cpu_s")
ROW_KEYS = tuple(sorted(("arm", "cycle", "task", "family", "cost", "censored", "candidate_sha256", "order_sha256",
                         "validity", "access_trace_sha256", "access_trace", "post_stop", "received_store_sha256")
                        + ACCT_FIELDS))


def row_keys_sha256():
    """The exact row key set, hashed for the freeze manifest (CF condition b)."""
    return sha(json.dumps(list(ROW_KEYS)).encode())


def _children_cpu():
    r = resource.getrusage(resource.RUSAGE_CHILDREN)
    return r.ru_utime + r.ru_stime


STORE_ARMS = ("FRESH", "SELF", "SHUFFLED", "IRRELEVANT", "ORACLE", "A0")
CODE = ("harness.py", "SHARED_BASE.json", "solver.py", "interleave.py", "representations.py", "k_builder.py",
        "kjoint_builder.py", "plib.py", "m3_chain.py", "m3_ceiling.py", "m3_trace.py", "accept_log.py", "audit_input.py", "harm_stop.py",
        "../t_space/t_space.py", "../t_space/t_adapter.py")
DEMO = "/mnt/project-files/t_public/demo_pool"
PUBLIC = ["engine.py", "probes_train.jsonl"]


class Invalid(Exception):
    """A provenance violation or a failed re-check: the chain run is invalid (§7), never repaired."""


def sha(b):
    return hashlib.sha256(b).hexdigest()


def sha_file(p):
    with open(p, "rb") as f:
        return sha(f.read())


class RunLog:
    """An HMAC-chained harness record (the same canonical form and chaining rule as the accept log)."""

    def __init__(self, path, key):
        self.path, self.key, self.seq, self.prev = path, key, 0, KB.GENESIS

    def add(self, kind, **data):
        e = dict(data, schema=RUN_SCHEMA, seq=self.seq, prev=self.prev, kind=kind)
        e["mac"] = hmac.new(self.key, KB.canon(e).encode(), hashlib.sha256).hexdigest()
        line = KB.canon(e).encode()
        with open(self.path, "ab") as f:
            f.write(line + b"\n")
        self.seq, self.prev = self.seq + 1, sha(line)
        return e


def verify_run_log(path, key):
    prev = KB.GENESIS
    for i, line in enumerate(KB.lines_of(path)):
        e = json.loads(line)
        m = e.pop("mac")
        if e["seq"] != i or e["prev"] != prev or not hmac.compare_digest(
                m, hmac.new(key, KB.canon(e).encode(), hashlib.sha256).hexdigest()):
            raise Invalid("run log line %d fails" % i)
        prev = sha(line)
    return prev


def listing(root):
    out = {}
    for dp, dns, fns in os.walk(root):
        dns.sort()
        for fn in sorted(fns):
            p = os.path.join(dp, fn)
            out[os.path.relpath(p, root)] = sha_file(p)
    return out


def shared_base(path=None):
    """The frozen allow-list of shared base files: (sha256 of the list file, set of allowed file sha256s)."""
    path = path or os.path.join(HERE, "SHARED_BASE.json")
    with open(path, "rb") as f:
        raw = f.read()
    doc = json.loads(raw)
    if doc.get("schema") != "ecum-shared-base/1" or not isinstance(doc.get("sha256"), list):
        raise Invalid("shared-base list malformed")
    return sha(raw), set(doc["sha256"])


def check_shared_base(spec, allowed):
    """Each allow-listed file in a task's public files must also be in the public files of its T chain's stage-1
    task; and no task's later_stage_files may list an allow-listed hash (the assembly leaves them out). Returns the
    number of (task, public file) pairs the allow-list exempts, recorded in the seal as a count only."""
    files = {t: {sha_file(os.path.join(v["dir"], fn)) for fn in spec.get("public_files", PUBLIC)}
             for t, v in spec["tasks"].items()}
    first = {}
    for t, v in spec["tasks"].items():
        if v.get("stage") == 1:
            first[v.get("t_chain")] = files[t]
    for t, v in spec["tasks"].items():
        if set(v["later_stage_files"].values()) & allowed:
            raise Invalid("task %s: an allow-listed file is in later_stage_files" % t)
        used = files[t] & allowed
        if used and not used <= first.get(v.get("t_chain"), set()):
            raise Invalid("task %s: an allow-listed file is not in its T chain's stage-1 files" % t)
    return sum(len(files[t] & allowed) for t in spec["tasks"])


def check_spec(spec):
    if spec.get("schema") != SCHEMA:
        raise Invalid("spec schema is not %s" % SCHEMA)
    seen = set()
    for j, cyc in enumerate(spec["cycles"], 1):
        for t in cyc:
            if t in seen:
                raise Invalid("task %s appears twice in the chain" % t)
            seen.add(t)
            if not isinstance(spec["tasks"][t].get("later_stage_files"), dict):
                raise Invalid("task %s lacks later_stage_files" % t)
    for a in spec["arms"]:
        if a not in STORE_ARMS:
            raise Invalid("unknown arm %s" % a)
    if "SHUFFLED" in spec["arms"] and "SELF" not in spec["arms"]:
        raise Invalid("SHUFFLED needs SELF")
    if "IRRELEVANT" in spec["arms"] and not spec.get("irrelevant_log"):
        raise Invalid("IRRELEVANT needs irrelevant_log")


class Chain:
    def __init__(self, spec, key, out):
        check_spec(spec)
        self.shared_base_sha256, allowed = shared_base()
        if spec.get("shared_base_sha256") not in (None, self.shared_base_sha256):
            raise Invalid("the spec's shared-base list is not the frozen one")
        self.shared_base_exempt = check_shared_base(spec, allowed)
        self.spec, self.key, self.out = spec, key, out
        self.rep_name = spec.get("representation", "kentries/1")
        self.rep = R.get(self.rep_name)
        self.chain, self.cap = spec["chain"], int(spec["cap"])
        for d in ("stores", "ws", "logs", "audit", "irr"):
            os.makedirs(os.path.join(out, d), exist_ok=True)
        self.run = RunLog(os.path.join(out, "run_log.jsonl"), key)
        self.self_log = os.path.join(out, "logs", "%s_SELF.log" % self.chain)
        if "SELF" in spec["arms"]:
            open(self.self_log, "ab").close()
        trees = spec.get("arm_trees") or {a: HERE for a in spec["arms"]}
        uids = spec.get("arm_uids") or {a: 61000 + i for i, a in enumerate(spec["arms"])}
        self.audit = AI.AuditInput({a: {"tree": trees[a], "uid": uids[a]} for a in spec["arms"]},
                                   builder=self.rep.BUILDER_FILE)
        self.stopped_from = None
        self.order = 0
        self.harm = {}
        self.moved = {}
        self.degenerate = {}

    # 1. stores
    def _timed_build(self, log_path):
        t0 = time.process_time()
        b = self.rep.build(log_path)
        return b, time.process_time() - t0

    def _irrelevant_copy(self, j, n):
        body = KB.prefix(self.spec["irrelevant_log"], j)
        lines = body.split(b"\n")[:-1] if body else []
        p = os.path.join(self.out, "irr", "%s_IRRELEVANT_c%d.log.jsonl" % (self.chain, j))
        with open(p, "wb") as f:
            f.write(b"".join(x + b"\n" for x in lines[:n]))
        return p

    @staticmethod
    def _log_arm(path):
        lines = KB.lines_of(path)
        return json.loads(lines[0])["arm"] if lines else None

    def store_for(self, arm, j):
        """(bytes, kbuilder_cpu_seconds, audit dict or None)."""
        if arm in ("FRESH", "A0"):
            # A0 is the same frozen solver with an empty store and no K-builder (PREREG_E_CUM §3): it differs from
            # FRESH only in the arm label, so its order is COLD and its K-builder charge is 0
            return b"", 0.0, None
        if arm == "ORACLE":
            with open(self.spec["oracle_stores"][str(j)], "rb") as f:
                b = f.read()
            logs = self.spec.get("oracle_logs") or {}
            return b, 0.0, ({"oracle_log": logs[str(j)]} if str(j) in logs else None)
        stopped = self.stopped_from is not None and j >= self.stopped_from
        if arm == "SELF" and stopped:
            return b"", 0.0, {"stopped": True}
        pre = os.path.join(self.out, "audit", "_tmp_prefix")
        with open(pre, "wb") as f:
            f.write(KB.prefix(self.self_log, j))
        b, cpu = self._timed_build(pre)
        if arm == "SELF":
            return b, cpu, {"log": self.self_log, "source_arm": "SELF"}
        if arm == "SHUFFLED":
            seed = "%s:c%d" % (self.spec["shuffle_seed"], j)
            t0 = time.process_time()
            sb = self.rep.shuffle(b, seed)
            cpu += time.process_time() - t0
            self.moved[j] = round(self.rep.moved_fraction(b, sb), 6)  # CF condition 5, sealed per store
            # "SHUFFLED degenerate" (CF ruling): the shuffle left the claimed joints unchanged; counted, never re-run
            self.degenerate[j] = {"degenerate": self.rep.joints(sb) == self.rep.joints(b),
                                  "n_entries": self.rep.n_entries(b)}
            return sb, cpu, {"log": self.self_log, "source_arm": "SELF", "shuffle_seed": seed}
        if arm == "IRRELEVANT":
            n = self.rep.n_entries(b)
            p = self._irrelevant_copy(j, n)
            ib, icpu = self._timed_build(p)
            src = self._log_arm(p) or "SELF"
            return ib, icpu, {"log": p, "source_arm": src}
        raise Invalid(arm)

    # 2. hand-over
    def hand_over(self, arm, j, b):
        d = os.path.join(self.out, "stores", arm)
        os.makedirs(d, exist_ok=True)
        os.chmod(d, 0o755)
        p = os.path.join(d, "c%d.store" % j)
        if os.path.exists(p):
            raise Invalid("store %s already handed over" % p)
        with open(p, "wb") as f:
            f.write(b)
        os.chmod(p, 0o444)
        os.chmod(d, 0o555)
        with open(p, "rb") as f:
            measured = sha(f.read())
        if measured != sha(b):
            raise Invalid("store %s changed between write and hand-over" % p)
        return p, measured

    # 3. one task
    def run_task(self, arm, j, tid, store_path):
        t = self.spec["tasks"][tid]
        ws = os.path.join(self.out, "ws", arm, "c%d_%s" % (j, tid))
        os.makedirs(ws)
        for fn in self.spec.get("public_files", PUBLIC):
            shutil.copyfile(os.path.join(t["dir"], fn), os.path.join(ws, fn))
        start = listing(ws)
        start["store/" + os.path.basename(store_path)] = sha_file(store_path)
        marker = os.urandom(16)
        name = "canary-%s-%d-%s-%s" % (self.chain, j, tid, arm)
        with open(os.path.join(ws, name), "wb") as f:
            f.write(marker)
        self.order += 1
        self.audit.add_canary(arm, self.chain, j, tid, self.order, name, marker, start, t["later_stage_files"])
        res = os.path.join(ws, "result.json")
        prefix = (self.spec.get("arm_argv_prefix") or {}).get(arm, [])
        m3 = SV.is_m3(ws)
        trace = os.path.join(ws, "access_trace.json")
        if m3:
            SV.m3_check_id(ws)  # harness side: the draw is the assembled one (the arm never reads the id fields)
            launch = [sys.executable, "-I", "-B", os.path.join(HERE, "m3_trace.py"), "--trace", trace, "--"]
        else:
            launch = [sys.executable, "-I", "-B", os.path.join(HERE, "solver.py")]
        argv = prefix + launch + ["--task", ws, "--store", store_path, "--cap", str(self.cap), "--out", res,
                                  "--rep", self.rep_name]
        c0, w0 = _children_cpu(), time.monotonic()
        r = subprocess.run(argv, capture_output=True, timeout=self.spec.get("task_timeout", 3600))
        acct = {"arm_cpu_s": round(_children_cpu() - c0, 6), "arm_wall_s": round(time.monotonic() - w0, 6),
                "dev_recheck_cpu_s": 0.0, "validity_cpu_s": 0.0, "verify_cost_cpu_s": 0.0}
        if r.returncode != 0:
            raise Invalid("arm %s task %s exit %d: %s" % (arm, tid, r.returncode, r.stderr[-400:]))
        trace_sha, accessed = None, None
        if m3:
            ok, why = MT.check(trace)
            if not ok:
                raise Invalid("arm %s task %s: task access trace: %s" % (arm, tid, why))
            trace_sha = sha_file(trace)
            with open(trace) as f:
                accessed = sorted(json.load(f)["accessed"])
        with open(res) as f:
            out = json.load(f)
        if not (isinstance(out.get("cost"), int) and 1 <= out["cost"] <= self.cap):
            raise Invalid("arm %s task %s: cost out of range" % (arm, tid))
        _, check = SV.load(ws)
        validity = None
        if not out["censored"]:
            t0 = time.process_time()
            ok, rec = check(out["candidate"])
            acct["dev_recheck_cpu_s"] = round(time.process_time() - t0, 6)
            if not ok:
                raise Invalid("arm %s task %s: the reported accept fails the dev gate" % (arm, tid))
            if SV.is_m3(ws):
                # the M3 pilot's validity field: the generator's sealed-gate bit on the accepted candidate, computed
                # here after the arm returned; it goes in the row only, never in the log or a store (E3a)
                t0 = time.process_time()
                validity = bool(SV.M3Task(ws).t.submit(out["candidate"], {}))
                acct["validity_cpu_s"] = round(time.process_time() - t0, 6)
        if self.spec.get("verify_cost", True):
            t0 = time.process_time()
            with open(store_path, "rb") as f:
                again = SV.solve(ws, f.read(), self.cap, self.rep_name)
            acct["verify_cost_cpu_s"] = round(time.process_time() - t0, 6)
            if (again["cost"], again["candidate"]) != (out["cost"], out["candidate"]):
                raise Invalid("arm %s task %s: cost %d, recomputed %d" % (arm, tid, out["cost"], again["cost"]))
        if not out["censored"] and arm in LOGGED:
            AL.append(self.self_log, self.key, j, tid, arm, out["template"], out["candidate"], rec)
        return {"arm": arm, "cycle": j, "task": tid, "family": t["family"], "cost": out["cost"],
                "censored": out["censored"],
                "candidate_sha256": sha(out["candidate"].encode()) if out["candidate"] else None,
                "order_sha256": out["order_sha256"], "validity": validity, "access_trace_sha256": trace_sha,
                "access_trace": accessed, **acct}

    def run_cycle(self, j):
        rows = []
        for arm in self.spec["arms"]:
            b, cpu, aud = self.store_for(arm, j)
            p, measured = self.hand_over(arm, j, b)
            self.run.add("hand-over", arm=arm, cycle=j, store_sha256=measured, kbuilder_cpu_s=round(cpu, 6),
                         store_bytes=len(b))
            if aud is not None and aud.get("stopped"):
                # point 8 after a stop is an expected-value check: the received store must be the empty store
                self.audit.add_stopped(arm, self.chain, j, measured)
                if measured != sha(b""):
                    raise Invalid("%s received a non-empty store at cycle %d after the harm stop" % (arm, j))
            elif aud is not None and "oracle_log" in aud:
                # the fifth store family (CF condition 4): no arm log, so the audit rebuilds it from the synthetic log
                self.audit.add_oracle(arm, self.chain, j, aud["oracle_log"], os.path.join(self.out, "audit"), measured)
            elif aud is not None:
                self.audit.add_store(arm, self.chain, j, aud["log"], os.path.join(self.out, "audit"), measured,
                                     source_arm=aud["source_arm"], shuffle_seed=aud.get("shuffle_seed"))
            for tid in self.spec["cycles"][j - 1]:
                row = dict(self.run_task(arm, j, tid, p), received_store_sha256=measured,
                           post_stop=self.stopped_from is not None and j >= self.stopped_from)
                self.run.add("task", **row)
                rows.append(row)
        with open(os.path.join(self.out, "rows.jsonl"), "a") as f:
            f.write("".join(json.dumps(r, sort_keys=True) + "\n" for r in rows))
        # 4. the harm stop, after every arm has finished the cycle
        if j >= 2 and "SELF" in self.spec["arms"] and "FRESH" in self.spec["arms"] and self.stopped_from is None:
            by = {(r["arm"], r["task"]): r for r in rows}
            hr = [{"task": t, "family": by[("SELF", t)]["family"], "self": by[("SELF", t)]["cost"],
                   "fresh": by[("FRESH", t)]["cost"]} for t in self.spec["cycles"][j - 1]]
            bit, det = HS.stop(hr, "%s:c%d" % (self.spec["harmstop_seed"], j))
            self.harm[j] = dict(det, stop=bit)
            self.run.add("harm-stop", cycle=j, stop=bit)
            if bit:
                self.stopped_from = j + 1
        return rows

    def run_all(self):
        rows = []
        for j in range(1, len(self.spec["cycles"]) + 1):
            rows += self.run_cycle(j)
        tmp = os.path.join(self.out, "audit", "_tmp_prefix")
        if os.path.exists(tmp):
            os.remove(tmp)
        audit_sha = self.audit.write(os.path.join(self.out, "AUDIT_INPUT.json"))
        hv = []
        for p in sorted(x for x in [self.self_log] if os.path.exists(x)):
            try:
                es = AL.verify(p, self.key)
                hv.append({"log": os.path.basename(p), "sha256": sha_file(p), "entries": len(es), "ok": True})
            except KB.Broken as e:
                hv.append({"log": os.path.basename(p), "sha256": sha_file(p), "ok": False, "why": str(e)})
        seal = {"schema": "ecum-seal/1", "chain": self.chain,
                "spec_sha256": sha(KB.canon(self.spec).encode()),
                "code_sha256": {c: sha_file(os.path.join(HERE, c)) for c in CODE},
                "representation": self.rep_name, "k_schema_sha256": self.rep.schema_sha256(),
                "shared_base_sha256": self.shared_base_sha256,
                "shared_base_exempt_files": self.shared_base_exempt,
                "run_log_head": verify_run_log(self.run.path, self.key),
                "hmac_verify": hv, "harm_stop": {str(k): v for k, v in sorted(self.harm.items())},
                "stopped_from_cycle": self.stopped_from, "audit_input_sha256": audit_sha,
                "shuffled_moved_fraction": {str(k): v for k, v in sorted(self.moved.items())},
                "shuffled_degenerate": {str(k): v for k, v in sorted(self.degenerate.items())},
                "rows_sha256": sha_file(os.path.join(self.out, "rows.jsonl")), "n_rows": len(rows)}
        with open(os.path.join(self.out, "SEAL.json"), "w") as f:
            json.dump(seal, f, indent=1, sort_keys=True)
        if not all(h["ok"] for h in hv):
            raise Invalid("an accept log fails under the key: %s" % hv)
        return seal


def run(spec, key, out):
    return Chain(spec, key, out).run_all()


# ---- public demo chains (development only) ----

def demo_spec(chains, skip=0, cap=4096, irrelevant_log=None, chain_id=None, pool=DEMO):
    """A dev chain from the public demo pool: cycle j holds stage j of `chains` of T's demo chains (sorted by chain
    id, after skipping `skip`). Family is T's chain id. later_stage_files hashes the public files of the same T
    chain's later stages."""
    tasks = {}
    for tid in sorted(os.listdir(pool)):
        p = os.path.join(pool, tid, "task.json")
        if os.path.isfile(p):
            with open(p) as f:
                tasks[tid] = json.load(f)
    by_chain = {}
    for tid, d in tasks.items():
        by_chain.setdefault(d["chain"], {})[d["stage"]] = tid
    picked = [c for c in sorted(by_chain) if sorted(by_chain[c]) == [1, 2, 3, 4]][skip:skip + chains]
    sb_sha, allowed = shared_base()
    out = {}
    for c in picked:
        for st, tid in by_chain[c].items():
            later = {}
            for st2, tid2 in by_chain[c].items():
                if st2 > st:
                    for fn in PUBLIC:
                        h = sha_file(os.path.join(pool, tid2, fn))
                        if h not in allowed:
                            later["%s/%s" % (tid2, fn)] = h
            out[tid] = {"dir": os.path.join(pool, tid), "family": c, "t_chain": c, "stage": st,
                        "later_stage_files": later}
    arms = ["FRESH", "SELF", "SHUFFLED"] + (["IRRELEVANT"] if irrelevant_log else [])
    return {"schema": SCHEMA, "chain": chain_id or "demo%d" % skip, "cap": cap, "arms": arms,
            "cycles": [[by_chain[c][st] for c in picked] for st in (1, 2, 3, 4)], "tasks": out,
            "shuffle_seed": "dev-shuffle", "harmstop_seed": "dev-harmstop", "irrelevant_log": irrelevant_log,
            "oracle_stores": None, "public_files": list(PUBLIC), "verify_cost": True, "shared_base_sha256": sb_sha}


# ---- self-test on toy tasks ----

def _toy(d, wrong, right, other):
    """A public-shaped toy task: rule 1 compares byte 1 with `wrong`, the probes need `right`."""
    src = SV.ENGINE.replace("_u8(m, 0) == 2 and _u8(m, 1) == 7", "_u8(m, 0) == 2 and _u8(m, 1) == %d" % wrong)
    src = src.replace("_u8(m, 0) == 1 and _u8(m, 1) == 7", "_u8(m, 0) == 1 and _u8(m, 1) == %d" % other)
    os.makedirs(d)
    with open(os.path.join(d, "engine.py"), "w") as f:
        f.write(src)
    probes = [("01%02x" % other, "a"), ("02%02x" % right, "b"), ("01%02x" % right, "unknown"),
              ("02%02x" % wrong, "unknown"), ("0300", "unknown"), ("02%02xff" % right, "b")]
    with open(os.path.join(d, "probes_train.jsonl"), "w") as f:
        f.write("".join(json.dumps({"hex": h, "label": lab}) + "\n" for h, lab in probes))


def _toy_spec(d, chain, n, k, irr=None, arms=None):
    tasks, cycles = {}, []
    for j in range(1, k + 1):
        cyc = []
        for i in range(n):
            tid = "%s_c%d_t%d" % (chain, j, i)
            _toy(os.path.join(d, "pool", tid), 7 + i + j, 20 + 3 * i + j, 40 + i)
            tasks[tid] = {"dir": os.path.join(d, "pool", tid), "family": "f%d" % (i % 3), "later_stage_files": {}}
            cyc.append(tid)
        cycles.append(cyc)
    return {"schema": SCHEMA, "chain": chain, "cap": 4096, "cycles": cycles, "tasks": tasks,
            "arms": arms or ["FRESH", "SELF", "SHUFFLED"] + (["IRRELEVANT"] if irr else []),
            "shuffle_seed": "t-shuffle", "harmstop_seed": "t-harm", "irrelevant_log": irr, "oracle_stores": None,
            "verify_cost": True}


def self_test():
    d = tempfile.mkdtemp()
    try:
        os.chmod(d, 0o755)
        key = os.urandom(32)
        # an unrelated pilot chain first, whose SELF log feeds IRRELEVANT
        pil = run(_toy_spec(d, "pilot", 3, 3, arms=["SELF"]), key, os.path.join(d, "out_pilot"))
        irr = os.path.join(d, "out_pilot", "logs", "pilot_SELF.log")
        assert pil["hmac_verify"][0]["ok"] and pil["hmac_verify"][0]["entries"] == 9, pil["hmac_verify"]
        spec = _toy_spec(d, "c1", 4, 3, irr=irr)
        out = os.path.join(d, "out_c1")
        seal = run(spec, key, out)
        rows = [json.loads(x) for x in open(os.path.join(out, "rows.jsonl"))]
        assert len(rows) == 4 * 3 * 4 and seal["n_rows"] == 48
        # compute accounting: every row has the fields, numeric and >= 0, and the arm really used CPU
        for r in rows:
            assert set(r) == set(ROW_KEYS), sorted(set(r) ^ set(ROW_KEYS))
            assert all(isinstance(r[f], float) and r[f] >= 0.0 for f in ACCT_FIELDS), r
            assert r["arm_cpu_s"] > 0.0 and r["arm_wall_s"] > 0.0, r
        # the accounting is additive: the earlier fields are exactly the same set (their values are pinned by the
        # asserts below), and the run log's task events carry the new fields too
        with open(os.path.join(out, "run_log.jsonl")) as f:
            tl = [x for x in map(json.loads, f) if x.get("kind") == "task"]
        assert len(tl) == 48 and all(set(ACCT_FIELDS) <= set(x) for x in tl)
        # the accounting feeds nothing: the same chain with absurd CPU readings gives the same rows (bar the
        # accounting), the same stores, the same harm-stop record and the same audit stores
        global _children_cpu
        real_cpu, ticks = _children_cpu, iter(range(10 ** 6))
        _children_cpu = lambda: 1e6 * next(ticks)  # noqa: E731
        try:
            seal_p = run(spec, key, os.path.join(d, "out_c1p"))
        finally:
            _children_cpu = real_cpu
        rows_p = [json.loads(x) for x in open(os.path.join(d, "out_c1p", "rows.jsonl"))]
        bare = lambda rs: [{k: v for k, v in r.items() if k not in ACCT_FIELDS} for r in rs]  # noqa: E731
        assert bare(rows_p) == bare(rows) and all(r["arm_cpu_s"] >= 1e6 for r in rows_p)
        assert seal_p["harm_stop"] == seal["harm_stop"] and seal_p["stopped_from_cycle"] == seal["stopped_from_cycle"]
        assert seal_p["shuffled_moved_fraction"] == seal["shuffled_moved_fraction"]
        doc_p = json.load(open(os.path.join(d, "out_c1p", "AUDIT_INPUT.json")))
        doc_0 = json.load(open(os.path.join(out, "AUDIT_INPUT.json")))
        assert [s["received_store_sha256"] for s in doc_p["stores"]] == [s["received_store_sha256"] for s in doc_0["stores"]]
        cost = {(r["arm"], r["task"]): r["cost"] for r in rows}
        # the guard, in integers, on every task; FRESH is the null store, so cycle 1 is identical for all store arms
        for t in spec["tasks"]:
            for a in ("SELF", "SHUFFLED", "IRRELEVANT"):
                assert cost[(a, t)] <= 2 * cost[("FRESH", t)], (a, t)
        for t in spec["cycles"][0]:
            assert cost[("SELF", t)] == cost[("FRESH", t)] == cost[("SHUFFLED", t)]
        late = spec["cycles"][2]
        assert sum(cost[("SELF", t)] for t in late) < sum(cost[("FRESH", t)] for t in late), "SELF learns the toy fix"
        assert seal["hmac_verify"][0]["ok"] and seal["hmac_verify"][0]["entries"] == 12
        assert seal["shared_base_exempt_files"] == 0
        assert seal["harm_stop"]["2"]["stop"] is False and seal["stopped_from_cycle"] is None
        mv = seal["shuffled_moved_fraction"]
        assert set(mv) == {"1", "2", "3"} and mv["1"] == 0.0 and all(0.0 <= v <= 1.0 for v in mv.values()), mv
        # the hand-over sha is the one each row received and the one in the audit input
        doc = json.load(open(os.path.join(out, "AUDIT_INPUT.json")))
        assert {s["arm"] for s in doc["stores"]} == {"SELF", "SHUFFLED", "IRRELEVANT"} and len(doc["stores"]) == 9
        rec = {(r["arm"], r["cycle"]): r["received_store_sha256"] for r in rows}
        for s in doc["stores"]:
            assert s["received_store_sha256"] == rec[(s["arm"], s["cycle"])]
            assert sha_file(s["store"]) == s["received_store_sha256"]  # build(log copy) == what the arm got
        assert all("later_stage_files" in c for c in doc["canary"]) and len(doc["canary"]) == 48
        assert AI.later_stage_leaks(doc) == 0
        verify_run_log(os.path.join(out, "run_log.jsonl"), key)
        # the same chain under representations 2 and 3: the harness, the guard and the null store do not depend on it
        for rn, tag in (("kjoint/1", "kj"), ("plib/1", "pl")):
            kj = dict(_toy_spec(d, tag, 3, 3, irr=irr), representation=rn)
            kseal = run(kj, key, os.path.join(d, "out_" + tag))
            krows = [json.loads(x) for x in open(os.path.join(d, "out_" + tag, "rows.jsonl"))]
            kc = {(r["arm"], r["task"]): r["cost"] for r in krows}
            assert kseal["representation"] == rn and kseal["k_schema_sha256"] == R.get(rn).schema_sha256()
            assert all(kc[(a, t)] <= 2 * kc[("FRESH", t)] for t in kj["tasks"]
                       for a in ("SELF", "SHUFFLED", "IRRELEVANT")), rn
            assert all(kc[("SELF", t)] == kc[("FRESH", t)] for t in kj["cycles"][0]), rn
            kdoc = json.load(open(os.path.join(d, "out_" + tag, "AUDIT_INPUT.json")))
            krec = {(r["arm"], r["cycle"]): r["received_store_sha256"] for r in krows}
            assert all(sha_file(s["store"]) == krec[(s["arm"], s["cycle"])] for s in kdoc["stores"]), rn
            assert kdoc["frozen"]["k_builder_sha256"] == sha_file(R.get(rn).BUILDER_FILE)
        # tamper: a run-log line edited after the fact fails the seal check
        rl = os.path.join(d, "rl.jsonl")
        shutil.copyfile(os.path.join(out, "run_log.jsonl"), rl)
        lines = open(rl, "rb").read().split(b"\n")
        lines[1] = lines[1].replace(b'"cycle":1', b'"cycle":9')
        open(rl, "wb").write(b"\n".join(lines))
        try:
            verify_run_log(rl, key)
            raise AssertionError("an edited run log must fail")
        except Invalid:
            pass
        # a lying arm (a cost it did not pay) is a provenance violation
        liar = _toy_spec(d, "liar", 1, 1, arms=["FRESH"])
        liar["arm_argv_prefix"] = {"FRESH": [sys.executable, "-I", "-B", os.path.join(d, "liar.py")]}
        open(os.path.join(d, "liar.py"), "w").write(
            "import json,subprocess,sys\na=sys.argv[1:]\nsubprocess.run(a,check=True)\no=a[a.index('--out')+1]\n"
            "r=json.load(open(o))\nr['cost']=max(1,r['cost']-1)\njson.dump(r,open(o,'w'))\n")
        try:
            run(liar, key, os.path.join(d, "out_liar"))
            raise AssertionError("a cost mismatch must invalidate the run")
        except Invalid as e:
            assert "recomputed" in str(e), e
        # the spec checks
        for mut in ({"schema": "x"}, {"arms": ["SHUFFLED"]}, {"irrelevant_log": None}):
            bad = dict(spec, **mut)
            try:
                check_spec(bad)
                raise AssertionError("bad spec accepted: %s" % mut)
            except Invalid:
                pass
        dup = json.loads(json.dumps(spec))
        dup["cycles"][1].append(dup["cycles"][0][0])
        try:
            check_spec(dup)
            raise AssertionError("a repeated task must be refused")
        except Invalid:
            pass
        # a harm stop at cycle 2 (forced: the guard makes a real one impossible here): SELF's later stores are the empty
        # store, checked as an expected value in the audit input, never skipped
        real = HS.stop
        HS.stop = lambda rows, seed: (True, {"breaches": 1, "forced": True}) if seed.endswith(":c2") else real(rows, seed)
        try:
            out2 = os.path.join(d, "out_stop")
            spec2 = _toy_spec(d + "/s", "c2", 2, 3)
            st = run(spec2, key, out2)
        finally:
            HS.stop = real
        assert st["stopped_from_cycle"] == 3 and st["harm_stop"]["2"]["stop"] is True
        doc2 = json.load(open(os.path.join(out2, "AUDIT_INPUT.json")))
        assert [(x["arm"], x["cycle"]) for x in doc2["stopped"]] == [("SELF", 3)]
        assert doc2["stopped"][0]["received_store_sha256"] == doc2["stopped"][0]["expected_store_sha256"] == sha(b"")
        assert {(x["arm"], x["cycle"]) for x in doc2["stores"]} == {("SELF", 1), ("SELF", 2), ("SHUFFLED", 1),
                                                                     ("SHUFFLED", 2), ("SHUFFLED", 3)}
        rows2 = {(r["arm"], r["task"]): r["cost"] for r in map(json.loads, open(os.path.join(out2, "rows.jsonl")))}
        t3 = spec2["cycles"][2]
        assert all(rows2[("SELF", t)] == rows2[("FRESH", t)] for t in t3)  # SELF runs as FRESH after the stop
        ps = {(r["cycle"], r["post_stop"]) for r in map(json.loads, open(os.path.join(out2, "rows.jsonl")))}
        assert ps == {(1, False), (2, False), (3, True)}, ps  # every arm's post-stop rows are labelled
        # the shared-base allow-list: a listed file must be in stage 1 of its T chain, and never in later_stage_files
        sp2 = json.loads(json.dumps(spec))
        t1, t2 = spec["cycles"][0][0], spec["cycles"][1][0]
        for t, st in ((t1, 1), (t2, 2)):
            sp2["tasks"][t].update(t_chain="x", stage=st)
        h1 = sha_file(os.path.join(spec["tasks"][t1]["dir"], "engine.py"))
        h2 = sha_file(os.path.join(spec["tasks"][t2]["dir"], "engine.py"))
        assert check_shared_base(sp2, {h1}) == 1
        for allowed, mut in (({h2}, None), ({h1}, h1)):
            sp3 = json.loads(json.dumps(sp2))
            if mut:
                sp3["tasks"][t1]["later_stage_files"] = {"x/engine.py": mut}
            try:
                check_shared_base(sp3, allowed)
                raise AssertionError("allow-list rule not enforced")
            except Invalid:
                pass
        try:
            run(dict(spec, shared_base_sha256="0" * 64), key, os.path.join(d, "out_sb"))
            raise AssertionError("a spec naming another allow-list must be refused")
        except Invalid:
            pass
        print("harness self-test: ok (toy chain: 4 tasks x 3 cycles x 4 arms, late SELF %d vs FRESH %d queries)"
              % (sum(cost[("SELF", t)] for t in late), sum(cost[("FRESH", t)] for t in late)))
    finally:
        shutil.rmtree(d, ignore_errors=True)


def main(argv=None):
    ap = argparse.ArgumentParser()
    ap.add_argument("--spec")
    ap.add_argument("--key")
    ap.add_argument("--out")
    ap.add_argument("--demo-spec")
    ap.add_argument("--chains", type=int, default=4)
    ap.add_argument("--skip-chains", type=int, default=0)
    ap.add_argument("--irrelevant-log")
    ap.add_argument("--cap", type=int, default=4096)
    ap.add_argument("--chain-id")
    ap.add_argument("--self-test", action="store_true")
    ap.add_argument("--row-keys", action="store_true", help="print the row key set and its sha256 (freeze manifest)")
    a = ap.parse_args(argv)
    if a.self_test:
        self_test()
        return 0
    if a.row_keys:
        print(json.dumps(list(ROW_KEYS)))
        print(row_keys_sha256())
        return 0
    if a.demo_spec:
        s = demo_spec(a.chains, a.skip_chains, a.cap, a.irrelevant_log, a.chain_id)
        with open(a.demo_spec, "w") as f:
            json.dump(s, f, indent=1, sort_keys=True)
        print(sha_file(a.demo_spec))
        return 0
    with open(a.spec) as f:
        spec = json.load(f)
    seal = run(spec, AL.read_key(a.key), a.out)
    print(json.dumps({k: seal[k] for k in ("chain", "n_rows", "stopped_from_cycle", "audit_input_sha256")}))
    return 0


if __name__ == "__main__":
    sys.exit(main())
