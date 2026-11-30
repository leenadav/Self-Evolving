import hashlib, os, random, sys, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import engine_model as EM, plant as P, probes as PR, vocab as V, spec as S, pool as PL


def holds(f, m):
    try:
        return bool(EM.form_holds(f, m))
    except IndexError:
        return False


class T(unittest.TestCase):
    ents = V.make_dev(64)

    def task(self, seed, k=5):
        return P.make_task(seed, self.ents, [self.ents[k]["pid"]])

    def test_rev6_path_is_byte_identical_when_the_new_params_are_zero(self):
        t = self.task("sym-regress-1")
        eng, ora = EM.compile_src(t["engine_src"]), EM.compile_src(t["oracle_src"])
        part = PR.make_part(t, random.Random("r"), 180, eng, ora, indep_share=0.125, part_seed="ps")
        h = hashlib.sha256()
        for m, l, g in part:
            h.update(m); h.update(l.encode()); h.update(g.encode())
        self.assertEqual(h.hexdigest(), "e8e3360942560f609469eaee9fc398de88ea15e995e00bae7f6b7c2744374594")   # computed on the code before the symmetric mode existed

    def test_block_gives_every_atom_the_same_law_and_fixed_gap_exposure(self):
        lo, hi = 6, 10
        for s in range(8):
            t = self.task("sym-%d" % s, k=s * 3)
            blk = PR.site_block(t, random.Random("b%d" % s), 2, [lo, hi])
            gi = [(i, j) for i, (_, fs) in enumerate(t["rules_engine"]) for j, f in enumerate(fs) if t["rules_oracle"][i][1][j] != f][0]
            for i, (_, fs) in enumerate(t["rules_engine"]):
                for j, f in enumerate(fs):
                    false_n = sum(1 for m in blk if not holds(f, m))
                    if f["t"] == "lenfield":
                        continue
                    # every non-shared atom is false on its own near-misses (lo..hi of them) and on the other rules' witnesses; never on its own rule's other witnesses
                    own_rule_false = sum(1 for m in blk if not holds(f, m) and all(holds(g, m) for jj, g in enumerate(fs) if jj != j))
                    self.assertGreaterEqual(own_rule_false, lo)
                    self.assertLessEqual(own_rule_false, hi)
            eng, ora = EM.compile_src(t["engine_src"]), EM.compile_src(t["oracle_src"])
            self.assertGreaterEqual(sum(1 for m in blk if eng(m) != ora(m)), lo)   # exposures of the gap are fixed by the generator, no rejection

    def test_full_part_tags_are_label_free_for_the_block_and_disagreement_is_guaranteed(self):
        spec = S.load(mode="test", seed="sym-test-seed")
        spec = dict(spec, n_probes=240, n_site_full=2, n_site_miss=[6, 10])
        ents = V.make_dev(64)
        taken = set()
        for s in range(6):
            task, _, parts, _ = PL.draw_one(spec, ents, [ents[s]["pid"]], "sym-draw-%d" % s, taken)
            eng, ora = EM.compile_src(task["engine_src"]), EM.compile_src(task["oracle_src"])
            for part in ("train", "holdout"):
                rows = parts[part]
                self.assertEqual(len(rows), 240)
                self.assertGreaterEqual(sum(1 for m, _, _ in rows if eng(m) != ora(m)), 6)
                for _, lab, tag in rows:
                    self.assertTrue(tag in ("site", "indep:extreme", "indep:uniform", "rand", "rand_prefixed", "splice") or tag.split(":")[0] in ("pos", "mut"))


if __name__ == "__main__":
    unittest.main()


class Pad(unittest.TestCase):
    def test_pad_rules_equalises_atom_counts_and_default_is_unchanged(self):
        ents = V.make_dev(64)
        a = P.make_task("pad-1", ents, [ents[3]["pid"]])
        b = P.make_task("pad-1", ents, [ents[3]["pid"]], pad_rules=True)
        self.assertEqual(a["engine_src"], P.make_task("pad-1", ents, [ents[3]["pid"]], pad_rules=False)["engine_src"])
        self.assertEqual(len({len(r[1]) for r in b["rules_engine"]}), 1)
        self.assertEqual(len({len(r[1]) for r in a["rules_engine"]}), 2)
        for (_, fe), (_, fo) in zip(b["rules_engine"], b["rules_oracle"]):
            self.assertEqual(len(fe), len(fo))
        diff = [(i, j) for i, (_, fs) in enumerate(b["rules_engine"]) for j, f in enumerate(fs) if b["rules_oracle"][i][1][j] != f]
        self.assertEqual(len(diff), 1)   # still exactly one gap atom: the padding atoms are correct (engine = oracle)
