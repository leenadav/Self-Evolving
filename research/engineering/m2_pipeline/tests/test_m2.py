"""M2 pipeline tests on toy targets built here (the pipeline itself names no target).

1. End to end with the frozen M1 pipeline on an interpreted toy whose 0x12 branch is knocked out: M1's gap goes to
   M2, whose space must hold the planted fix at rank 1 (gain on every gap input, no harm), with a valid m2-space/1.
2. A compiled toy (Go, rebuilt through the interface's rev-6 "rebuild" entry, with a run-private build cache) whose
   case list lost one value: the case_add candidate must rank first; go.mod and build-tag lines are never edited.
3. Without labels (R-none) no clone_arm is written; the space still forms from code and traffic.
4. A length bound set one too tight (the gap inputs carry no field value, only a longer body): the bound candidate
   built from length knowledge ranks first, moving the bound by the least amount; a gap with no candidate is
   reported with its reason instead of vanishing.
6. Hardening round (PRACTICE_M3_BATCH.md): a family the engine lacks entirely (no handler, no dispatch entry), whose
   symptom inputs carry no labels while labelled examples of it exist elsewhere. The gap's label comes from linked
   examples (shared byte signature), and clone_dispatch (a copied handler plus a new table entry, two sites) ranks
   first with full gain and no harm. Also: end-relative field offsets.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
M2 = os.path.dirname(HERE)
M1 = os.path.join(os.path.dirname(M2), "m1_pipeline")
sys.path.insert(0, M2)
import m2  # noqa: E402

TOY = '''import sys
d = open(sys.argv[1], "rb").read()
b = d[0] if d else 0
if b == 0x10:
    print("alpha")
elif b == 0x11:
    print("beta")
elif b == 0x13:
    print("gamma")
elif b == 0x14 and len(d) > 8:
    print("delta")
else:
    print("unknown")
'''

GO = '''package main

import (
	"fmt"
	"os"
)

func main() {
	d, _ := os.ReadFile(os.Args[1])
	if len(d) == 0 {
		fmt.Println("unknown")
		return
	}
	switch d[0] {
	case 0x01, 0x02:
		fmt.Println("a")
	case 0x05:
		fmt.Println("b")
	default:
		fmt.Println("unknown")
	}
}
'''


def inputs(tmp, values, labeller, n=10):
    os.makedirs(tmp + "/in", exist_ok=True)
    rows, labels = [], []
    for b in values:
        for k in range(n):
            iid = "i%02x_%d" % (b, k)
            body = bytes([b]) + bytes((b * 7 + k * 13 + j) % 251 for j in range(12))
            with open("%s/in/%s.bin" % (tmp, iid), "wb") as f:
                f.write(body)
            rows.append({"input_id": iid, "path": "in/%s.bin" % iid})
            labels.append({"input_id": iid, "label": labeller(b)})
    with open(tmp + "/inputs.jsonl", "w") as f:
        f.write("\n".join(json.dumps(r) for r in rows))
    with open(tmp + "/labels.jsonl", "w") as f:
        f.write("\n".join(json.dumps(r) for r in labels))


def m2run(iface, report, out, arm):
    return m2.main(["--interface", iface, "--m1-report", report, "--out", out, "--arm", arm, "--seed", "0",
                    "--workers", "4"])


def schema_ok(rec):
    try:
        import jsonschema
    except ImportError:
        return True
    s = json.load(open(os.path.join(os.path.dirname(M2), "..", "experiments", "m1_discovery", "m2_space.schema.json")))
    jsonschema.validate(rec, s)
    return True


def apply_diff(tree, diff):
    p = subprocess.run(["patch", "-p1", "-d", tree], input=diff.encode(), capture_output=True)
    return p.returncode == 0


class T(unittest.TestCase):
    def test_end_to_end_with_m1(self):
        tmp = tempfile.mkdtemp()
        os.makedirs(tmp + "/src")
        open(tmp + "/src/toy.py", "w").write(TOY)
        lab = {0x10: "alpha", 0x11: "beta", 0x12: "beta2", 0x13: "gamma", 0x14: "delta"}
        inputs(tmp, (0x10, 0x11, 0x12, 0x13, 0x14) + tuple(range(0x30, 0x40)), lambda b: lab.get(b, "unknown"))
        iface = {"target_source": "src", "executor": [sys.executable, tmp + "/src/toy.py", "{input}"],
                 "projection": "one class word; unknown when nothing matches", "inputs": "inputs.jsonl",
                 "references": {"labels": "labels.jsonl"}, "budget": {"wall_seconds": 120, "executor_timeout_seconds": 10}}
        json.dump(iface, open(tmp + "/interface.json", "w"))
        r = subprocess.run([sys.executable, "-B", os.path.join(M1, "m1.py"), "--interface", tmp + "/interface.json",
                            "--out", tmp + "/m1", "--arm", "R-label"], capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        rep = json.load(open(tmp + "/m1/report.json"))
        gid = rep["gaps"][0]["gap_id"]
        m2run(tmp + "/interface.json", tmp + "/m1/report.json", tmp + "/m2", "R-label")
        rec = json.load(open("%s/m2/spaces/%s.json" % (tmp, gid)))
        self.assertTrue(schema_ok(rec))
        order = open(os.path.join(tmp, "m2", rec["space"]["ordering"]["path"])).read().split()
        self.assertEqual(len(order), rec["space"]["size"])
        log = [json.loads(x) for x in open("%s/m2/spaces/%s/search_log.jsonl" % (tmp, gid))]
        top = log[0]
        self.assertEqual((top["template"], top["value"], top["gain"], top["harm"]), ("clone_arm", 0x12, 10, 0), top)
        cands = {json.loads(x)["candidate_id"]: json.loads(x)["diff"] for x in open(os.path.join(tmp, "m2", rec["space"]["candidates"]["path"]))}
        tree = tmp + "/applied"
        shutil.copytree(tmp + "/src", tree)
        self.assertTrue(apply_diff(tree, cands[order[0]]))
        out = subprocess.run([sys.executable, tree + "/toy.py", tmp + "/in/i12_3.bin"], capture_output=True).stdout
        self.assertEqual(out.strip(), b"beta2")
        self.assertGreater(rec["bits_by_source"]["code"], 0)
        prov = [json.loads(x)["path"] for x in open(tmp + "/m2/provenance_read.jsonl")]
        self.assertTrue(all(p.startswith(os.path.realpath(tmp)) or p.startswith(tmp) for p in prov), prov[:3])

    def test_compiled_target_case_add(self):
        if not shutil.which("go"):
            self.skipTest("no go toolchain")
        tmp = tempfile.mkdtemp()
        os.makedirs(tmp + "/src")
        open(tmp + "/src/main.go", "w").write(GO)
        open(tmp + "/src/go.mod", "w").write("module toy\n\ngo 1.21\n")
        env = dict(os.environ, GOFLAGS="-mod=mod", GOPROXY="off", CGO_ENABLED="0", GOCACHE=tmp + "/gocache")
        os.environ.update({"GOCACHE": tmp + "/gocache", "GOPROXY": "off", "CGO_ENABLED": "0"})
        art = tmp + "/bin/engine"
        r = subprocess.run(["go", "build", "-o", art, "."], cwd=tmp + "/src", env=env, capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        lab = {1: "a", 2: "a", 3: "a", 5: "b"}
        inputs(tmp, (1, 2, 3, 5, 9, 10, 11), lambda b: lab.get(b, "unknown"))
        iface = {"target_source": "src", "executor": [art, "{input}"], "projection": "one word", "inputs": "inputs.jsonl",
                 "references": {"labels": "labels.jsonl"}, "budget": {"executor_timeout_seconds": 10},
                 "rebuild": {"argv": ["env", "GOCACHE={cache}", "GOPROXY=off", "CGO_ENABLED=0", "go", "-C", "{tree}",
                                      "build", "-trimpath", "-o", "{out}/engine", "."],
                             "artifact": "engine", "received_artifact": art, "timeout_seconds": 300}}
        json.dump(iface, open(tmp + "/interface.json", "w"))
        report = {"schema": "m1-report/1", "gaps": [{"gap_id": "g01", "rank": 1,
                                                     "input_cluster": {"input_ids": ["i03_%d" % k for k in range(10)]},
                                                     "sites": [{"file": "main.go", "start_line": 15, "end_line": 20,
                                                                "role": "dispatch", "confidence": 0.5}]}]}
        json.dump(report, open(tmp + "/report.json", "w"))
        m2run(tmp + "/interface.json", tmp + "/report.json", tmp + "/m2", "R-label")
        log = [json.loads(x) for x in open(tmp + "/m2/spaces/g01/search_log.jsonl")]
        self.assertEqual((log[0]["template"], log[0]["value"], log[0]["gain"], log[0]["harm"]), ("case_add", 3, 10, 0), log[:3])
        cands = [json.loads(x) for x in open(tmp + "/m2/spaces/g01/candidates.jsonl")]
        self.assertFalse(any("go.mod" in c["diff"] or "go:build" in c["diff"] for c in cands))

    def test_build_configuration_is_never_edited(self):
        lines = ["//go:build x == 1", "package p", "func f(b int) bool { return b == 1 }"]
        self.assertEqual(m2.edits_for("p.go", lines, m2.code_items(lines, 1, 1)[0], 2), []) if m2.code_items(lines, 1, 1) else None
        self.assertTrue(m2.edits_for("p.go", lines, m2.code_items(lines, 3, 3)[0], 2))
        self.assertTrue(m2.NOT_EDITABLE.search("go/go.mod") and m2.NOT_EDITABLE.search("vendor/x/y.go"))
        self.assertFalse(m2.NOT_EDITABLE.search("go/internal/p/p.go"))

    def test_no_labels_no_clone(self):
        tmp = tempfile.mkdtemp()
        os.makedirs(tmp + "/src")
        open(tmp + "/src/toy.py", "w").write(TOY)
        inputs(tmp, (0x10, 0x11, 0x12, 0x13, 0x14) + tuple(range(0x30, 0x34)), lambda b: "x")
        iface = {"target_source": "src", "executor": [sys.executable, tmp + "/src/toy.py", "{input}"], "projection": "w",
                 "inputs": "inputs.jsonl", "references": {"labels": "labels.jsonl"}, "budget": {}}
        json.dump(iface, open(tmp + "/interface.json", "w"))
        report = {"schema": "m1-report/1", "gaps": [{"gap_id": "g01", "rank": 1,
                                                     "input_cluster": {"input_ids": ["i12_%d" % k for k in range(10)]},
                                                     "sites": [{"file": "toy.py", "start_line": 4, "end_line": 9,
                                                                "role": "dispatch", "confidence": 0.5}]}]}
        json.dump(report, open(tmp + "/report.json", "w"))
        m2run(tmp + "/interface.json", tmp + "/report.json", tmp + "/m2", "R-none")
        log = [json.loads(x) for x in open(tmp + "/m2/spaces/g01/search_log.jsonl")]
        self.assertFalse(any(c["template"] == "clone_arm" for c in log))
        self.assertTrue(any(c["value"] == 0x12 and c["gain"] == 10 and c["harm"] == 0 for c in log), log[:3])

    def test_length_bound(self):
        tmp = tempfile.mkdtemp()
        os.makedirs(tmp + "/src")
        open(tmp + "/src/toy.py", "w").write(LEN_TOY)
        os.makedirs(tmp + "/in")
        rows = []
        for k in range(60):
            body = bytes((k * 11 + j) % 251 for j in range(k % 21 + 2))
            d = bytes([len(body) + 2, 0x20 + k % 3]) + body
            if k < 12:
                d = bytes([22 + 2, 0x20 + k % 3]) + bytes(range(22))  # body of 22: one past the bound of 21
            iid = "x%02d" % k
            open("%s/in/%s.bin" % (tmp, iid), "wb").write(d)
            rows.append({"input_id": iid, "path": "in/%s.bin" % iid})
        open(tmp + "/inputs.jsonl", "w").write("\n".join(json.dumps(r) for r in rows))
        iface = {"target_source": "src", "executor": [sys.executable, tmp + "/src/toy.py", "{input}"], "projection": "w",
                 "inputs": "inputs.jsonl", "references": {}, "budget": {}}
        json.dump(iface, open(tmp + "/interface.json", "w"))
        report = {"schema": "m1-report/1", "gaps": [
            {"gap_id": "g01", "rank": 1, "input_cluster": {"input_ids": ["x%02d" % k for k in range(12)]},
             "sites": [{"file": "toy.py", "start_line": 5, "end_line": 6, "role": "rejecting_predicate", "confidence": 0.5}]},
            {"gap_id": "g02", "rank": 2, "input_cluster": {"input_ids": ["x30"]},
             "sites": [{"file": "missing.py", "start_line": 1, "end_line": 1, "role": "dispatch", "confidence": 0.1}]}]}
        json.dump(report, open(tmp + "/report.json", "w"))
        m2run(tmp + "/interface.json", tmp + "/report.json", tmp + "/m2", "R-none")
        log = [json.loads(x) for x in open(tmp + "/m2/spaces/g01/search_log.jsonl")]
        self.assertEqual((log[0]["template"], log[0]["value"], log[0]["gain"], log[0]["harm"]), ("bound", 22, 12, 0), log[:3])
        skipped = json.load(open(tmp + "/m2/gaps_without_space.json"))
        self.assertEqual([(g["gap_id"], g["reason"]) for g in skipped], [("g02", "no_editable_site")])

    def test_missing_family_clone_dispatch_with_linked_labels(self):
        tmp = tempfile.mkdtemp()
        os.makedirs(tmp + "/src")
        open(tmp + "/src/eng.py", "w").write(DISPATCH_TOY)
        os.makedirs(tmp + "/in")
        rows, labels = [], []
        fam = {0x21: "red", 0x22: "blue", 0x2c: "green"}  # 0x2c has no handler: the missing family
        for k in range(90):
            t = (0x21, 0x22, 0x2c)[k % 3]
            body = bytes([7, t]) + bytes((k * 5 + j) % 200 for j in range(6))
            iid = ("s%02d" if t == 0x2c and k < 60 else "o%02d") % k
            open("%s/in/%s.bin" % (tmp, iid), "wb").write(body)
            rows.append({"input_id": iid, "path": "in/%s.bin" % iid})
            if not iid.startswith("s"):  # symptom inputs carry no label; three labelled examples of 0x2c do
                labels.append({"input_id": iid, "label": fam[t]})
        open(tmp + "/inputs.jsonl", "w").write("\n".join(json.dumps(r) for r in rows))
        open(tmp + "/labels.jsonl", "w").write("\n".join(json.dumps(r) for r in labels))
        iface = {"target_source": "src", "executor": [sys.executable, tmp + "/src/eng.py", "{input}"], "projection": "w",
                 "inputs": "inputs.jsonl", "references": {"labels": "labels.jsonl"}, "budget": {}}
        json.dump(iface, open(tmp + "/interface.json", "w"))
        gap_ids = [r["input_id"] for r in rows if r["input_id"].startswith("s")]
        report = {"schema": "m1-report/1", "gaps": [{"gap_id": "g01", "rank": 1, "input_cluster": {"input_ids": gap_ids},
                  "sites": [{"file": "eng.py", "start_line": 12, "end_line": 16, "role": "dispatch", "confidence": 0.5}]}]}
        json.dump(report, open(tmp + "/report.json", "w"))
        m2run(tmp + "/interface.json", tmp + "/report.json", tmp + "/m2", "R-label")
        k = json.load(open(tmp + "/m2/spaces/g01/knowledge.json"))
        self.assertEqual(k["expected_projection_source"], "linked_labels")
        log = [json.loads(x) for x in open(tmp + "/m2/spaces/g01/search_log.jsonl")]
        self.assertEqual((log[0]["template"], log[0]["value"], log[0]["gain"], log[0]["harm"]),
                         ("clone_dispatch", 0x2c, len(gap_ids), 0), log[:3])
        cands = {json.loads(x)["candidate_id"]: json.loads(x)["diff"] for x in open(tmp + "/m2/spaces/g01/candidates.jsonl")}
        tree = tmp + "/applied"
        shutil.copytree(tmp + "/src", tree)
        self.assertTrue(apply_diff(tree, cands[log[0]["candidate_id"]]))
        out = subprocess.run([sys.executable, tree + "/eng.py", "%s/in/%s.bin" % (tmp, gap_ids[0])], capture_output=True).stdout
        self.assertEqual(out.strip(), b"green")

    def test_end_relative_fields(self):
        d = bytes([1, 2, 3, 4, 5])
        self.assertEqual((m2.read_field(d, -1, 1, "big"), m2.read_field(d, -2, 2, "big"), m2.read_field(d, -9, 1, "big")),
                         (5, 0x0405, None))
        self.assertEqual(m2.signature([b"\x07\x2cab", b"\x07\x2ccd"])[:2], [(0, 7), (1, 0x2c)])


    def test_field_bound_values(self):
        # a count field at offset 4 holds 44..49 in every gap input; the site bound is "<= 43": the covering value 49
        gap = [bytes([9, 0, 0, 0, 44 + k % 6, 1, 2]) for k in range(12)]
        items = [{"kind": "cmp", "op": "<=", "value": 43}, {"kind": "cmp", "op": "==", "value": 14}]
        vals = dict(m2.field_bound_values(gap, items))
        self.assertIn(49, vals)
        self.assertEqual(vals[49], 1.0)
        self.assertEqual(m2.field_bound_values(gap, [{"kind": "cmp", "op": "==", "value": 43}]), [])

    def test_linked_label_one_position(self):
        cluster = [bytes([0xe0, k, 10 + k] + [k] * k) for k in range(5)]  # only byte 0 is constant
        self.assertEqual(m2.signature(cluster), [(0, 0xe0)])
        labelled = [(bytes([0xe0, 9, 1]), "hata"), (bytes([0xe0, 3, 2]), "hata"), (bytes([0x10, 3, 2]), "other")]
        self.assertEqual(m2.linked_label(cluster, labelled, True), "hata")
        self.assertIsNone(m2.linked_label(cluster, labelled, False))

DISPATCH_TOY = '''import sys
d = open(sys.argv[1], "rb").read()

def h_red(b):
    return "red"

def h_blue(b):
    return "blue"

def classify(b):
    if len(b) < 2:
        return None
    t = b[1]
    TABLE = {0x21: h_red, 0x22: h_blue}
    f = TABLE.get(t)
    return f(b) if f else None

r = classify(d)
print(r if r else "none")
'''


LEN_TOY = '''import sys
d = open(sys.argv[1], "rb").read()
body = d[2:]
t = d[1] if len(d) > 1 else 0
if len(body) <= 21 and t in (0x20, 0x21, 0x22):
    print("ok")
else:
    print("none")
'''


if __name__ == "__main__":
    unittest.main()
