"""fable_b0.py: the SEL split guards (SPLIT.md §2.6). No traffic file needed."""
import json
import os
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import fable_b0 as F  # noqa: E402


def split_text(final=F.SEL_FINAL, design=F.SEL_DESIGN):
    return ("# x\n\n**SEL-FINAL (7 families):** %s.\n\n**SEL-DESIGN (15 families):** %s.\n\nrest\n"
            % (", ".join(final), ", ".join(design)))


class SplitTest(unittest.TestCase):
    def write(self, text):
        fd, p = tempfile.mkstemp(suffix=".md")
        os.write(fd, text.encode())
        os.close(fd)
        self.addCleanup(os.remove, p)
        return p

    def test_lists_are_disjoint_and_cover_22(self):
        self.assertEqual(len(set(F.SEL_FINAL) | set(F.SEL_DESIGN)), 22)
        self.assertFalse(set(F.SEL_FINAL) & set(F.SEL_DESIGN))

    def test_split_file_must_name_both_lists(self):
        F.check_split(self.write(split_text()))
        with self.assertRaises(SystemExit):
            F.check_split(self.write(split_text(final=F.SEL_FINAL[:6])))
        with self.assertRaises(SystemExit):
            F.check_split(self.write("no lists here\n"))

    def test_unregistered_traffic_is_refused(self):
        src = self.write(json.dumps({"label": "x", "hex": "00", "transport": "udp", "source": "s"}) + "\n")
        with self.assertRaises(SystemExit):
            F.filter_traffic(src, src + ".out")

    def test_final_pass_needs_matching_rule(self):
        rule = self.write("rule\n")
        base = ["--fable-dev", ".", "--traffic", "t", "--split", self.write(split_text()), "--out", tempfile.mkdtemp()]
        with self.assertRaises(SystemExit):
            F.main(base + ["--final-pass", "0" * 64, "--rule", rule])
        with self.assertRaises(SystemExit):
            F.main(base + ["--rule", rule])

    def test_second_final_pass_is_refused(self):
        rule = self.write("rule\n")
        out = tempfile.mkdtemp()
        self.addCleanup(lambda: [os.remove(os.path.join(out, f)) for f in os.listdir(out)] and None)
        base = ["--fable-dev", ".", "--traffic", "t", "--split", self.write(split_text()), "--out", out,
                "--final-pass", F.sha(rule), "--rule", rule]
        with open(os.path.join(out, "manifest.jsonl"), "w") as f:
            f.write(json.dumps({"mode": "final"}) + "\n")
        with self.assertRaises(SystemExit) as cm:
            F.main(base)
        self.assertIn("already exists", str(cm.exception))
        os.remove(os.path.join(out, "manifest.jsonl"))
        open(os.path.join(out, "result_final.json"), "w").close()
        with self.assertRaises(SystemExit) as cm:
            F.main(base)
        self.assertIn("already exists", str(cm.exception))

    def test_keep_only_drops_other_families(self):
        r = {"engines": [], "late_engines": [], "base_point": "b", "gates": [], "points": ["p"], "taus": [], "budgets": [],
             "picks": {"p": {"aa": 1, "bb": 2}}, "outer": {"p": {"aa": {"tp": 1}, "bb": {"tp": 2}}},
             "curve": {"p": {"1": {"aa": 0, "bb": 0}}}, "memorise": {"aa": 0, "bb": 0}, "predicted": {"p": [1, 2, 3]}}
        out = F.keep_only({"result": r, "shuffled": None}, "aa")["result"]
        self.assertNotIn("bb", json.dumps(out))
        self.assertNotIn("predicted", out)
        self.assertEqual(out["outer"], {"p": {"aa": {"tp": 1}}})


if __name__ == "__main__":
    unittest.main()
