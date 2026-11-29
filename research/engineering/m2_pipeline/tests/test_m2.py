"""M2 pipeline tests on toy targets built here (the pipeline itself names no target).

1. End to end with the frozen M1 pipeline on an interpreted toy whose 0x12 branch is knocked out: M1's gap goes to
   M2, whose space must hold the planted fix at rank 1 (gain on every gap input, no harm), with a valid m2-space/1.
2. A compiled toy (Go, rebuilt through the interface's rev-6 "rebuild" entry, with a run-private build cache) whose
   case list lost one value: the case_add candidate must rank first; go.mod and build-tag lines are never edited.
3. Without labels (R-none) no clone_arm is written; the space still forms from code and traffic.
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


if __name__ == "__main__":
    unittest.main()
