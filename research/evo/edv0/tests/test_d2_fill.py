"""Self-tests of D2's fill stage (core/fill.py, flag 'fill', default OFF): flags-off sha, a seed-coincidence kind dropped by accepted
even-index fills while composition's rules stay, the fill rng is its own stream, fills are never confirmation items, the odd half is held
out, and the cap abort. python3 -B tests/test_d2_fill.py"""
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
from core import fill as FL
from core import kinds as K
from core import kinds_target as T
from core.engine import Config, LearnerSpec, UnifiedEngine
from core.learners import Candidate, Learner
from core.questions import Checker

KC = dict(KMAX=3, W=(1,), VMAX=8, SIZE_MAX=3, EVAL_CAP=10 ** 7)


def fitem(r):
    body = bytes([2, r.randrange(1, 256)]) + bytes(r.randrange(1, 256) for _ in range(r.randrange(1, 4)))
    return bytes([len(body) + 1]) + body


class Raw:  # accepted iff byte 0 is the length, byte 1 is in {1, 2, 3} and byte 2 is not 0
    def answer(self, xs): return [len(x) > 2 and x[0] == len(x) and x[1] in (1, 2, 3) and x[2] != 0 for x in xs]
    def close(self): pass


class LenRule(object):  # a stand-in composition rule: fires unless byte 0 is the length
    def viol(self, x, view=None): return not (len(x) > 0 and x[0] == len(x))


class Fixed(object):  # fires unless byte i is v
    def __init__(self, i, v): self.i, self.v = i, v
    def viol(self, x, view=None): return len(x) <= self.i or x[self.i] != self.v


class Comp(Learner):
    name = "composition"
    def reset(self): pass
    def guess(self): pass
    def candidates(self): return [Candidate("byte 0 is the length", LenRule(), self)]
    def emitted(self): return {"byte 0 is the length"}


def run(FQ=400, CAP=10 ** 9, K_=0, kinds=True, pre=()):
    r = random.Random(5); seeds = [fitem(r) for _ in range(6)]
    chk = Checker(Raw(), budget=20000)
    if pre:
        chk.many(list(pre))   # items already in the cache before the stage runs
    specs = [LearnerSpec("composition", lambda c, s, rr, say: Comp()),
             LearnerSpec("kinds", T.factory(K.KindConfig(**KC), N_max=10 ** 6, shares={"kinds": 10 ** 6}, work_cap=CAP))]
    st = FL.FillStage(dict(FILL_Q=FQ, FILL_TRIES=8, WORK_CAP=CAP))
    cfg = Config({"composition": True, "kinds": kinds}, fill=True, K=K_, confirm_label="d2 test")
    e = UnifiedEngine(specs, cfg, chk, make_changed=lambda x, ss, rr: x[:-1] + bytes([rr.randrange(256)]), fill_stage=st)
    return e.run(seeds, random.Random(3)), st, chk, seeds


class Fill(unittest.TestCase):
    def test_flag_off_keeps_the_v1_config_sha(self):
        self.assertEqual(Config({"kinds": True}).sha(), Config({"kinds": True}, fill=False).sha())
        self.assertNotEqual(Config({"kinds": True}).sha(), Config({"kinds": True}, fill=True).sha())
        with self.assertRaises(ValueError):
            UnifiedEngine([], Config({}, fill=True), Checker(Raw(), budget=5))

    def test_coincidence_kind_dropped_and_composition_kept(self):
        e, st, chk, seeds = run()
        s = st.stats()
        self.assertGreater(s["accepted_even"], 0)
        texts = {c.text for c in e.closed}
        self.assertIn("byte 0 is the length", texts)
        self.assertFalse(any(t.startswith("in(") and "{2}" in t for t in texts), sorted(texts)[:10])
        self.assertTrue(any(t.startswith("in(") and "{2}" in t for t in st.dropped))
        self.assertEqual(s["dropped_fire_on_seed"], 0)
        self.assertEqual(s["free_positions"][0], len(seeds[0]) - 1)   # only the length byte is constrained
        self.assertLessEqual(s["charged"], 400)

    def test_fill_rng_is_its_own_stream(self):
        a, b = FL.fill_rng("lab"), random.Random("lab")
        self.assertNotEqual([a.random() for _ in range(5)], [b.random() for _ in range(5)])
        self.assertEqual([FL.fill_rng("lab").random() for _ in range(3)], [FL.fill_rng("lab").random() for _ in range(3)])

    def test_fills_are_never_confirmation_items(self):
        e, st, chk, _ = run(K_=30)
        self.assertTrue(st.items)
        self.assertTrue(all(chk.first_role[z] in ("propose", "fenced") for z in st.items))
        self.assertIn("confirm", set(chk.first_role.values()))

    def test_odd_half_is_held_out(self):
        e, st, chk, _ = run(FQ=3000)
        self.assertGreater(len(st.odd), 0)
        self.assertTrue(all(st.items.index(z) % 2 == 1 for z in st.odd))
        self.assertTrue(all(st.items.index(z) % 2 == 0 for z in st.even))
        n = st.holdout_fires(e.admitted)
        self.assertGreaterEqual(n, 0); self.assertIn("fill_holdout", st.work.by_stage)

    def test_parity_is_fixed_by_generation_order_not_by_cache_hits(self):
        e1, st1, _, _ = run(FQ=3000)
        e2, st2, _, _ = run(FQ=3000, pre=st1.items[1::3])   # a third of the fills answered from the cache in the second run
        self.assertGreater(st2.cached, 0)
        self.assertEqual(st1.items[:len(st1.items)], st2.items[:len(st1.items)])
        self.assertEqual(st1.even, st2.even[:len(st1.even)]); self.assertEqual(st1.odd, st2.odd[:len(st1.odd)])

    def test_one_free_position_gives_no_item_in_both_halves(self):
        class Tight(Comp):   # composition fixes every byte except byte 2: 256 distinct fills at most
            def candidates(self):
                out = [Candidate("byte 0 is the length", LenRule(), self)]
                for i, v in ((1, 2), (3, 9), (4, 9), (5, 9)):
                    out.append(Candidate("byte %d fixed" % i, Fixed(i, v), self))
                return out
        r = random.Random(5); seeds = [bytes([6, 2, r.randrange(1, 256), 9, 9, 9]) for _ in range(3)]
        chk = Checker(Raw(), budget=20000)
        st = FL.FillStage(dict(FILL_Q=2000, FILL_TRIES=8, WORK_CAP=10 ** 9))
        specs = [LearnerSpec("composition", lambda c, s, rr, say: Tight()),
                 LearnerSpec("kinds", T.factory(K.KindConfig(**KC), N_max=10 ** 6, shares={"kinds": 10 ** 6}, work_cap=10 ** 9))]
        e = UnifiedEngine(specs, Config({"composition": True, "kinds": True}, fill=True, confirm_label="d2 tight"), chk, fill_stage=st)
        e.run(seeds, random.Random(3))
        s = st.stats()
        self.assertEqual(s["free_positions"], [1, 1, 1])
        self.assertGreater(s["duplicates_skipped"], 0)
        self.assertEqual(s["even_odd_overlap"], 0)
        self.assertEqual(len(st.items), len(set(st.items)))
        self.assertLessEqual(s["made"], 256)

    def test_cap_aborts_and_keeps_composition(self):
        e, st, chk, _ = run(CAP=50)
        self.assertFalse(any(isinstance(c.rule, T.CountingRule) for c in e.admitted))
        self.assertIn("byte 0 is the length", {c.text for c in e.admitted})

    def test_deterministic(self):
        a = run()[1].stats(); b = run()[1].stats()
        self.assertEqual(a, b)


if __name__ == "__main__":
    unittest.main()
