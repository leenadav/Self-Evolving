"""typed_exact_builds (record-only, dev): a negative binds only if letting it through changes a correct dev answer."""
import os
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, HERE)
from run import threshold as TS   # noqa: E402

SRC = "package x\n\nfunc f(length int) error {\n\tif length > 160 || length%4 != 0 {\n\t\treturn bad()\n\t}\n\treturn nil\n}\n"
TERM = {"path": "f.go", "line": 4, "term": 0, "op": ">", "k": 100, "lhs": "length", "lit": "100",
        "terms": ["length > 100", "length%4 != 0"], "init": "", "pos": [160], "neg": [400, 108]}


class Helpers(unittest.TestCase):
    def test_relax_and_order(self):
        self.assertEqual([TS.relax_to(o, 10) for o in (">", ">=", "<", "<=")], [10, 11, 10, 9])
        self.assertEqual(TS.nearest_first(">", [400, 108]), [108, 400])
        self.assertEqual(TS.nearest_first("<", [3, 9]), [9, 3])

    def test_term_line_keeps_the_other_terms(self):
        line = SRC.split("\n")[3]
        self.assertEqual(TS.term_line(line, TERM, 108), "\tif length > 108 || length%4 != 0 {")
        self.assertIsNone(TS.term_line("\treturn nil", TERM, 108))


class FakeAd(object):
    """binds(c): does a build at constant c change a correct dev answer."""
    def __init__(self, binds):
        self.binds, self.builds = binds, []

    def file_text(self, path):
        return SRC

    def build(self, diff):
        c = int(diff.split("+\tif length > ")[1].split(" ")[0])
        self.builds.append(c)
        return {"ok": True, "artifact": c}

    def dev_verify(self, artifact, m1, run_go_test=True):
        self.go = run_go_test
        h = 1 if self.binds(artifact) else 0
        return {"trace": {"harm": h, "regressions": 0, "collisions": 0, "inputs": 50}}


def run_with(binds, n):
    from run import edv0 as E
    r = E.Run.__new__(E.Run)
    r.ad, r.typed_exact_builds, r._meters, r.meters = FakeAd(binds), n, {}, False
    return r, r.exact_by_builds("G", TERM, {"m1": {}}, [])


class ExactByBuilds(unittest.TestCase):
    def test_a_negative_rejected_later_does_not_bind(self):
        r, out = run_with(lambda c: c >= 400, 4)   # 108 is rejected later (length%4); letting 400 through harms
        self.assertEqual(r.ad.builds, [108, 400])
        self.assertFalse(r.ad.go, "dev replay only, no go test")
        self.assertEqual([t["binds"] for t in out["tests"]], [False, True])
        self.assertEqual((out["claim"], out["lo"], out["hi"]), ("CLASS", 160, 399))
        self.assertEqual((out["extra_builds"], out["extra_replays"], out["charged"]), (2, 100, False))
        self.assertEqual(r._meters["G"]["uncharged"]["builds"], 2)

    def test_exact_when_the_nearest_negative_binds_at_the_positive_bound(self):
        t = dict(TERM, pos=[160], neg=[161])
        from run import edv0 as E
        r = E.Run.__new__(E.Run)
        r.ad, r.typed_exact_builds, r._meters, r.meters = FakeAd(lambda c: True), 2, {}, False
        out = r.exact_by_builds("G", t, {"m1": {}}, [])
        self.assertEqual((out["claim"], out["lo"], out["hi"]), (TS.EXACT_ON_DEV, 160, 160))
        out2 = r.exact_by_builds("G", t, {"m1": {}}, ["f.go:9#0"])
        self.assertEqual(out2["claim"], "CLASS", "another consistent term: not one program")

    def test_build_budget(self):
        r, out = run_with(lambda c: False, 1)
        self.assertEqual((r.ad.builds, out["claim"], out["hi"]), ([108], "CLASS", None))


class AdmittedSide(unittest.TestCase):
    def test_still_rejected(self):
        self.assertEqual(TS.still_rejected(">", [108, 400], 160), [400])
        self.assertEqual(TS.still_rejected(">=", [160, 400], 160), [160, 400])
        self.assertEqual(TS.still_rejected("<", [3, 9], 5), [3])
        self.assertEqual(TS.still_rejected("<=", [5, 9], 5), [5])
        self.assertEqual(TS.still_rejected(">", [108, 400], None), [108, 400])

    def test_a_negative_the_admitted_constant_lets_through_is_not_built(self):
        """CF, dk2: under an admitted 160, 'relaxing' to 108 tightens the term; its regression came from positives."""
        from run import edv0 as E
        r = E.Run.__new__(E.Run)
        r.ad, r.typed_exact_builds, r._meters, r.meters = FakeAd(lambda c: c < 160 or c >= 400), 4, {}, False
        out = r.exact_by_builds("G", TERM, {"m1": {}}, [], admitted=160)
        self.assertEqual(r.ad.builds, [400])
        skipped = [t for t in out["tests"] if t.get("reason")]
        self.assertEqual([(t["neg_value"], t["built"], t["binds"]) for t in skipped], [(108, False, False)])
        self.assertEqual((out["claim"], out["lo"], out["hi"], out["extra_builds"]), ("CLASS", 160, 399, 1))


class SlotNumbering(unittest.TestCase):
    def test_extra_builds_leave_the_candidate_numbering_alone(self):
        """dk2 side-effect pair: an extra build took slot cand/00005, so the next real candidate was built at cand/00006
        (same sha) and the ledger's artifact path differed from the run without the flag."""
        import tempfile
        from run import edv0 as E

        class SlotAd(FakeAd):
            def build(self, diff):
                r = FakeAd.build(self, diff)
                n = len(os.listdir(os.path.join(self.workdir, "cand"))) + 1
                os.makedirs(os.path.join(self.workdir, "cand", "%05d" % n))
                return r
        with tempfile.TemporaryDirectory() as wd:
            os.makedirs(os.path.join(wd, "cand", "00001"))
            ad = SlotAd(lambda c: c >= 400)
            ad.workdir = wd
            r = E.Run.__new__(E.Run)
            r.ad, r.typed_exact_builds, r._meters, r.meters = ad, 4, {}, False
            out = r.exact_by_builds("G", TERM, {"m1": {}}, [])
            self.assertEqual(out["extra_builds"], 2)
            self.assertEqual(sorted(os.listdir(os.path.join(wd, "cand"))), ["00001"])
            self.assertEqual(len(os.listdir(os.path.join(wd, "cand_extra"))), 2)


class DriverWiring(unittest.TestCase):
    def test_needs_typed_admission_and_is_off_by_default(self):
        import test_meters as TM
        r, _, recs = TM.run_toy(threshold_search=True, typed_exact_builds=4)
        self.assertEqual(r.typed_exact_builds, 0)
        self.assertNotIn("typed_exact_builds", recs[0])
        r, _, recs = TM.run_toy(threshold_search=True, typed_admission=True, typed_exact_builds=4)
        self.assertEqual((r.typed_exact_builds, recs[0]["typed_exact_builds"]), (4, 4))
        self.assertFalse(any("with_extra_builds" in p for p in recs), "toy admissions are not threshold edits")


if __name__ == "__main__":
    unittest.main()
