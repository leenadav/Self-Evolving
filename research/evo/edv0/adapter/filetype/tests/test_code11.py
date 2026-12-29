"""FILETYPE-11 on invented data only (no numpy, no sound; code11/draw.py's Signs need both and are not tried here)."""
import contextlib
import importlib.util
import io
import json
import os
import tempfile
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "code11", path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


D, B = load("code11_draw", "draw.py"), load("code11_beside", "beside.py")
NAMES = {w: {"p%03d_nohash_%d.wav" % (i, k): "%s%d%d" % (w, i, k if i else 0) for i in range(300) for k in range(2)} for w in ("a", "b", "c")}


class Sound(bytes):
    def tobytes(self):
        return bytes(self)


class Signs:
    seen = []

    def fit(self, X):
        Signs.seen = list(X)
        return self

    def text(self, x):
        return b"sign:" + x


class T(unittest.TestCase):
    def test_words(self):
        (d1, n1), (d2, n2), (f, nf) = (D.words(s) for s in ("dev1", "dev2", "final"))
        self.assertEqual((len(d1), len(f), d2, n1, n2, nf), (17, 18, d1[::-1], [], [], d1))
        self.assertEqual(sorted(d1 + f), sorted(D.WORDS))
        self.assertFalse(set(D.WORDS) & D.nine.RENAMED)                       # no word is a label that code8/run.py renames

    def test_signs_are_no_spaces(self):
        self.assertEqual((len(D.SIGNS), len(set(D.SIGNS)), sum(D.VIEWS)), (180, 180, 180))
        self.assertFalse([c for c in D.SIGNS.decode("latin1") if c.isspace()])

    def test_choose(self):
        rows = D.choose(NAMES, {"a": 200, "b": 50, "c": None})
        n = {w: [r for r in rows if r[0] == w] for w in "abc"}
        self.assertEqual((len(n["a"]), len(n["b"]), len(n["c"])), (200, 50, D.NEVER))
        self.assertFalse([r for r in rows if r[1].split("_")[0] in r[2]])
        side = {}
        for y, _, g, half in rows:
            side.setdefault(g, set()).add("test" if half in ("test", "never") else half)
        self.assertEqual({len(v) for v in side.values()}, {1})                # one person on one side only, over all words
        self.assertEqual(len([r for r in n["a"] if r[1].startswith("p000")]), min(1, len([r for r in n["a"] if r[1].startswith("p000")])))      # equal recordings once

    def test_draw(self):
        sound = {w: {f: Sound(("%s %s" % (w, v)).encode()) for f, v in NAMES["a"].items()} for w in D.WORDS}
        with tempfile.TemporaryDirectory() as d:
            asked = []
            with unittest.mock.patch.object(D, "read", lambda p, want: asked.append(want) or sound), unittest.mock.patch.object(D, "Signs", Signs), contextlib.redirect_stdout(io.StringIO()):
                for s in ("dev1", "final"):
                    with unittest.mock.patch("sys.argv", ["draw", "--audio", "x", "--set", s, "--out", d + "/" + s]):
                        D.main()
                        self.assertRaises(SystemExit, D.main)
            self.assertEqual((asked[0], len(asked[1])), (set(D.words("dev1")[0]), 35))         # no final word is read for a rehearsal
            R, N, S = (json.load(open(d + "/final/" + n)) for n in ("rows.json", "never.json", "source.json"))
            self.assertEqual(({r["y"] for r in R}, {r["y"] for r in N}, len(S)), (set(D.words("final")[0]), set(D.words("dev1")[0]), len(R) + len(N)))
            self.assertEqual([y for y, _ in S if y in D.words("final")[0]], [r["y"] for r in R])
            first = [r for r in R if D.first(r["half"], r["group"])]
            self.assertEqual(len(Signs.seen), len(first))                    # the signs come from the first cycle alone
            self.assertTrue(open(d + "/final/files/" + R[0]["id"] + ".bin").read().startswith("sign:" + R[0]["y"]))

    def test_first_is_cycle_one(self):
        eight = D.sources.load("ft8_run_for_11", os.path.join(HERE, "code8", "run.py"))
        for i in range(200):
            for half in (1, 2, 3, 4):
                self.assertEqual(D.first(half, "g%d" % i), eight.cycle(half, "g%d" % i) == 1)
        self.assertFalse(D.first("test", "g1") or D.first("never", "g1"))

    def test_matched(self):
        self.assertEqual(B.matched([1, 1, 0, 1, 0, 0], .75), (3, 4))
        self.assertEqual(B.matched([0, 1], .9), (0, 0))


if __name__ == "__main__":
    unittest.main()
