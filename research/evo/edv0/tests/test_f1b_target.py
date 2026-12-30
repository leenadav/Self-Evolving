"""Self-tests of F1b's counting evaluator and read trace (core/kinds_target.py): the same boolean as kinds.holds on the whole enumerated
space of small sizes, a deterministic count, first-need-only charging, and the trace property (a byte not read cannot change the result).
python3 -B tests/test_f1b_target.py   (no oracle, no numpy)"""
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
import hashlib

from core import kinds as K
from core import kinds_target as T
from core import target as TG
from core.engine import Config, LearnerSpec, UnifiedEngine
from core.learners import Candidate, Learner
from core.questions import Checker

KINDS_SHA = "ad52f7e5702c2892021aeb3391ee5bb8575356aef9b4de153f3be3d84cdbd62e"   # F1's frozen kinds.py: F1b never changes it
KC = dict(KMAX=3, W=(1,), VMAX=8, SIZE_MAX=3, EVAL_CAP=10 ** 7)

SMALL = dict(KMAX=2, W=(1, 2), VMAX=8, SIZE_MAX=5, EVAL_CAP=10 ** 7)


def items(r, n):
    out = []
    for _ in range(n):
        body = bytes(r.randrange(256) for _ in range(r.randrange(0, 9)))
        out.append(bytes([len(body) + 1]) + body)
    out += [b"", b"\x00", b"\x01\x01\x01\x01", bytes(range(8))]
    return out


def space(seeds):
    cfg = K.KindConfig(**SMALL)
    memo = {}
    for size in range(1, cfg.SIZE_MAX + 1):
        for s in K.statements(cfg, size, seeds, memo=memo):
            if not K.unfit(s):
                yield s


class Target(unittest.TestCase):
    def setUp(self):
        r = random.Random("f1b target test")
        self.xs = items(r, 24)
        self.progs = list(space(self.xs[:3]))

    def test_same_boolean_as_kinds_on_the_whole_small_space(self):
        self.assertGreater(len(self.progs), 1000)
        for s in self.progs:
            for x in self.xs:
                self.assertEqual(T.Eval().holds(s, x), K.holds(s, x), (K.text(s), x))

    def test_count_is_deterministic_and_positive(self):
        for s in self.progs[:500]:
            a, b = T.Eval(), T.Eval()
            a.holds(s, self.xs[0]); b.holds(s, self.xs[0])
            self.assertEqual(a.n, b.n); self.assertGreater(a.n, 0)

    def test_work_charges_the_first_need_only(self):
        w = T.Work()
        s = self.progs[-1]
        w.holds(s, self.xs[1]); first = w.n
        w.holds(s, self.xs[1]); w.holds(s, bytes(self.xs[1]))   # an equal item is the same pair
        self.assertEqual(w.n, first)
        w.holds(s, self.xs[2]); self.assertGreaterEqual(w.n, first)

    def test_work_stage_split_sums_to_total(self):
        w = T.Work()
        for s in self.progs[:50]:
            w.holds(s, self.xs[0])
        w.set_stage("dedupe")
        for s in self.progs[:80]:
            w.holds(s, self.xs[3])
        w.charge(5)
        self.assertEqual(sum(v for k, v in w.by_stage.items() if not k.startswith("units_")), w.n)
        self.assertEqual(w.by_stage["units_dedupe"], 5)

    def test_work_cap(self):
        w = T.Work(cap=10)
        while not w.over():
            w.charge(3)
        self.assertEqual(w.n, 12)

    def test_unread_byte_never_changes_the_result(self):
        r = random.Random("f1b unread")
        for s in self.progs[::7]:
            for x in self.xs:
                if not x:
                    continue
                rd, _ = T.reads(s, x)
                want = T.Eval().holds(s, x)
                for p in range(len(x)):
                    if p in rd:
                        continue
                    y = bytearray(x); y[p] = (y[p] + 1 + r.randrange(255)) % 256
                    self.assertEqual(T.Eval().holds(s, bytes(y)), want, (K.text(s), x, p))


def fitem(r, v1):
    body = bytes([v1, r.randrange(1, 256)]) + bytes(r.randrange(1, 256) for _ in range(r.randrange(0, 4)))
    return bytes([len(body) + 1]) + body


class Raw:  # accepted iff byte 0 is the length, byte 1 is in {1, 2, 3} and byte 2 is not 0
    def __init__(self): self.n = 0
    def answer(self, xs):
        self.n += len(xs); return [len(x) > 2 and x[0] == len(x) and x[1] in (1, 2, 3) and x[2] != 0 for x in xs]
    def close(self): pass


class ByteRule(object):  # a stand-in composition rule: fires when byte i is not v (no trace: scanned in full, 1 unit per evaluation)
    def __init__(self, i, v): self.i, self.v = i, v
    def viol(self, x, view=None): return len(x) <= self.i or x[self.i] != self.v


class Comp(Learner):
    name = "composition"
    def __init__(self, rules): self.rules = rules
    def reset(self): pass
    def guess(self): pass
    def candidates(self): return [Candidate("byte %d == %d" % (r.i, r.v), r, self) for r in self.rules]
    def emitted(self): return {"byte %d == %d" % (r.i, r.v) for r in self.rules}


def run(kinds=True, comp=(), TQ=2000, CAP=10 ** 9, K_=0, seeds=None, fence=(), size=3):
    r = random.Random(5)
    seeds = seeds or [fitem(r, 2) for _ in range(8)]
    raw = Raw(); chk = Checker(raw, budget=5000, fence=fence)
    specs = [LearnerSpec("kinds", T.factory(K.KindConfig(**dict(KC, SIZE_MAX=size)), N_max=10 ** 6, shares={"kinds": 10 ** 6}, work_cap=CAP)),
             LearnerSpec("composition", lambda c, s, rr, say: Comp(list(comp)))]
    st = TG.TargetStage(dict(TARGET_Q=TQ, WORK_CAP=CAP))
    cfg = Config({"kinds": kinds, "composition": bool(comp)}, target=True, K=K_, confirm_label="f1b test" if K_ else None)
    e = UnifiedEngine(specs, cfg, chk, make_changed=lambda x, ss, rr: x[:-1] + bytes([rr.randrange(256)]), target_stage=st)
    return e.run(seeds, random.Random(3)), st, chk, seeds


def full_scan_copy(st, c, seeds):
    """Every position, no trace: the reference the traced scan must equal (uncounted Work)."""
    w = st.work; st.work = T.Work()
    try:
        for seed in seeds:
            if st.fires(c, seed):
                continue
            n = len(seed); o = int(hashlib.sha256(c.text.encode("utf-8")).hexdigest(), 16) % n
            for p in [(o + i) % n for i in range(n)]:
                for d in (1, -1):
                    y = bytearray(seed); y[p] = (y[p] + d) % 256
                    if st.fires(c, bytes(y)):
                        return bytes(y)
            return None
    finally:
        st.work = w


class Stage(unittest.TestCase):
    def test_kinds_py_is_byte_identical(self):
        with open(os.path.join(HERE, "core", "kinds.py"), "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), KINDS_SHA)

    def test_flag_off_keeps_the_v1_config_sha(self):
        self.assertEqual(Config({"kinds": True}).sha(), Config({"kinds": True}, target=False).sha())
        self.assertNotEqual(Config({"kinds": True}).sha(), Config({"kinds": True}, target=True).sha())
        with self.assertRaises(ValueError):
            UnifiedEngine([], Config({}, target=True), Checker(Raw(), budget=5))

    def test_coincidence_kind_is_dropped_by_its_own_accepted_copy(self):
        e, st, chk, seeds = run()
        texts = {c.text for c in e.closed}
        coinc = [r for r in st.records if r["rule"].startswith("in(") and "{2}" in r["rule"]]
        self.assertTrue(coinc, [r["rule"] for r in st.records][:20])
        self.assertTrue(all(r["outcome"].startswith("dropped") for r in coinc), coinc)
        self.assertFalse(any(t.startswith("in(") and "{2}" in t for t in texts))
        self.assertLessEqual(st.charged, st.TARGET_Q)
        self.assertTrue(all(role == "propose" for x, role in chk.first_role.items() if x not in seeds))

    def test_past_target_q_is_untested_and_not_admitted(self):
        e, st, chk, _ = run(TQ=1)
        self.assertEqual(st.charged, 1)
        unt = [r["rule"] for r in st.records if r["outcome"] == "untested"]
        self.assertTrue(unt)
        self.assertFalse(set(unt) & {c.text[:120] for c in e.admitted})

    def test_traced_scan_gives_the_same_copy_as_the_full_scan(self):
        e, st, chk, seeds = run(TQ=0, size=4)
        ln = e.learners[0]
        n = 0
        for s in ln.survivors:   # every seed survivor, not only the kept kinds
            c = Candidate(K.text(s), T.CountingRule(s, st.work), ln)
            self.assertEqual(st.copy(c, seeds), full_scan_copy(st, c, seeds), c.text); n += 1
        self.assertGreater(n, 100)

    def test_confirmation_runs_after_targeting_and_is_charged(self):
        e, st, chk, _ = run(K_=20, size=4)
        self.assertTrue(e.closed)
        self.assertGreater(st.work.by_stage.get("confirm", 0), 0)
        roles = [role for role in chk.first_role.values()]
        self.assertIn("confirm", roles)
        self.assertLessEqual(len(e.admitted), len(e.closed))

    def test_cache_check_work_is_printed_apart_and_positions_tried_recorded(self):
        e, st, chk, _ = run(size=4)
        s = st.stats()
        self.assertIn("target_cache", s["work_by_stage"]); self.assertIn("target", s["work_by_stage"])
        self.assertGreater(s["positions_tried"]["total"], 0)
        self.assertGreaterEqual(s["positions_tried"]["max"], 1)

    def test_work_is_deterministic(self):
        a = run()[1].stats(); b = run()[1].stats()
        self.assertEqual(a["work"], b["work"]); self.assertEqual(a["work_by_stage"], b["work_by_stage"])

    def test_seed_memo_of_survivors_only_counts_like_memoising_every_pair(self):
        e, st, chk, seeds = run(TQ=0)
        ln = e.learners[0]
        w = T.Work(); memo = {}
        for size in range(1, ln.cfg.SIZE_MAX + 1):
            for s in K.statements(ln.cfg, size, seeds, memo=memo):
                if not K.unfit(s):
                    all(w.holds(s, x) for x in seeds)
        self.assertEqual(w.n, ln.work.by_stage["seeds"])

    def test_composition_rules_are_targeted_in_full_and_charged_units(self):
        e, st, chk, _ = run(kinds=False, comp=[ByteRule(1, 2), ByteRule(0, 0)])
        pl = st.stats()["per_learner"]["composition"]
        self.assertEqual(pl["candidates"], 2)
        self.assertNotIn("byte 1 == 2", {c.text for c in e.closed})   # 2 -> 3 is accepted: the narrow rule is dropped
        self.assertGreater(st.work.by_stage.get("units_target", 0), 0)

    def test_work_cap_aborts_kinds_and_keeps_composition_unpruned(self):
        e, st, chk, _ = run(comp=[ByteRule(1, 2)], CAP=50)
        self.assertTrue(e.learners[0].work_capped)
        self.assertFalse(any(TG.is_kind(c) for c in e.admitted))
        self.assertIn("byte 1 == 2", {c.text for c in e.admitted})

    def test_fenced_copy_reads_false_and_is_counted(self):
        from core.questions import default_key
        e0, st0, chk0, seeds = run(TQ=1)
        z = [x for x, role in chk0.first_role.items() if role == "propose" and x not in seeds]
        self.assertEqual(len(z), 1)
        first = next(r for r in st0.records if "accepted" in r)
        e1, st1, chk1, _ = run(TQ=1, fence={default_key(z[0])})
        f = next(r for r in st1.records if "accepted" in r)
        self.assertEqual(first["rule"], f["rule"])
        self.assertTrue(f["fenced"]); self.assertFalse(f["accepted"]); self.assertEqual(f["outcome"], "survived")
        self.assertEqual(st1.stats()["per_learner"]["kinds"]["fenced"], 1)


if __name__ == "__main__":
    unittest.main()
