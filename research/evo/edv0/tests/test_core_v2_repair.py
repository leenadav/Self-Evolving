"""Self-tests of core v2 item 3 (core/repair.py, Config.repair, default OFF): edits and ddmin, traced reads and locate, the W1 repair
(refit and replace, non-vacuous), the W2 focused search (counted = visited), R4 charging, shares, and flags-off defaults.
python3 -B tests/test_core_v2_repair.py   (no oracle, no numpy)"""
import ast
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core import kinds as K
from core import repair as R
from core.engine import Config, LearnerSpec, UnifiedEngine
from core.learners import Learner
from core.questions import Checker, default_key

KC = dict(KMAX=3, W=(1,), VMAX=8, SIZE_MAX=4, EVAL_CAP=10 ** 7)
SH = {"kinds": 10 ** 6, "repair": 10 ** 6}


def item(r, v1, v2=None):
    body = bytes([v1, v2 if v2 is not None else r.randrange(1, 256)]) + bytes(r.randrange(1, 256) for _ in range(r.randrange(0, 4)))
    return bytes([len(body) + 1]) + body


class Raw:  # accepted iff byte 0 is the length, byte 1 is in {1, 2, 3} and byte 2 is not 0
    def answer(self, xs): return [len(x) > 2 and x[0] == len(x) and x[1] in (1, 2, 3) and x[2] != 0 for x in xs]
    def close(self): pass


class Asker(Learner):  # a stand-in for another learner whose PROPOSE questions produce the wrong answers
    name = "asker"
    def __init__(self, checker, items): self.checker, self.items = checker, items
    def reset(self): pass
    def guess(self): self.checker.many(self.items)
    def candidates(self): return []
    def emitted(self): return set()


def engine(asked, repair=True, shares=SH, rq=None, kinds_on=True, two_sided=False, asker_first=False):
    """The asker is listed AFTER kinds by default, so its answers reach the repair stage but not kinds' accepted-item filter (PI option B);
    asker_first=True shows the other order, where the filter drops a too-narrow kind before repair can see it."""
    r = random.Random(5); seeds = [item(r, 1 + i % 2) for i in range(12)]
    kc = K.KindConfig(**KC); chk = Checker(Raw(), budget=5000)
    specs = [LearnerSpec("kinds", K.factory(kc, N_max=sum(shares.values()), shares={"kinds": shares["kinds"]})),
             LearnerSpec("asker", lambda c, s, rr, say: Asker(c, asked))]
    if asker_first:
        specs = specs[::-1]
    st = R.RepairStage(rq or R.RepairConfig.load_global(), kc, sum(shares.values()), shares) if repair else None
    e = UnifiedEngine(specs, Config({"asker": True, "kinds": kinds_on}, repair=repair, two_sided=two_sided), chk, repair_stage=st)
    return e.run(seeds, random.Random(3)), chk, st, seeds


class Repair(unittest.TestCase):
    def test_repair_module_literals_inside_the_allowlist(self):
        with open(os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), "core", "repair.py")) as f:
            tree = ast.parse(f.read())
        lits = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, (int, float))
                and not isinstance(n.value, bool)}
        self.assertLessEqual(lits, {0, 1, 8, 256}, lits)

    def test_edits_apply_roundtrip(self):
        r = random.Random(1)
        for _ in range(200):
            s = bytes(r.randrange(4) for _ in range(r.randrange(0, 9))); x = bytes(r.randrange(4) for _ in range(r.randrange(0, 9)))
            D = R.edits(s, x)
            self.assertEqual(R.apply(s, D), x); self.assertEqual(R.apply(s, []), s)

    def test_ddmin_minimal_and_capped(self):
        got, capped = R.ddmin(16, lambda idx: 3 in idx and 11 in idx)
        self.assertEqual(sorted(got), [3, 11]); self.assertFalse(capped)
        calls = []

        def stop(idx):
            calls.append(1)
            if len(calls) > 4:
                raise R._Stop()
            return 3 in idx
        got, capped = R.ddmin(16, stop)
        self.assertTrue(capped and 3 in got)

    def test_reads_and_locate(self):
        prog = ("eq", ("len",), ("u", ("k", 0), 1, "big"))
        x = bytes([3, 7, 7])
        self.assertEqual(R.locate(prog, x, {0}), (1 + 1,))
        self.assertEqual(R.locate(prog, x, {R.LEN}), (1,))
        self.assertEqual(R.locate(prog, x, {9}), ())
        walk = ("walk", ("k", 0), ("u", ("pos",), 1, "big"))
        acc = R.reads(walk, bytes([1 + 1, 9, 1]))
        self.assertEqual(acc[(1 + 1,)], {0, 1 + 1})

    def test_w1_refits_a_too_narrow_set_and_charges_repair_questions(self):
        s0 = item(random.Random(5), 1)                     # the engine's first seed (same rng): 5 bytes
        acc = bytes([s0[0], 3, 200]) + bytes((b % 250) + 1 for b in s0[3:][::-1])  # unseen value plus edits that do not matter
        ref = bytes([s0[0], 9]) + s0[1 + 1:]                    # refused: a value outside
        e, chk, st, seeds = engine([acc, ref])
        repaired = [c for c in e.closed if c.proposers == ["repair"]]
        self.assertIn("in(1,{1,2,3})", [c.text for c in repaired])
        s = st.stats()
        self.assertGreaterEqual(s["W1"], 1); self.assertLessEqual(max(rec["charged"] for rec in s["records"]), 64)
        self.assertTrue(set(st.emitted_order()) <= e.emitted)       # every visited repair program counts toward N_max
        for c in repaired:
            self.assertTrue(all(K.holds(c.rule.prog, z) for z in seeds)); self.assertTrue(K.holds(c.rule.prog, acc))

    def test_option_b_asker_first_drops_the_too_narrow_kind_before_repair(self):
        s0 = item(random.Random(5), 1)
        acc = bytes([s0[0], 3, 200]) + bytes((b % 250) + 1 for b in s0[3:][::-1])
        ref = bytes([s0[0], 9]) + s0[1 + 1:]
        e, chk, st, seeds = engine([acc, ref], asker_first=True)
        kl = [ln for ln in e.learners if ln.name == "kinds"][0]
        self.assertGreater(kl.stats["accepted_items"], 0); self.assertGreater(kl.stats["dropped_by_accepted"], 0)
        self.assertTrue(all(K.holds(c.rule.prog, acc) for c in e.closed if "kinds" in c.proposers))   # no kind fails an accepted item
        self.assertFalse([c for c in e.closed if c.proposers == ["repair"] and c.text == "in(1,{1,2,3})"])

    def test_shrink_charges_every_new_question_as_repair(self):
        s0 = bytes([5, 1, 160, 190, 92])
        x = bytes([5, 3, 200, 7, 9])                        # 4 single-byte edits; only the one at position 1 matters
        st = R.RepairStage(R.RepairConfig.load_global(), K.KindConfig(**KC), 10, {"repair": 10})
        chk = Checker(Raw(), budget=100)
        chk.many([x])                                       # asked before (propose): cached, not charged again
        prog = ("in", ("k", 1), frozenset([1, 1 + 1]))
        xm, P, rec = st.shrink(chk, [s0], x, lambda z, a: bool(a) and not K.holds(prog, z))
        self.assertEqual(xm, bytes([5, 3, 160, 190, 92])); self.assertEqual(P, {1})
        self.assertEqual(rec["edits"], 4); self.assertEqual(rec["kept"], 1)
        self.assertGreater(rec["charged"], 0); self.assertLessEqual(rec["charged"], 64)
        self.assertEqual(chk.ledger.by_role()["repair"]["questions"], rec["charged"])   # R4: each charged call ledgered as repair
        self.assertEqual(R.locate(prog, xm, P), ())         # the S3 node itself (the root here)

    def test_w1_without_refused_items_is_vacuous_not_survived(self):
        r = random.Random(9)
        e, chk, st, _ = engine([item(r, 3)])
        recs = [x for x in st.stats()["records"] if x["kind"] == "W1"]
        self.assertTrue(recs and all(x["repairs"] == 0 for x in recs) and sum(x["vacuous"] for x in recs) > 0)
        self.assertFalse([c for c in e.closed if c.proposers == ["repair"]])

    def test_w2_focused_search_counts_every_visited_program(self):
        r = random.Random(9)
        miss = item(r, 1, 0)                                  # refused (byte 2 is 0); with only the asker on, no rule fires on it
        e, chk, st, seeds = engine([miss], kinds_on=False, two_sided=True)
        w2 = [x for x in st.stats()["records"] if x["kind"] == "W2"]
        self.assertTrue(w2 and w2[0]["repairs"] > 0)
        self.assertEqual(st.stats()["visited"], len(st.emitted_order()))
        self.assertGreater(st.stats()["visited"], w2[0]["repairs"])
        for c in e.closed:
            if c.proposers == ["repair"]:
                self.assertTrue(c.rule.viol(miss))

    def test_w2_off_unless_two_sided_and_pins_flagged(self):
        r = random.Random(9)
        miss = item(r, 1, 0)
        e, chk, st, _ = engine([miss], kinds_on=False)                  # RT54 J1b: two-sided off, no W2 repair
        self.assertEqual(st.stats()["W2"], 0); self.assertEqual(st.stats()["w2_skipped_two_sided_off"], 1)
        e, chk, st, _ = engine([miss], kinds_on=False, two_sided=True)
        rep = [c for c in e.closed if c.proposers == ["repair"]]
        self.assertEqual(st.stats()["pins"], sum(c.pin for c in rep))  # J1a: every repair carries its pin flag, counted
        self.assertTrue(any(c.pin for c in rep) and any(not c.pin for c in rep))
        self.assertTrue(all(c.pin == c.text.startswith(("in(", "all(")) for c in rep if not c.text.startswith("all(")))

    def test_never_reads_confirm_or_fenced_entries(self):
        r = random.Random(9)
        miss = item(r, 1, 0)
        kc = K.KindConfig(**KC); chk = Checker(Raw(), budget=5000, fence={default_key(miss)})
        with chk.as_role("confirm"):
            chk.many([item(r, 1, 0)])                                    # RT54 K1: a confirm-role refused item is never a miss
        chk.many([miss])                                                 # fenced: refused by design, never a counterexample
        st = R.RepairStage(R.RepairConfig.load_global(), kc, 10 ** 6, {"repair": 10 ** 6})
        e = UnifiedEngine([], Config({}, repair=True, two_sided=True), chk, repair_stage=st)
        e.closed = []
        self.assertEqual(st.run(e, [item(r, 1)]), []); self.assertEqual(st.stats()["W2"], 0)

    def test_shrink_marks_fence_touched(self):
        s0 = bytes([5, 1, 160, 190, 92]); x = bytes([5, 3, 200, 7, 9])
        fenced = bytes([5, 3, 200, 190, 92])
        chk = Checker(Raw(), budget=100, fence={default_key(fenced)})
        st = R.RepairStage(R.RepairConfig.load_global(), K.KindConfig(**KC), 10, {"repair": 10})
        chk.many([x])
        _, _, rec = st.shrink(chk, [s0], x, lambda z, a: bool(a))
        self.assertTrue(rec["fence_touched"]); self.assertGreaterEqual(rec["fenced"], 1); self.assertEqual(rec["parent"], "nearest_seed")

    def test_k1_order_repair_runs_before_any_confirm_question(self):
        seen = {}
        orig = R.RepairStage.run

        def spy(self, engine, seeds):
            seen["roles"] = set(engine.checker.first_role.values())
            return orig(self, engine, seeds)
        R.RepairStage.run = spy
        try:
            r = random.Random(9)
            kc = K.KindConfig(**KC); chk = Checker(Raw(), budget=5000)
            specs = [LearnerSpec("asker", lambda c, s, rr, say: Asker(c, [item(r, 3), item(r, 9)])),
                     LearnerSpec("kinds", K.factory(kc, N_max=2 * 10 ** 6, shares={"kinds": 10 ** 6}))]
            st = R.RepairStage(R.RepairConfig.load_global(), kc, 2 * 10 ** 6, SH)
            mk = lambda x, s, rr: x + bytes([rr.randrange(256)])
            UnifiedEngine(specs, Config({"asker": True, "kinds": True}, repair=True, K=8, confirm_label="test/repair/confirm"), chk, make_changed=mk, repair_stage=st).run(
                [item(random.Random(5), 1 + i % 2) for i in range(12)], random.Random(3))
        finally:
            R.RepairStage.run = orig
        self.assertNotIn("confirm", seen["roles"])                  # fails if the stage ever moves after confirmation
        self.assertIn("confirm", set(chk.first_role.values()))

    def test_w2_drops_programs_firing_on_known_accepted_and_prints_variant(self):
        r = random.Random(9)
        miss, ok = item(r, 1, 0), item(r, 3)
        e, chk, st, _ = engine([miss, ok], kinds_on=False, two_sided=True)
        self.assertEqual(st.stats()["variant"], "W1+W2")
        for c in e.closed:
            if c.proposers == ["repair"]:
                self.assertTrue(K.holds(c.rule.prog, ok))
        e, chk, st, _ = engine([miss], kinds_on=False)
        self.assertEqual(st.stats()["variant"], "W1 only")

    def test_share_cap_and_refusals(self):
        r = random.Random(9)
        e, chk, st, _ = engine([item(r, 1, 0)], shares={"kinds": 10 ** 6, "repair": 50}, kinds_on=False, two_sided=True)
        self.assertTrue(st.stats()["capped"]); self.assertEqual(st.stats()["visited"], 50)
        with self.assertRaises(ValueError):
            R.RepairStage(R.RepairConfig.load_global(), K.KindConfig(**KC), 10, {"kinds": 8, "repair": 8})
        with self.assertRaises(ValueError):
            R.RepairStage(R.RepairConfig.load_global(), K.KindConfig(**KC), 10, {"kinds": 8})

    def test_question_budget_caps_shrink(self):
        r = random.Random(9)
        e, chk, st, _ = engine([item(r, 3), item(r, 9)], rq=R.RepairConfig(REPAIR_Q=1, SHRINK_MAX=64))
        self.assertLessEqual(st.stats()["charged"], 1)

    def test_probe_and_prune_drops_rules_with_accepted_probes(self):
        r = random.Random(5); seeds = [item(r, 1 + i % 2) for i in range(12)]
        kc = K.KindConfig(**KC); chk = Checker(Raw(), budget=5000)
        mk = lambda x, s, rr: bytes([x[0], rr.choice([1, 1 + 1, 3, 9])]) + x[1 + 1:]   # changes byte 1 only
        spec = LearnerSpec("kinds", K.factory(kc, N_max=10 ** 6, shares={"kinds": 10 ** 6}))
        ps = R.ProbeStage(R.RepairConfig.load_global(), mk)
        e = UnifiedEngine([spec], Config({"kinds": True}, probe=True), chk, make_changed=mk, probe_stage=ps).run(seeds, random.Random(3))
        recs = {x["rule"]: x for x in ps.stats()["records"]}
        self.assertTrue(recs["in(1,{1,2})"]["pruned"])                       # its probes with value 3 are accepted
        self.assertNotIn("in(1,{1,2})", [c.text for c in e.closed])
        noprobe = [t for t, x in recs.items() if x["probes"] == 0]
        self.assertEqual(ps.stats()["unprobed"], len(noprobe)); self.assertEqual(ps.stats()["fence_touched"], 0)
        self.assertEqual(ps.stats()["skipped_repair_q"], 0)
        ps2 = R.ProbeStage(R.RepairConfig(REPAIR_Q=0, SHRINK_MAX=64, PROBE_N=8, PROBE_TRIES=64, PROBE_TOL=0.0), mk)
        UnifiedEngine([spec], Config({"kinds": True}, probe=True), Checker(Raw(), budget=5000), make_changed=mk, probe_stage=ps2).run(
            seeds, random.Random(3))
        st2 = ps2.stats()
        self.assertGreater(st2["skipped_repair_q"], 0); self.assertEqual(st2["pruned"], 0)
        self.assertEqual(st2["unprobed"] + st2["skipped_repair_q"], sum(x["probes"] == 0 for x in st2["records"]))
        self.assertTrue(noprobe and all(t in [c.text for c in e.closed] for t in noprobe))  # no fired probe: kept
        self.assertEqual(chk.ledger.by_phase()["probe"]["questions"], ps.stats()["charged"])
        self.assertNotIn("confirm", chk.ledger.by_role())
        self.assertEqual(Config({"a": True}, probe=False).as_dict(), Config({"a": True}).as_dict())
        with self.assertRaises(ValueError):
            UnifiedEngine([], Config({}, probe=True), chk)

    def test_n_max_rechecked_after_repair(self):
        from core.engine import NMaxExceeded
        r = random.Random(9); miss = item(r, 1, 0)
        e, chk, st, _ = engine([miss], kinds_on=False, two_sided=True)
        n = len(e.emitted)
        self.assertGreater(n, 0)
        rs, kc = random.Random(5), K.KindConfig(**KC)
        seeds = [item(rs, 1 + i % 2) for i in range(12)]

        def build(over_cap):
            chk2 = Checker(Raw(), budget=5000)
            st2 = R.RepairStage(R.RepairConfig.load_global(), kc, n - 1, {"repair": n - 1})
            specs = [LearnerSpec("asker", lambda c, s, rr, say: Asker(c, [miss]))]
            return UnifiedEngine(specs, Config({"asker": True}, repair=True, two_sided=True, N_max=n // (1 + 1), over_cap=over_cap),
                                 chk2, repair_stage=st2)
        with self.assertRaises(NMaxExceeded):                          # RT55 C2: repair cannot push past N_max unnoticed
            build("raise").run(seeds, random.Random(3))
        e2 = build("cap").run(seeds, random.Random(3))
        self.assertTrue(e2.capped)
        kept = set(e2.repair_stage.emitted_order()[:n // (1 + 1)])
        self.assertTrue(all(c.text in kept for c in e2.closed))

    def test_flag_off_default_and_needs_stage(self):
        self.assertEqual(Config({"a": True}, repair=False).as_dict(), Config({"a": True}).as_dict())
        with self.assertRaises(ValueError):
            UnifiedEngine([], Config({}, repair=True), Checker(Raw()))
        e, chk, st, _ = engine([item(random.Random(9), 3)], repair=False)
        self.assertFalse([c for c in e.closed if c.proposers == ["repair"]])
        self.assertNotIn("repair", chk.ledger.by_role())


if __name__ == "__main__":
    res = unittest.main(exit=False, verbosity=1).result
    print("OK" if res.wasSuccessful() else "FAIL")
