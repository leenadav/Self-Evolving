"""FILETYPE-8 on invented data only (no numpy, no learner)."""
import importlib.util
import json
import math
import os
import re
import subprocess
import tempfile
import unittest
import unittest.mock

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, os.path.join(HERE, "code8", path))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


E = load("engine", "engine.py")
R = load("code8_run", "run.py")


class T(unittest.TestCase):
    def test_pick(self):
        self.assertEqual(E.pick({"rs": [5, 3, 2, 4], "go": [1, 3, 2, 5]}, 4), ["rs", "go", None, "go"])
        self.assertEqual(E.pick({}, 2), [None, None])

    def test_doubtful(self):
        self.assertEqual(E.doubtful([[.9, .1], [.5, .5], [.6, .4]]), [1, 2, 0])

    def test_questions(self):
        ruled, guessed = ["a", "a", None, None, "b"], ["a", "b", "txt", "a", "b"]
        q, n = E.questions(ruled, guessed, [4, 3, 2, 1, 0], 1, 4)
        self.assertEqual(n, 2)                                             # files 1 and 3; no name against 'txt' is no disagreement
        self.assertEqual((sorted(q[:2]), q[2:]), ([1, 3], [4, 2]))

    def test_lessons(self):
        heard = {0: "rs", 1: "txt", 2: "go"}
        sure = {0: "go", **{i: "rs" for i in range(10, 40)}, **{i: "py" for i in range(50, 90)}, 91: "go"}
        got = E.lessons(heard, sure, 1)
        self.assertEqual([g[0] for g in got], ["rs"])                      # go has too few files, py was never an answer, txt is no kind
        self.assertEqual((got[0][1][0], len(got[0][1])), (0, 31))          # the answer wins over the guesser
        self.assertEqual((got[0][2][:2], len(got[0][2])), ([1, 2], 43))

    def test_cycle(self):
        c = [R.cycle(h, "g%d" % i) for h in (1, 4) for i in range(200)]
        self.assertEqual(set(c), {1, 2, 7, 8})
        self.assertEqual(R.cycle(2, "x"), R.cycle("2", "x"))

    def test_changes(self):
        self.assertEqual(R.changes(["a", "a", "b", None, "a"], ["b", None, "b", "a", "c"], ["b", "b", "b", "a", "b"]), (3, 1, 1, 0))
        self.assertEqual(R.changes(["b", "b", "b"], ["b", None, "a"], ["b"] * 3), (0, 0, 0, 1))

    def test_together(self):
        W = E.together(["go", "rs", "txt"], [[.5, .3, .2], [.1, .1, .8], [.34, .33, .33]], {"rs": [5, 0, 0]})
        self.assertAlmostEqual(W[0][1], (.3 + .5) / 1.5)
        self.assertEqual(E.say(["go", "rs", "txt"], W, .3), ["rs", None, None])
        self.assertEqual(E.say(["go", "rs", "txt"], W, .2), ["rs", None, "go"])

    def test_go(self):
        rule = lambda s: [[(True, s)]]  # noqa: E731
        names, words = ["aa", "bb", "txt"], [b"xy", b"y ", b"  z"[1:], b"xyz"]
        coef, idf, cut = [[2., 0, 1, 0], [0, 3, 0, -1], [0, 0, .5, 0]], [1., 1.5, 1, 2], [.1, 0, .2]
        rules = {"aa": [rule(b"q")] * 5, "bb": [rule(b"q")] * 2 + [rule(b"y")] * 2 + [[]]}
        files = [b"xyxy", b"y  y \\t", b"a z", b"xyz", b"q", b"", b"qy y", b"xy\\n z"]
        raw = [f.replace(b"\\t", b"\t").replace(b"\\n", b"\n") for f in files]

        def guess(x):
            x = re.sub(rb"[\t-\r\x1c-\x20\x85\xa0]{2,}", b" ", x)
            n = [sum(x[i:i + len(w)] == w for i in range(len(x))) for w in words]
            v = [(1 + math.log(c)) * d if c else 0 for c, d in zip(n, idf)]
            s = math.sqrt(sum(a * a for a in v)) or 1
            z = [math.exp(b + sum(a / s * c for a, c in zip(v, row))) for row, b in zip(coef, cut)]
            return [a / sum(z) for a in z]
        with tempfile.TemporaryDirectory() as d:
            go = d + "/internal/magic"
            os.makedirs(go)
            with open(d + "/tree.go", "w") as h:
                h.write('package m\nvar (\n\ttext      = newMIME("text/plain", ".txt", magic.Text, a, b)\n)\n')
            R.install(d, names, (words, idf, coef, cut), rules)
            t = open(d + "/tree.go").read()
            self.assertIn("magic.Text, a, b, learnedN0, learnedN1)", t)
            self.assertIn('learnedN1 = newMIME("text/x-found-bb", ".bb", magic.LearnedN1)', t)
            with open(go + "/go.mod", "w") as h:
                h.write("module magic\ngo 1.21\n")
            with open(go + "/m_test.go", "w") as h:
                h.write('package magic\nimport ("testing";"fmt")\nfunc TestM(t *testing.T) { for _, s := range []string{%s} { fmt.Print(learnedBest([]byte(s)), learnedBest([]byte(s)), " ") } }\n' % ", ".join('"%s"' % f.decode() for f in files))
            try:
                out = subprocess.run(["go", "test", "-run", "TestM", "-v", "."], cwd=go, env=dict(os.environ, GOPROXY="off", GOTOOLCHAIN="local"), capture_output=True, text=True)
            except FileNotFoundError:
                raise unittest.SkipTest("no Go here") from None
            self.assertEqual(out.returncode, 0, out.stdout + out.stderr)
            want = E.say(names, E.together(names, [guess(x) for x in raw], {k: E.votes((v, raw)) for k, v in rules.items()}), E.LEVEL)
            self.assertEqual(set(want), {"aa", "bb", None})
            got = [int(x) for x in out.stdout.split("RUN   TestM\n")[1].split("---")[0].split()]
            self.assertEqual([None if j < 0 else names[j] for j in got[::2]], want)
            self.assertEqual(got[::2], got[1::2])                          # the remembered answer is the same

    def test_cut_off_reply(self):
        """The draw asks again after a reply that was cut off, and stops when four in a row were."""
        draw = load("ft8_draw", "draw.py")
        replies = iter(['{"a": ', '{"a": "b', '{"a": 1}'] + ['{"a": '] * 4)
        ask = draw.patient(lambda u: json.loads(next(replies)))
        with unittest.mock.patch.object(draw.time, "sleep"):
            self.assertEqual(ask("u"), {"a": 1})
            self.assertRaises(ValueError, ask, "u")
        self.assertEqual(list(replies), [])

    def test_outcome(self):
        base = dict(kinds=[12, 13, 11], early=[(100, 9)] * 3, last=[(100, 6)] * 3, fixed=[(6, 2)] * 3, net=(.01, .02), beyond=(.001, .01), rows={"x": (.01, .02)}, rival=(-.01, .01), share=.99, broken="", floor="")
        ok = lambda **k: R.outcome(dict(base, **k), "")  # noqa: E731
        self.assertTrue(ok().startswith("STARTING FROM NOTHING, KNOWS MORE AFTER EACH STEP AND CORRECTS ITSELF"))
        self.assertIn("CORRECTS ITSELF MORE THAN AN ORDINARY LEARNER DOES, AS GOOD AS", ok())
        self.assertIn("CORRECTS ITSELF (AS A LEARNER THAT HEARS MORE ANSWERS DOES), AS GOOD AS", ok(beyond=(0, .01)))
        self.assertIn("BETTER THAN ORDINARY METHODS", ok(rival=(.001, .01)))
        self.assertIn("WORSE THAN", ok(share=.9))
        for k in ({"kinds": [12, 13, 9]}, {"last": [(100, 11)] * 3}, {"last": [(100, 9)] * 3}, {"fixed": [(4, 4)] * 3}, {"net": (0, .1)}, {"rows": {"x": (0, .1)}}, {"broken": "TestX"}):
            self.assertTrue(ok(**k).startswith("DOES NOT KEEP"), k)
        self.assertTrue(ok(floor="few").startswith("UNDECIDABLE"))


if __name__ == "__main__":
    unittest.main()
