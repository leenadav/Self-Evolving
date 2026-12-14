"""ARMS-COST-PARITY: check_setup refuses a SYSTEM/arm mismatch on SYSTEM's opt-in cost flag --replay-call-cap (#447).
SYSTEM's run_start writes replay_call_cap_s only when the flag is on; the arms' dev_run writes the same key only when its
--replay-call-cap is on (test_call_cap.py). Any difference, either way, is refused. The budget flag (--replay-timeout-budget)
is already checked by timeout_budget_errors (#443); one test here pins that it stays checked under --counted."""
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import check_setup as C   # noqa: E402

CHECK = os.path.join(os.path.dirname(HERE), "check_setup.py")


def rs(cap=None, budget=None):
    p = {"stage": "run_start", "tree": "t" * 64}
    if cap is not None:
        p["replay_call_cap_s"] = cap
    if budget is not None:
        p["replay_timeout_budget"] = budget
    return {"payload": p}


def run(cap=None):
    d = {"gate_setting": {"gate": "stub", "d0_tree": "t" * 64}}
    if cap is not None:
        d["replay_call_cap_s"] = cap
    return d


class ReplayCallCapVsSystem(unittest.TestCase):
    def test_off_on_both_sides_is_equal(self):
        self.assertEqual(C.system_run_start_errors([("a", run()), ("b", run())], rs()), [])

    def test_system_on_arms_off_is_an_error(self):
        errs = C.system_run_start_errors([("a", run())], rs(cap=30))
        self.assertTrue(errs and any("replay_call_cap" in e for e in errs), errs)

    def test_system_on_is_an_error_under_counted_too(self):
        errs = C.system_run_start_errors([("a", run())], rs(cap=30), counted=True)
        self.assertTrue(any("replay_call_cap" in e for e in errs), errs)

    def test_arms_on_system_off_is_an_error(self):
        self.assertTrue(any("replay_call_cap" in e for e in C.system_run_start_errors([("a", run(cap=30))], rs())))

    def test_same_value_is_equal(self):
        self.assertEqual(C.system_run_start_errors([("a", run(cap=30))], rs(cap=30)), [])

    def test_different_values_is_an_error(self):
        self.assertTrue(C.system_run_start_errors([("a", run(cap=20))], rs(cap=30)))

    def test_cli_refuses_system_cap_on(self):
        with tempfile.TemporaryDirectory() as d:
            paths = []
            for n, obj in (("a.json", run()), ("b.json", run()), ("rs.json", rs(cap=30))):
                p = os.path.join(d, n)
                with open(p, "w") as f:
                    json.dump(obj, f)
                paths.append(p)
            r = subprocess.run([sys.executable, "-B", CHECK, paths[0], paths[1], "--system-run-start", paths[2]],
                               capture_output=True, text=True)
            self.assertNotEqual(r.returncode, 0, r.stdout + r.stderr)
            self.assertIn("replay_call_cap", r.stdout + r.stderr)


class ReplayTimeoutBudgetStaysChecked(unittest.TestCase):
    def test_system_budget_on_arms_off_is_an_error_under_counted(self):
        errs = C.timeout_budget_errors([("a", run())], ("rs", C.timeout_budget_of(rs(budget=3))), counted=True)
        self.assertTrue(errs and "replay_timeout_budget" in errs[0], errs)


PRC = {"k": 20, "floor_s": 10, "max_s": 300}


def rs_prc(prc=None, chunk_walls=False):
    p = {"stage": "run_start", "tree": "t" * 64}
    if prc is not None:
        p["parent_relative_cap"] = prc
    if chunk_walls:
        p["chunk_walls"] = True
    return {"payload": p}


class ParentRelativeCapVsSystem(unittest.TestCase):
    """SYSTEM's --parent-relative-cap (#471) caps dev_verify's candidate replay calls relative to the parent's walls; the arms
    have no such setting, so a SYSTEM run_start with it on is refused (CF follow-up to #475)."""

    def test_off_on_both_sides_is_equal(self):
        self.assertEqual(C.system_run_start_errors([("a", run())], rs_prc()), [])

    def test_system_on_arms_off_is_an_error(self):
        errs = C.system_run_start_errors([("a", run())], rs_prc(PRC))
        self.assertTrue(any("parent_relative_cap" in e for e in errs), errs)

    def test_system_on_is_an_error_under_counted_too(self):
        errs = C.system_run_start_errors([("a", run())], rs_prc(PRC), counted=True)
        self.assertTrue(any("parent_relative_cap" in e for e in errs), errs)

    def test_arms_on_system_off_is_an_error(self):
        d = dict(run(), parent_relative_cap=PRC)
        self.assertTrue(any("parent_relative_cap" in e for e in C.system_run_start_errors([("a", d)], rs_prc())))

    def test_chunk_walls_alone_is_record_only_and_not_refused(self):
        self.assertEqual(C.system_run_start_errors([("a", run())], rs_prc(chunk_walls=True)), [])


if __name__ == "__main__":
    unittest.main()
