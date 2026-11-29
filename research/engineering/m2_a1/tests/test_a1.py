"""A1 (A0 M2 plus fixed repair templates): template unit tests, the end-to-end ranking of a mask-bit repair, and the frozen hash."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ENG = os.path.dirname(HERE)
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(ENG, "m2_pipeline", "tests"))
import a1  # noqa: E402
import test_m2 as T2  # noqa: E402  (toy helpers)

M1 = os.path.join(ENG, "m1_pipeline")
TOY = '''import sys
d = open(sys.argv[1], "rb").read()
b = d[0] if d else 0
if (b & 0xFF) == 0x10:
    print("alpha")
elif b == 0x11:
    print("beta")
elif b == 0x13:
    print("gamma")
else:
    print("unknown")
'''


class TestTemplates(unittest.TestCase):
    def test_mask_clear_only_bits_a_gap_value_carries(self):
        lines = ["if (b & 0xF0) == 0x10:"]
        out = a1.mask_clear(lines, 1, [(0x90, "traffic")])
        self.assertEqual([b for _, b, _ in out], [4, 7])  # 0x90 carries bits 4 and 7; bits 5 and 6 of the mask stay
        self.assertIn(["if (b & 0x70) == 0x10:"], [n for n, _, _ in out])

    def test_mask_clear_ignores_logical_and(self):
        self.assertEqual(a1.mask_clear(["if a && b == 3:"], 1, [(255, "x")]), [])

    def test_rule_swap_keeps_chain_well_formed(self):
        lines = ["if a == 1:", "    x()", "elif a == 2:", "    y()", "else:", "    z()"]
        new = a1.rule_swap(lines, 1)[0]
        self.assertEqual(new, ["if a == 2:", "    y()", "elif a == 1:", "    x()", "else:", "    z()"])
        self.assertEqual(a1.rule_swap(lines, 5), [])  # else is not an arm head
        self.assertEqual(a1.rule_swap(["//go:build x"], 1), [])

    def test_rule_swap_case_clauses(self):
        lines = ["\tcase 1:", "\t\ta()", "\tcase 2:", "\t\tb()"]
        self.assertEqual(a1.rule_swap(lines, 1)[0], ["\tcase 2:", "\t\tb()", "\tcase 1:", "\t\ta()"])


class TestVersionBranch(unittest.TestCase):
    def it(self, lines):
        return a1.m2.code_items(lines, 1, 1)[0]

    def test_python_arm_copied_as_elif(self):
        lines = ["if ver >= 3:", "    f()", "    g()", "x = 1"]
        new = a1.version_branch("a.py", lines, self.it(lines), 5)[0]
        self.assertEqual(new, ["if ver >= 3:", "    f()", "    g()", "elif ver >= 5:", "    f()", "    g()", "x = 1"])

    def test_brace_arm_copied_before_closing_brace(self):
        lines = ["\tif ver >= 3 {", "\t\tf()", "\t}", "\tx()"]
        new = a1.version_branch("a.go", lines, self.it(lines), 5)[0]
        self.assertEqual(new, ["\tif ver >= 3 {", "\t\tf()", "\t} else if ver >= 5 {", "\t\tf()", "\t}", "\tx()"])

    def test_equality_and_same_value_refused(self):
        self.assertEqual(a1.version_branch("a.py", ["if v == 3:", "    f()"], self.it(["if v == 3:", "    f()"]), 5), [])
        self.assertEqual(a1.version_branch("a.py", ["if v >= 3:", "    f()"], self.it(["if v >= 3:", "    f()"]), 3), [])


class TestEndToEnd(unittest.TestCase):
    def test_mask_repair_found_after_a0_templates(self):
        tmp = tempfile.mkdtemp()
        os.makedirs(tmp + "/src")
        open(tmp + "/src/toy.py", "w").write(TOY)
        lab = {0x10: "alpha", 0x90: "alpha", 0x11: "beta", 0x13: "gamma"}
        T2.inputs(tmp, (0x10, 0x90, 0x11, 0x13) + tuple(range(0x30, 0x38)), lambda b: lab.get(b, "unknown"))
        json.dump({"target_source": "src", "executor": [sys.executable, tmp + "/src/toy.py", "{input}"],
                   "projection": "one class word", "inputs": "inputs.jsonl", "references": {"labels": "labels.jsonl"},
                   "budget": {"wall_seconds": 120, "executor_timeout_seconds": 10}}, open(tmp + "/interface.json", "w"))
        r = subprocess.run([sys.executable, "-B", os.path.join(M1, "m1.py"), "--interface", tmp + "/interface.json",
                            "--out", tmp + "/m1", "--arm", "R-label"], capture_output=True)
        self.assertEqual(r.returncode, 0, r.stderr)
        gid = json.load(open(tmp + "/m1/report.json"))["gaps"][0]["gap_id"]
        a1.main(["--interface", tmp + "/interface.json", "--m1-report", tmp + "/m1/report.json", "--out", tmp + "/m2",
                 "--arm", "R-label", "--seed", "0", "--workers", "4"])
        rec = json.load(open("%s/m2/spaces/%s.json" % (tmp, gid)))
        self.assertEqual(rec["schema"], "m2-space/1")
        self.assertEqual(rec["run"]["pipeline_sha256"], a1.pipeline_sha256())
        log = [json.loads(x) for x in open("%s/m2/spaces/%s/search_log.jsonl" % (tmp, gid))]
        self.assertTrue(any(x["template"] == "mask_clear" and x["gain"] > 0 and x["harm"] == 0 for x in log), log[:5])


class TestFrozen(unittest.TestCase):
    def test_system_json(self):
        sys.path.insert(0, os.path.join(ENG, "arm_harness"))
        import harness_v2
        from arm_harness import tree_sha
        decl = json.load(open(os.path.join(HERE, "SYSTEM.json")))
        dst = os.path.join(tempfile.mkdtemp(), "p")
        harness_v2.copy_program(HERE, dst, decl["program_include"])
        self.assertEqual(tree_sha(dst), decl["program_sha256"])
        self.assertEqual(decl["pipeline_sha256"], a1.pipeline_sha256())
        self.assertEqual(decl["system_id"], "A1-M2")

    def test_a0_unchanged(self):
        self.assertTrue(a1.m2.pipeline_sha256().startswith("62abaf5f"))


if __name__ == "__main__":
    unittest.main()
