import os, random, re, sys
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import unittest
import errors as E
import engine_model as EM, plant as P, vocab as V

DEV = V.make_dev(64)


def shapes(text):
    return {re.sub(r"0x[0-9a-f]+|\b\d+\b", "N", l.strip()) for l in text.splitlines() if re.search(r"_u(8|16le)\(m, 0x", l) and "def" not in l}


class MA(unittest.TestCase):
    def test_vocab_entries_are_the_three_public_fields(self):
        V.check(DEV)
        with self.assertRaises(E.Refusal):
            V.check([dict(DEV[0], extra=1)] + DEV[1:])
        with self.assertRaises(E.Refusal):
            V.check(DEV[:10])

    def test_each_atom_kind_plants_the_only_disagreement_and_the_fix_restores_agreement(self):
        for k in V.ATOM_KINDS:
            e = next(x for x in DEV if x["atom_kind"] == k)
            for seed in range(30):
                t = P.make_task(seed, DEV, [e["pid"]])
                eng, ora = EM.compile_src(t["engine_src"]), EM.compile_src(t["oracle_src"])
                site, rng = t["sites"][0], random.Random(seed)
                i = t["labels"].index(site["label"])
                n_dis = 0
                for _ in range(400):
                    m = EM.build_witness(t["rules_oracle"][i][1], t["L"], rng)          # the oracle holds at the site
                    self.assertEqual(ora(m), site["label"], (k, seed))
                    n_dis += eng(m) != ora(m)
                    base = [f for f in t["rules_oracle"][i][1] if f["t"] != "rel"]       # site bytes random: the engine's literal may hold where the oracle's relation does not
                    m2 = EM.build_witness(base, t["L"], rng)
                    n_dis += eng(m2) != ora(m2)
                self.assertGreater(n_dis, 20, (k, seed))   # a real share of witnesses disagree, in one direction or the other
                diff = [1 for a, b in zip(t["engine_src"].splitlines(), t["oracle_src"].splitlines()) if a != b]
                self.assertEqual(len(diff), len(t["sites"]))   # the sources differ only at the site lines
                # the fix restores agreement: the engine with the site replaced by the oracle's form IS the oracle
                fixed = EM.render(t["rules_oracle"], t["labels"])
                self.assertEqual(fixed, t["oracle_src"])
                fx = EM.compile_src(fixed)
                for _ in range(300):
                    m = bytes(rng.randrange(256) for _ in range(t["L"]))
                    self.assertEqual(fx(m), ora(m))

    def test_shown_engine_shapes_are_shapes_of_primitive_free_tasks(self):
        free = set()
        for s in range(300):
            free |= shapes(P.make_task(1000 + s, DEV, [])["engine_src"])
        for e in DEV:
            for s in range(10):
                t = P.make_task(s, DEV, [e["pid"]])
                self.assertTrue(shapes(t["engine_src"]) <= free, (e["atom_kind"], shapes(t["engine_src"]) - free))
                for bad in ("len(m) -", "sum(", "0xff)"):
                    self.assertNotIn(bad, t["engine_src"])

    def test_one_primitive_per_site_and_tasks_sharing_a_pid_share_nothing_else(self):
        pid = DEV[0]["pid"]
        a, b = P.make_task(1, DEV, [pid]), P.make_task(2, DEV, [pid])
        self.assertNotEqual(a["rules_oracle"], b["rules_oracle"])
        t = P.make_task(3, DEV, [DEV[0]["pid"], DEV[1]["pid"], DEV[2]["pid"]])
        self.assertEqual(len(t["sites"]), 3)
        self.assertEqual(len({s["label"] for s in t["sites"]}), 3)
        t = P.make_task(4, DEV, [DEV[i]["pid"] for i in range(6)])   # two sites per rule: offsets must not overlap
        for lab, forms in t["rules_oracle"]:
            used = []
            for f in forms:
                for o, w in _spans(f):
                    used += list(range(o, o + w))
            self.assertEqual(len(used), len(set(used)), lab)

    def test_deterministic(self):
        self.assertEqual(P.make_task(7, DEV, [DEV[3]["pid"]])["engine_src"], P.make_task(7, DEV, [DEV[3]["pid"]])["engine_src"])


def _spans(f):
    if f["t"] == "rel":
        out = [(f["o"], f["w"])]
        if f["atom"] in ("feq", "mask_eq", "lt_field"):
            out.append((f["ob"], f["w"] if f["atom"] == "feq" else 1))
        if f["atom"] == "sum8":
            out.append((f["ob"], f["oe"] - f["ob"]))
        return out
    return [(f["o"], f.get("w", 2 if f["t"] == "lenfield" else 1))]


if __name__ == "__main__":
    unittest.main()
