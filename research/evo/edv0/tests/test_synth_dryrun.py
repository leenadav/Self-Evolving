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

    def test_summary_is_the_synthesis_part(self):
        s = SC.summarise({"a": {"emitted_core": 120}, "b": {"emitted_core": 70000}})
        self.assertEqual((s["synthesis_max_emitted"], s["n_max_if_synthesis_alone"], s["k_if_synthesis_alone"], s["k_floor"]), (70000, 70000, SC.k_for(70000), 225))
        self.assertIn("Fable", s["n_max_frozen"])
        self.assertEqual(SC.summarise({"a": {"emitted_core": 10}})["n_max_if_synthesis_alone"], 5000)

    def test_fenced_and_final_equal_items_dropped_before_any_question(self):
        items = toy_items()
        planted_f, planted_q = items["pa"][0][1], items["pb"][0][1]
        kept, nf, nq = SC.exclude(items, lambda d: d == planted_f, lambda d: d == planted_q)
        self.assertEqual((nf["pa"], nq["pb"], sum(nf.values()), sum(nq.values())), (1, 1, 1, 1))

        class Never(Raw):
            def answer(self, xs):
                assert all(x[1] not in (planted_f, planted_q) for x in xs), "an excluded item reached the oracle"
                return Raw.answer(self, xs)
        f = SC.count_family("pa", kept, Never(kept["pa"]), 20000)
        self.assertEqual(f["questions"], len(SC.family_items(items, "pa")) - 2)

    def test_exclusions_are_required(self):
        for args in (("", ""), ("a.txt", "s.sh")):
            with self.assertRaises(SystemExit):
                SC.held_by(args[0], args[1], lambda d: "")

    def test_kh_line_script_interface(self):
        import tempfile
        d = tempfile.mkdtemp(); p = os.path.join(d, "kh.py")
        with open(p, "w") as f:    # a stand-in with the KH's interface: hex lines in, one 1/0 line out each, one process
            f.write("#!/usr/bin/env python3\nimport sys\nfor ln in sys.stdin:\n    print('1' if ln.strip() == 'abcd' else '0', flush=True)\n")
        os.chmod(p, 0o700)
        ask = SC.held_by("", p, lambda d: "")
        self.assertEqual((ask(bytes.fromhex("abcd")), ask(b"\x01"), ask(bytes.fromhex("abcd"))), (True, False, True))
        ask.close()
        with open(p, "w") as f:
            f.write("#!/usr/bin/env python3\nimport sys\nfor ln in sys.stdin:\n    print('yes', flush=True)\n")
        bad = SC.held_by("", p, lambda d: "")
        with self.assertRaises(SystemExit):
            bad(b"\x01")
        bad.close()

    def test_item_both_fenced_and_final_equal_counted_in_both_dropped_once(self):
        items = toy_items(); both = items["pa"][1][1]
        kept, nf, nq = SC.exclude(items, lambda d: d == both, lambda d: d == both)
        self.assertEqual((nf["pa"], nq["pa"]), (1, 1))
        self.assertEqual(len(kept["pa"]), len(items["pa"]) - 1)

if __name__ == "__main__":
    unittest.main(verbosity=1)
