"""REHEARSAL-1 items 2 and 5 (dev_run --expect-d0-tree, --d0-strip-report): the run is bound to the D0 the operator placed and to
the bytes of that D0's strip report; WORK/d0_check.json records counts and booleans only; a counted setting needs both and a
counted-shaped report; nothing is computed or written when the flags are off in a dev run."""
import hashlib
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from run import dev_run as DR   # noqa: E402
from adapter.protocol import clone as CL   # noqa: E402

COUNTED_REPORT = {"set": "wf-t", "go_only": True, "label_token": "fam-0123456789", "label_token_source": "supplied",
                  "tokenized": {"go/x.go": 1}, "repin_pack": {"lock_rewritten": True},
                  "catalog": {"family_profile_dropped": True, "description_aligned": True}, "counted": True,
                  "residue_after_strip": {}, "json": {}, "python": {}, "go_test": {}, "removed_top_level": ["docs"]}


def tree():
    d = tempfile.mkdtemp()
    clone = os.path.join(d, "clone")
    os.makedirs(os.path.join(clone, "go"))
    with open(os.path.join(clone, "go", "a.go"), "w") as f:
        f.write("package a\n")
    return d, clone


def report(d, rep):
    raw = json.dumps(rep).encode()
    p = os.path.join(d, "strip_report_%s.json" % hashlib.sha256(raw).hexdigest()[:12])
    with open(p, "wb") as f:
        f.write(raw)
    return [p, hashlib.sha256(raw).hexdigest()]


class D0Check(unittest.TestCase):
    def test_expected_tree_is_recorded_and_another_is_refused(self):
        d, clone = tree()
        tid = CL.tree_id(clone)
        out = DR.d0_check(clone, d, tid[:16])
        self.assertEqual(out, {"d0_tree": tid, "expect_d0_tree": tid[:16], "equal": True})
        with open(os.path.join(d, "d0_check.json")) as f:
            self.assertEqual(json.load(f), out)
        wrong = ("0" if tid[0] != "0" else "1") + tid[1:16]
        with self.assertRaises(SystemExit) as e:
            DR.d0_check(clone, d, wrong)
        self.assertIn("is not the expected D0", str(e.exception))

    def test_strip_report_bytes_are_checked_and_only_counts_recorded(self):
        d, clone = tree()
        rep = dict(COUNTED_REPORT, residue_after_strip={"go/secret_name.go": 2})
        p, sha = report(d, rep)
        with self.assertRaises(SystemExit) as e:
            DR.d0_check(clone, d, None, [p, "0" * 64])
        self.assertIn("does not hash", str(e.exception))
        out = DR.d0_check(clone, d, None, [p, sha])
        self.assertEqual(out["strip_report"], {"sha256": sha, "label_token_source": "supplied", "counted": True, "go_only": True,
                                               "repin_pack": True, "tokenized": True, "catalog_aligned": True, "residue_files": 1})
        text = json.dumps(out)
        for leak in ("secret_name", "fam-0123456789", p, "wf-t"):   # no residue file names, token, custody path or set id
            self.assertNotIn(leak, text)

    def test_counted_needs_both_and_a_counted_report(self):
        d, clone = tree()
        tid = CL.tree_id(clone)
        good = report(d, COUNTED_REPORT)
        for expect, rep in ((None, good), (tid[:16], None)):
            with self.assertRaises(SystemExit) as e:
                DR.d0_check(clone, d, expect, rep, counted=True)
            self.assertIn("needs --expect-d0-tree and --d0-strip-report", str(e.exception))
        for bad in ({"label_token_source": "set-id (dev only)"}, {"counted": False}, {"residue_after_strip": {"go/a.go": 1}},
                    {"catalog": {"family_profile_dropped": True}}):
            with self.assertRaises(SystemExit) as e:
                DR.d0_check(clone, d, tid[:16], report(d, dict(COUNTED_REPORT, **bad)), counted=True)
            self.assertIn("a counted setting needs a strip report", str(e.exception))
        self.assertTrue(DR.d0_check(clone, d, tid, good, counted=True)["equal"])

    def test_dev_report_is_recorded_not_refused_in_a_dev_run(self):
        d, clone = tree()
        rep = dict(COUNTED_REPORT, label_token_source="set-id (dev only)", counted=False)
        out = DR.d0_check(clone, d, None, report(d, rep))
        self.assertEqual((out["strip_report"]["label_token_source"], out["strip_report"]["counted"]), ("set-id (dev only)", False))

    def refused(self, msg, *extra):
        argv = sys.argv
        sys.argv = ["dev_run.py", "--work", os.path.join(tempfile.mkdtemp(), "w"), "--traffic", "x", "--holdout", "x",
                    "--cand-cap", "64", *extra]
        try:
            with self.assertRaises(SystemExit) as e:
                DR.main()
        finally:
            sys.argv = argv
        self.assertIn(msg, str(e.exception))

    def test_argument_checks(self):
        for bad in ("abc", "A" * 16, "0" * 15, "0" * 65):
            self.refused("16 to 64 lower-case hex", "--expect-d0-tree", bad)
        self.refused("is for a pre-stripped D0", "--d0-strip-report", "r.json", "0" * 64, "--learner-strip", "spec.json")

    def run_main_on_empty_clone(self, *extra):
        calls = []
        real = DR.d0_check
        DR.d0_check = lambda *a, **k: calls.append(a)
        work = os.path.join(tempfile.mkdtemp(), "w")
        os.makedirs(os.path.join(work, "clone"))   # an existing clone: no materialize, no knockouts
        argv = sys.argv
        sys.argv = ["dev_run.py", "--work", work, "--traffic", os.devnull, "--holdout", os.devnull, "--cand-cap", "64", *extra]
        try:
            DR.main()
        except BaseException:   # the adapter or the run fails on the empty clone; only whether d0_check ran matters
            pass
        finally:
            sys.argv = argv
            DR.d0_check = real
        return calls, work

    def test_off_in_a_dev_run_without_the_flags(self):
        calls, work = self.run_main_on_empty_clone()
        self.assertEqual(calls, [])
        self.assertFalse(os.path.exists(os.path.join(work, "d0_check.json")))
        calls, _ = self.run_main_on_empty_clone("--expect-d0-tree", "0" * 16)   # the same path with the flag reaches d0_check
        self.assertEqual(len(calls), 1)

if __name__ == "__main__":
    unittest.main()
