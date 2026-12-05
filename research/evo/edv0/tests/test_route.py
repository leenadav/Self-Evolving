"""Route search (run/route.py): route-literal swaps proposed from the threshold probe's suspect guard sites, in the shape
of a dispatcher that returns the wrong family name. No Go build is run."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from run import route as RT   # noqa: E402

DISPATCH = """package engine

func route(prefix []byte) string {
	if magicA(prefix) {
		return "alpha"
	}
	if magicB(prefix) {
		return "alpha" // knocked out: should name beta
	}
	return "gamma"
}
"""
VALIDATE = """package framed

func alphaValidate(d []byte) (*Result, error) {
	if cookie(d) != 0x1a2b3c4d {
		return nil, parsing.Malformed("bad cookie")
	}
	return &Result{ProtocolName: "alpha"}, nil
}

func other(d []byte) error {
	return nil
}
"""
FILES = {"go/internal/engine/dispatch.go": DISPATCH, "go/internal/framed/v.go": VALIDATE}
GUARD = ("go/internal/framed/v.go", 4)


class TestRoute(unittest.TestCase):
    def test_enclosing_and_literals(self):
        lines = VALIDATE.split("\n")
        span = RT.enclosing(lines, 4)
        self.assertEqual(span, (3, 8))
        self.assertIn("alpha", RT.literals(lines, span))
        self.assertIsNone(RT.enclosing(["package x", "", "var y = 1"], 3))

    def test_swaps_every_route_line_of_the_wrong_family(self):
        out, info = RT.edits(FILES, [GUARD], "beta")
        self.assertEqual(info["wrong"], ["alpha"])
        self.assertEqual([(e["line"], e["new"]) for e in out], [(5, '\t\treturn "beta"'), (8, '\t\treturn "beta"')])
        self.assertTrue(all(e["template"] == "route_search" and e["value"] == "alpha->beta" for e in out))

    def test_nothing_without_family_or_suspect(self):
        self.assertEqual(RT.edits(FILES, [GUARD], None)[0], [])
        self.assertEqual(RT.edits(FILES, [], "beta")[0], [])

    def test_gap_family_itself_is_not_wrong(self):
        out, info = RT.edits(FILES, [GUARD], "alpha")
        self.assertEqual((out, info["wrong"]), ([], []))

    def test_literals_not_returned_by_a_route_are_ignored(self):
        files = dict(FILES)
        files["go/internal/framed/v.go"] = VALIDATE.replace('ProtocolName: "alpha"', 'ProtocolName: "delta"')
        self.assertEqual(RT.edits(files, [GUARD], "beta")[0], [], "delta is never returned by a route line")


class DriverWiring(unittest.TestCase):
    """Off by default; with threshold search off the flag does nothing; on the toy (no suspect guard) it adds a logged,
    empty search and changes nothing else."""

    def run_toy(self, **kw):
        import tempfile
        from core import store as S
        from run import edv0 as E, gate_client as G
        sys.path.insert(0, HERE)
        import test_edv0_run as T
        work = tempfile.mkdtemp()
        ad = T.ToyAdapter(T.SRC, T.traffic(1), work)
        log = os.path.join(work, "run.jsonl")
        r = E.Run(ad, G.LocalGateStub(lambda req: (True, "ok")), log, cand_cap=40, seed=0, **kw)
        s = r.run(max_rounds=10)
        return r, s, [x["payload"] for x in S.read_records(log)]

    def test_flag_needs_threshold_search(self):
        r, _, recs = self.run_toy(route_search=True)
        self.assertFalse(r.route_search)
        self.assertNotIn("route_search", recs[0])

    def test_default_off_and_flag_on_agree_on_the_toy(self):
        _, s0, recs0 = self.run_toy(threshold_search=True)
        _, s1, recs1 = self.run_toy(threshold_search=True, route_search=True)
        self.assertNotIn("route_search", recs0[0])
        self.assertFalse(any("gap_family" in p for p in recs0), "flag off: the attempt record is unchanged")
        self.assertTrue(recs1[0]["route_search"])
        rs = [p for p in recs1 if p.get("stage") == "route_search"]
        self.assertTrue(rs and all(p["n_new"] == 0 for p in rs))
        self.assertEqual((s0["streak"], len(s0["admitted"])), (s1["streak"], len(s1["admitted"])))


if __name__ == "__main__":
    unittest.main()
