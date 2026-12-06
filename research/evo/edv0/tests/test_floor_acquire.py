"""FLOOR-1 (dev-only, record-only): oracle-labelled acquisition for gaps under the triage floor (run/floor_acquire.py)."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from adapter.protocol import frames as FR   # noqa: E402
from run import floor_acquire as FA   # noqa: E402


class FakeAd(object):
    m1_arm = "R-label"

    def __init__(self, root, traffic):
        self.root = root
        self.payloads = {"i1": b"\x00\x00\x00\x04abcd", "i2": b"\x00\x00\x00\x04wxyz", "i9": b"zzzz"}
        self.by_id = {i: {"sources": ["%s:r%s" % (os.path.basename(traffic), i)], "labelled": True, "expected": "foo"} for i in self.payloads}

    def current_build(self):
        return os.path.join(self.root, "d0")

    def _input_bytes(self, iid):
        return FR.encode("tcp", [("C", self.payloads[iid])])


def write_traffic(path, split="dev"):
    with open(path, "w") as f:
        for i in ("i1", "i2", "i9"):
            f.write(json.dumps({"input_id": "r" + i, "split": split, "label": "foo/1", "hex": "00"}) + "\n")


class FloorAcquire(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.tr = os.path.join(self.d, "dk.jsonl")
        write_traffic(self.tr)
        self.real = FA.OB.project_bytes
        # base answers the label for pad mutants only; d0 never does: pad mutants are kept, nothing else
        FA.OB.project_bytes = lambda art, items: {cid: ("identified foo" if art.endswith("base") and b[-1:] == b"\x00" else "unknown") for cid, b in items}

    def tearDown(self):
        FA.OB.project_bytes = self.real

    def gaps(self):
        return [{"gap_id": "g1", "input_cluster": {"input_ids": ["i1", "i2"]}},           # under the floor: seeds
                {"gap_id": "g2", "input_cluster": {"input_ids": ["i%d" % k for k in range(10)]}}]   # not under (n counts known ids only)

    def test_self_test(self):
        FA.self_test()

    def test_variant_a_carries_the_seed_label_and_stays_in_outdir(self):
        ad = FakeAd(self.d, self.tr)
        out = os.path.join(self.d, "floor1")
        path, rec = FA.acquire(ad, os.path.join(self.d, "base"), self.gaps(), self.tr, out, "A", floor=3)
        self.assertTrue(path.startswith(out))
        rows = [json.loads(x) for x in open(path)]
        self.assertTrue(rows)
        self.assertTrue(all(r["label"] == "foo/1" and r["split"] == "dev" and r["provenance"] == FA.PROVENANCE for r in rows))
        self.assertTrue(all(r["input_id"].startswith("fl1-") for r in rows))
        self.assertEqual([g["gap_id"] for g in rec["gaps"]], ["g1"])   # g2: 3 known inputs, not under a floor of 3
        self.assertEqual(rec["replays"], 2 * rec["gaps"][0]["candidates"])
        self.assertEqual(set(rec["gaps"][0]["kept_by_op"]), {"pad"})
        self.assertEqual(sorted(os.listdir(out)), [os.path.basename(path)])

    def test_variant_b_is_unlabelled(self):
        path, _ = FA.acquire(FakeAd(self.d, self.tr), os.path.join(self.d, "base"), self.gaps()[:1], self.tr, os.path.join(self.d, "f"), "B")
        self.assertTrue(all("label" not in json.loads(x) for x in open(path)))

    def test_holdout_seed_row_fails_the_run(self):
        write_traffic(self.tr, split="holdout")
        with self.assertRaises(ValueError):
            FA.acquire(FakeAd(self.d, self.tr), os.path.join(self.d, "base"), self.gaps()[:1], self.tr, os.path.join(self.d, "f"), "A")

    def test_refuses_holdout_and_gate_paths(self):
        h = os.path.join(self.d, "dk_h.jsonl")
        write_traffic(h)
        with self.assertRaises(ValueError):
            FA.acquire(FakeAd(self.d, h), os.path.join(self.d, "base"), self.gaps()[:1], h, os.path.join(self.d, "f"), "A")
        with self.assertRaises(ValueError):
            FA.acquire(FakeAd(self.d, self.tr), os.path.join(self.d, "base"), self.gaps()[:1], self.tr, os.path.join(self.d, "holdout"), "A")

    def test_withheld_arm_refused(self):
        ad = FakeAd(self.d, self.tr)
        ad.m1_arm = "R-none"
        with self.assertRaises(ValueError):
            FA.acquire(ad, os.path.join(self.d, "base"), self.gaps(), self.tr, os.path.join(self.d, "f"), "A")


class RecordOnly(unittest.TestCase):
    def test_record_once_per_tree_and_nothing_else(self):
        from run import edv0 as E
        r = E.Run.__new__(E.Run)
        logged = []

        class St(object):
            def append(self, *a):
                logged.append(a)

        class Ad(object):
            def tree_id(self):
                return "T0"

            def evidence(self, g):
                return {"n_samples": 2}
        r.ad, r.store, r._fa_done = Ad(), St(), set()
        r.floor_acquire = {"variant": "A", "base_artifact": "b", "traffic": "t", "outdir": tempfile.mkdtemp()}
        real = FA.acquire
        FA.acquire = lambda *a, **k: (None, {"replays": 0, "gaps": []})
        try:
            rep = {"gaps": [{"gap_id": "g1", "input_cluster": {"input_ids": ["a", "b"]}}]}
            r._record_floor(rep)
            r._record_floor(rep)
        finally:
            FA.acquire = real
        self.assertEqual(len(logged), 1)
        rec = logged[0][2]
        self.assertEqual(rec["stage"], "floor_acquire")
        self.assertEqual(rec["pass1"], [{"gap_id": "g1", "n": 2, "triage": "insufficient_evidence"}])
        self.assertEqual(rep, {"gaps": [{"gap_id": "g1", "input_cluster": {"input_ids": ["a", "b"]}}]})   # the M1 report is untouched

    def test_off_by_default(self):
        import inspect
        from run import edv0 as E
        self.assertIsNone(inspect.signature(E.Run.__init__).parameters["floor_acquire"].default)


if __name__ == "__main__":
    unittest.main()
