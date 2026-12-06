"""TRIAGE-1 step 1 (dev-only, record-only): merged groups of gaps under the floor, by the probe's rejecting guard terms."""
import builtins
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from run import threshold as TS, triage_group as TG   # noqa: E402

SRC = "package x\n\nfunc f(data []byte) error {\n\tif len(data) < 8 {\n\t\treturn parsing.Malformed(\"short\")\n\t}\n\treturn nil\n}\n"
GUARD = {"path": "go/internal/x/f.go", "line": 4, "term": 0}
PID = TS.probe_id(GUARD)


class LabelTrap(dict):
    """An input's meta: any read of a label or of the meta itself fails the test."""
    def __getitem__(self, k):
        raise AssertionError("the grouping read input meta key %r" % k)

    def get(self, k, d=None):
        raise AssertionError("the grouping read input meta key %r" % k)


class FakeAd(object):
    def __init__(self, root, gaps):
        self.clone_dir, self.workdir = root, os.path.join(root, "w")
        os.makedirs(os.path.join(self.workdir, "cand"))
        self.by_id = {i: LabelTrap() for _, ids in gaps for i in ids}
        self.report = {"gaps": [{"input_cluster": {"input_ids": ids}, "claimed_missing_capability": {"behaviour_now": b}} for b, ids in gaps]}
        self.builds, self.spec_b = 0, True

    def evidence(self, gap):   # the adapter's triage features of a member gap (no label read in this fake)
        ids = gap["input_cluster"]["input_ids"]
        spec = self.spec_b if ids[0][0] == "b" else True
        return {"n_samples": len(ids), "has_structure": True, "spec_supports": spec, "family_hint": None}

    def tree_id(self):
        return "T0"

    def build(self, diff):
        assert "EVOPROBE" in diff
        self.builds += 1
        d = os.path.join(self.workdir, "cand", "%05d" % self.builds)
        os.makedirs(d)
        return {"ok": True, "artifact": d}

    @property
    def meta(self):
        raise AssertionError("the grouping read the adapter's meta (labels)")


def make_run(root, gaps, labels, meters=True):
    from run import edv0 as E
    os.makedirs(os.path.join(root, "go", "internal", "x"))
    with open(os.path.join(root, "go", "internal", "x", "f.go"), "w") as f:
        f.write(SRC)
    r = E.Run.__new__(E.Run)
    r.ad, r.labels, r.meters, r._meters, r._tg_cache, r.triage_group = FakeAd(root, gaps), labels, meters, {}, {}, True
    r.checks, r.cur = {}, {"gap": None}

    class Store(object):
        recs = []

        def append(self, kind, prov, rec):
            self.recs.append(rec)
    r.store = Store()
    r.store.recs = []
    return r


def lengths(ad, art, ids):   # the probe replay: inputs a*, b* are rejected (len 3), c* passes (len 9)
    return {i: "EVOPROBE%s %d\n" % (PID, 3 if i[0] in "ab" else 9) for i in ids}


class Grouping(unittest.TestCase):
    def setUp(self):
        self.real = TS.replay_stderr
        TS.replay_stderr = lengths

    def tearDown(self):
        TS.replay_stderr = self.real

    def run_case(self, labels, spec_b=True):
        from run import edv0 as E
        gaps = [("x", ["a1", "a2", "a3"]), ("y", ["b1", "b2", "b3", "b4", "b5"]), ("z", ["c1"])]
        with tempfile.TemporaryDirectory() as d:
            r = make_run(d, gaps, labels)
            r.ad.spec_b = spec_b
            opened = []
            real_open = builtins.open

            def spy(p, *a, **k):
                opened.append(str(p))
                return real_open(p, *a, **k)
            builtins.open = spy
            try:
                g = r.ad.report["gaps"][0]
                r._record_group({"id": E.gap_key(g), "m1": g}, {"n_samples": 3, "has_structure": True, "spec_supports": True}, 8)
                r._record_group({"id": E.gap_key(g), "m1": g}, {"n_samples": 3, "has_structure": True, "spec_supports": True}, 8)
            finally:
                builtins.open = real_open
            self.assertFalse([p for p in opened if "knockout" in p or "inverse" in p], "never opens a knockout file")
            self.assertEqual(os.listdir(os.path.join(r.ad.workdir, "cand")), [], "the probe build is parked out of cand/")
            return r

    def test_groups_by_the_same_rejecting_terms_in_both_label_arms(self):
        for labels in ("supplied", "withheld"):
            r = self.run_case(labels)
            rec, again = r.store.recs
            self.assertEqual((rec["group_n"], len(rec["group_members"]), rec["group_key_terms"]), (8, 2, [PID]))
            self.assertTrue(rec["would_pass_merged"])
            self.assertEqual(rec["triage_if_merged"], "missing_capability")
            self.assertEqual(sorted(rec["member_verdicts"].values()), ["missing_capability"] * 2)
            self.assertEqual(rec["note"], "would pass the floor if the unit were a merged group")
            self.assertEqual(r.ad.builds, 1, "one probe build per tree, then cached")
            self.assertTrue(again["probe_cached"])
            self.assertEqual(r.checks, {}, "nothing is charged")
            self.assertEqual(r._meters[rec["gap"]]["uncharged"]["builds"], 1)
            self.assertEqual(r._meters[rec["gap"]]["uncharged"]["replays"], 9)
            self.assertEqual(r._meters[rec["gap"]]["charged"]["builds"], 0)

    def test_a_member_that_abstains_makes_the_group_abstain(self):
        rec = self.run_case("supplied", spec_b=False).store.recs[0]
        self.assertTrue(rec["would_pass_merged"])
        self.assertEqual(sorted(rec["member_verdicts"].values()), ["abstain", "missing_capability"])
        self.assertEqual(rec["triage_if_merged"], "abstain", "no favourable member is picked")

    def test_only_under_the_floor_and_only_with_the_flag(self):
        from run import edv0 as E
        for flag, n, called in ((False, 3, False), (True, 3, True), (True, 8, False)):
            r = E.Run.__new__(E.Run)
            r.cur, r.triage_group, r.probe_triage, r.store = {}, flag, False, None
            r.ad = type("Ad", (), {"evidence": lambda self, m1, n=n: {"n_samples": n, "family_hint": None}})()
            seen = []
            r._record_group = lambda gap, ev, floor: seen.append(floor)
            out = r.evidence({"id": "G", "m1": {}})
            self.assertEqual(out, {"n_samples": n}, "the triage evidence itself is unchanged")
            self.assertEqual(seen, [8] if called else [])

if __name__ == "__main__":
    unittest.main()
