"""FILETYPE-10 on invented data only (no numpy, no learner; code10/familiar.py has a check of its own that needs them)."""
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
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "code10", path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


D, R, F = load("code10_draw", "draw.py"), load("code10_run", "run.py"), load("code10_familiar", "familiar.py")
GOOD = {"floor": "", "unmet": [(5, 100, 10)], "kept": [(90, 100)], "new": [(9, 18)], "right": [(90, 100)], "never": [.1, .2], "rival": [.01, .02], "sooner": [.01, .02]}


class T(unittest.TestCase):
    def test_when(self):
        G = ["g%d" % i for i in range(3000)]
        for role, want in (("known", {1, 2, 3, 4, 5, 6, 7, 8, "test"}), ("new", {5, 6, 7, 8, "test"}), ("never", {"test"})):
            self.assertEqual({D.when(g, role) for g in G}, want)
        self.assertEqual([g for g in G if D.when(g, "known") == "test"], [g for g in G if D.when(g, "new") == "test"])

    def test_languages(self):
        T_ = [("l%03d" % i, "l%03d" % i) for i in range(200)] + [("eng", "eng")]
        got = {s: D.languages(T_, {"eng"}, s) for s in ("dev", "spent", "final")}
        self.assertEqual(got["dev"], got["spent"][::-1])
        self.assertEqual(got["final"][1], ["eng"])
        self.assertFalse(set(got["final"][0]) & (set(got["dev"][0]) | set(got["dev"][1])))

    def test_draw(self):
        names = ["l%03d" % i for i in range(200)]
        with tempfile.TemporaryDirectory() as d:
            put = lambda n, s: open(os.path.join(d, n), "w").write(s)  # noqa: E731
            put("labels.csv", "Label;English;ISO 369-3\n" + "".join("%s;%s;%s\n" % (n, n, n) for n in names + ["eng"]))
            for s in ("train", "test"):
                put("x_%s.txt" % s, "".join("%s text %s%d\n" % (n, s, i) for n in names + ["eng"] for i in range(20)))
                put("y_%s.txt" % s, "".join("%s\n" % n for n in names + ["eng"] for i in range(20)))
            put("known.md", "| English | eng | Eng |\n")
            with unittest.mock.patch("sys.argv", ["draw", "--wili", d, "--known", d + "/known.md", "--set", "final", "--out", d + "/o"]), contextlib.redirect_stdout(io.StringIO()):
                D.main()
                self.assertRaises(SystemExit, D.main)
            rows = json.load(open(d + "/o/rows.json"))
            self.assertEqual({r["y"] for r in rows if r["role"] == "never"}, {"eng"})
            tried = set(sorted({"eng text %s%d" % (s, i) for s in ("train", "test") for i in range(20)}, key=lambda t: D.h("filetype9outside:" + t))[:30])
            drawn = {open(d + "/o/files/" + r["id"] + ".bin").read() for r in rows if r["role"] == "never"}
            self.assertEqual((len(drawn), drawn & tried), (10, set()))
            self.assertFalse([r for r in rows if r["role"] == "new" and r["when"] in (1, 2, 3, 4) or r["role"] == "never" and r["when"] != "test"])
            self.assertFalse([r for r in rows if r["y"] in r["group"]])
            self.assertEqual(len({(r["group"], r["when"]) for r in rows}), len({r["group"] for r in rows}))

    def test_matched(self):
        said, truth = ["a", "a", "b", None], ["a", "b", "b", "a"]
        self.assertEqual(R.matched([.9, .8, .7, .1], said, 1, truth), ["a", None, None, None])
        self.assertEqual(R.matched([.9, .8, .7, .1], said, 2, truth), ["a", "a", "b", None])
        self.assertEqual(R.matched([.9, .8, .7, .1], said, 3, truth), said)

    def test_table(self):
        self.assertEqual(R.table(["a", "a", None, "b"], ["a", "b", "b", "c"], ["known", "new", "new", "never"]), {"known": (1, 0, 1), "new": (0, 1, 2), "never": (0, 1, 1)})

    def test_outcome(self):
        o = lambda **k: R.outcome({**GOOD, **k}, "")  # noqa: E731
        self.assertTrue(o().startswith("KNOWS WHAT IT DOES NOT KNOW, ASKS AND ADDS IT, BETTER THAN ORDINARY WAYS TO REFUSE, AND FINDS NEW KINDS SOONER"))
        self.assertIn("NO BETTER THAN ORDINARY", o(rival=[0, .1]))
        self.assertIn("BUT DOES NOT FIND", o(sooner=[-.1, .1]))
        for k, v in (("unmet", [(6, 100, 10)]), ("kept", [(89, 100)]), ("new", [(8, 18)]), ("right", [(89, 100)]), ("never", [0, .2])):
            self.assertTrue(o(**{k: v}).startswith("DOES NOT KNOW WELL ENOUGH"), k)
        self.assertEqual(R.outcome({**GOOD, "floor": "few"}, "cost"), "UNDECIDABLE (dev, not counted): few. cost")

    def test_remember(self):
        def judge(kind, names, texts, *_):                                 # text 5 is familiar only once 4 is in
            return [(1.0 if i == 4 or i == 5 and 4 in kind else 0.0,) for i in texts]
        with unittest.mock.patch.object(F, "judge", judge):
            got = F.remember({1: "a", 2: "a", 3: "a"}, {1: "b"}, {1: "a", 2: "a", 3: "c"}, {4: "a", 5: "a", 6: "a"}, dict.fromkeys(range(9), 0), _Any(), None, None, 0)
        self.assertEqual(got, {1: "b", 2: "a", 4: "a", 5: "a"})            # the answer wins, a changed name leaves, 6 stays out

    def test_ask_few(self):
        self.assertEqual(F.ask(None, [7, 8, 9], None, 2, 1), [7, 8])


class _Any:
    def __getitem__(self, _):
        return None


if __name__ == "__main__":
    unittest.main()
