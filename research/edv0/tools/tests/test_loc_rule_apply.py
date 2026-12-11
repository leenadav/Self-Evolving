"""loc_rule_apply: one or more tests per clause of LOC_SELECTION_RULE c2586edf, on synthetic tables only."""
import copy
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import loc_rule_apply as L   # noqa: E402

R = L.RULES


def unit(gap, site, st="burned", base="gt63", rule="le63", only=None, source=None, high=10, bsrc="loop", rsrc="loop"):
    rules = {}
    for r in R:
        s = rule if (only is None or r == only) else base
        rules[r] = {"covered": True, "status": s, "pos": None, "source": rsrc if (only is None or r == only) else "loop",
                    "added_low": 0, "added_high": high}
    return {"gap": gap, "site": site, "set": st, "source": source or ("kh" if st == "burned" else "dev"),
            "baseline": {"status": base, "pos": None, "source": bsrc}, "rules": rules}


def run(*units):
    return L.apply(L.load([{"rule_sha": L.RULE_SHA, "units": list(units)}]))


class Classify(unittest.TestCase):
    def test_recovered_pushed_same(self):
        x = run(unit("a", "s1", base="gt63", rule="le63"), unit("b", "s2", base="le63", rule="gt63"),
                unit("c", "s3", base="le63", rule="le63"), unit("d", "s4", base="gt63", rule="gt63"))["rules"]["W1"]
        self.assertEqual((x["recovered"], x["pushed"], x["not_determined"], x["net"], x["n"]), (1, 1, 0, 0, 4))

    def test_not_determined_neither(self):
        x = run(unit("a", "s1", base="ND", rule="le63"), unit("b", "s2", base="gt63", rule="ND"))["rules"]["W1"]
        self.assertEqual((x["recovered"], x["pushed"], x["not_determined"]), (0, 0, 2))


class Overlap(unittest.TestCase):
    def test_site_in_both_sets_counts_once_as_burned(self):
        res = run(unit("k", "s1", "burned", base="gt63", rule="gt63"), unit("d", "s1", "dev", base="gt63", rule="le63"))
        self.assertEqual(res["n_units"], 1)
        self.assertEqual(res["dropped_dev_rows"], 1)
        self.assertEqual(res["rules"]["W1"]["recovered"], 0)   # the burned row is used
        self.assertEqual(res["rules"]["W1"]["dev_before_overlap_info"]["recovered"], 1)

    def test_two_sites_of_one_family_count_twice(self):
        self.assertEqual(run(unit("a", "fam:s1"), unit("b", "fam:s2"))["rules"]["W1"]["recovered"], 2)

    def test_overlap_changes_the_verdict_step_order_pinned(self):
        # Before the overlap the dev clause fails (dev pushed 1 > dev recovered 0); after it the pushed dev row is
        # replaced by its burned row, so the dev clause holds and net = 2 passes. Net and the dev clause use the same set.
        units = [unit("k1", "s1"), unit("k2", "s2"), unit("k3", "s3", base="gt63", rule="gt63"),
                 unit("d3", "s3", "dev", base="le63", rule="gt63")]
        x = run(*units)["rules"]["W1"]
        self.assertEqual((x["net"], x["dev_pushed"], x["dev_recovered"]), (2, 0, 0))
        self.assertEqual(x["dev_before_overlap_info"]["pushed"], 1)
        self.assertTrue(x["verdict"].startswith("PASS"))


class PassConditions(unittest.TestCase):
    def test_net_two_passes_one_fails(self):
        self.assertTrue(run(unit("a", "s1"), unit("b", "s2"))["rules"]["W1"]["verdict"].startswith("PASS"))
        x = run(unit("a", "s1"))["rules"]["W1"]
        self.assertEqual(x["verdict"], "FAIL")
        self.assertFalse(x["cond_net"])

    def test_dev_clause_fails_even_with_net(self):
        units = [unit("k%d" % i, "s%d" % i) for i in range(4)]   # burned: net +4
        units += [unit("d1", "d1", "dev", base="le63", rule="gt63"), unit("d2", "d2", "dev", base="le63", rule="gt63"),
                  unit("d3", "d3", "dev", base="gt63", rule="le63")]
        x = run(*units)["rules"]["W1"]
        self.assertEqual((x["net"], x["dev_pushed"], x["dev_recovered"]), (3, 2, 1))
        self.assertFalse(x["cond_dev"])
        self.assertEqual(x["verdict"], "FAIL")

    def test_median_high_boundary_even_n(self):
        ok = run(unit("a", "s1", high=200), unit("b", "s2", high=400))["rules"]["W1"]   # median 300
        self.assertEqual(ok["median_high"], 300)
        self.assertTrue(ok["cond_high"])
        bad = run(unit("a", "s1", high=200), unit("b", "s2", high=402))["rules"]["W1"]   # median 301
        self.assertFalse(bad["cond_high"])
        self.assertEqual(bad["verdict"], "FAIL")

    def test_null_high_bounds_straddle_makes_pass_not_decisive(self):
        a, b, c = unit("a", "s1", high=100), unit("b", "s2", high=290), unit("c", "s3", base="gt63", rule="gt63")
        for r in R:
            c["rules"][r]["added_high"] = None
        x = run(a, b, c)["rules"]["W1"]
        self.assertEqual((x["median_high"], x["null_high"]), (195.0, 1))
        self.assertEqual(x["median_high_bounds"], [100, 290])   # nulls=0 -> 100, nulls=inf -> 290: no straddle
        self.assertTrue(x["verdict"].startswith("PASS (decisive"))
        b2 = copy.deepcopy(b)
        for r in R:
            b2["rules"][r]["added_high"] = 310
        y = run(a, b2, c)["rules"]["W1"]   # median 205; bounds [100, 310] straddle 300
        self.assertTrue(y["high_bounds_straddle"])
        self.assertIn("NOT DECISIVE", y["verdict"])


class LowerBound(unittest.TestCase):
    def test_model_sourced_recovery_is_not_decisive(self):
        self.assertTrue(run(unit("a", "s1"), unit("b", "s2"))["rules"]["W1"]["verdict"].startswith("PASS (decisive"))
        x = run(unit("a", "s1", rsrc="model"), unit("b", "s2"))["rules"]["W1"]
        self.assertIn("NOT DECISIVE", x["verdict"])
        self.assertEqual(x["lower_bound_units"], 1)
        self.assertEqual((x["net_loop_only"], x["n_loop_only"]), (1, 1))

    def test_model_le63_on_both_sides_also_not_decisive(self):
        # CF edit B: a unit that is le63 at baseline and under the rule from a model source can still become a push.
        x = run(unit("a", "s1"), unit("b", "s2"), unit("c", "s3", base="le63", rule="le63", bsrc="model", rsrc="model"))
        x = x["rules"]["W1"]
        self.assertEqual(x["pushed"], 0)
        self.assertEqual(x["lower_bound_units"], 1)
        self.assertIn("NOT DECISIVE", x["verdict"])


class Pick(unittest.TestCase):
    def test_tie_on_net_flagged_no_pick(self):
        a, b = unit("a", "s1", high=10), unit("b", "s2", high=10)
        b["rules"]["W1"]["added_high"] = 50
        p = run(a, b)["pick_inputs"]
        self.assertTrue(p["note"].startswith("TIE ON NET:"))
        self.assertEqual(set(p["top_net"]), set(R))

    def test_tie_on_net_and_median(self):
        self.assertEqual(run(unit("a", "s1"), unit("b", "s2"))["pick_inputs"]["note"], "TIE ON NET AND MEDIAN HIGH: no pick")

    def test_single_best_is_shown_not_picked(self):
        p = run(unit("a", "s1", only="W3"), unit("b", "s2", only="W3"))["pick_inputs"]
        self.assertEqual(p["passing"], ["W3"])
        self.assertIn("no pick made here", p["note"])

    def test_none_passes(self):
        self.assertEqual(run(unit("a", "s1", rule="gt63"))["pick_inputs"]["note"],
                         "NO RULE PASSES -> NO LOC LEVER (per the rule)")


class Refusals(unittest.TestCase):
    def bad(self, t):
        with self.assertRaises(L.Refused):
            L.load([t])

    def test_refusals(self):
        u = unit("a", "s1")
        self.bad({"rule_sha": "deadbeef", "units": [u]})
        x = copy.deepcopy(u)
        x["rules"]["W4"] = x["rules"]["W1"]
        self.bad({"rule_sha": L.RULE_SHA, "units": [x]})
        x = copy.deepcopy(u)
        del x["rules"]["W3"]
        self.bad({"rule_sha": L.RULE_SHA, "units": [x]})
        x = copy.deepcopy(u)
        x["rules"]["W1"].update(status="le63", pos=64)
        self.bad({"rule_sha": L.RULE_SHA, "units": [x]})
        x = copy.deepcopy(u)
        x["baseline"].update(status="gt63", pos=63)
        self.bad({"rule_sha": L.RULE_SHA, "units": [x]})
        x = copy.deepcopy(u)
        x["rules"]["W1"].update(covered=False, status="le63")
        self.bad({"rule_sha": L.RULE_SHA, "units": [x]})
        x = copy.deepcopy(u)
        x["site"] = ""
        self.bad({"rule_sha": L.RULE_SHA, "units": [x]})
        self.bad({"rule_sha": L.RULE_SHA, "units": [u, copy.deepcopy(u)]})   # duplicate (gap, set)
        x = copy.deepcopy(u)
        x["baseline"]["source"] = "guess"
        self.bad({"rule_sha": L.RULE_SHA, "units": [x]})

    def test_output_labels(self):
        res = run(unit("a", "s1"))
        self.assertIn("SELECTED-ON", res["labels"])
        self.assertIn("attested, not verified", res["labels"])
        self.assertEqual(res["rule_sha"], "c2586edf")
        self.assertIn("picks no rule", L.render(res))


if __name__ == "__main__":
    unittest.main()
