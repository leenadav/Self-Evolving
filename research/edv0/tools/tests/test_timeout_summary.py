"""TIMEOUT-SUMMARY on synthetic ledgers (gap labels g01.., counts, recorded seconds, ids)."""
import os
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import timeout_summary as T   # noqa: E402


def rec(gap, cid, sec, stage="replay_timeout"):
    return {"kind": "verification", "payload": {"stage": stage, "gap": gap, "candidate_id": cid,
                                                "replay_timeout": {"seconds": sec, "artifact_sha256": "x"}}}


class TimeoutSummary(unittest.TestCase):
    def test_per_gap_counts_seconds_ids(self):
        recs = [rec("GA", "c1", 300), {"kind": "knowledge", "payload": {"stage": "other"}}, rec("GB", "c2", 20),
                rec("GA", "c3", 300), rec("GA", "c9", 300, stage="dev_check")]
        res = T.summarize(recs)
        self.assertEqual(list(res), ["g01", "g02"])
        self.assertEqual(res["g01"], {"count": 2, "seconds": 600, "ids": ["c1", "c3"]})
        self.assertEqual(res["g02"], {"count": 1, "seconds": 20, "ids": ["c2"]})

    def test_thirteen_on_one_gap(self):
        res = T.summarize([rec("GX", "c%d" % i, 300) for i in range(13)])
        self.assertEqual(list(res), ["g01"])
        self.assertEqual((res["g01"]["count"], res["g01"]["seconds"]), (13, 3900))

    def test_render_is_name_blind_and_ids_optional(self):
        res = T.summarize([rec("GSECRETNAME", "c1", 300)])
        text = T.render(res)
        self.assertNotIn("GSECRETNAME", text)
        self.assertNotIn("c1", text)
        self.assertIn("c1", T.render(res, ids=True))
        self.assertIn("not measured wall time", text)

    def test_empty_and_malformed_records(self):
        self.assertEqual(T.summarize([]), {})
        self.assertEqual(T.summarize([{}, {"payload": None}, {"payload": {"stage": "replay_timeout"}}]), {})


if __name__ == "__main__":
    unittest.main()
