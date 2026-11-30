import json, os, shutil, subprocess, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import m1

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


class Args:
    pass


def build(tmp):
    os.makedirs(tmp + "/src"); os.makedirs(tmp + "/in")
    open(tmp + "/src/toy.py", "w").write(TOY)
    rows, labels = [], []
    # the unmodified reference also knows 0x12 -> "beta2"; the target (knocked out) does not
    for b in (0x10, 0x11, 0x12, 0x13, 0x14) + tuple(range(0x30, 0x40)):
        for k in range(10):
            iid = "i%02x_%d" % (b, k)
            body = bytes([b]) + bytes((b * 7 + k * 13 + j) % 251 for j in range(12))
            open("%s/in/%s.bin" % (tmp, iid), "wb").write(body)
            rows.append({"input_id": iid, "path": "in/%s.bin" % iid})
            labels.append({"input_id": iid, "label": {0x10: "alpha", 0x11: "beta", 0x12: "beta2", 0x13: "gamma", 0x14: "delta"}.get(b, "unknown")})
    open(tmp + "/inputs.jsonl", "w").write("\n".join(json.dumps(r) for r in rows))
    open(tmp + "/labels.jsonl", "w").write("\n".join(json.dumps(r) for r in labels))
    iface = {"target_source": "src", "executor": [sys.executable, tmp + "/src/toy.py", "{input}"], "projection": "one class word; unknown when nothing matches",
             "inputs": "inputs.jsonl", "references": {"labels": "labels.jsonl"}, "budget": {"wall_seconds": 120, "reference_queries": 0}}
    json.dump(iface, open(tmp + "/interface.json", "w"))
    return tmp + "/interface.json"


def run(arm):
    tmp = tempfile.mkdtemp(); ip = build(tmp)
    a = Args(); a.interface, a.out, a.run_id, a.system_id, a.arm, a.seed, a.llm = ip, tmp + "/out", "t", "m1-det", arm, 0, "off"
    return tmp, m1.run(a)


TOY_JSON = '''import sys, json
d = open(sys.argv[1], "rb").read()
b = d[0] if d else 0
names = {0x10: ("alpha", 1), 0x11: ("beta", 2), 0x13: ("gamma", 4), 0x14: ("delta", 5)}
if b in names:
    print(json.dumps({"service": {"name": names[b][0], "rev": names[b][1]}, "flags": 0}))
else:
    print(json.dumps({"service": {"name": "none", "rev": 0}, "flags": 0}))
'''


def build_aligned(tmp):
    """Labels are free text in another format than the JSON projection (every label unique, so no value-to-value map exists)."""
    os.makedirs(tmp + "/src"); os.makedirs(tmp + "/in")
    open(tmp + "/src/toy.py", "w").write(TOY_JSON)
    rows, labels = [], []
    nm = {0x10: ("alpha", 1), 0x11: ("beta", 2), 0x12: ("beta2", 3), 0x13: ("gamma", 4), 0x14: ("delta", 5)}
    for b in (0x10, 0x11, 0x12, 0x13, 0x14) + tuple(range(0x30, 0x40)):
        for k in range(10):
            iid = "i%02x_%d" % (b, k)
            open("%s/in/%s.bin" % (tmp, iid), "wb").write(bytes([b]) + bytes((b * 7 + k * 13 + j) % 251 for j in range(12)))
            rows.append({"input_id": iid, "path": "in/%s.bin" % iid})
            lab = "%s version %d / client build %d.%d" % (nm[b][0], nm[b][1], b, k) if b in nm else "none unlisted / client build %d.%d" % (b, k)
            labels.append({"input_id": iid, "label": lab})
    open(tmp + "/inputs.jsonl", "w").write("\n".join(json.dumps(r) for r in rows))
    open(tmp + "/labels.jsonl", "w").write("\n".join(json.dumps(r) for r in labels))
    json.dump({"target_source": "src", "executor": [sys.executable, tmp + "/src/toy.py", "{input}"], "projection": "a JSON object",
               "inputs": "inputs.jsonl", "references": {"labels": "labels.jsonl"}, "budget": {"wall_seconds": 120, "reference_queries": 0}}, open(tmp + "/interface.json", "w"))
    return tmp + "/interface.json"


class T(unittest.TestCase):
    def test_alignment_finds_relabel_when_formats_differ(self):
        tmp = tempfile.mkdtemp(); ip = build_aligned(tmp)
        a = Args(); a.interface, a.out, a.run_id, a.system_id, a.arm, a.seed, a.llm = ip, tmp + "/out", "t", "m1-det", "R-label", 0, "off"
        rep = m1.run(a)
        ids = set()
        for g in rep["gaps"]:
            self.assertEqual(g["evidence"][0]["kind"], "reference_disagreement")
            ids |= set(g["input_cluster"]["input_ids"])
        self.assertEqual(ids, {"i12_%d" % k for k in range(10)})   # the planted relabel (the label names a service the target projects as none), nothing else
        shutil.rmtree(tmp)

    def test_alignment_quiet_when_nothing_is_planted(self):
        tmp = tempfile.mkdtemp(); ip = build_aligned(tmp)
        lab = [json.loads(l) for l in open(tmp + "/labels.jsonl")]
        for r in lab:
            if r["input_id"].startswith("i12_"):
                r["label"] = "none unlisted / client build 18.0"
        open(tmp + "/labels.jsonl", "w").write("\n".join(json.dumps(r) for r in lab))
        a = Args(); a.interface, a.out, a.run_id, a.system_id, a.arm, a.seed, a.llm = ip, tmp + "/out", "t", "m1-det", "R-label", 0, "off"
        rep = m1.run(a)
        self.assertEqual([g for g in rep["gaps"] if g["evidence"][0]["kind"] == "reference_disagreement"], [])
        shutil.rmtree(tmp)

    def test_label_arm_finds_the_missing_branch(self):
        tmp, rep = run("R-label")
        g = rep["gaps"][0]
        self.assertEqual(g["evidence"][0]["kind"], "reference_disagreement")
        self.assertEqual(sorted(g["input_cluster"]["input_ids"]), sorted("i12_%d" % k for k in range(10)))
        s = g["sites"][0]
        self.assertTrue(s["file"].endswith("toy.py"))
        self.assertLessEqual(s["start_line"], 8); self.assertGreaterEqual(s["end_line"], 5)  # the elif chain around 0x11/0x13
        shutil.rmtree(tmp)

    def test_no_reference_cannot_separate_missing_from_unknown(self):
        tmp, rep = run("R-none")
        kinds = {g["evidence"][0]["kind"] for g in rep["gaps"]}
        self.assertEqual(kinds, {"abstention_cluster"})
        ids = set()
        for g in rep["gaps"]:
            ids |= set(g["input_cluster"]["input_ids"])
        self.assertIn("i12_0", ids)       # found, but together with genuinely unknown inputs
        self.assertIn("i30_0", ids)
        shutil.rmtree(tmp)

    def test_deterministic_and_schema(self):
        t1, r1 = run("R-label"); t2, r2 = run("R-label")
        for r in (r1, r2):
            r["self_reported_cost"]["wall_seconds"] = 0
            r["run"]["interface_manifest_sha256"] = "0" * 64
        self.assertEqual(json.dumps(r1, sort_keys=True), json.dumps(r2, sort_keys=True))
        try:
            import jsonschema
        except ImportError:
            self.skipTest("jsonschema not installed")
        schema = json.load(open(os.path.join(HERE, "..", "..", "..", "experiments", "m1_discovery", "m1_report.schema.json")))
        jsonschema.validate(r1, schema)
        shutil.rmtree(t1); shutil.rmtree(t2)

    def test_rev2_rules_and_metamorphic_copy(self):
        t1, r1 = run("R-label")
        n = len(r1["gaps"])
        self.assertEqual([g["rank"] for g in r1["gaps"]], list(range(1, n + 1)))
        for g in r1["gaps"]:
            self.assertLessEqual(len(g["input_cluster"]["input_ids"]), 20)  # 10 % of 200 inputs
            for s in g["sites"]:
                self.assertGreaterEqual(s["end_line"], s["start_line"]); self.assertLessEqual(s["end_line"] - s["start_line"] + 1, 40)
        # metamorphic copy: rename the identifier, rewrite log strings and add a comment full of numbers; the cluster must not move
        global TOY
        orig = TOY
        TOY = orig.replace("d = open", "payload = open").replace("d[0] if d", "payload[0] if payload").replace("len(d)", "len(payload)").replace('"alpha"', '"first"') + "# 0x12 0x11 0x13 notes\n"
        try:
            t2, r2 = run("R-label")
        finally:
            TOY = orig
        self.assertEqual(sorted(r1["gaps"][0]["input_cluster"]["input_ids"]), sorted(r2["gaps"][0]["input_cluster"]["input_ids"]))
        self.assertEqual(r2["gaps"][0]["sites"][0]["file"], "toy.py")
        shutil.rmtree(t1); shutil.rmtree(t2)

    def test_frozen_hash(self):
        import m1_common
        text = open(os.path.join(os.path.dirname(HERE), "FROZEN_DETERMINISTIC.md")).read()
        self.assertIn(m1_common.pipeline_sha256(), text)

    def test_llm_on_refuses(self):
        from localise import llm_name
        with self.assertRaises(NotImplementedError):
            llm_name({}, enabled=True)

    def test_no_target_names_in_pipeline_code(self):
        bad = ["ntp", "stun", "ike", "dns", "dhcp", "quic", "memcached", "openvpn", "wireguard", "tftp", "snmp", "radius", "protocol"]
        for fn in os.listdir(os.path.dirname(HERE)):
            if fn.endswith(".py"):
                text = open(os.path.join(os.path.dirname(HERE), fn)).read().lower()
                import re
                for w in bad:
                    self.assertIsNone(re.search(r"\b%s\b" % w, text), "%s in %s" % (w, fn))


if __name__ == "__main__":
    unittest.main()
