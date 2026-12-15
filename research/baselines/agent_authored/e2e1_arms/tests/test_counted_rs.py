"""check_setup against SYSTEM's run_start (KH notes on #431): (a) every arm run's --loc-widen rule equals SYSTEM's;
(b) under --counted every arm run was started with --expect-d0-tree and its D0 tree equals SYSTEM's run_start tree."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import check_setup as C   # noqa: E402

TREE = "0b52fb427a60c8b8" + "0" * 48


def run(tree=TREE, rule=None, expect=True):
    d = {"gate_setting": {"gate": "stub", "d0_tree": tree}}
    if rule is not None:
        d["loc_widen"] = rule
    if expect:
        d["expect_d0_tree"] = {"prefix": TREE[:16], "d0_tree": tree, "equal": True}
    return d


def rs(tree=TREE, rule=None):
    p = {"stage": "run_start", "tree": tree, "adapter_meta": {}}   # v8 R4: the runs here carry no adapter_meta either (all None)
    if rule is not None:
        p["loc_widen"] = rule
    return {"payload": p}


class LocWidenVsSystem(unittest.TestCase):
    def test_off_on_both_sides_is_equal(self):
        self.assertEqual(C.system_run_start_errors([("a", run())], rs()), [])

    def test_same_rule_is_equal(self):
        self.assertEqual(C.system_run_start_errors([("a", run(rule="W3")), ("b", run(rule="W3"))], rs(rule="W3")), [])

    def test_system_on_arms_off_is_an_error(self):
        errs = C.system_run_start_errors([("a", run())], rs(rule="W3"))
        self.assertTrue(errs and "loc_widen" in errs[0], errs)

    def test_arms_on_system_off_is_an_error(self):
        self.assertTrue(C.system_run_start_errors([("a", run(rule="W1"))], rs()))

    def test_different_rules_is_an_error(self):
        self.assertTrue(C.system_run_start_errors([("a", run(rule="W1"))], rs(rule="W2-10")))


class D0TreeUnderCounted(unittest.TestCase):
    def test_equal_tree_with_expect_passes(self):
        self.assertEqual(C.system_run_start_errors([("a", run())], rs(), counted=True), [])

    def test_counted_without_expect_d0_tree_is_an_error(self):
        errs = C.system_run_start_errors([("a", run(expect=False))], rs(), counted=True)
        self.assertTrue(errs and any("--expect-d0-tree" in e for e in errs), errs)

    def test_not_counted_without_expect_is_fine(self):
        self.assertEqual(C.system_run_start_errors([("a", run(expect=False))], rs()), [])

    def test_counted_tree_differs_from_systems_is_an_error(self):
        errs = C.system_run_start_errors([("a", run(tree="f" * 64))], rs(), counted=True)
        self.assertTrue(errs and any("d0_tree" in e for e in errs), errs)

    def test_counted_system_run_start_without_tree_is_an_error(self):
        errs = C.system_run_start_errors([("a", run())], {"payload": {"stage": "run_start"}}, counted=True)
        self.assertTrue(errs and any("tree" in e for e in errs), errs)


class Main(unittest.TestCase):
    def test_main_applies_both_checks(self):
        with tempfile.TemporaryDirectory() as d:
            p, r = os.path.join(d, "a.json"), os.path.join(d, "rs.json")
            json.dump(run(rule="W3"), open(p, "w"))
            json.dump(rs(rule="none"), open(r, "w"))
            errs = C.run_start_errors_from_file([("a", json.load(open(p)))], r, counted=False)
            self.assertTrue(any("loc_widen" in e for e in errs), errs)


if __name__ == "__main__":
    unittest.main()
