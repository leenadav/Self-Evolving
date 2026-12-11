"""--loc-widen (build sprint 1, PR C): site sets of each fixed rule on a fixture, and the geometry of the dev unit the LOC census
measured as an S2 loss (E 13 lines past its localised range, in a different function): none, W1 and W2-10 miss it; W2-30, W2-60
and W3 cover it. Rules: step10 FIXED_RULES af5e7a6b. No rule is chosen here."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from run import localize as LZ   # noqa: E402

P = "go/internal/protocols/framed/fixture.go"
# 1 package / 3 blank / 3-7 import block / 9-15 func a / 17 var / 19-21 type / 23-40 func b / 42 const / 44-61 func c
LINES = ["package framed", "", "import (", "\t\"errors\"", "", "\t\"strings\"", ")", "",
         "func a(x int) bool {"] + ["\t_ = x"] * 5 + ["}", "",
         "var errShort = errors.New(\"short\")", "",
         "type t struct {", "\tn int", "}", "",
         "func b(data []byte) error {"] + ["\t_ = data"] * 16 + ["}", "",
         "const k = 4", "",
         "func c(s string) bool {"] + ["\t_ = strings.TrimSpace(s)"] * 15 + ["\treturn len(s) > k", "}"]
TEXT = "\n".join(LINES) + "\n"
FILES = {P: TEXT}


def lines_of(sites):
    out = set()
    for st in sites:
        out.update(range(st["start_line"], st["end_line"] + 1))
    return out


class FixtureGeometry(unittest.TestCase):
    def test_fixture_layout(self):
        self.assertEqual(LZ.go_funcs(TEXT), [("a", 9, 15), ("b", 23, 40), ("c", 44, 61)])
        self.assertEqual(LZ.top_decls(TEXT), [(3, 7), (9, 15), (17, 17), (19, 21), (23, 40), (42, 42), (44, 61)])


class Rules(unittest.TestCase):
    SITE = {"path": P, "start_line": 25, "end_line": 27, "origin": "m1"}

    def test_none_is_identity(self):
        sites = [dict(self.SITE)]
        self.assertIs(LZ.widen_sites(sites, "none", FILES), sites)

    def test_w1_enclosing_function(self):
        out = LZ.widen_sites([dict(self.SITE)], "W1", FILES)
        self.assertEqual([(s["start_line"], s["end_line"]) for s in out], [(23, 40)])
        self.assertEqual(out[0]["widened_from"], [25, 27])
        self.assertEqual(out[0]["widen_rule"], "W1")
        self.assertEqual(out[0]["origin"], "m1")

    def test_w1_union_of_overlapping_functions(self):
        out = LZ.widen_sites([{"path": P, "start_line": 14, "end_line": 24}], "W1", FILES)
        self.assertEqual([(s["start_line"], s["end_line"]) for s in out], [(9, 40)])

    def test_w1_outside_any_function_unchanged_span(self):
        out = LZ.widen_sites([{"path": P, "start_line": 17, "end_line": 17}], "W1", FILES)
        self.assertEqual([(s["start_line"], s["end_line"]) for s in out], [(17, 17)])

    def test_w2_windows_clamped(self):
        for rule, want in (("W2-10", (15, 37)), ("W2-30", (1, 57)), ("W2-60", (1, 61))):
            out = LZ.widen_sites([dict(self.SITE)], rule, FILES)
            self.assertEqual((out[0]["start_line"], out[0]["end_line"]), want, rule)

    def test_w3_every_declaration_at_first_site_position(self):
        other = {"path": "go/internal/x.go", "start_line": 1, "end_line": 2}
        sites = [dict(self.SITE), other, {"path": P, "start_line": 50, "end_line": 51}]
        out = LZ.widen_sites(sites, "W3", FILES)
        spans = [(s["path"], s["start_line"], s["end_line"]) for s in out]
        decl = [(P, a, b) for a, b in LZ.top_decls(TEXT)]
        self.assertEqual(spans, decl + [("go/internal/x.go", 1, 2)])   # file not in FILES: kept as is; P's second site dropped

    def test_m1_file_key(self):
        out = LZ.widen_sites([{"file": "protocols/framed/fixture.go", "start_line": 25, "end_line": 27}], "W2-10", FILES)
        self.assertEqual((out[0]["start_line"], out[0]["end_line"]), (15, 37))
        self.assertEqual(LZ.site_path(out[0]), P)

    def test_order_kept(self):
        s2 = {"path": P, "start_line": 46, "end_line": 47}
        out = LZ.widen_sites([dict(self.SITE), s2], "W2-10", FILES)
        self.assertEqual([s["widened_from"] for s in out], [[25, 27], [46, 47]])

    def test_unknown_rule(self):
        with self.assertRaises(ValueError):
            LZ.widen_sites([], "W2-20", FILES)


class S2LossGeometry(unittest.TestCase):
    """E sits 13 lines past the end of its localised range, inside the NEXT function (the census's S2 loss geometry)."""
    SITE = {"path": P, "start_line": 25, "end_line": 32, "origin": "contract_family:encloses literal"}
    E_LINE = 45   # 13 lines past 32, inside func c

    def test_coverage_by_rule(self):
        want = {"none": False, "W1": False, "W2-10": False, "W2-30": True, "W2-60": True, "W3": True}
        for rule in LZ.WIDEN_RULES:
            got = self.E_LINE in lines_of(LZ.widen_sites([dict(self.SITE)], rule, FILES))
            self.assertEqual(got, want[rule], rule)

    def test_rank_of_a_candidate_in_the_widened_span(self):
        """A diff whose hunk sits at E takes the family site's rank (0) once the family site is widened over E; unwidened it
        ranks after every site (a family file outside every site), as site_rank defines."""
        diff = "--- a/%s\n+++ b/%s\n@@ -%d,7 +%d,7 @@\n" % (P, P, self.E_LINE - 3, self.E_LINE - 3)
        want = {"none": 1, "W1": 1, "W2-10": 1, "W2-30": 0, "W2-60": 0}
        for rule, r in want.items():
            self.assertEqual(LZ.site_rank(diff, LZ.widen_sites([dict(self.SITE)], rule, FILES)), r, rule)


if __name__ == "__main__":
    unittest.main()
