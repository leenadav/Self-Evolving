"""Self-tests of core v2 item 1 (core/kinds.py, flag 'kinds', default OFF): the language's literal allowlist, the count formula against the
enumerator, evaluation of each primitive, the S4 ablation, dedupe, R2 counting and the engine plug-in.
python3 -B tests/test_core_v2_kinds.py   (no oracle, no numpy)"""
import ast
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from core import kinds as K
from core.engine import Config, LearnerSpec, UnifiedEngine
from core.questions import Checker

def src():
    with open(os.path.join(HERE, "core", "kinds.py")) as f:
        return f.read()


SMALL = dict(KMAX=1, W=(1,), VMAX=8, SIZE_MAX=4, EVAL_CAP=10 ** 7)


def cfg(**kw):
    d = dict(SMALL); d.update(kw); return K.KindConfig(**d)


def len_in_first_byte(r, n):
    out = []
    for _ in range(n):
        body = bytes(r.randrange(256) for _ in range(r.randrange(0, 9)))
        out.append(bytes([len(body) + 1]) + body)
    return out


class Kinds(unittest.TestCase):
    def test_language_literals_are_only_the_allowlist(self):
        tree = ast.parse(src())
        lits = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, (int, float))
                and not isinstance(n.value, bool)}
        self.assertLessEqual(lits, {0, 1, 8, 256}, lits)

    def test_no_fold_and_no_banned_primitives(self):
        text = src()
        ops = {t[0] for s in range(1, 4) for t in K.terms(cfg(), s, True)}
        self.assertEqual(ops, {"len", "k", "pos", "u", "+", "-", "*", "//", "mod"})
        for banned in ("crc", "zlib", "fold(", "magic", "decode("):
            self.assertNotIn(banned, text.lower())

    def test_count_formula_equals_enumerator(self):
        for walks in (True, False):
            c = cfg(walks=walks, SIZE_MAX=5)
            seeds = len_in_first_byte(random.Random(1), 6)
            want = K.count_formula(c)
            memo = {}
            got = {s: sum(1 for _ in K.statements(c, s, seeds, memo=memo)) for s in range(1, c.SIZE_MAX + 1)}
            self.assertEqual(got, want)

    def test_primitives_evaluate(self):
        x = bytes([0, 5, 1, 2])
        self.assertEqual(K.term(("u", ("k", 0), 1 + 1, "big"), x), 5)
        self.assertEqual(K.term(("u", ("k", 0), 1 + 1, "little"), x), 5 * 256)
        self.assertIsNone(K.term(("u", ("k", 1 + 1 + 1), 1 + 1, "big"), x))
        self.assertEqual(K.term(("//", ("k", 9), ("k", 4)), x), 1 + 1)
        self.assertEqual(K.term(("mod", ("k", 9), ("k", 4)), x), 1)
        self.assertIsNone(K.term(("mod", ("k", 5), ("k", 0)), x))
        self.assertTrue(K.holds(("eq", ("len",), ("+", ("k", 1 + 1), ("k", 1 + 1))), x))
        recs = bytes([2, 9, 1, 3, 7, 7])                  # records [n][n-1 bytes], chained to the end
        step = ("u", ("pos",), 1, "big")
        self.assertEqual(K.walk(recs, ("k", 0), step), [0, 2, 3])
        self.assertTrue(K.holds(("walk", ("k", 0), step), recs))
        self.assertFalse(K.holds(("walk", ("k", 0), step), recs + b"\x00"))   # zero step: false
        self.assertTrue(K.holds(("all", ("k", 0), step, ("le", ("u", ("pos",), 1, "big"), ("k", 3))), recs))

    def test_search_finds_length_kind_and_counts_every_program(self):
        r = random.Random(7); seeds = len_in_first_byte(r, 12)
        ln = K.KindLearner(None, seeds, r, lambda *a: None, cfg()).fit()
        texts = [c.text for c in ln.candidates()]
        self.assertIn("eq(len,u(0,1,big))", texts)
        self.assertEqual(ln.stats["evaluated"], sum(K.count_formula(cfg()).values()))
        self.assertEqual(len(ln.emitted()), ln.stats["evaluated"])        # R2: every evaluated program, fitted or not, is in N_max
        self.assertTrue(any(t.endswith("V?)") for t in ln.emitted()))
        self.assertNotIn("walk(len,pos)", [c.text for c in ln.candidates()])  # vacuous (empty walk) dropped, still counted
        self.assertGreater(ln.stats["vacuous"], 0)
        self.assertGreater(ln.stats["survivors_seeds"], ln.stats["kinds_after_dedupe"])     # dedupe merges, both counted
        for c in ln.candidates():
            self.assertFalse(any(c.rule.viol(x) for x in seeds))
            self.assertEqual(c.polarity, "reject")

    def test_global_bounds_and_dry_run(self):
        g = K.KindConfig.load_global()
        self.assertEqual(g.as_dict()["W"], [1, 1 + 1, 4, 8]); self.assertTrue(g.walks)
        self.assertFalse(K.KindConfig.load_global(walks=False).walks)
        with self.assertRaises(ValueError):
            K.KindConfig.load_global(KMAX=512)
        small = cfg(SIZE_MAX=4)
        rows, n, capped = K.dry_run(small, len_in_first_byte(random.Random(1), 4))
        self.assertTrue(all(a == b for a, b in rows.values())); self.assertFalse(capped)
        self.assertLessEqual(sum(K.count_formula(g).values()), g.EVAL_CAP)    # the global cap holds the full space

    def test_changed_items_split_kinds_random_bytes_merge(self):
        def grow(x, seeds, r):     # a change maker that repeats the item: seeds' structure, not random bytes
            return x + x
        r = random.Random(7); seeds = len_in_first_byte(r, 12)
        plain = K.KindLearner(None, seeds, r, lambda *a: None, cfg()).fit()
        rich = K.KindLearner(None, seeds, r, lambda *a: None, cfg(), make_changed=grow).fit()
        self.assertGreater(rich.stats["kinds_after_dedupe"], plain.stats["kinds_after_dedupe"])
        self.assertEqual(rich.stats["evaluated"], plain.stats["evaluated"])
        self.assertEqual(K.changed_items(cfg(), seeds, grow), K.changed_items(cfg(), seeds, grow))   # fixed rng label

    def test_shares_refused_past_n_max_and_share_caps(self):
        with self.assertRaises(ValueError):
            K.factory(cfg(), N_max=100, shares={"kinds": 80, "synthesis": 40})
        with self.assertRaises(ValueError):
            K.factory(cfg(), N_max=None, shares={"kinds": 80})
        r = random.Random(7); seeds = len_in_first_byte(r, 4)
        ln = K.factory(cfg(), N_max=100, shares={"kinds": 60, "synthesis": 40})(None, seeds, r, lambda *a: None).fit()
        self.assertEqual(ln.stats["evaluated"], 60); self.assertTrue(ln.stats["capped"]); self.assertEqual(len(ln.emitted()), 60)

    def test_cap_labels_capped(self):
        r = random.Random(7); seeds = len_in_first_byte(r, 4)
        ln = K.KindLearner(None, seeds, r, lambda *a: None, cfg(EVAL_CAP=100)).fit()
        self.assertTrue(ln.stats["capped"]); self.assertEqual(ln.stats["evaluated"], 100)

    def test_walk_ablation_removes_walks_only(self):
        seeds = len_in_first_byte(random.Random(1), 4)
        on = {K.text(s)[:3] for s in K.statements(cfg(walks=True), 4, seeds) if s}
        off = {K.text(s)[:3] for s in K.statements(cfg(walks=False), 4, seeds) if s}
        self.assertIn("wal", on); self.assertNotIn("wal", off); self.assertNotIn("all", off)

    def test_dedupe_strings_fixed(self):
        seeds = [b"ab", b"abcd"]
        self.assertEqual(K.dedupe_strings(cfg(), seeds), K.dedupe_strings(cfg(), seeds))
        self.assertEqual(len(K.dedupe_strings(cfg(), seeds)), 256)

    def test_engine_plugin_off_by_default_and_on_behind_flag(self):
        class Raw:
            def answer(self, xs): return [len(x) > 0 and x[0] == len(x) for x in xs]
            def close(self): pass
        r = random.Random(3); seeds = len_in_first_byte(r, 10)
        spec = LearnerSpec("kinds", K.factory(cfg(), N_max=10 ** 6, shares={"kinds": 10 ** 6}))
        off = UnifiedEngine([spec], Config({}), Checker(Raw(), budget=50)).run(seeds, random.Random(3))
        self.assertEqual((off.learners, off.closed), ([], []))
        chk = Checker(Raw(), budget=50)
        on = UnifiedEngine([spec], Config({"kinds": True}), chk).run(seeds, random.Random(3))
        self.assertIn("eq(len,u(0,1,big))", [c.text for c in on.admitted])
        full = len(on.emitted)
        cap = UnifiedEngine([spec], Config({"kinds": True}, N_max=full // (1 + 1), over_cap="cap"), Checker(Raw(), budget=50)).run(
            seeds, random.Random(3))
        order = on.learners[0].emitted_order()
        self.assertTrue(cap.capped); self.assertEqual(cap.overflow, full - full // (1 + 1))
        self.assertTrue(all(c.text in set(order[:full // (1 + 1)]) for c in cap.closed))
        self.assertIn("eq(len,u(0,1,big))", [c.text for c in cap.closed])    # small programs come first in ledger order
        self.assertEqual(chk.ledger.n if hasattr(chk.ledger, "n") else len(chk.ledger.rows), 0)  # the search asks no questions


class AcceptedFilter(unittest.TestCase):
    """PI option B: survivors must also hold on every item already accepted in propose/repair questions (never confirm), no question asked."""
    class Raw:
        def answer(self, xs): return [len(x) > 0 and x[0] == len(x) for x in xs]
        def close(self): pass

    def seeds(self):
        r = random.Random(5)
        return [bytes([len(b) + 2, 0]) + b for b in (bytes(r.randrange(256) for _ in range(r.randrange(1, 7))) for _ in range(6))]

    def fit(self, role):
        chk = Checker(self.Raw(), budget=50)
        if role:
            with chk.as_role(role):
                chk.many([b"\x03\x05\x07", b"\x09"])   # accepted (byte 1 not 0), refused
        used = chk.used
        ln = K.factory(cfg(), N_max=10 ** 6, shares={"kinds": 10 ** 6})(chk, self.seeds(), random.Random(1), lambda *a: None).fit()
        self.assertEqual(chk.used, used)   # the filter asks nothing
        return ln

    def test_coincidence_dropped_by_accepted_propose_item(self):
        texts = lambda ln: {c.text for c in ln.candidates()}
        none, prop, rep, conf = self.fit(None), self.fit("propose"), self.fit("repair"), self.fit("confirm")
        coincidence = "in(1,{0})"   # byte 1 is 0 on every seed: a seed coincidence
        self.assertIn(coincidence, texts(none)); self.assertIn(coincidence, texts(conf))
        self.assertNotIn(coincidence, texts(prop)); self.assertNotIn(coincidence, texts(rep))
        self.assertEqual((none.stats["accepted_items"], conf.stats["accepted_items"], prop.stats["accepted_items"]), (0, 0, 1))
        self.assertGreater(prop.stats["dropped_by_accepted"], 0)
        self.assertEqual(prop.stats["evaluated"], none.stats["evaluated"])   # survivors change, the count does not
        self.assertEqual(prop.stats["survivors_seeds"], none.stats["survivors_seeds"])

    def test_no_checker_means_empty_filter(self):
        ln = K.factory(cfg(), N_max=10 ** 6, shares={"kinds": 10 ** 6})(None, self.seeds(), random.Random(1), lambda *a: None).fit()
        self.assertEqual((ln.stats["accepted_items"], ln.stats["dropped_by_accepted"]), (0, 0))


if __name__ == "__main__":
    res = unittest.main(exit=False, verbosity=1).result
    print("OK" if res.wasSuccessful() else "FAIL")
