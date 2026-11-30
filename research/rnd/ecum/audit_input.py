"""E-CUM: write the contract falsifier's audit input (ecum_audit_cf.py, schema "ecum-audit-input/1").

The harness calls these functions as a chain runs. The key holder runs the audit and hashes its input and report into
the seal.
- add_store(): for each (arm, chain, cycle), it exports the log prefix of cycles < cycle with k_builder.prefix, builds
  the store from that prefix, and records log, store, received_store_sha256 and store_source_arm. The store the run
  received must be this one, so the harness passes the sha it actually handed the arm.
- add_canary(): one marker per task, with that task's start listing ({relpath: sha256} of what the arm saw at start).
- write(): the frozen hashes, the arms (tree, uid), the K-builder path and its audit argv, the stores and the canaries.

  python3 -B audit_input.py --self-test"""
import hashlib
import json
import os
import shutil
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
        self.stores, self.canary = [], []

    def add_store(self, arm, chain, cycle, log, outdir, received_sha256=None, source_arm=None, store_bytes=None):
        """Export the prefix and build the store; returns (store path, store sha256)."""
        os.makedirs(outdir, exist_ok=True)
        lp = os.path.join(outdir, "%s_%s_c%d.log.jsonl" % (chain, arm, cycle))
        with open(lp, "wb") as f:
            f.write(KB.prefix(log, cycle))
        b = KB.build(lp) if store_bytes is None else store_bytes
        sp = os.path.join(outdir, "%s_%s_c%d.store" % (chain, arm, cycle))
        with open(sp, "wb") as f:
            f.write(b)
        os.chmod(sp, 0o444)
        h = hashlib.sha256(b).hexdigest()
        self.stores.append({"arm": arm, "chain": chain, "cycle": cycle, "log": lp, "store": sp,
                            "received_store_sha256": received_sha256 or h, "store_source_arm": source_arm or arm})
        return sp, h

    def add_canary(self, arm, chain, cycle, task, order, marker_name, marker_bytes, start_listing):
        self.canary.append({"arm": arm, "chain": chain, "cycle": cycle, "task": task, "order": order,
                            "marker_name": marker_name, "marker_sha256": hashlib.sha256(marker_bytes).hexdigest(),
                            "start_listing": dict(start_listing)})

    def doc(self):
        return {"schema": SCHEMA, "frozen": self.frozen, "arms": self.arms,
                "k_builder": {"path": self.builder, "argv": list(ARGV)}, "stores": self.stores, "canary": self.canary}

    def write(self, path):
        with open(path, "w") as f:
            json.dump(self.doc(), f, indent=1, sort_keys=True)
        return sha_file(path)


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
        _, h2 = ai.add_store("SELF", "c1", 2, log, os.path.join(d, "stores"))
        _, h3 = ai.add_store("SELF", "c1", 3, log, os.path.join(d, "stores"))
        assert h2 != h3 and json.loads(open(ai.stores[0]["store"]).read())["n_entries"] == 1
        ai.add_canary("SELF", "c1", 1, 1, 1, "canary-c1-1-1", b"m1", {})
        ai.add_canary("SELF", "c1", 2, 5, 2, "canary-c1-2-5", b"m5", {"inputs/x.bin": "ab" * 32})
        p = os.path.join(d, "AUDIT_INPUT.json")
        ai.write(p)
        doc = json.load(open(p))
        assert doc["schema"] == SCHEMA and doc["k_builder"]["argv"] == ARGV
        assert doc["frozen"]["arm_tree_sha256"]["SELF"] == tree_sha(tree)
        assert doc["frozen"]["k_builder_sha256"] == sha_file(BUILDER)
        assert [s["cycle"] for s in doc["stores"]] == [2, 3] and all(s["store_source_arm"] == "SELF" for s in doc["stores"])
        print("audit_input self-test: ok")
    finally:
        shutil.rmtree(d)


if __name__ == "__main__":
    if sys.argv[1:] == ["--self-test"]:
        self_test()
    else:
        print(__doc__)
