"""A2 M2 tests on a toy built here, with a hand-written a2-host-graph/1 (the Engineer's lifter makes the real one).

1. M1's site (line 30, far from every comparison) misses the arm that should change; the graph's Field and Predicate bring it in, field-typed values come
   first, and compose_validator (a copy of the validator block testing the gap value, emitting the label) ranks
   first with full gain and no harm. The record validates against m2_space.v2.schema.json when jsonschema exists.
2. A candidate that edits a declared site (graph Declaration, or the gap's declaration_sites) goes to
   policy_changes.jsonl and never into the space; a correlated relation whose state is absent is listed as an
   architecture change.
3. Without a graph in the report A2 behaves as A0 (which finds nothing at that site) under its own pipeline hash.
"""
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
A2 = os.path.dirname(HERE)
sys.path.insert(0, A2)
import a2  # noqa: E402

TOY = '''import sys
d = open(sys.argv[1], "rb").read()
b = d[0] if d else 0
if b == 0x10:
    print("alpha")
elif b == 0x11:
    print("beta")
elif b == 0x13:
    print("gamma")
else:
    print("unknown")
''' + "".join("pad%d = %d\n" % (k, k) for k in range(20))


def build(tmp, graph, decl_sites=None):
    os.makedirs(tmp + "/src")
    open(tmp + "/src/toy.py", "w").write(TOY)
    os.makedirs(tmp + "/in")
    rows, labels = [], []
    lab = {0x10: "alpha", 0x11: "beta", 0x12: "beta2", 0x13: "gamma"}
    for b in (0x10, 0x11, 0x12, 0x13, 0x30, 0x31):
        for k in range(10):
            iid = "i%02x_%d" % (b, k)
            open("%s/in/%s.bin" % (tmp, iid), "wb").write(bytes([b]) + bytes((b + k + j) % 251 for j in range(8)))
            rows.append({"input_id": iid, "path": "in/%s.bin" % iid})
            labels.append({"input_id": iid, "label": lab.get(b, "unknown")})
    open(tmp + "/inputs.jsonl", "w").write("\n".join(json.dumps(r) for r in rows))
    open(tmp + "/labels.jsonl", "w").write("\n".join(json.dumps(r) for r in labels))
    iface = {"target_source": "src", "executor": [sys.executable, tmp + "/src/toy.py", "{input}"], "projection": "w",
             "inputs": "inputs.jsonl", "references": {"labels": "labels.jsonl"}, "budget": {}}
    json.dump(iface, open(tmp + "/interface.json", "w"))
    os.makedirs(tmp + "/m1/artifacts")
    gap = {"gap_id": "g01", "rank": 1, "input_cluster": {"input_ids": ["i12_%d" % k for k in range(10)]},
           "sites": [{"file": "toy.py", "start_line": 30, "end_line": 30, "role": "dispatch", "confidence": 0.3}]}
    if decl_sites:
        gap["declaration"] = {"tag": "undeclared", "declaration_sites": decl_sites}
    rep = {"schema": "m1-report/2", "gaps": [gap]}
    if graph is not None:
        raw = json.dumps(graph).encode()
        open(tmp + "/m1/artifacts/host_graph.json", "wb").write(raw)
        rep["capability_model"] = {"summary": "toy", "artifacts": [
            {"path": "artifacts/host_graph.json", "sha256": a2.m2.sha(raw), "kind": "other"}]}
    json.dump(rep, open(tmp + "/m1/report.json", "w"))


GRAPH = {"schema": "a2-host-graph/1", "root": "src", "files": [], "placebo": None, "edges": [], "switches": {},
         "nodes": [
             {"id": "O0", "type": "Outcome", "class": "NoDispatch", "reason": "unknown", "site": "toy.py:11",
              "function": "<module>", "stmt_span": [11, 11]},
             {"id": "F0", "type": "Field", "family": None, "name": "b", "offset": 0, "width": 1, "endianness": "byte",
              "dynamic": False, "sites": ["toy.py:3"]},
             {"id": "P1", "type": "Predicate", "kind": "Const", "op": "==", "args": {"fields": ["F0"], "literal": ["0x11"], "text": "b == 0x11"},
              "site": "toy.py:6", "function": "<module>"},
             {"id": "O1", "type": "Outcome", "class": "Identified", "reason": "beta", "site": "toy.py:7",
              "function": "<module>", "stmt_span": [7, 7]},
             {"id": "V1", "type": "Validator", "predicates": ["P1"], "outcome": "O1", "function": "<module>",
              "site": "toy.py:6", "stmt_span": [6, 7], "precedence": 1}]}


def run(tmp):
    return a2.main(["--interface", tmp + "/interface.json", "--m1-report", tmp + "/m1/report.json", "--out",
                    tmp + "/m2", "--arm", "R-label", "--workers", "4"])


def schema_ok(rec):
    try:
        import jsonschema
    except ImportError:
        return True
    s = json.load(open(os.path.join(A2, "..", "..", "experiments", "m1_discovery", "m2_space.v2.schema.json")))
    jsonschema.validate(rec, s)
    return True


class T(unittest.TestCase):
    def test_graph_brings_site_and_composition(self):
        tmp = tempfile.mkdtemp()
        build(tmp, GRAPH)
        run(tmp)
        rec = json.load(open(tmp + "/m2/spaces/g01.json"))
        self.assertEqual(rec["schema"], "m2-space/2")
        self.assertTrue(schema_ok(rec))
        log = [json.loads(x) for x in open(tmp + "/m2/spaces/g01/search_log.jsonl")]
        top = log[0]
        self.assertEqual((top["value"], top["gain"], top["harm"]), (0x12, 10, 0), log[:3])
        self.assertIn(top["template"], ("compose_validator", "clone_arm"))
        # the composition is built from the graph alone (no M1 site near it); here it equals A0's clone_arm diff,
        # so the space keeps one copy under the first template
        h = a2.A2Hooks(GRAPH)
        lines = TOY.splitlines()
        comp = h.construct(tmp + "/src", {"gap_id": "g01"}, {"values": [(0x12, "traffic")], "expect": "beta2",
                                                             "sites": []}, 10)
        self.assertEqual([c["template"] for c in comp], ["compose_validator"])
        self.assertIn(comp[0]["candidate_id"], {c["candidate_id"] for c in log[:2]})
        self.assertEqual(comp[0]["new_lines"][7:9], ['elif b == 0x12:', '    print("beta2")'], lines)
        note = json.load(open(tmp + "/m2/spaces/g01/a2_knowledge.json"))
        self.assertEqual([v["value"] for v in note["field_values"]][:1], [0x12])
        self.assertEqual(note["graph_sites"], ["P1"])
        prov = [json.loads(x)["path"] for x in open(tmp + "/m2/provenance_read.jsonl")]
        self.assertTrue(any(p.endswith("host_graph.json") for p in prov))
        cands = {json.loads(x)["candidate_id"]: json.loads(x)["diff"] for x in open(tmp + "/m2/spaces/g01/candidates.jsonl")}
        tree = tmp + "/applied"
        shutil.copytree(tmp + "/src", tree)
        self.assertEqual(subprocess.run(["patch", "-p1", "-d", tree], input=cands[top["candidate_id"]].encode(),
                                        capture_output=True).returncode, 0)
        out = subprocess.run([sys.executable, tree + "/toy.py", tmp + "/in/i12_3.bin"], capture_output=True).stdout
        self.assertEqual(out.strip(), b"beta2")

    def test_declared_edits_are_policy_changes(self):
        tmp = tempfile.mkdtemp()
        g = json.loads(json.dumps(GRAPH))
        g["nodes"].append({"id": "D1", "type": "Declaration", "source": "code", "site": "toy.py:6", "family": None,
                           "text": "declared", "flag": None})
        g["nodes"].append({"id": "R1", "type": "Relation", "tier": "correlated", "fields": [], "predicates": [],
                           "state": "absent", "function": "<module>", "site": "toy.py:1"})
        g["nodes"].append({"id": "R2", "type": "Relation", "tier": "correlated", "fields": [], "predicates": [],
                           "state": "absent", "function": "elsewhere", "site": "other.py:1"})  # not near: not listed
        build(tmp, g, decl_sites=["toy.py:4"])
        run(tmp)
        gdir = tmp + "/m2/spaces/g01"
        pol = [json.loads(x) for x in open(gdir + "/policy_changes.jsonl")]
        self.assertTrue(pol and all(p["declaration_site"] in ("toy.py:4", "toy.py:6") for p in pol))
        space = {json.loads(x)["candidate_id"] for x in open(gdir + "/candidates.jsonl")} if os.path.exists(gdir + "/candidates.jsonl") else set()
        self.assertFalse(space & {p["candidate_id"] for p in pol})
        for p in pol:  # every routed diff really touches a declared line
            self.assertTrue(any(x.startswith("-") and ("0x10" in x or "0x11" in x) for x in p["diff"].splitlines()), p["diff"])
        arch = [json.loads(x) for x in open(gdir + "/architecture_changes.jsonl")]
        self.assertEqual([r["relation"] for r in arch], ["R1"])
        if os.path.exists(tmp + "/m2/spaces/g01.json"):
            rec = json.load(open(tmp + "/m2/spaces/g01.json"))
            self.assertTrue(schema_ok(rec))
            self.assertIn("policy_changes", rec)

    def test_no_graph_is_a0_with_v2_schema(self):
        tmp = tempfile.mkdtemp()
        build(tmp, None)
        run(tmp)
        self.assertFalse(os.path.exists(tmp + "/m2/spaces/g01.json"))
        skipped = json.load(open(tmp + "/m2/gaps_without_space.json"))
        self.assertEqual([g["gap_id"] for g in skipped], ["g01"])
        self.assertNotEqual(a2.pipeline_sha256(), a2.m2.pipeline_sha256())


if __name__ == "__main__":
    unittest.main()
