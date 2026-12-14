"""WF-1 (dev only): whole-family removal patches and their labelled traffic."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from dev_gaps import whole_family as WF   # noqa: E402


def case(cid, label, kind="datagram", hint=None):
    c = {"id": cid, "kind": kind, "hint": hint, "config": {},
         "expected": {"observation" if kind == "datagram" else "final": {"status": "identified", "application_protocol": label}}}
    if kind == "datagram":
        c["payload"] = "0102"
    else:
        c["chunks"] = ["0a00"]
    return c


class TrafficTest(unittest.TestCase):
    def rows(self, cases, family="zork"):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "cases.json")
            with open(p, "w") as f:
                json.dump({"cases": cases}, f)
            return WF.traffic_rows({"set": "wf-t", "family": family, "base": "t", "ops": [], "identifiers": ["zork"]}, p)

    def test_family_rows_marked_by_id_or_label(self):
        rs = self.rows([case("datagram/zork-proto-1", "!unknown"), case("datagram/other-2", "zork-proto/2"), case("stream/x-3", "mysql", "stream"),
                        case("stream/session-09-zork-bad/half", "!incomplete", "stream")], family="zork-proto")
        marks = dict((r["source"].rsplit("id=", 1)[1], r["family_case"]) for r in rs)
        self.assertEqual(marks, {"datagram/zork-proto-1": True, "datagram/other-2": True, "stream/x-3": False,
                                 "stream/session-09-zork-bad/half": True})

    def test_every_other_case_is_kept_and_hinted_cases_left_out(self):
        rs = self.rows([case("a/%d" % i, "mysql", "stream") for i in range(40)] + [case("d/zork-h", "zork", hint="zork")])
        self.assertEqual(len(rs), 40)   # no control sampling; the hinted case is replayed with the default config, so it is out
        self.assertTrue(all(r["split"] in ("dev", "holdout") for r in rs))

    def test_extra_rows_family_only_no_repeat(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "old.jsonl")
            with open(p, "w") as f:
                for r in ({"input_id": "sg-1", "label": "zork", "split": "dev"}, {"input_id": "sg-2", "label": "mysql", "split": "dev"},
                          {"input_id": "pc-x", "label": "zork", "split": "holdout"}, {"input_id": "sg-3", "label": "zork"}):
                    f.write(json.dumps(r) + "\n")
            rs = WF.extra_rows({"family": "zork"}, [p], {"pc-x"})
        self.assertEqual([(r["input_id"], r["split"], r["family_case"], r["label_source"]) for r in rs], [("sg-1", "dev", True, "detector")])

    def test_projection_labels(self):
        self.assertEqual(WF.label_of_projection("identified zork/2"), "zork/2")
        self.assertEqual(WF.label_of_projection("unknown"), "!unknown")
        self.assertTrue(WF.family_matches("zork/2", "zork"))
        self.assertFalse(WF.family_matches("zorkx", "zork"))


class SelfTest(unittest.TestCase):
    def test_self_test(self):
        WF.self_test()


if __name__ == "__main__":
    unittest.main()
