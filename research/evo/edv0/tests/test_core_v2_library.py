"""Self-tests of core v2 item 5 (core/library.py; the kinds learner's library argument, default None = off): build from one run, pins
out by default, extension marking, JSON round trip and sha, planned instance count, the empty-library byte identity, counting each text
once, and the library acting only under a cap.
python3 -B tests/test_core_v2_library.py   (no oracle, no numpy)"""
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import kinds as K
from core import library as LIB
from core.learners import Candidate

KC = dict(KMAX=3, W=(1,), VMAX=8, SIZE_MAX=4, EVAL_CAP=10 ** 7)


def seeds_len_first(r, n):
    out = []
    for _ in range(n):
        body = bytes(r.randrange(256) for _ in range(r.randrange(0, 9)))
        out.append(bytes([len(body) + 1]) + body)
    return out


def learner(seeds, library=None, **kw):
    d = dict(KC); d.update(kw)
    return K.KindLearner(None, seeds, random.Random(1), lambda *a: None, K.KindConfig(**d), library=library).fit()


class _L:
    name = "kinds"


def cands(progs):
    return [Candidate(K.text(p), K.Rule(p), _L()) for p in progs]


EQ = ("eq", ("len",), ("u", ("k", 0), 1, "big"))
PIN = ("in", ("k", 1), frozenset([1, 1 + 1]))


class Library(unittest.TestCase):
    def test_build_pins_out_extension_roundtrip_sha(self):
        big = ("eq", ("len",), ("+", ("u", ("k", 0), 1, "big"), ("k", 0)))       # size 6 > SIZE_MAX 4 + 1: left out
        ext = ("eq", ("len",), ("u", ("u", ("k", 0), 1, "big"), 1, "big"))      # size 5 = SIZE_MAX + 1: extension
        lib = LIB.build(cands([EQ, PIN, ext, big, EQ]), "run-sha-A", "fmtA", K.KindConfig(**KC))
        names = [e["kind"] for e in lib["kinds"]]
        self.assertEqual(names, [K.kind_of(EQ), K.kind_of(ext)])
        self.assertEqual([e["extension"] for e in lib["kinds"]], [False, True])
        self.assertEqual(lib["run_sha"], "run-sha-A")
        self.assertIn("in(k,V)", [e["kind"] for e in LIB.build(cands([PIN]), "r", "f", K.KindConfig(**KC), pins=True)["kinds"]])
        back = LIB.loads(LIB.dumps(lib))
        self.assertEqual(back, lib); self.assertEqual(LIB.sha(back), LIB.sha(lib))
        self.assertEqual(LIB.planned(lib, K.KindConfig(**KC)), 4 + 4)

    def test_instances_fill_holes_and_refit_sets(self):
        cfg = K.KindConfig(**KC)
        got = [K.text(p) for p in LIB.instances(LIB.open_holes(EQ), cfg, [b"\x02a"])]
        self.assertEqual(got, ["eq(len,u(%d,1,big))" % i for i in range(4)])
        pin = list(LIB.instances(LIB.open_holes(PIN), cfg, [b"\x00\x07", b"\x00\x09"]))
        self.assertEqual(K.text(pin[1]), "in(1,{7,9})")

    def test_empty_library_is_byte_identical_to_no_library(self):
        seeds = seeds_len_first(random.Random(7), 10)
        a, b = learner(seeds), learner(seeds, library=dict(run_sha="x", source="y", pins_in=False, kinds=[]))
        self.assertEqual([c.text for c in a.candidates()], [c.text for c in b.candidates()])
        self.assertEqual(a.emitted_order(), b.emitted_order()); self.assertEqual(a.stats, b.stats)

    def test_library_acts_only_under_a_cap_and_counts_each_text_once(self):
        seeds = seeds_len_first(random.Random(7), 10)
        lib = LIB.build(cands([EQ]), "run-sha-A", "fmtA", K.KindConfig(**KC))
        full_off, full_on = learner(seeds), learner(seeds, library=lib)
        self.assertEqual({c.text for c in full_off.candidates()}, {c.text for c in full_on.candidates()})   # no cap: no effect
        self.assertEqual(full_off.stats["evaluated"], full_on.stats["evaluated"])                           # each text once
        self.assertEqual(len(full_on.emitted()), full_on.stats["evaluated"])
        self.assertFalse(full_off.stats["capped"])
        self.assertEqual(full_on.stats["library"]["outcome"], "could not differ from library-off (order only)")
        cap = 60                                                    # the ordinary order reaches EQ only at program 100
        off, on = learner(seeds, EVAL_CAP=cap), learner(seeds, library=lib, EVAL_CAP=cap)
        self.assertTrue(off.stats["capped"] and on.stats["capped"])
        self.assertNotIn(K.text(EQ), [c.text for c in off.candidates()])
        on_c = {c.text: c for c in on.candidates()}
        self.assertIn(K.text(EQ), on_c); self.assertTrue(on_c[K.text(EQ)].from_library)
        st = on.stats["library"]
        self.assertEqual(st["evaluated"], 4); self.assertEqual(st["kinds_not_reached"], 0); self.assertEqual(st["sha"], LIB.sha(lib))
        self.assertEqual(on.stats["evaluated"], cap); self.assertEqual(len(on.emitted()), cap)
        self.assertTrue(st["off_capped"]); self.assertNotIn("outcome", st)

    def test_capped_before_start_and_report_lines(self):
        seeds = seeds_len_first(random.Random(7), 10)
        lib = LIB.build(cands([EQ]), "run-sha-A", "fmtA", K.KindConfig(**KC))
        on = learner(seeds, library=lib, EVAL_CAP=3)
        self.assertTrue(on.stats["library"]["capped_before_start"]); self.assertEqual(on.stats["library"]["share"], 3)
        on, off = learner(seeds, library=lib, EVAL_CAP=60), learner(seeds, EVAL_CAP=60)
        rep = LIB.report(on.stats, off.stats, on.candidates(), off.candidates())
        self.assertEqual(rep["on"], dict(capped=True, evaluated=60)); self.assertEqual(rep["off"], dict(capped=True, evaluated=60))
        self.assertGreaterEqual(rep["admitted_from_library"], 1); self.assertEqual(rep["admitted_from_extension"], 0)
        self.assertEqual(rep["admitted_order_only"], rep["admitted_on"])
        self.assertLessEqual(rep["from_library_also_reached_off"], rep["admitted_from_library"])

    def test_extension_reach_reported_apart(self):
        seeds = seeds_len_first(random.Random(7), 10)
        ext = ("le", ("u", ("u", ("k", 0), 1, "big"), 1, "big"), ("k", 3))      # size 5 = SIZE_MAX + 1
        lib = LIB.build(cands([ext]), "run-sha-A", "fmtA", K.KindConfig(**KC))
        on = learner(seeds, library=lib)
        st = on.stats["library"]
        self.assertGreater(st["extension_evaluated"], 0); self.assertNotIn("outcome", st)
        self.assertEqual(len(on.emitted()), on.stats["evaluated"])              # extension instances count toward N_max
        self.assertTrue(all(c.from_library for c in on.candidates() if c.from_extension))

    def test_merge_leave_one_out(self):
        cfg = K.KindConfig(**KC)
        a = LIB.build(cands([EQ]), "ra", "fa", cfg)
        b = LIB.build(cands([EQ, ("le", ("len",), ("k", 3))]), "rb", "fb", cfg)
        m = LIB.merge([a, b], "fT")
        with self.assertRaises(ValueError):
            LIB.merge([a, b], "fb")
        self.assertEqual(m["target"], "fT"); self.assertNotEqual(LIB.sha(m), LIB.sha(LIB.merge([a, b], "fU")))
        self.assertEqual(len(m["kinds"]), 1 + 1); self.assertEqual(m["run_sha"], ["ra", "rb"]); self.assertEqual(m["kinds"][0]["source"], "fa")


if __name__ == "__main__":
    res = unittest.main(exit=False, verbosity=1).result
    print("OK" if res.wasSuccessful() else "FAIL")
