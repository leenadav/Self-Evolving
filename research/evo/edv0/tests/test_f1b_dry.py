"""Self-test of the F1b step-1 driver (unified/replay/f1b_dry.py) on a toy invented format written here (never a dev or R1 seed): it runs,
prints counts only, holds K + TARGET_Q back from the learners and writes no rule text. The f1b arm (444,348 programs) is left out for speed.
python3 -B tests/test_f1b_dry.py"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path[:0] = [HERE, os.path.join(HERE, "unified", "replay")]
import f1b_dry as D  # noqa: E402

TOY = '''import random
def toy(seed):
    def make(r):
        body = bytes([r.choice((1, 2, 3))]) + bytes(r.randrange(1, 256) for _ in range(r.randrange(2, 6)))
        return bytes([len(body) + 1]) + body
    def ok(x):
        return len(x) > 2 and x[0] == len(x) and x[1] in (1, 2, 3)
    return make, ok
'''


class Dry(unittest.TestCase):
    def test_v11t_arm_runs_counts_only(self):
        D.ARMS = (("v11t", False),)
        with tempfile.TemporaryDirectory() as inv, tempfile.TemporaryDirectory() as out:
            with open(os.path.join(inv, "invent.py"), "w") as f:
                f.write(TOY)
            r = D.one(("toy", 7, inv, out, 5))
            a = r["arms"]["v11t"]
            self.assertNotIn("crash", a, a)
            self.assertEqual(a["composition_budget"], 20000 - a["K"] - a["target_q"])
            self.assertIn("per_learner", a["target"])
            self.assertLessEqual(a["target"]["charged"], a["target_q"])
            with open(os.path.join(out, "toy_7.json")) as f:
                txt = f.read()
            self.assertNotIn("records", json.loads(txt)["arms"]["v11t"]["target"])   # no rule texts on the mount
            self.assertEqual(r["label"], D.LABEL)
            if "diag_traced_vs_full" in a:
                self.assertEqual(a["diag_traced_vs_full"]["differences"], 0)


if __name__ == "__main__":
    unittest.main()
