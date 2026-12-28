"""FILETYPE-9's sample on invented data only."""
import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("code9_draw", os.path.join(HERE, "code9", "draw.py"))
D = importlib.util.module_from_spec(spec)
spec.loader.exec_module(D)


class T(unittest.TestCase):
    def test_sizes(self):
        s = D.sizes()
        self.assertEqual((len(s), s[0], s[-1], s == sorted(s, reverse=True)), (40, 1000, 150, True))

    def test_pages(self):
        t = ["alpha bravo one", "bravo alpha two", "alpha gamma", "delta echoo"] + ["common %s words" % (c * 40) for c in "pqrstu"]
        self.assertEqual(D.pages(t)[0][:4], [0, 0, 2, 3])                     # two rare words link, one does not
        self.assertEqual(len(set(D.pages(t)[0][4:])), 6)                      # words found in more than four texts link nothing
        self.assertEqual(D.pages(["abcdefgh ij kl", "abcdefgh ij km", "zyxw vuts rq"]), ([0, 0, 2], 1))      # nearly equal texts are linked
        self.assertEqual(list(D.alike(["abcde", "xyz"], .5, ["abcd", "qqqq"])), [(0, 0)])

    def test_draw(self):
        names = ["l%02d" % i for i in range(60)] + ["ara", "eng"]
        with tempfile.TemporaryDirectory() as d:
            put = lambda n, s: open(os.path.join(d, n), "w").write(s)  # noqa: E731
            put("labels.csv", "Label;English;ISO 369-3\n" + "".join("%s;%s;%s\n" % (n, n, n) for n in names))
            for s in ("train", "test"):
                put("x_%s.txt" % s, "".join("%s text %s%d\n" % (n, s, i // 2) for n in names for i in range(8)))
                put("y_%s.txt" % s, "".join("%s\n" % n for n in names for i in range(8)))
            put("known.md", "| English | eng | Eng |\n| Arabic | arb | Arb |\n")
            seen = {}
            for side in ("dev", "final"):
                with unittest.mock.patch("sys.argv", ["draw", "--wili", d, "--known", d + "/known.md", "--side", side, "--out", d + "/" + side]), contextlib.redirect_stdout(io.StringIO()):
                    D.main()
                    self.assertRaises(SystemExit, D.main)
                R = json.load(open(d + "/" + side + "/rows.json"))
                seen[side] = {r["y"] for r in R}
                self.assertEqual(len(R), 8 * len(seen[side]))              # equal texts once
                self.assertEqual(len({(r["group"], r["half"]) for r in R}), len({r["group"] for r in R}))
                self.assertFalse([r for r in R if r["y"] in r["group"]])
                self.assertNotEqual([r["y"] for r in R], sorted(r["y"] for r in R))
            put("labels.csv", "Label;English;ISO 369-3\n" + "".join("%s;%s;%s\n" % (n, n, n) for n in sorted(D.RENAMED)))
            for side in ("dev", "final"):
                with unittest.mock.patch("sys.argv", ["draw", "--wili", d, "--known", d + "/known.md", "--side", side, "--out", d + "/no" + side]), contextlib.redirect_stdout(io.StringIO()):
                    self.assertRaises(SystemExit, D.main)
            self.assertFalse(seen["dev"] & seen["final"] or {"eng", "ara"} & (seen["dev"] | seen["final"]))


if __name__ == "__main__":
    unittest.main()
