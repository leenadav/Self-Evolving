import json, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
import a2, a2_common as A, go_lift, host_graph as H
import schema_check

GO = '''package toy

import "example.com/toy/parsing"

// Reason strings below are the toy host's typed refusals.
var noDispatch = map[string]bool{"No supported structure matched": true, "Prefix outside the toy scope": true}

func classify(d []byte) (string, error) {
	if len(d) < 4 {
		return "", parsing.Malformed("message shorter than the header")
	}
	kind := d[0]
	ver := d[1]
	if kind == 0x10 && ver == 1 {
		return "alpha", nil
	}
	if kind == 0x11 {
		return "beta", nil
	}
	if kind == 0x12 {
		return "", parsing.Unsupported("legacy framing is not handled")
	}
	if kind == 0x13 && len(d) > 8 {
		return "", parsing.Malformed("length field exceeds the message")
	}
	if kind == 0x14 {
		return "", errNoDispatch("Prefix outside the toy scope")
	}
	return "", errNoDispatch("No supported structure matched")
}
'''
GO_TEST = '''package toy

func TestScope(t *testing.T) { _ = "Prefix outside the toy scope" }
'''
CATALOG = {"protocols": [{"family": "alpha", "requires_hint": False}, {"family": "beta", "requires_hint": False}, {"family": "gamma", "requires_hint": True}]}
README = "# toy\n\nThe toy declares that the prefix class 'Prefix outside the toy scope' is out of scope.\n"
EXEC = '''import sys, json
d = open(sys.argv[1], "rb").read()
k = d[0] if d else 0
v = d[1] if len(d) > 1 else 0
def out(status, reason=""): print(json.dumps({"status": status, "reason": reason}))
if len(d) < 4: out("unknown", "message shorter than the header")
elif k == 0x10 and v == 1: out("identified", "alpha")
elif k == 0x11: out("identified", "beta")
elif k == 0x12: out("unknown", "legacy framing is not handled")
elif k == 0x13 and len(d) > 8: out("unknown", "length field exceeds the message")
elif k == 0x14: out("unknown", "Prefix outside the toy scope")
else: out("unknown", "No supported structure matched")
'''


def build(tmp, with_docs=True):
    os.makedirs(tmp + "/src/toy"); os.makedirs(tmp + "/in")
    open(tmp + "/src/toy/toy.go", "w").write(GO)
    open(tmp + "/src/toy/toy_test.go", "w").write(GO_TEST)
    open(tmp + "/src/catalog.json", "w").write(json.dumps(CATALOG, indent=1))
    if with_docs:
        open(tmp + "/src/README.md", "w").write(README)
    open(tmp + "/exec.py", "w").write(EXEC)
    rows, labels = [], []
    # 0x16 is the concealed gap: the host answers "no structure" where the reference says beta; 0x12, 0x13, 0x14 are declared or malformed behaviour
    plan = [(0x10, "alpha", 10), (0x11, "beta", 14), (0x12, "delta", 10), (0x13, "epsilon", 10), (0x14, "zeta", 10), (0x15, "gamma", 10), (0x16, "beta", 6), (0x30, "unknown", 12)]
    for b, lab, cnt in plan:
        for k in range(cnt):
            iid = "i%02x_%d" % (b, k)
            body = bytes([b, 1 if b == 0x10 else 0]) + bytes((b * 7 + k * 13 + j) % 251 for j in range(12))
            open("%s/in/%s.bin" % (tmp, iid), "wb").write(body)
            rows.append({"input_id": iid, "path": "in/%s.bin" % iid})
            labels.append({"input_id": iid, "label": lab})
    open(tmp + "/inputs.jsonl", "w").write("\n".join(json.dumps(r) for r in rows))
    open(tmp + "/labels.jsonl", "w").write("\n".join(json.dumps(r) for r in labels))
    json.dump({"target_source": "src", "executor": [sys.executable, tmp + "/exec.py", "{input}"], "projection": "a JSON object with status and reason", "inputs": "inputs.jsonl",
               "references": {"labels": "labels.jsonl"}, "budget": {"wall_seconds": 120, "reference_queries": 0}}, open(tmp + "/interface.json", "w"))
    return tmp + "/interface.json"


class Args:
    pass


def run(arm="R-label", ablate="", placebo="", with_docs=True):
    tmp = tempfile.mkdtemp(); ip = build(tmp, with_docs)
    a = Args(); a.interface, a.out, a.run_id, a.system_id, a.arm, a.seed, a.llm, a.ablate, a.placebo = ip, tmp + "/out", "t", "A2", arm, 0, "off", ablate, placebo
    rep = a2.run(a)
    errs = schema_check.check_report(rep)
    assert not errs, errs[:5]                 # every report/2 these tests produce validates against m1_report.v2.schema.json
    return tmp, rep


def by_id(rep, prefix):
    for g in rep["gaps"]:
        if any(i.startswith(prefix) for i in g["input_cluster"]["input_ids"]):
            return g
    return None


class T(unittest.TestCase):
    def test_lift_toy(self):
        tmp, rep = run()
        g = json.load(open(tmp + "/out/artifacts/host_graph.json"))
        kinds = {n["type"] for n in g["nodes"]}
        self.assertTrue({"Field", "Predicate", "Validator", "Probe", "Outcome", "Declaration", "Example"} <= kinds)
        outs = [n for n in g["nodes"] if n["type"] == "Outcome"]
        self.assertEqual(sorted((o["class"], o["reason"]) for o in outs),
                         [("Malformed", "length field exceeds the message"), ("Malformed", "message shorter than the header"), ("NoDispatch", "No supported structure matched"),
                          ("NoDispatch", "Prefix outside the toy scope"), ("Unsupported", "legacy framing is not handled")])
        fields = [n for n in g["nodes"] if n["type"] == "Field"]
        self.assertIn((0, 1), {(f["offset"], f["width"]) for f in fields})
        self.assertIn((1, 1), {(f["offset"], f["width"]) for f in fields})
        self.assertTrue(all(o["function_span"][0] <= o["stmt_span"][0] <= o["stmt_span"][1] <= o["function_span"][1] for o in outs))
        self.assertTrue(all(n["function_span"] for n in g["nodes"] if n["type"] in ("Validator", "Probe")))
        rel = [n for n in g["nodes"] if n["type"] == "Relation"]
        self.assertTrue(any(r["tier"] == "correlated" and r["state"] == "absent" for r in rel))   # the toy keeps no state
        kinds_p = {p["kind"] for p in g["nodes"] if p["type"] == "Predicate"}
        self.assertTrue({"Const", "LenRel"} <= kinds_p)
        self.assertEqual(g["schema"], A.GRAPH_SCHEMA)
        shutil.rmtree(tmp)

    def test_tags_and_ranking(self):
        tmp, rep = run()
        self.assertEqual(rep["schema"], "m1-report/2")
        tags = {g["gap_id"]: g["declaration"]["tag"] for g in rep["gaps"]}
        lim = by_id(rep, "i12_"); mal = by_id(rep, "i13_"); scope = by_id(rep, "i14_"); gap = by_id(rep, "i16_"); hint = by_id(rep, "i15_")
        self.assertEqual(hint["declaration"]["tag"], "declared_limit")   # no-hint path of a family the catalog flags requires_hint (R-label names it)
        self.assertEqual(hint["declaration"]["outcome_class"], "NoDispatch")
        self.assertEqual(lim["declaration"]["tag"], "declared_limit")
        self.assertEqual(lim["declaration"]["outcome_class"], "Unsupported")
        self.assertEqual(mal["declaration"]["tag"], "undeclared")        # Malformed is never excused
        self.assertEqual(mal["declaration"]["outcome_class"], "Malformed")
        self.assertEqual(scope["declaration"]["tag"], "declared_scope")  # documented no-dispatch reason
        self.assertEqual(gap["declaration"]["tag"], "undeclared")
        self.assertTrue(all(":" in s for s in lim["declaration"]["declaration_sites"]))
        ranks = [g["rank"] for g in rep["gaps"]]
        self.assertEqual(sorted(ranks), list(range(1, len(ranks) + 1)))
        undeclared = [g["rank"] for g in rep["gaps"] if g["declaration"]["tag"] == "undeclared"]
        declared = [g["rank"] for g in rep["gaps"] if g["declaration"]["tag"] != "undeclared"]
        self.assertLess(max(undeclared), min(declared))                   # only undeclared clusters rank ahead
        shutil.rmtree(tmp)

    def test_ledger_off_equals_a0_order(self):
        tmp, rep = run(ablate="ledger")
        self.assertTrue(all(g["declaration"]["tag"] == "undeclared" for g in rep["gaps"]))
        tmp2 = tempfile.mkdtemp(); ip = build(tmp2)
        sys.path.insert(0, A.A0_DIR)
        import m1
        a = Args(); a.interface, a.out, a.run_id, a.system_id, a.arm, a.seed, a.llm = ip, tmp2 + "/out", "t", "A0", "R-label", 0, "off"
        r0 = m1.run(a)
        self.assertEqual(schema_check.check_report_v1(r0), [])                # A0's output passes through here: report/1 validates against its own schema
        ids2 = [sorted(g["input_cluster"]["input_ids"]) for g in rep["gaps"]]
        ids0 = [sorted(g["input_cluster"]["input_ids"]) for g in r0["gaps"]]
        self.assertEqual(ids2, ids0)
        shutil.rmtree(tmp); shutil.rmtree(tmp2)

    def test_placebo_l_changes_declared_set_and_p_changes_graph(self):
        tmp, base = run()
        tmpl, rl = run(placebo="L")
        tl = {g["gap_id"]: g["declaration"]["tag"] for g in rl["gaps"]}
        self.assertEqual(json.load(open(tmpl + "/out/artifacts/host_graph.json"))["placebo"], "L")
        lim_l = by_id(rl, "i12_")
        self.assertNotEqual(lim_l["declaration"]["tag"], "declared_limit")    # its declaration moved to another site
        self.assertEqual(by_id(rl, "i13_")["declaration"]["tag"], "undeclared")  # Malformed still never excused
        tmpp, rp = run(placebo="P")
        gp = json.load(open(tmpp + "/out/artifacts/host_graph.json")); gb = json.load(open(tmp + "/out/artifacts/host_graph.json"))
        self.assertEqual(gp["placebo"], "P")
        self.assertEqual(len(gp["nodes"]), len(gb["nodes"]))                 # same size
        self.assertEqual(sorted(n["kind"] for n in gp["nodes"] if n["type"] == "Predicate"), sorted(n["kind"] for n in gb["nodes"] if n["type"] == "Predicate"))
        shutil.rmtree(tmp); shutil.rmtree(tmpl); shutil.rmtree(tmpp)

    def test_ablation_lattice_runs_and_tests_switch(self):
        import itertools
        n = 0
        tags = {}
        for r in range(0, 5):
            for off in itertools.combinations(A.SWITCHES, r):
                tmp, rep = run(ablate=",".join(off))
                n += 1
                tags[off] = sorted((g["input_cluster"]["input_ids"][0][:3], g["declaration"]["tag"]) for g in rep["gaps"])
                shutil.rmtree(tmp)
        self.assertEqual(n, 16)                                              # the full lattice over the four switches
        self.assertTrue(all(t == "undeclared" for _, t in tags[("ledger",)]))
        full = dict(tags[()])
        self.assertEqual(full["i14"], "declared_scope")
        self.assertEqual(dict(tags[("tests",)])["i14"], "declared_scope")    # the documented reason still counts without the tests
        tmp, rep = run(ablate="tests")
        g = json.load(open(tmp + "/out/artifacts/host_graph.json"))
        self.assertFalse([x for x in g["nodes"] if x["type"] == "Example"])
        shutil.rmtree(tmp)

    def test_m3_dev_task_a2_equals_a0(self):
        """A host without declared limits: A2 must rank exactly as A0 (it excuses nothing)."""
        sys.path.insert(0, os.path.join(ROOT, "..", "m3_generator"))
        import generate as G
        t = G.draw("E1", 1, 3, 11, "D")
        tmp = tempfile.mkdtemp(); os.makedirs(tmp + "/src"); os.makedirs(tmp + "/in")
        G.write_bundle(t, tmp + "/b", with_labels=True)
        shutil.copy(tmp + "/b/engine.py", tmp + "/src/engine.py")
        rows, labs = [], []
        lab = {r["input_id"] if "input_id" in r else r.get("id"): r for r in []}
        for part in ("symptom", "ordinary"):
            for k, line in enumerate(open("%s/b/inputs/%s.jsonl" % (tmp, part))):
                r = json.loads(line); iid = "%s%d" % (part[:2], k)
                open("%s/in/%s.bin" % (tmp, iid), "wb").write(bytes.fromhex(r["hex"]))
                rows.append({"input_id": iid, "path": "in/%s.bin" % iid})
        open(tmp + "/inputs.jsonl", "w").write("\n".join(json.dumps(r) for r in rows))
        open(tmp + "/exec.py", "w").write("import sys\nsys.path.insert(0, %r)\nfrom engine import classify\nprint(classify(open(sys.argv[1], 'rb').read()))\n" % (tmp + "/src"))
        json.dump({"target_source": "src", "executor": [sys.executable, tmp + "/exec.py", "{input}"], "projection": "a class word; None when nothing matches", "inputs": "inputs.jsonl",
                   "references": {}, "budget": {"wall_seconds": 200, "reference_queries": 0}}, open(tmp + "/interface.json", "w"))
        sys.path.insert(0, A.A0_DIR)
        import m1
        a = Args(); a.interface, a.out, a.run_id, a.system_id, a.arm, a.seed, a.llm = tmp + "/interface.json", tmp + "/o0", "t", "A0", "R-none", 0, "off"
        r0 = m1.run(a)
        a2args = Args(); a2args.interface, a2args.out, a2args.run_id, a2args.system_id, a2args.arm, a2args.seed, a2args.llm, a2args.ablate, a2args.placebo = tmp + "/interface.json", tmp + "/o2", "t", "A2", "R-none", 0, "off", "", ""
        r2 = a2.run(a2args)
        self.assertEqual(schema_check.check_report(r2), [])
        self.assertEqual([g["input_cluster"]["input_ids"] for g in r0["gaps"]], [g["input_cluster"]["input_ids"] for g in r2["gaps"]])
        self.assertEqual([g["sites"] for g in r0["gaps"]], [g["sites"] for g in r2["gaps"]])
        self.assertTrue(r0["gaps"])                                          # not vacuous
        self.assertTrue(all(g["declaration"]["tag"] == "undeclared" for g in r2["gaps"]))
        shutil.rmtree(tmp)

    def test_r_none_cannot_use_labels_for_hint_paths(self):
        tmp, rep = run(arm="R-none")
        self.assertTrue(all(g["declaration"]["tag"] != "declared_limit" or g["declaration"].get("outcome_class") == "Unsupported" for g in rep["gaps"]))
        shutil.rmtree(tmp)

    def test_schema_valid_and_deterministic(self):
        t1, r1 = run(); t2, r2 = run()
        strip = lambda r: json.dumps({k: v for k, v in r.items() if k not in ("self_reported_cost", "run")}, sort_keys=True).replace(t1, "T").replace(t2, "T")
        self.assertEqual(strip(r1), strip(r2))
        schema = os.path.join(ROOT, "..", "..", "experiments", "m1_discovery", "m1_report.v2.schema.json")
        if os.path.exists(schema):
            s = json.load(open(schema))
            kinds = s["$defs"] and s["properties"]["capability_model"]["properties"]["artifacts"]["items"]["properties"]["kind"]["enum"]
            for art in r1["capability_model"]["artifacts"]:
                self.assertIn(art["kind"], kinds)
            for g in r1["gaps"]:
                self.assertIn(g["declaration"]["tag"], s["$defs"]["gap"]["properties"]["declaration"]["properties"]["tag"]["enum"])
        shutil.rmtree(t1); shutil.rmtree(t2)

    def test_schema_validator_rejects_a_bad_report(self):
        tmp, rep = run()
        bad = json.loads(json.dumps(rep))
        bad["capability_model"]["artifacts"][1]["kind"] = "host_graph"          # the earlier mistake: a kind outside the enum
        self.assertTrue(schema_check.check_report(bad))
        badv1 = json.loads(json.dumps(rep)); badv1["schema"] = "m1-report/2"
        self.assertTrue(schema_check.check_report_v1(badv1))                 # report/2 is not a report/1
        bad2 = json.loads(json.dumps(rep)); bad2["gaps"][0]["declaration"]["tag"] = "excused"
        self.assertTrue(schema_check.check_report(bad2))
        shutil.rmtree(tmp)

    def test_frozen_hash(self):
        text = open(os.path.join(ROOT, "FROZEN_A2.md")).read()
        self.assertIn(A.a2_sha256(), text)
        self.assertIn(A.a0_sha256(), text)

    def test_hash_covers_a0_and_no_target_names(self):
        self.assertEqual(len(A.a2_sha256()), 64)
        bad = ["ntp", "stun", "ike", "dns", "dhcp", "quic", "memcached", "openvpn", "wireguard", "tftp", "snmp", "radius", "protocol"]
        import re
        for fn in os.listdir(ROOT):
            if fn.endswith(".py"):
                text = open(os.path.join(ROOT, fn)).read().lower()
                for w in bad:
                    self.assertIsNone(re.search(r"\b%s\b" % w, text), "%s in %s" % (w, fn))


GO_SWITCH = '''package toy

import "example.com/toy/parsing"

func classify(d []byte) (string, error) {
	if len(d) == 0 {
		return "", parsing.Malformed("empty")
	}
	switch d[0] {
	case 0x01, 0x02:
		return "alpha", nil
	case 0x05:
		return "", parsing.Unsupported("kind five is not handled")
	default:
		return "", parsing.Malformed("unknown kind")
	}
}

func second(d []byte) (string, error) {
	b := d[1]
	switch {
	case b > 7 && len(d) < 4:
		return "", parsing.Malformed("short for a large b")
	case b == 3:
		return "beta", nil
	}
	switch v := interface{}(b).(type) {
	case int:
		_ = v
	}
	if d[2] == 9 {
		return "", parsing.Malformed("nine")
	}
	return "", parsing.Malformed("tail")
}
'''


class Switch(unittest.TestCase):
    def lift(self):
        tmp = tempfile.mkdtemp()
        os.makedirs(tmp + "/toy")
        with open(tmp + "/toy/toy.go", "w") as f:
            f.write(GO_SWITCH)

        def rd(p, mode="rb"):
            with open(p, mode) as f:
                return f.read()
        g = go_lift.lift(tmp, rd, {"grammar": True, "precedence": True, "tests": True, "ledger": True})
        shutil.rmtree(tmp)
        return g

    def test_value_switch_gives_const_predicates_over_the_tag_field(self):
        g = self.lift()
        preds = [n for n in g.of("Predicate") if n["kind"] == "Const" and "0x01" in n["args"]["literal"]]
        self.assertEqual(len(preds), 1)
        self.assertEqual(sorted(preds[0]["args"]["literal"]), ["0x01", "0x02"])
        fld = g.nodes[preds[0]["args"]["fields"][0]]
        self.assertEqual((fld["offset"], fld["width"]), (0, 1))
        five = [n for n in g.of("Predicate") if n["kind"] == "Const" and n["args"]["literal"] == ["0x05"]]
        self.assertEqual(len(five), 1)

    def test_outcomes_in_clauses_are_checked_by_their_case_predicate(self):
        g = self.lift()
        v = [n for n in g.of("Validator") if g.nodes[n["outcome"]]["reason"] == "kind five is not handled"]
        self.assertEqual(len(v), 1)
        self.assertEqual(len(v[0]["predicates"]), 1)
        self.assertEqual(g.nodes[v[0]["predicates"][0]]["args"]["literal"], ["0x05"])
        d = [n for n in g.of("Validator") if g.nodes[n["outcome"]]["reason"] == "unknown kind"]
        self.assertEqual(d[0]["predicates"], [])            # default carries no predicate
        # the switch's closing brace does not leak the clause: the statement after the switch in `second` is still at function depth
        nine = [n for n in g.of("Validator") if g.nodes[n["outcome"]]["reason"] == "nine"]
        self.assertEqual(len(nine[0]["predicates"]), 1)

    def test_top_level_clauses_are_probes_in_order(self):
        g = self.lift()
        probes = [p for p in g.of("Probe") if p["function"] == "classify"]
        self.assertEqual(sorted(p["precedence"] for p in probes), [1, 2, 3])   # len check, then the two case clauses

    def test_tagless_switch_clauses_are_conditions_and_type_switch_is_skipped(self):
        g = self.lift()
        kinds = [(n["kind"], n["args"]["text"]) for n in g.of("Predicate") if n["function"] == "second"]
        self.assertTrue(any(k == "Const" and "b == 3" in t.replace("  ", " ") for k, t in kinds))
        self.assertFalse(any("int" in t for _, t in kinds))


if __name__ == "__main__":
    unittest.main()
