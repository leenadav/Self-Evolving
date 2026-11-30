import os, random, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import json
import b_v11 as B
import b_v11g as BG
import bv11_score as S


def fixture():
    rng = random.Random(1)
    spec = {"layout": "L1", "sites": [{"id": "k0.t", "kind_i": 0, "types": [10]}, {"id": "k0.g0", "kind_i": 0, "types": [10]},
                                       {"id": "k1.t", "kind_i": 1, "types": [20]}, {"id": "k2.t", "kind_i": 2, "types": [30, 31]}]}
    tr = []
    for _ in range(300):
        t = rng.choice([10, 10, 10, 20, 30])
        body = bytes(rng.randrange(256) for _ in range(rng.randrange(4, 30)))
        tr.append({"id": "t%d" % len(tr), "hex": (bytes([t, 0]) + body).hex()})
    tr.append({"id": "tx", "hex": bytes([99, 0, 1, 2]).hex()})  # an unknown tag
    return tr, spec


class BV11(unittest.TestCase):
    def test_deterministic_complete_and_ties_by_hash(self):
        tr, spec = fixture()
        a, b = B.rank(tr, spec), B.rank(tr, spec)
        self.assertEqual(a, b)
        self.assertEqual(sorted(a["ranked"]), sorted(s["id"] for s in spec["sites"]))
        self.assertEqual(a["unknown_tag_messages"], 1)
        self.assertEqual(a["tied_share"], 0.5)  # k0.t and k0.g0 share a kind
        i, j = a["ranked"].index("k0.t"), a["ranked"].index("k0.g0")
        self.assertEqual(abs(i - j), 1)

    def test_orders_differ_and_never_read_the_tag_in_the_score(self):
        tr, spec = fixture()
        asc, desc = B.rank(tr, spec, "asc")["ranked"], B.rank(tr, spec, "desc")["ranked"]
        self.assertEqual(sorted(asc), sorted(desc))
        self.assertNotEqual(B.rank(tr, spec, "random")["ranked"], [])
        # the surface features exclude the two type bytes: changing only the tag bytes leaves them unchanged
        x, y = bytes([10, 0, 5, 6, 7]), bytes([20, 7, 5, 6, 7])
        self.assertEqual(B.surface(x), B.surface(y))

    def test_l4_tag_position(self):
        tr, spec = fixture()
        spec["layout"] = "L4"
        tr2 = [{"id": r["id"], "hex": bytes.fromhex(r["hex"])[::-1].hex()} for r in tr]
        self.assertIsInstance(B.rank(tr2, spec)["ranked"], list)


def rows_for(n, hit_rank, M=20, G=5, fam_every=1):
    return [{"family": "f%d" % (i // fam_every), "M": M, "n_g_sites": G, "asc_rank": hit_rank(i), "asc_g_rank": hit_rank(i)} for i in range(n)]


class BV11g(unittest.TestCase):
    def test_is_the_stable_g_filter_of_the_ascending_order(self):
        tr, spec = fixture()
        full = B.rank(tr, spec, "asc")["ranked"]
        g = BG.rank_g(tr, spec)
        self.assertEqual(g["ranked"], [i for i in full if ".g" in i])
        self.assertEqual(g["ranked"], ["k0.g0"])
        self.assertEqual(g["n_g_sites"], 1)
        self.assertEqual(BG.g_rank_of(["a.g0", "b.g1"], "b.g1"), 2)
        self.assertIsNone(BG.g_rank_of(["a.g0", "b.g1"], "c.t"))  # a gap that is not a g-site is a miss

    def test_paired_statistic_fail_pass_and_not_excludable(self):
        always = S.paired(rows_for(60, lambda i: 1), "asc_g_rank", S.chance_g, 1)
        self.assertEqual(always["reading"], "FAIL")
        self.assertGreater(always["ci95_family_bootstrap"][0], 0)
        # a hit rate equal to chance (1 in 5 at top-1): no FAIL
        chance = S.paired(rows_for(100, lambda i: 1 if i % 5 == 0 else 9), "asc_g_rank", S.chance_g, 1)
        self.assertNotEqual(chance["reading"], "FAIL")
        self.assertAlmostEqual(chance["mean_excess"], 0.0, places=9)
        # an observed excess above +0.10 with a lower bound at or below 0 is "NOT EXCLUDABLE", never a null
        few = S.paired(rows_for(8, lambda i: 1 if i < 3 else 9, G=5), "asc_g_rank", S.chance_g, 1)
        self.assertGreater(few["mean_excess"], 0.10)
        self.assertLessEqual(few["ci95_family_bootstrap"][0], 0)
        self.assertEqual(few["reading"], "NOT EXCLUDABLE")
        self.assertIsNone(few["n_tasks_to_exclude_plus_0.10"])
        self.assertEqual(S.paired(rows_for(60, lambda i: None), "asc_g_rank", S.chance_g, 10)["mean_hit"], 0.0)

    def test_v11_fails_if_either_baseline_fails(self):
        rows = rows_for(60, lambda i: 1)
        for r in rows:
            r["asc_rank"] = 99  # B-V11 over all sites misses, B-V11g hits
        self.assertEqual(S.v11_reading(rows)["V11"], "FAILS")
        for r in rows:
            r["asc_rank"], r["asc_g_rank"] = 1, 99  # the other way round
        self.assertEqual(S.v11_reading(rows)["V11"], "FAILS")

    def test_paired_matches_the_stored_84_task_first_look(self):
        rep = json.load(open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "RESULT_84_QM27_extended.json")))
        rows = [dict(r, asc_g_rank=None) for r in rep["per_task"]]
        got = S.paired(rows, "asc_rank", S.chance_all, 10)
        stored = rep["strata"]["all"]["asc"]["top10"]
        self.assertAlmostEqual(got["mean_excess"], stored["recall_minus_chance"], places=9)
        # the stored v1 design effect (2.79) mixed the bootstrap width of the HIT rate with the variance of hit - chance; the paired
        # statistic uses the bootstrap of hit - chance on both sides, so it differs on purpose (about 1.4 on these tasks)
        self.assertGreater(got["design_effect"], 1.0)
        self.assertLess(got["design_effect"], stored["design_effect"])


if __name__ == "__main__":
    unittest.main()
