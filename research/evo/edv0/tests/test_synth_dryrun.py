"""Unit tests of the counts-only synthesis dry-run driver (unified/dryrun/synth_counts.py) on a toy field: no traffic, no oracle, no adapter.pchk.
python3 -B tests/test_synth_dryrun.py"""
import json
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "unified", "dryrun"))
import synth_counts as SC   # noqa: E402
from structure import struct0 as S0   # noqa: E402


def toy_items():
    """{token: [(transport, bytes)]} from STRUCT-0's synthetic rows, labels as tokens."""
    out = {}
    for r in S0.synthetic_rows():
        if not r["label"].startswith("!"):
            out.setdefault(r["label"].lower(), [])
            m = (r["transport"], bytes.fromhex(r["hex"]))
            if m not in out[r["label"].lower()]:
                out[r["label"].lower()].append(m)
    return out


class Raw(object):     # family X's toy oracle: accepts exactly X's own messages
    def __init__(self, own):
        self.own = set(own); self.calls = 0

    def answer(self, xs):
        self.calls += 1
        assert len(xs) <= 64
        return [x in self.own for x in xs]

    def close(self):
        pass


class DryRun(unittest.TestCase):
    def test_k_formula(self):
        self.assertEqual((SC.k_for(5000), SC.k_for(50000), SC.k_for(500000)), (225, 270, 315))

    def test_count_family_numbers_only(self):
        items = toy_items()
        f = SC.count_family("pa", items, Raw(items["pa"]), 20000)
        n = len(SC.family_items(items, "pa"))
        self.assertEqual(f["items"], n); self.assertEqual(f["questions"], n); self.assertEqual(f["by_role"], {"propose": n})
        self.assertEqual(f["learners"]["synth_b"]["label_questions_charged"], n)
        self.assertEqual(f["learners"]["synth0"]["label_questions_charged"], 0)      # same items, answered from the cache
        self.assertEqual(f["learners"]["synth_b"]["positives"], len(items["pa"]))
        self.assertGreaterEqual(f["emitted_core"], max(v["emitted"] for v in f["learners"].values()))
        text = json.dumps(f)
        for ms in items.values():
            for _, d in ms:
                if len(d) >= 4:
                    self.assertNotIn(d.hex(), text)              # no message leaves in the record
        self.assertNotIn("preds", text); self.assertNotIn("atoms", text)   # no rule text either

    def test_summary(self):
        s = SC.summarise({"a": {"emitted_core": 120}, "b": {"emitted_core": 70000}})
        self.assertEqual(s, dict(max_emitted_core=70000, n_max=70000, k=SC.k_for(70000), k_floor=225))
        self.assertEqual(SC.summarise({"a": {"emitted_core": 10}})["n_max"], 5000)


if __name__ == "__main__":
    unittest.main(verbosity=1)
