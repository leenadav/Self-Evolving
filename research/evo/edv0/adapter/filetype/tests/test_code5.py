"""FILETYPE-5 on invented data only."""
import collections
import importlib.util
import os
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))


def load(name):
    spec = importlib.util.spec_from_file_location("code5_" + name, os.path.join(HERE, "code5", name + ".py"))
    m = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(m)
    return m


class T(unittest.TestCase):
    def test_parts(self):
        D = load("draw")
        n = collections.Counter(D.part("owner:%d" % i) for i in range(5000))
        self.assertEqual(set(n), {"test", 1, 2, 3, 4})
        self.assertTrue(1850 < n["test"] < 2150)
        self.assertTrue(all(650 < n[c] < 850 for c in (1, 2, 3, 4)))
        self.assertEqual(D.part("owner:7"), D.part("owner:7"))

    def test_outcome(self):
        R = load("run")
        rec = {f: (180, 175, 200) for f in R.NAME}
        ok = lambda **k: R.outcome(**dict(dict(better=[.001, .01], further=[.001, .01], far=[.001, .01], order=(90, 90), extra=[.001, .01], rand=[.001, .01], beaten=4, wrong=20, base=1000, recall=rec, broken="", floor="", tail=""), **k))  # noqa: E731
        self.assertTrue(ok().startswith("BETTER AFTER 4 CYCLES, AND KEEPS IMPROVING AFTER THE FIRST (dev"))
        self.assertIn("NOT CLEARLY MORE THAN RANDOM", ok(extra=[0, .01]))
        for k in ({"further": [0, .01]}, {"far": [0, .01]}, {"order": (90, 91)}):
            self.assertTrue(ok(**k).startswith("BETTER AFTER 4 CYCLES, BUT NO CLEAR GAIN"), k)
        for k in ({"better": [0, .01]}, {"rand": [0, .01]}, {"beaten": 3}, {"wrong": 21}, {"recall": dict(rec, py=(180, 173, 200))}, {"broken": "TestX"}):
            self.assertTrue(ok(**k).startswith("NO SOUND GAIN"), k)
        self.assertTrue(ok(floor="few").startswith("UNDECIDABLE"))


if __name__ == "__main__":
    unittest.main()
