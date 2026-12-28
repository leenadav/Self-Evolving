"""FILETYPE-6 on invented data only."""
import importlib.util
import os
import unittest
from unittest import mock

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
spec = importlib.util.spec_from_file_location("code6_run", os.path.join(HERE, "code6", "run.py"))
R = importlib.util.module_from_spec(spec)
spec.loader.exec_module(R)


class T(unittest.TestCase):
    def test_told(self):
        self.assertEqual([R.told((0, 0), str(i), "py") for i in range(50)], ["py"] * 50)
        for y in ("py", "md"):
            got = [R.told((30, 1), str(i), y) for i in range(4000)]
            self.assertEqual(got, [R.told((30, 1), str(i), y) for i in range(4000)])
            self.assertTrue(.27 < sum(g != y for g in got) / 4000 < .33)
            self.assertEqual({g for g in got if g != y}, set(R.NAME) if y == "md" else (set(R.NAME) | {"none"}) - {y})

    def chains(self, better, k=(0, 0)):
        """Rules are names; a file is (its bytes, owner, format, id); `better` says whether the correction made in cycle c beats the rules before it."""
        P = [("f%d" % i, "o%d" % i, "py", str(i)) for i in range(60)]
        heard = []

        def answer(rules, x):
            return "py" if int(x[1:]) % 10 < rules else None

        def mark(rules, stream, k, skip, asked):
            heard.append((stream, k, list(asked)))
            return rules + (1 if better[stream] else -1), [("mark%d" % stream, "o", "py")]
        with mock.patch.object(R.four, "answer", answer), mock.patch.object(R, "mark", mark), mock.patch.dict(R._D, old=5, streams={c: P for c in (1, 2, 3, 4)}):
            new, fresh = mark(5, 1, (0, 0), [], [])
            return dict(zip((True, False), R.chain((True, k, new, fresh)))), heard

    def test_chain(self):
        got, heard = self.chains({1: True, 2: False, 3: True}, k=(70, 3))
        rules, log = got[True]
        self.assertEqual(rules, 7)                                         # 5, 6, (5 refused), 7
        self.assertEqual([e["taken"] for e in log], [True, False, True])
        self.assertEqual(got[False][0], 6)                                 # 5, 6, 5, 6
        self.assertTrue(all(e["taken"] for e in got[False][1]))
        self.assertEqual([(s, k) for s, k, _ in heard], [(1, (0, 0)), (2, (70, 3)), (3, (0, 0)), (2, (70, 3)), (3, (0, 0))])      # wrong answers in the second cycle only
        marks = lambda a: [x[0] for x in a if x[0].startswith("mark")]  # noqa: E731
        self.assertEqual(marks(heard[2][2]), ["mark1"])                    # the refused cycle's answers are forgotten
        self.assertEqual(marks(heard[4][2]), ["mark1", "mark2"])

    def test_nothing_refused(self):
        got, heard = self.chains({1: True, 2: True, 3: True})
        self.assertEqual(got[True], got[False])
        self.assertEqual(len(heard), 3)                                    # not run twice

    def test_ties_refused(self):
        P = [("a", "o", "py", "1")]
        with mock.patch.object(R.four, "answer", lambda r, x: r):
            self.assertEqual(R.compare("go", "rb", P, "x"), ([0], 0, 0, 1))
            self.assertEqual(R.compare("go", "py", P, "x"), ([0], 0, 1, 1))
            self.assertEqual(R.compare("py", "py", P, "x"), ([], 0, 0, 0))

    def test_outcome(self):
        rec = {f: (180, 175, 200) for f in R.NAME}
        ok = lambda **k: R.outcome(dict(dict(harm=[.001, .01], better=[.001, .01], cost=[-.002, .0009], limit=.001, fewer=4, wrong=[(20, 1000)], recall=rec, broken="", floor=""), **k), "")  # noqa: E731
        self.assertTrue(ok().startswith("CHECKING ITSELF LIMITS THE HARM OF WRONG ANSWERS, AND COSTS LITTLE"))
        self.assertIn("BUT ITS COST WHEN ALL ANSWERS ARE RIGHT IS NOT SETTLED", ok(cost=[-.002, .001]))
        for k in ({"harm": [0, .01]}, {"better": [0, .01]}, {"fewer": 3}, {"wrong": [(1, 1000), (21, 1000)]}, {"recall": dict(rec, py=(180, 173, 200))}, {"broken": "TestX"}):
            self.assertTrue(ok(**k).startswith("CHECKING ITSELF SHOWS NO SOUND GAIN"), k)
        self.assertTrue(ok(floor="few").startswith("UNDECIDABLE"))


if __name__ == "__main__":
    unittest.main()
