"""FILETYPE-2 on invented data only."""
import importlib.util
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)


def load(name):
    spec = importlib.util.spec_from_file_location("code_" + name, os.path.join(HERE, "code", name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


D, R = load("draw"), load("run")


class T(unittest.TestCase):
    def test_verdict_and_outcome(self):
        new, old, sh = {"tp": 90, "n": 100, "fp_plain": 9, "neg_plain": 1000, "confused": 2, "confusers": 40}, {"tp": 10, "n": 100}, [{"tp": 1, "n": 100}] * 5
        self.assertEqual(R.verdict(new, old, sh, 100), "ADDED")
        self.assertEqual(R.verdict(new, old, sh, 99), "undecidable")
        self.assertEqual(R.verdict(dict(new, tp=84, fp_plain=11, confused=3), dict(old, tp=60), sh, 100), "misses recall, gain, false positives, confusers")
        self.assertEqual(R.verdict(new, old, sh[1:] + [{"tp": 11, "n": 100}], 100), "misses shuffle")
        self.assertEqual(R.verdict(dict(new, confusers=39), old, sh, 100), "undecidable")
        self.assertIn("name TOML (pyproject", R.outcome({f: "ADDED" if f == "toml" else "x" for f in R.NAME}, 0, 9, "", "", 29))
        v = {"py": "ADDED", "rb": "ADDED", "go": "misses recall", "toml": "undecidable"}
        self.assertTrue(R.outcome(v, 20, 1000, "", "").startswith("2 OF 4"))
        self.assertTrue(R.outcome(v, 21, 1000, "", "").startswith("NOT USABLE"))
        self.assertTrue(R.outcome(v, 0, 1000, "TestDetect", "").startswith("NOT USABLE"))

    def test_install_appends_last(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(d + "/internal/magic")
            with open(d + "/tree.go", "w") as f:
                f.write('package mimetype\n\nvar (\n\ttext     = newMIME("text/plain", ".txt", magic.Text, svg, gedcom)\n)\n')
            R.install(d, {f: [[((True, b"x"),)]] for f in R.NAME})
            with open(d + "/tree.go") as f, open(d + "/internal/magic/learned.go") as g:
                tree, src = f.read(), g.read()
        self.assertIn("svg, gedcom, learnedPy, learnedRb, learnedGo, learnedToml)", tree)
        self.assertEqual(src.count("func Learned"), 4)

    def test_draw_keys_and_judge(self):
        for url, want in (("git+https://github.com/Some-One/x.git", ["github.com/some-one"]), ("git@gitlab.com:a/b.git", ["gitlab.com/a"]), ("k8s.io/api", ["k8s.io"]),
                          ("https://www.example.com/x", []), ("https://a.github.io/b", ["github.com/a"]), ("https://pkg.readthedocs.io/", []), ("", [])):
            self.assertEqual(D.owners([url]), want)
        self.assertEqual(D.owners(["https://own.dev", "https://github.com/a/b"]), ["github.com/a", "own.dev"])
        a = D.keys("npm", "@Scope/a", ["https://github.com/o/a"], ["A <a@example.org>"])
        self.assertTrue(a & D.keys("npm", "@scope/b", [], []))
        self.assertTrue(a & D.keys("gem", "c", ["https://github.com/O/c"], []))
        self.assertFalse(a & D.keys("gem", "c", [], []))
        with tempfile.TemporaryDirectory() as d:
            for ext, body, want in (("py", b"x = 1\n", "py"), ("py", b"x = = 1\n", None), ("json", b"{}", "json"), ("ini", b"[a]\nb = 1\n", None),
                                    ("ini", b"[a]\nb = c d\n", "ini"), ("yaml", b"a: 1\n", "yml")):
                with open(d + "/f", "wb") as f:
                    f.write(body)
                self.assertEqual(D.judge(ext, d + "/f"), want)


if __name__ == "__main__":
    unittest.main()
