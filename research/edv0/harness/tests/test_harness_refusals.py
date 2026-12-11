"""CI-runnable refusals of the DK5 harness (no clone, no Go build, no namespace, no data). The full refusal_tests.py / mask_tests.py
need a pinned clone, the cached b6 and `unshare -r -m`, so they stay lab-run (README.md); these tests cover the refusals that need
none of that: forbidden path fragments, the subprocess (strace) filter, and mask_exec's fail-closed exits (97 before any mount)."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import harness as Hn   # noqa: E402
from harness_paths import FORBIDDEN   # noqa: E402


def run_py(*args, stdin=None):
    return subprocess.run([sys.executable, "-B"] + list(args), input=stdin, capture_output=True, text=True, check=False)


class ForbiddenPaths(unittest.TestCase):
    def test_every_fragment_is_refused(self):
        for frag in FORBIDDEN:
            self.assertTrue(Hn.bad_path("/x/%s/y.jsonl" % frag.strip("/")) or Hn.bad_path("/%s" % frag.strip("/")), frag)

    def test_dev_traffic_is_not_refused(self):
        self.assertIsNone(Hn.bad_path("/x/dk4.jsonl"))


class StraceFilter(unittest.TestCase):
    def test_counts_forbidden_opens_and_the_holdout(self):
        frag = next(f for f in FORBIDDEN if "/" not in f)
        lines = 'openat(AT_FDCWD, "/a/%s/z", O_RDONLY) = 3\nopenat(AT_FDCWD, "/a/holdout.jsonl", O_RDONLY) = 4\nexecve("/bin/true", [], []) = 0\n' % frag
        with tempfile.TemporaryDirectory() as d:
            out = os.path.join(d, "o.json")
            r = run_py(os.path.join(HERE, "strace_filter.py"), out, "/data/holdout.jsonl", stdin=lines)
            self.assertEqual(r.returncode, 0, r.stderr)
            with open(out) as fh:
                c = json.load(fh)["counts"]
        self.assertEqual((c["forbidden"], c["holdout_opened"], c["execve"], c["open"]), (1, 1, 1, 2))


class MaskExecFailsClosed(unittest.TestCase):
    """mask_exec exits 97 before it mounts anything or starts the command."""

    def go(self, lst_text, sha=None):
        with tempfile.TemporaryDirectory() as d:
            lst = os.path.join(d, "list.txt")
            raw = lst_text.replace("@D", d).encode()
            open(lst, "wb").write(raw)
            os.makedirs(os.path.join(d, "canary_masked"))
            marker = os.path.join(d, "ran")
            r = run_py(os.path.join(HERE, "mask_exec.py"), lst, sha or hashlib.sha256(raw).hexdigest(), os.path.join(d, "status.json"),
                       "--", sys.executable, "-c", "open(%r,'w')" % marker)
            return r, os.path.exists(marker)

    def test_bad_sha(self):
        r, ran = self.go("@D/canary_masked\n", sha="0" * 64)
        self.assertEqual(r.returncode, 97)
        self.assertIn("list sha mismatch", r.stderr)
        self.assertFalse(ran)

    def test_no_canary_on_the_list(self):
        r, ran = self.go("@D\n")
        self.assertEqual(r.returncode, 97)
        self.assertIn("no canary directory", r.stderr)
        self.assertFalse(ran)

    def test_missing_path(self):
        r, ran = self.go("@D/does_not_exist\n@D/canary_masked\n")
        self.assertEqual(r.returncode, 97)
        self.assertIn("a listed path is missing", r.stderr)
        self.assertFalse(ran)


class SelfTest(unittest.TestCase):
    def test_harness_self_test(self):
        r = run_py(os.path.join(HERE, "harness.py"), "--self-test")
        self.assertEqual(r.returncode, 0, r.stderr)
        self.assertIn("self-test ok", r.stdout)


if __name__ == "__main__":
    unittest.main()
