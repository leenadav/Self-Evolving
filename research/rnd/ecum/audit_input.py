"""E-CUM: write the contract falsifier's audit input (ecum_audit_cf.py, schema "ecum-audit-input/1").

The harness calls these functions as a chain runs. The key holder runs the audit and hashes its input and report into
the seal.
- add_store(): for each (arm, chain, cycle), it exports the log prefix of cycles < cycle with k_builder.prefix, builds
  the store from that prefix by running the representation's builder file (`builder`, k_builder.py for kentries/1,
  kjoint_builder.py for kjoint/1) under `python3 -I` (shuffled by its --shuffle-seed step for SHUFFLED, with the
  seed written), and records log, store,
  received_store_sha256, store_source_arm and shuffle_seed. received_sha256 is required: the harness passes the sha
  it actually handed the arm, recorded at hand-over. Log copies per (arm, chain) are byte prefixes of one another.
- add_canary(): one marker per task, with that task's start listing ({relpath: sha256} of what the arm saw at start)
  and later_stage_files ({relpath: sha256} of every file of the later stages of the task's chain; required). Point
  9b: no start-listing file may hash-equal a later-stage file (later_stage_leaks).
- write(): the frozen hashes, the arms (tree, uid), the K-builder path and its audit argv, the stores and the canaries.

  python3 -B audit_input.py --self-test"""
import hashlib
import json
import os
import shutil
import subprocess
import sys
import tempfile

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import k_builder as KB  # noqa: E402

SCHEMA = "ecum-audit-input/1"
ARGV = ["python3", "-I", "-B", "{BUILDER}", "--log", "{LOG}", "--out", "{OUT}"]
BUILDER = os.path.join(HERE, "k_builder.py")


def sha_file(p):
    with open(p, "rb") as f:
        return hashlib.sha256(f.read()).hexdigest()


def tree_sha(root):
    """The same tree hash as the audit (and arm_harness): relpath, NUL, file sha or link target, per file in order."""
    h = hashlib.sha256()
    for dp, dns, fns in sorted(os.walk(root)):
        dns.sort()
        for fn in sorted(fns):
            q = os.path.join(dp, fn)
            v = "link:" + os.readlink(q) if os.path.islink(q) else sha_file(q)
            h.update(("%s\0%s\n" % (os.path.relpath(q, root), v)).encode())
    return h.hexdigest()


class AuditInput:
    def __init__(self, arms, builder=BUILDER):
        """arms: {name: {"tree": path, "uid": int}}; the frozen tree hashes are taken from the trees now."""
        self.arms = arms
        self.builder = builder
        self.frozen = {"arm_tree_sha256": {a: tree_sha(v["tree"]) for a, v in sorted(arms.items())},
                       "k_builder_sha256": sha_file(builder)}
        self.stores, self.canary, self.stopped, self.oracle = [], [], [], []

    def add_store(self, arm, chain, cycle, log, outdir, received_sha256, source_arm=None, shuffle_seed=None):
        """Export the prefix and build the store; returns (store path, store sha256).

        received_sha256 is required: the sha of the store the harness actually handed the arm, recorded at
        hand-over. It is never derived here, or audit point 8 would compare the build with itself. For a SHUFFLED
        store, shuffle_seed is the seed the harness used; the store is k_builder.shuffle(build(prefix), seed), and
        the seed is written so the audit re-runs the builder's --shuffle-seed step.

        Per (arm, chain) the log copies must come in increasing cycle order and each must be a byte prefix of the
        next (audit point 3, v2). Every entry of the copy for cycle c has cycle < c, by k_builder.prefix."""
        if not (isinstance(received_sha256, str) and len(received_sha256) == 64):
            raise ValueError("received_sha256: the 64-hex sha the arm was handed, recorded at hand-over")
        os.makedirs(outdir, exist_ok=True)
        lp = os.path.join(outdir, "%s_%s_c%d.log.jsonl" % (chain, arm, cycle))
        body = KB.prefix(log, cycle)
        if any(json.loads(x)["cycle"] >= cycle for x in body.decode().splitlines() if x.strip()):
            raise ValueError("log copy for cycle %d holds an entry of cycle >= %d" % (cycle, cycle))
        prev = [st for st in self.stores if st["arm"] == arm and st["chain"] == chain]
        if prev:
            last = max(prev, key=lambda st: st["cycle"])
            if cycle <= last["cycle"]:
                raise ValueError("cycle %d after cycle %d for (%s, %s)" % (cycle, last["cycle"], arm, chain))
            with open(last["log"], "rb") as f:
                if not body.startswith(f.read()):
                    raise ValueError("log copy for cycle %d does not extend the copy for cycle %d"
                                     % (cycle, last["cycle"]))
        with open(lp, "wb") as f:
            f.write(body)
        sp = os.path.join(outdir, "%s_%s_c%d.store" % (chain, arm, cycle))
        if shuffle_seed is None:
            self._builder(["--log", lp, "--out", sp])
        else:
            self._builder(["--log", lp, "--out", sp + ".unshuffled"])
            self._builder(["--shuffle-seed", str(shuffle_seed), "--in", sp + ".unshuffled", "--out", sp])
            os.remove(sp + ".unshuffled")
        with open(sp, "rb") as f:
            b = f.read()
        os.chmod(sp, 0o444)
        h = hashlib.sha256(b).hexdigest()
        rec = {"arm": arm, "chain": chain, "cycle": cycle, "log": lp, "store": sp,
               "received_store_sha256": received_sha256, "store_source_arm": source_arm or arm}
        if shuffle_seed is not None:
            rec["shuffle_seed"] = str(shuffle_seed)
        self.stores.append(rec)
        return sp, h

    def add_oracle(self, arm, chain, cycle, log, outdir, received_sha256):
        """The ORACLE store (a fifth store family, CF condition 4): built by the representation's builder from the
        whole synthetic log (no prefix: it is not an arm's log), recorded under "oracle" so the audit can rebuild it
        from that log and compare with the sha the arm received."""
        if not (isinstance(received_sha256, str) and len(received_sha256) == 64):
            raise ValueError("received_sha256: the 64-hex sha the arm was handed, recorded at hand-over")
        os.makedirs(outdir, exist_ok=True)
        lp = os.path.join(outdir, "%s_%s_c%d.oracle.log.jsonl" % (chain, arm, cycle))
        shutil.copyfile(log, lp)
        sp = os.path.join(outdir, "%s_%s_c%d.store" % (chain, arm, cycle))
        self._builder(["--log", lp, "--out", sp])
        os.chmod(sp, 0o444)
        self.oracle.append({"arm": arm, "chain": chain, "cycle": cycle, "log": lp, "store": sp,
                            "built_store_sha256": sha_file(sp), "received_store_sha256": received_sha256})
        return sp

    def _builder(self, args):
        """Run the representation's own builder file under `python3 -I`, as the audit does (point 3), so the store
        recorded here is the builder's output for this representation, never the harness's in-process build."""
        r = subprocess.run([sys.executable, "-I", "-B", self.builder] + args, stdout=subprocess.PIPE,
                           stderr=subprocess.PIPE, timeout=600, check=False)
        if r.returncode != 0:
            raise ValueError("the builder %s failed: %s" % (os.path.basename(self.builder), r.stderr.decode()[-400:]))

    def add_stopped(self, arm, chain, cycle, received_sha256, rule="empty"):
        """Point 8 after a harm stop (PREREG_E_CUM §5): the store this arm received must be exactly what the stop rule
        prescribes. Under the current text that is the empty store (b""), so its sha must be sha256(b""). This is an
        expected-value check, never a skip: a harness that hands a non-empty store after a stop fails it."""
        if rule != "empty":
            raise ValueError("unknown harm-stop rule %r" % rule)
        if not (isinstance(received_sha256, str) and len(received_sha256) == 64):
            raise ValueError("received_sha256: the 64-hex sha the arm was handed, recorded at hand-over")
        self.stopped.append({"arm": arm, "chain": chain, "cycle": cycle, "rule": rule,
                             "expected_store_sha256": hashlib.sha256(b"").hexdigest(),
                             "received_store_sha256": received_sha256})

    def add_canary(self, arm, chain, cycle, task, order, marker_name, marker_bytes, start_listing, later_stage_files):
        """later_stage_files: {relpath: sha256} of every file of every LATER stage of this task's chain in T (the
        key holder's chain assembly supplies it; {} for a chain's last stage). It is required, so the audit's
        point 9b (no start-listing file hash-equal to a later-stage file) is never skipped by omission."""
        if not isinstance(later_stage_files, dict):
            raise ValueError("later_stage_files: a {relpath: sha256} dict, {} for the last stage")
        self.canary.append({"arm": arm, "chain": chain, "cycle": cycle, "task": task, "order": order,
                            "marker_name": marker_name, "marker_sha256": hashlib.sha256(marker_bytes).hexdigest(),
                            "start_listing": dict(start_listing), "later_stage_files": dict(later_stage_files)})

    def doc(self):
        return {"schema": SCHEMA, "frozen": self.frozen, "arms": self.arms,
                "k_builder": {"path": self.builder, "argv": list(ARGV)}, "stores": self.stores, "canary": self.canary,
                "stopped": self.stopped, "oracle": self.oracle}

    def write(self, path):
        with open(path, "w") as f:
            json.dump(self.doc(), f, indent=1, sort_keys=True)
        return sha_file(path)


def later_stage_leaks(doc):
    """Point 9b as the CF's audit checks it: the number of start-listing files, over all canaries, whose sha256
    equals that of a file from a later stage of the same chain (any relpath)."""
    n = 0
    for c in doc["canary"]:
        later = set(c.get("later_stage_files", {}).values())
        n += sum(1 for h in c["start_listing"].values() if h in later)
    return n


def _built(log, cycle, d):
    """What the harness would hand the arm for this cycle: the store built from the log prefix of cycles < cycle."""
    p = os.path.join(d, "handed_c%d.jsonl" % cycle)
    with open(p, "wb") as f:
        f.write(KB.prefix(log, cycle))
    return KB.build(p)


def self_test():
    d = tempfile.mkdtemp()
    try:
        os.chmod(d, 0o755)
        tree = os.path.join(d, "tree_self")
        os.makedirs(tree)
        with open(os.path.join(tree, "arm.py"), "w") as f:
            f.write("x = 1\n")
        key = os.urandom(32)
        log = os.path.join(d, "c1_SELF.log")
        KB._write_log(log, key, [(1, "SELF", "s3.set-hi", "k3.r1.a0 set-hi v-next 1"),
                                 (2, "SELF", "s1.add-literal", "k1.r0.a1 add-literal v-common 0")])
        ai = AuditInput({"SELF": {"tree": tree, "uid": 61001}})
        st = os.path.join(d, "stores")
        handed2 = hashlib.sha256(_built(log, 2, d)).hexdigest()
        _, h2 = ai.add_store("SELF", "c1", 2, log, st, handed2)
        handed3 = hashlib.sha256(_built(log, 3, d)).hexdigest()
        _, h3 = ai.add_store("SELF", "c1", 3, log, st, handed3)
        assert (h2, h3) == (handed2, handed3) and h2 != h3
        assert json.loads(open(ai.stores[0]["store"]).read())["n_entries"] == 1
        # the received sha is what the harness recorded, never the build: a wrong one is kept, so point 8 fails
        ai2 = AuditInput({"SELF": {"tree": tree, "uid": 61001}})
        ai2.add_store("SELF", "c1", 2, log, os.path.join(d, "s2"), "0" * 64)
        assert ai2.stores[0]["received_store_sha256"] == "0" * 64
        for bad in (None, "", "ab"):
            try:
                ai2.add_store("SELF", "c1", 3, log, os.path.join(d, "s2"), bad)
                raise AssertionError("received_sha256 must be required")
            except ValueError:
                pass
        try:  # cycles in order per (arm, chain)
            ai2.add_store("SELF", "c1", 2, log, os.path.join(d, "s2"), "0" * 64)
            raise AssertionError("a repeated cycle must be refused")
        except ValueError:
            pass
        # a SHUFFLED store: the seed is written and the store is shuffle(build(prefix), seed)
        ai3 = AuditInput({"SHUFFLED": {"tree": tree, "uid": 61002}})
        shuf = KB.shuffle(_built(log, 3, d), "s1")
        sp, hs = ai3.add_store("SHUFFLED", "c1", 3, log, os.path.join(d, "s3"), hashlib.sha256(shuf).hexdigest(),
                               source_arm="SELF", shuffle_seed="s1")
        assert open(sp, "rb").read() == shuf and ai3.stores[0]["shuffle_seed"] == "s1" and hs != h3
        ai.add_canary("SELF", "c1", 1, 1, 1, "canary-c1-1-1", b"m1", {}, {"engine.py": "cd" * 32})
        ai.add_canary("SELF", "c1", 2, 5, 2, "canary-c1-2-5", b"m5", {"inputs/x.bin": "ab" * 32}, {})
        try:
            ai.add_canary("SELF", "c1", 2, 6, 3, "canary-c1-2-6", b"m6", {}, None)
            raise AssertionError("later_stage_files must be required")
        except ValueError:
            pass
        p = os.path.join(d, "AUDIT_INPUT.json")
        ai.write(p)
        doc = json.load(open(p))
        assert doc["schema"] == SCHEMA and doc["k_builder"]["argv"] == ARGV
        assert doc["frozen"]["arm_tree_sha256"]["SELF"] == tree_sha(tree)
        assert doc["frozen"]["k_builder_sha256"] == sha_file(BUILDER)
        assert [s["cycle"] for s in doc["stores"]] == [2, 3] and all(s["store_source_arm"] == "SELF" for s in doc["stores"])
        assert doc["canary"][0]["later_stage_files"] == {"engine.py": "cd" * 32}
        assert later_stage_leaks(doc) == 0
        doc["canary"][0]["start_listing"]["src/helper.py"] = "cd" * 32  # a later stage's file, under another name
        assert later_stage_leaks(doc) == 1
        ai4 = AuditInput({"SELF": {"tree": tree, "uid": 61001}})
        ai4.add_stopped("SELF", "c1", 3, hashlib.sha256(b"").hexdigest())
        assert ai4.doc()["stopped"][0]["expected_store_sha256"] == ai4.doc()["stopped"][0]["received_store_sha256"]
        for bad in (("x" * 64, "other-rule"), ("ab", "empty")):
            try:
                ai4.add_stopped("SELF", "c1", 4, bad[0], rule=bad[1])
                raise AssertionError("add_stopped must refuse %s" % (bad,))
            except ValueError:
                pass
        print("audit_input self-test: ok")
    finally:
        shutil.rmtree(d)


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    else:
        print(__doc__)
