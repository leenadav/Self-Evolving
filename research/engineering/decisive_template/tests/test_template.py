"""pin_config refuses an unfilled template, the unbuilt A1 and repeated system ids; a filled one hashes like the harness."""
import json
import os
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import pin_config as P  # noqa: E402
import run_arm  # noqa: E402

T = json.load(open(os.path.join(HERE, "decisive_config.template.json")))
VALS = {"DRAW_RUN_ID": "r", "DRAW_ENGINE_JSON": "/e.json", "DRAW_ENGINE_SHA256": "0" * 64, "PIN_GATE_PYTHON": "/usr/bin/python3",
        "PIN_GATE_SUBMIT_PY": "/g/gate_submit.py", "PIN_GATE_CONFIG": "/g/c.json", "PIN_GATE_UID": 991, "PIN_GATE_GID": 991,
        "PIN_GATE_DROP_DIR": "/g/drop", "PIN_GATE_PRIVATE_PATHS": ["/g/ledger"], "PIN_MUST_BE_UNREADABLE": ["/g"]}


class TestTemplate(unittest.TestCase):
    def test_unfilled_and_a1_refused(self):
        _, probs = P.pin(T, REPO, {})
        self.assertTrue(any("A1 is not built" in p for p in probs))
        self.assertTrue(any(p.startswith("placeholder left") for p in probs))

    def test_filled_without_a1(self):
        cfg, probs = P.pin(T, REPO, VALS, omit={"A1": P.A1_DEFERRED})
        self.assertEqual(probs, [])
        self.assertEqual(cfg["_omitted"], [{"arm": "A1", "reason": "A1 deferred: M2-only arm, H-A2-2 not read until A1 is frozen"}])
        _, probs = P.pin(T, REPO, VALS, omit={"A1": ""})
        self.assertIn("omitting A1 needs a reason", probs)
        self.assertEqual([a["system_id"] for a in cfg["arms"]], ["A0", "A2", "A2-P", "A2-L"])
        a2 = [a["program_sha256"] for a in cfg["arms"][1:]]
        self.assertEqual(len(set(a2)), 1)  # one tree, told apart by system id and driver argument only
        self.assertEqual(cfg["gate"]["submit"]["private"], ["/g/ledger"])

    def test_repeated_ids_refused(self):
        t = json.loads(json.dumps(T))
        t["arms"][3]["system_id"] = "A2"
        _, probs = P.pin(t, REPO, VALS, omit={"A1": P.A1_DEFERRED})
        self.assertTrue(any("distinct" in p for p in probs))

    def test_driver_commands(self):
        c = run_arm.commands("A2-L", "R-label", "/i", "/o", "0", "A2-L", 2)
        self.assertIn("--placebo", c[0])
        self.assertTrue(c[1][3].endswith("m2_a2/a2.py"))
        self.assertTrue(run_arm.commands("A0", "R-label", "/i", "/o", "0", "A0", 2)[0][3].endswith("m1_pipeline/m1.py"))
        with self.assertRaises(SystemExit):
            run_arm.commands("A1", "R-label", "/i", "/o", "0", "A1", 2)


if __name__ == "__main__":
    unittest.main()
