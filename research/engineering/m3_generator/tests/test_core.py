import json, os, shutil, sys, tempfile, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import m3_common as C, m3_task as T, m3_bundle as B, m3_analyser as A, generate as G


def tasks(n_per_key=1, keys=range(1, 13), part="D"):
    out = []
    for key in keys:
        got = 0
        for i in range(60):
            rec = C.admissible(key)[(i * 5) % len(C.admissible(key))]
            fams = [f for f in C.all_families() if C.family_part(f) == part and C.family_compatible(f, key)]
            try:
                out.append(B.Task(fams[i % len(fams)], i, key, rec)); got += 1
            except T.Infeasible:
                continue
            if got >= n_per_key:
                break
    return out


TASKS = tasks()


class Core(unittest.TestCase):
    def test_every_key_builds_and_the_true_fix_is_accepted(self):
        self.assertEqual(sorted({t.key for t in TASKS}), list(range(1, 13)))
        for t in TASKS:
            fix = t.true_fix()
            self.assertTrue(t.check(fix), (t.key, t.recipe))
            self.assertTrue(t.submit(fix, {}), (t.key, t.recipe))

    def test_unfixed_engine_fails_the_symptom_and_wrong_form_is_inert(self):
        for t in TASKS:
            sid, kind, vr, off = t.true_fix().split()
            wrong_site = [s["id"] for s in T.sites_of(t.mT) if s["id"] != sid and s["key"] == t.site["key"]]
            if wrong_site:
                self.assertFalse(t.check("%s %s %s 0" % (wrong_site[0], kind, vr)) and t.submit("%s %s %s 0" % (wrong_site[0], kind, vr), {}))
            other = [k for k, _ in C.admissible(t.site["key"]) if k != kind][0]
            self.assertFalse(t.submit("%s %s %s 0" % (sid, other, vr), {}))

    def test_gap_is_exactly_the_planted_difference(self):
        for t in TASKS:
            self.assertTrue(all(t.fE(x) != t.fT(x) for x in t.symptom + t.comp_pos))
            self.assertTrue(all(t.fE(x) == t.fT(x) for x in t.ordinary + t.comp_neg))

    def test_analyser_recovers_the_key(self):
        ok = sum(1 for t in TASKS if A.analyse(t.srcT, t.symptom, t.ordinary)["key"] == t.key)
        self.assertGreaterEqual(ok, len(TASKS) - 0, "analyser missed %d of %d" % (len(TASKS) - ok, len(TASKS)))

    def test_space_size_and_admissibility(self):
        for t in TASKS:
            sp = t.space()
            n = G._count_space(sp)
            self.assertTrue(1000 <= n <= 20000, n)
            for k in range(1, 13):
                self.assertTrue(18 <= len(C.admissible(k)) <= 26)

    def test_bundle_is_deterministic_and_hides_the_oracle(self):
        a, b = tempfile.mkdtemp(), tempfile.mkdtemp()
        t1 = G.draw("E1", 1, 2, 7); t2 = G.draw("E1", 1, 2, 7)
        r1, r2 = G.write_bundle(t1, a + "/x"), G.write_bundle(t2, b + "/x")
        self.assertEqual(r1["bundle_sha256"], r2["bundle_sha256"])
        names = set(os.listdir(a + "/x"))
        self.assertNotIn("key.json", names); self.assertNotIn("engine_oracle.py", names)
        text = "".join(open(os.path.join(dp, f)).read() for dp, _, fs in os.walk(a + "/x") for f in fs)
        self.assertNotIn(t1.mE and "engine_oracle", text)
        self.assertEqual(os.system("%s %s/x/tests/test_engine.py > /dev/null" % (sys.executable, a)), 0)
        shutil.rmtree(a); shutil.rmtree(b); shutil.rmtree(a + "/x.hidden", ignore_errors=True)

    def test_family_split_and_vocabulary(self):
        fs = C.all_families()
        self.assertEqual({p: sum(1 for f in fs if C.family_part(f) == p) for p in "SHD"}, {"S": 96, "H": 64, "D": 32})
        words = {}
        for t in TASKS[:6]:
            w = set(t.mE["name_words"]) | {kd["label"] for kd in t.mE["kinds"]}
            self.assertEqual({C.vocab_part(x) for x in w}, {"D"})


if __name__ == "__main__":
    unittest.main()
