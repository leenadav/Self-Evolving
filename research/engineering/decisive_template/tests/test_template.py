"""pin_config refuses an unfilled template, the unbuilt A1 and repeated system ids; a filled one hashes like the harness."""
import hashlib
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
REPO = os.path.dirname(os.path.dirname(os.path.dirname(HERE)))
sys.path.insert(0, HERE)
import pin_config as P  # noqa: E402
import run_arm  # noqa: E402

T = json.load(open(os.path.join(HERE, "decisive_config.template.json")))
T["system_ro"] = []  # the tests scan CLEAN_ROOT (below) instead of this host
VALS = {"DRAW_RUN_ID": "r", "DRAW_ENGINE_JSON": "/e.json", "DRAW_ENGINE_SHA256": "0" * 64, "PIN_GATE_PYTHON": "/usr/bin/python3",
        "PIN_GATE_SUBMIT_PY": "/g/gate_submit.py", "PIN_GATE_CONFIG": "/g/c.json", "PIN_GATE_UID": 991, "PIN_GATE_GID": 991,
        "PIN_GATE_DROP_DIR": "/g/drop", "PIN_GATE_PRIVATE_PATHS": ["/g/ledger"], "PIN_MUST_BE_UNREADABLE": ["/g"],
        "PIN_FORBID_SHA256": ["ab" * 32], "PIN_FORBID_MARKERS": ["MARKER-X"], "PIN_FORBID_NAMES_EXTRA": ["gko_keys"]}
CLEAN_ROOT = tempfile.mkdtemp()  # a system root with nothing in it, so the host scan runs and finds nothing
T_BUILD = "cd" * 32


def engine_values(recv=T_BUILD, e0=None, **over):
    d = tempfile.mkdtemp()
    p = os.path.join(d, "engine.json")
    with open(p, "w") as f:
        json.dump({"schema": "engine/1", "rebuild": {"received_artifact_sha256": recv}}, f)
    v = dict(VALS, DRAW_ENGINE_JSON=p, DRAW_ENGINE_SHA256=hashlib.sha256(open(p, "rb").read()).hexdigest())
    v["_checks"] = {"gate_t_build_sha256": T_BUILD, "e0_file": e0 or "e0/%s.json" % T_BUILD}
    T["system_ro"] = [CLEAN_ROOT]
    v.update(over)
    return v


class TestTemplate(unittest.TestCase):
    def test_unfilled_refused(self):
        _, probs = P.pin(T, REPO, {})
        self.assertTrue(any(p.startswith("placeholder left") for p in probs))

    def test_all_five_arms(self):
        cfg, probs = P.pin(T, REPO, engine_values())
        self.assertEqual(probs, [])
        self.assertEqual([a["system_id"] for a in cfg["arms"]], ["A0", "A1", "A2", "A2-P", "A2-L"])
        self.assertNotIn("_omitted", cfg)
        a1 = cfg["arms"][1]
        self.assertIn("m2_a1/*.py", a1["program_include"])
        self.assertEqual(len(set(a["program_sha256"] for a in cfg["arms"][:3])), 3)  # A0, A1, A2 trees differ

    def test_filled_without_a1(self):
        cfg, probs = P.pin(T, REPO, engine_values(), omit={"A1": P.A1_DEFERRED})
        self.assertEqual(probs, [])
        self.assertNotIn("_checks", cfg)
        self.assertEqual(cfg["_omitted"], [{"arm": "A1", "reason": "A1 deferred: M2-only arm, H-A2-2 not read until A1 is frozen"}])
        _, probs = P.pin(T, REPO, engine_values(), omit={"A1": ""})
        self.assertIn("omitting A1 needs a reason", probs)
        self.assertEqual([a["system_id"] for a in cfg["arms"]], ["A0", "A2", "A2-P", "A2-L"])  # --omit A1 still works
        a2 = [a["program_sha256"] for a in cfg["arms"][1:]]
        self.assertEqual(len(set(a2)), 1)  # one tree, told apart by system id and driver argument only
        self.assertEqual(cfg["gate"]["submit"]["private"], ["/g/ledger"])

    def test_repeated_ids_refused(self):
        t = json.loads(json.dumps(T))
        t["arms"][3]["system_id"] = "A2"
        _, probs = P.pin(t, REPO, engine_values(), omit={"A1": P.A1_DEFERRED})
        self.assertTrue(any("distinct" in p for p in probs))

    def test_forbid_lists_must_be_filled(self):  # (5)
        for k in ("PIN_FORBID_SHA256", "PIN_FORBID_MARKERS"):
            _, probs = P.pin(T, REPO, engine_values(**{k: []}), omit={"A1": P.A1_DEFERRED})
            self.assertTrue(any("forbid." in p and "is empty" in p for p in probs), probs)
        self.assertIn("companion", T["forbid"]["names"])
        self.assertNotIn("e0", T["forbid"]["names"])
        cfg, _ = P.pin(T, REPO, engine_values(), omit={"A1": P.A1_DEFERRED})
        self.assertEqual(cfg["forbid"]["names"][-2:], ["companion", "gko_keys"])  # the operator's names spliced in

    def test_host_false_positive_names_refused(self):
        root = tempfile.mkdtemp()
        os.makedirs(os.path.join(root, "zoneinfo", "Asia"))
        open(os.path.join(root, "zoneinfo", "Asia", "Bangkok"), "w").close()
        t = json.loads(json.dumps(T))
        t["system_ro"] = [root]
        v = engine_values(PIN_FORBID_NAMES_EXTRA=["gko"])
        probs = P.pin(t, REPO, v, omit={"A1": P.A1_DEFERRED})[1]
        self.assertTrue(any("'gko' matches a host system path" in p and "Bangkok" in p for p in probs), probs)
        v = engine_values(PIN_FORBID_NAMES_EXTRA=["gko_keys"])
        self.assertEqual(P.pin(t, REPO, v, omit={"A1": P.A1_DEFERRED})[1], [])

    def test_gate_engine_e0_agree(self):  # (6)
        ok = {"A1": P.A1_DEFERRED}
        self.assertEqual(P.pin(T, REPO, engine_values(), omit=ok)[1], [])
        for v in (engine_values(recv="ef" * 32), engine_values(e0="e0/%s.json" % ("ef" * 32)), engine_values(e0="e0/x.json")):
            probs = P.pin(T, REPO, v, omit=ok)[1]
            self.assertTrue(any("differ" in p or "e0_file" in p for p in probs), probs)
        v = engine_values()
        v["_checks"] = {}
        self.assertTrue(any("_checks needs" in p for p in P.pin(T, REPO, v, omit=ok)[1]))
        v = engine_values()
        v["DRAW_ENGINE_SHA256"] = "0" * 64
        self.assertTrue(any("engine file sha256" in p for p in P.pin(T, REPO, v, omit=ok)[1]))

    def test_driver_check_record(self):  # (7)
        out = tempfile.mkdtemp()
        os.makedirs(os.path.join(out, "m1"))
        os.makedirs(os.path.join(out, "m2", "spaces"))
        json.dump({"run": {"pipeline_sha256": run_arm.FROZEN["A2"][0]}}, open(os.path.join(out, "m1", "report.json"), "w"))
        json.dump({"run": {"pipeline_sha256": run_arm.FROZEN["A2"][1]}}, open(os.path.join(out, "m2", "spaces", "g01.json"), "w"))
        rec, probs = run_arm.check_record("A2-P", out)
        self.assertEqual(probs, [])
        self.assertEqual(len(rec["driver_sha256"]), 64)
        self.assertTrue(run_arm.check_record("A0", out)[1])  # A2 hashes are not A0's

    def test_extra_names_required(self):  # (i)
        for extra in ([], [""], None):
            v = engine_values(PIN_FORBID_NAMES_EXTRA=extra)
            if extra is None:
                del v["PIN_FORBID_NAMES_EXTRA"]
            probs = P.pin(T, REPO, v, omit={"A1": P.A1_DEFERRED})[1]
            self.assertTrue(any("PIN_FORBID_NAMES_EXTRA" in p for p in probs), (extra, probs))

    def test_host_scan_cannot_be_turned_off(self):  # (ii)
        for off in (False, 0, None):
            probs = P.pin(T, REPO, engine_values(_scan_host=off), omit={"A1": P.A1_DEFERRED})[1]
            self.assertTrue(any("_scan_host may not be turned off" in p for p in probs), (off, probs))

    def test_driver_commands(self):
        c = run_arm.commands("A2-L", "R-label", "/i", "/o", "0", "A2-L", 2)
        self.assertIn("--placebo", c[0])
        self.assertTrue(c[1][3].endswith("m2_a2/a2.py"))
        self.assertTrue(run_arm.commands("A0", "R-label", "/i", "/o", "0", "A0", 2)[0][3].endswith("m1_pipeline/m1.py"))
        c = run_arm.commands("A1", "R-label", "/i", "/o", "0", "A1", 2)
        self.assertTrue(c[0][3].endswith("m1_pipeline/m1.py") and c[1][3].endswith("m2_a1/a1.py"))
        self.assertEqual(c[1][c[1].index("--system-id") + 1], "A1")
        self.assertEqual(run_arm.FROZEN["A1"], (run_arm.FROZEN["A0"][0], "8246c7f9359051f1e60c7ad1c8359299f34af999bf0dbe4750956f787c905728"))
        with self.assertRaises(SystemExit):
            run_arm.commands("A9", "R-label", "/i", "/o", "0", "A9", 2)


if __name__ == "__main__":
    unittest.main()
