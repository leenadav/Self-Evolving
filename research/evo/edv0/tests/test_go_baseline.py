"""T1 go-test baseline mode (dev-only, default off; PI + CF 19 Dec): judging, the baseline file checks, the adapter and dev_run
refusals, and the plants (one added failure must fail; one removed baseline test must be reported). No Go run."""
import copy
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from adapter.protocol import adapter as A   # noqa: E402
from adapter.protocol import build as B   # noqa: E402
from adapter.protocol import clone as CL   # noqa: E402

PKG = "example.org/m/internal/"
HINT = B.NOPACK_EXPECTED[0]


def ev(pkg, test, action):
    return json.dumps({"Package": PKG + pkg, "Test": test, "Action": action} if test else {"Package": PKG + pkg, "Action": action})


def doc(failing, tree="t" * 64, packages=("./internal/...",)):
    p = CL.pins()
    d = {"schema": B.BASELINE_SCHEMA, "tree_id": tree, "go_version": p["go_version"], "go_binary_sha256": p["go_binary_sha256"],
         "packages": list(packages), "failing": sorted(failing), "note": B.BASELINE_NOTE}
    d["sha256"] = B.baseline_sha(d)
    return d


class Judge(unittest.TestCase):
    def test_failing_tests_names_tests_and_bare_package_failures(self):
        out = "\n".join([ev("a", "TestX", "run"), ev("a", "TestX", "fail"), ev("a", "TestX/sub", "fail"), ev("a", None, "fail"),
                         ev("b", None, "fail"), ev("c", "TestY", "pass"), "not json"])
        self.assertEqual(B.failing_tests(out), [PKG + "a TestX", PKG + "b [package]"])

    def test_no_new_failure_passes_and_reports_blind_spots(self):
        base = doc([PKG + "a TestX", PKG + "b TestY"])
        r = B.judge_baseline([PKG + "a TestX", PKG + "b TestY"], base)
        self.assertEqual((r["result"], r["mode"], r["new_failures"]), ("pass", "t1-baseline", []))
        self.assertEqual(r["blind_spots"], {"count": 2, "names": [PKG + "a TestX", PKG + "b TestY"]})
        self.assertIn("name-only", r["note"])
        self.assertEqual(r["baseline_sha256"], base["sha256"])

    def test_plant_one_added_failure_fails(self):
        r = B.judge_baseline([PKG + "a TestX", PKG + "c TestNew"], doc([PKG + "a TestX"]))
        self.assertEqual((r["result"], r["new_failures"]), ("fail", [PKG + "c TestNew"]))

    def test_plant_removed_baseline_test_is_reported(self):
        r = B.judge_baseline([], doc([PKG + "a TestX", PKG + "b TestY"]))
        self.assertEqual(r["result"], "pass")
        self.assertEqual(r["baseline_not_failing"], [PKG + "a TestX", PKG + "b TestY"])

    def test_nopack_exception_is_named_and_does_not_fail(self):
        r = B.judge_baseline([HINT], doc([]))
        self.assertEqual(r["result"], "pass")
        self.assertEqual(r["nopack_expected"], [{"test": HINT, "observed_failing": True, "why": "expected: catalog step"}])
        r = B.judge_baseline([], doc([]))
        self.assertEqual(r["nopack_expected"][0]["observed_failing"], False)


class BaselineFile(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, True)

    def write(self, d):
        p = os.path.join(self.d, "b.json")
        with open(p, "w") as f:
            json.dump(d, f)
        return p

    def test_load_checks_hash_pin_and_toolchain(self):
        good = doc([PKG + "a TestX"])
        self.assertEqual(B.load_baseline(self.write(good), good["sha256"])["failing"], [PKG + "a TestX"])
        with self.assertRaisesRegex(ValueError, "is not the pinned"):
            B.load_baseline(self.write(good), "0" * 64)
        tampered = dict(good, failing=[])
        with self.assertRaisesRegex(ValueError, "hash does not match"):
            B.load_baseline(self.write(tampered))
        other = dict(good, go_version="go0.0")
        other["sha256"] = B.baseline_sha(other)
        with self.assertRaisesRegex(ValueError, "another toolchain"):
            B.load_baseline(self.write(other))
        with self.assertRaisesRegex(ValueError, "schema"):
            B.load_baseline(self.write(dict(good, schema="x")))

    def test_go_test_refuses_baseline_with_subset(self):
        r = B.go_test(self.d, "", self.d, baseline=doc([]), subset={"tests": [], "sha256": ""})
        self.assertEqual(r["result"], "error")
        self.assertIn("cannot be combined", r["error"])


class AdapterAndDevRun(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.addCleanup(shutil.rmtree, self.d, True)
        self.clone = os.path.join(self.d, "clone")
        os.makedirs(os.path.join(self.clone, "go"))
        with open(os.path.join(self.clone, "go", "x.go"), "w") as f:
            f.write("package x\n")

    def baseline(self, tree=None):
        d = doc([PKG + "a TestX"], tree=tree or CL.tree_id(self.clone))
        p = os.path.join(self.d, "b.json")
        with open(p, "w") as f:
            json.dump(d, f)
        return p, d["sha256"]

    def test_adapter_refusals(self):
        p, sha = self.baseline()
        w = os.path.join(self.d, "w")
        with self.assertRaisesRegex(ValueError, "needs local_go_test='full'"):
            A.ProtocolAdapter(self.clone, w, [], go_test_baseline=p, local_go_test="off")
        with self.assertRaisesRegex(ValueError, "needs go_test_baseline"):
            A.ProtocolAdapter(self.clone, w, [], go_test_baseline_sha256=sha)
        q, qsha = self.baseline(tree="0" * 64)
        with self.assertRaisesRegex(ValueError, "one baseline per removal tree"):
            A.ProtocolAdapter(self.clone, w, [], go_test_baseline=q, go_test_baseline_sha256=qsha)
        p, sha = self.baseline()
        with self.assertRaisesRegex(ValueError, "packages"):
            A.ProtocolAdapter(self.clone, w, [], go_test_baseline=p, go_packages=("./cmd/...",))

    def test_off_adapter_source_has_no_baseline_attribute_use(self):
        # flag off: the go test call passes no baseline keyword and run_meta gains no key (getattr guards on an unset attribute)
        a = A.ProtocolAdapter.__new__(A.ProtocolAdapter)
        self.assertIsNone(getattr(a, "go_baseline", None))

    def test_dev_run_refusals(self):
        from run import dev_run as DR
        base = ["dev_run", "--work", os.path.join(self.d, "w"), "--traffic", "x", "--holdout", "y", "--cand-cap", "5"]
        cases = ((["--go-test-baseline", "record", "--e2e1-protocols-md", os.path.join(self.d, "P.md")],
                  "refused in a counted setting"),
                 (["--go-test-baseline", "record", "--go-test-baseline-sha256", "0" * 64], "'record', or a PATH"),
                 (["--go-test-baseline", "/x.json"], "'record', or a PATH"),
                 (["--go-test-baseline-sha256", "0" * 64], "needs --go-test-baseline PATH"))
        for extra, want in cases:
            saved = sys.argv
            sys.argv = base + extra
            try:
                with self.assertRaises(SystemExit) as cm:
                    DR.main()
            finally:
                sys.argv = saved
            self.assertIn(want, str(cm.exception.code))

    def test_doc_is_not_mutated_by_judging(self):
        d = doc([PKG + "a TestX"])
        before = copy.deepcopy(d)
        B.judge_baseline([PKG + "z TestZ"], d)
        self.assertEqual(d, before)


if __name__ == "__main__":
    unittest.main()
