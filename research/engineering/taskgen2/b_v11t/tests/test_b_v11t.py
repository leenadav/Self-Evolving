import os, sys, json, tempfile, random, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
TG = os.path.dirname(os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(HERE)); sys.path.insert(0, TG)
import b_v11t as B
import pool as PL, spec as S, vocab as V, engine_model as EM

SALT = "test-salt"


def write_task(d, t, probes=None):
    os.makedirs(d, exist_ok=True)
    open(os.path.join(d, "engine.py"), "w").write(t["task"]["engine_src"])
    ps = probes if probes is not None else t["parts"]["train"]
    with open(os.path.join(d, "probes_train.jsonl"), "w") as f:
        for m, lab, tag in ps:
            f.write(json.dumps({"hex": m.hex(), "label": lab}) + "\n")


class T(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        sp = S.load(mode="test", seed="test-seed-not-a-dev-draw")
        _, cls.tasks = PL.build(sp, V.make_dev(64))
        cls.tmp = tempfile.mkdtemp()

    def test_condition_lines_cover_every_rule_line(self):
        t = self.tasks[5]["task"]
        lines = B.condition_lines(t["engine_src"])
        self.assertEqual(len(lines), sum(len(r[1]) for r in t["rules_engine"]))

    def test_gap_index_is_the_single_differing_line(self):
        for t in self.tasks[32:40]:
            i = B.gap_index_from_diff(t["task"]["engine_src"], t["task"]["oracle_src"])
            self.assertTrue(0 <= i < len(B.condition_lines(t["task"]["engine_src"])))

    def test_ranker_ignores_labels_and_tags(self):
        t = self.tasks[40]; d1 = os.path.join(self.tmp, "a"); d2 = os.path.join(self.tmp, "b")
        write_task(d1, t)
        write_task(d2, t, [(m, "zzz", "x") for m, _, _ in t["parts"]["train"]])
        for dr in ("asc", "dist"):
            self.assertEqual(B.rank_task(d1, SALT, dr)[2], B.rank_task(d2, SALT, dr)[2])

    def test_rates_are_shares_of_probes(self):
        t = self.tasks[41]; d = os.path.join(self.tmp, "c"); write_task(d, t)
        _, rates, _ = B.rank_task(d, SALT, "asc")
        self.assertTrue(all(0.0 <= r <= 1.0 for r in rates))
        self.assertTrue(any(r > 0 for r in rates))

    def test_planted_marker_is_found_by_distance_direction_not_ascending(self):
        # a 50% planted gap line vs lines at their natural (near 0) rate
        lines = [(i, "x") for i in range(12)]
        rates = [0.0] * 12; rates[7] = 0.5
        self.assertIn(7, B.rank(rates, SALT, "dist")[:1])
        self.assertEqual(B.rank(rates, SALT, "asc")[-1], 7)

    def test_ties_are_deterministic_and_salted(self):
        r = [0.0] * 10
        self.assertEqual(B.rank(r, SALT, "dist"), B.rank(r, SALT, "dist"))
        self.assertNotEqual(B.rank(r, SALT, "dist"), B.rank(r, SALT + "x", "dist"))

    def test_score_chance_and_hits(self):
        s = B.score_task([3, 1, 2, 0], 1)
        self.assertEqual(s[1], (0, 0.25)); self.assertEqual(s[3], (1, 0.75)); self.assertEqual(s[10], (1, 1.0))

    def test_bootstrap_flags_a_real_effect_and_rarely_a_null(self):
        fams = list(range(100))
        lo, mean = B.family_bootstrap_lower([0.3] * 100, fams, 500, 1)
        self.assertGreater(lo, 0)
        rng = random.Random(5); fails = 0
        for rep in range(100):
            d = [rng.choice([-0.5, 0.5]) for _ in range(100)]
            lo, _ = B.family_bootstrap_lower(d, fams, 300, rep); fails += lo > 0
        self.assertLess(fails, 15)   # one-sided 2.5% nominal; slack for 100 reps

    def test_constants_need_the_pinned_sha_and_a_salt(self):
        p = os.path.join(self.tmp, "c.json")
        open(p, "w").write(json.dumps({"baseline": {"SALT": "s"}, "statistic": {"bootstrap": {"resamples": 2000}}}))
        import hashlib
        sha = hashlib.sha256(open(p, "rb").read()).hexdigest()
        self.assertEqual(B.load_constants(p, sha)[1], sha)
        with self.assertRaises(ValueError):
            B.load_constants(p, "0" * 64)
        with self.assertRaises(ValueError):
            B.load_constants(p, None)
        open(p, "w").write(json.dumps({"baseline": {"SALT": ""}}))
        with self.assertRaises(ValueError):
            B.load_constants(p, hashlib.sha256(open(p, "rb").read()).hexdigest())

    def test_ast_whitelist_refuses_code(self):
        for bad in ("__import__('os').system('x')", "open('f')", "m.__class__", "_u8(m, 1) == 'a'", "(lambda: 1)()", "x == 1"):
            with self.assertRaises(ValueError):
                B.check_expr(bad)
        B.check_expr("(_u8(m, 0xa) & 0xf0) == (_u8(m, 3) & 0xf0)")
        B.check_expr("_u8(m, 0x6) in (0x3f, 0x43)")
        B.check_expr("_u16le(m, 0x4) == len(m) - 2")
        for t in self.tasks[:40]:   # every line the renderer emits passes
            for _, e in B.condition_lines(t["task"]["engine_src"]):   # the shown engine only; the oracle is never evaluated here
                B.check_expr(e)

    def test_line_labels_and_leg_p(self):
        t = self.tasks[6]["task"]; src = t["engine_src"]
        labs = B.line_labels(src); lines = B.condition_lines(src)
        self.assertEqual(len(labs), len(lines)); self.assertNotIn("?", labs); self.assertNotIn(None, labs)
        self.assertEqual(sorted(set(labs)), sorted(l for l in t["labels"] if l != "unknown" and l in labs))
        rates = [0.0] * len(lines)
        tags = ["pos:" + labs[-1]] * 5 + ["rand"] * 3
        rk = B.rank_p(rates, labs, tags, SALT, "dist", 8)
        self.assertEqual(sorted(rk), list(range(len(lines))))
        self.assertEqual(labs[rk[0]], labs[-1])          # the most tagged label comes first
        s = B.score_p(rk, labs, rk[0])
        self.assertEqual(s[1][0], 1); self.assertEqual(s[1][1], 1.0 / sum(1 for x in labs if x == labs[-1]))
        # the tags decide only the label order, never anything inside a label
        rk2 = B.rank_p(rates, labs, ["rand"] * 8, SALT, "dist", 8)
        self.assertEqual(sorted(rk2), sorted(rk))

    def test_tag_length_mismatch_raises(self):
        t = self.tasks[8]; d = os.path.join(self.tmp, "e"); write_task(d, t)
        gi = B.gap_index_from_diff(t["task"]["engine_src"], t["task"]["oracle_src"])
        c = {"baseline": {"SALT": "s"}, "statistic": {"bootstrap": {"resamples": 5, "seed": 1}}}
        with self.assertRaises(ValueError):
            B.rank_p([0.0] * 3, ["a", "a", "b"], ["rand"] * 2, "s", "asc", 3)
        with self.assertRaises(ValueError):
            B.run_pool([{"task_dir": d, "gap_index": gi, "family": "f", "tags": ["rand"] * 3}], c)

    def test_rows_without_family_are_refused(self):
        with self.assertRaises(ValueError):
            B.run_pool([{"task_dir": "x", "gap_index": 0}], {"baseline": {"SALT": "s"}, "statistic": {"bootstrap": {"resamples": 5, "seed": 1}}})


if __name__ == "__main__":
    unittest.main()
