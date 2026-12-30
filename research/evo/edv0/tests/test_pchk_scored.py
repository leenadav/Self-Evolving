import random
import unittest

from adapter.pchk.config import confirm_label
from unified.scored import engine_run as ER


class Oracle(object):
    """Accepts messages that start with b'GET'. Items are (transport, bytes)."""
    def __init__(self): self.n = 0
    def answer(self, items): self.n += len(items); return [x[1].startswith(b"GET") for x in items]
    def close(self): pass


OWN = [b"GET /a HTTP/1.1\r\n", b"GET /bb HTTP/1.1\r\n", b"GET /ccc HTTP/1.0\r\n"]
OTHER = [bytes([i, 1, 2, 3, 4, 5, 6]) for i in range(30)]


class T(unittest.TestCase):
    def run_k(self, K, budget=1000, build=0):
        return ER.run_build("t1", build, "tcp", OWN, OTHER, [("tcp", m) for m in OWN + OTHER], Oracle, set(), K, 5000, budget, {})

    def test_confirmation_only_after_learners_hidden_budget_and_label(self):
        eng, ck, info = self.run_k(225, 1000)
        self.assertEqual(info["learner_budget"], 775); self.assertEqual(info["admits"], 0)
        self.assertEqual(info["by_role"].get("confirm"), 225)
        self.assertIn("list_hash", info); self.assertIn("confirm_drawn_sha", info)
        eng2, _, info2 = self.run_k(225, 1000)
        self.assertEqual(info["confirm_drawn_sha"], info2["confirm_drawn_sha"])             # label alone seeds the draw
        _, _, info3 = self.run_k(225, 1000, build=1)
        self.assertNotEqual(info["confirm_drawn_sha"], info3["confirm_drawn_sha"])
        self.assertEqual(eng.cfg.confirm_label, confirm_label("t1", 0))

    def test_ablation_arms_have_their_own_confirm_label_and_ablated_menu_is_used(self):
        a = ER.run_build("t1", 0, "tcp", OWN, OTHER, [("tcp", m) for m in OWN + OTHER], Oracle, set(), 225, 5000, 1000, {})[2]
        b = ER.run_build("t1", 0, "tcp", OWN, OTHER, [("tcp", m) for m in OWN + OTHER], Oracle, set(), 225, 5000, 1000, {}, ablated=True, arm_tag="ablated")[2]
        c = ER.run_build("t1", 0, "tcp", OWN, OTHER, [("tcp", m) for m in OWN + OTHER], Oracle, set(), 225, 5000, 1000, {}, arm_tag="off synth0")[2]
        self.assertEqual(a["confirm_label"], "protocol-checker confirm t1 0"); self.assertEqual(b["confirm_label"], "protocol-checker confirm t1 0 ablated")
        self.assertEqual(len({a["confirm_drawn_sha"], b["confirm_drawn_sha"], c["confirm_drawn_sha"]}), 3); self.assertTrue(b["ablated"] and not a["ablated"])

    def test_ablated_menu_has_no_supplied_kinds(self):
        from adapter.format.menu import ablated_menu, build_menu
        self.assertGreater(len(build_menu().folds), 0); self.assertEqual((len(ablated_menu().folds), len(ablated_menu().sums)), (0, 0))

    def test_k0_has_no_confirmation(self):
        _, ck, info = self.run_k(0, 1000)
        self.assertNotIn("confirm", info["by_role"]); self.assertNotIn("confirm_drawn_sha", info)     # the list hash is now on every path (CF), the confirmation draw only at K > 0

    def test_reserve_blocks_learners_from_the_last_k(self):
        from core.questions import Checker
        c = Checker(Oracle(), 100, ER.item_key); rv = ER.Reserve(c, 30)
        self.assertEqual(rv.left(), 70)
        rv.many([("tcp", b"GET %d" % i) for i in range(70)])
        with self.assertRaises(RuntimeError):
            rv.many([("tcp", b"x%d" % i) for i in range(3)])
        c.many([("tcp", b"y%d" % i) for i in range(30)])        # the engine itself may use the reserve

    def test_ontransport_and_rule_view(self):
        from core.questions import Checker
        c = Checker(Oracle(), 100, ER.item_key); ot = ER.OnTransport(c, "udp")
        self.assertEqual(ot.many([b"GETx", b"no"]), [True, False]); self.assertTrue(c.seen(("udp", b"GETx"))); self.assertTrue(ot.seen(b"no"))
        class R: text = "r"; viol = staticmethod(lambda item, view: item == b"B")
        self.assertTrue(ER._ItemRule(R).viol(("tcp", b"B"), None)); self.assertFalse(ER._ItemRule(R).viol(("tcp", b"C"), None))

    def test_seeds_deterministic_and_only_accepted(self):
        from core.questions import Checker
        a = ER.draw_seeds("t1", OWN, "tcp", 0, Checker(Oracle(), 100, ER.item_key)); b = ER.draw_seeds("t1", OWN, "tcp", 0, Checker(Oracle(), 100, ER.item_key))
        self.assertEqual(a, b); self.assertEqual(len(a[0]), 5)


class Lines(object):
    """A stdin stand-in that logs every line read."""
    def __init__(self, lines, log): self.lines, self.log, self.n = list(lines), log, 0
    def __iter__(self): return self
    def __next__(self):
        if self.n >= len(self.lines): raise StopIteration
        self.log.append("read"); self.n += 1; return self.lines[self.n - 1]


class TwoPhase(unittest.TestCase):
    def test_stdin_is_not_read_before_the_barrier(self):
        import contextlib, io, json, os, tempfile
        from unified.scored import run_arm as RA
        items = {"t1": [("tcp", m) for m in OWN], "t2": [("tcp", m) for m in OTHER[:6]]}
        log = []
        canary = json.dumps(dict(x="t1", transport="tcp", hex=b"GET /z".hex(), item_sha="canary"))
        out = io.StringIO()
        old = RA.arm_config; RA.arm_config = lambda arm, off: (set(), 225, False)
        real_print = print

        def tracing_print(*a, **k):
            log.append("print:" + " ".join(map(str, a))[:30]); real_print(*a, **k)
        RA.print = tracing_print
        try:
            with contextlib.redirect_stdout(out), tempfile.TemporaryDirectory() as d:
                state, res = RA.run("1", "", ["t1"], items, lambda t: Oracle, None, {}, d, Lines([canary], log), budget=1000)
                files = sorted(os.listdir(d))
                with open(os.path.join(d, "verdicts_1_t1_2.json")) as vf:
                    vrec = json.load(vf)
        finally:
            RA.arm_config = old; del RA.print
        self.assertTrue(log[0].startswith("print:TRAINING DONE state")); self.assertEqual(log[1], "read")     # the barrier line precedes the first read
        self.assertEqual((vrec["build"], vrec["X"], vrec["arm"]), ("2", "t1", "1"))       # build is the STRING "2" (Baselines' aggregator)
        self.assertIn("state_1.json", files); self.assertEqual(len([f for f in files if f.startswith("verdicts_")]), 3)
        self.assertEqual(set(res), {("t1", 0), ("t1", 1), ("t1", 2)}); self.assertTrue(all(list(v) == ["canary"] for v in res.values()))
        self.assertEqual(set(state["family_builds"]), {"t1/0", "t1/1", "t1/2"})

    def test_the_khs_one_argument_script_works_as_the_oracles_fence(self):
        """The KH's counts-only start failed: the oracle calls fence(transport, data), the KH script takes the message bytes alone. A held question must come back False through the REAL oracle."""
        import os, sys
        from adapter.pchk import oracle as O
        from unified.scored import run_arm as RA
        fake = [sys.executable, "-B", os.path.join(os.path.dirname(os.path.abspath(__file__)), "fake_xmatch.py")]
        calls = []
        def kh_script(data):                 # one argument, as combined_counts.KhScript.__call__
            calls.append(data); return data.startswith(b"\x01held")
        o = O.ProtocolOracle("f1", ("f1",), fence=RA.oracle_fence(kh_script), argv=fake)
        try:
            self.assertEqual(o.answer([("tcp", b"\x01held 1"), ("tcp", b"\x01free 1")]), [False, True])
            self.assertEqual(o.judge_fenced_total(), 1); self.assertEqual(len(calls), 2)
        finally:
            o.close()
        with self.assertRaises(TypeError):                # the unwrapped script is the bug that stopped the run
            O.ProtocolOracle("f1", ("f1",), fence=kh_script, argv=fake).answer([("tcp", b"\x01x")])

    def test_arm_config(self):
        from unified.scored import run_arm as RA
        self.assertEqual(RA.arm_config("1", ""), ({"composition", "fable", "synth_b", "synth0"}, 225, False))
        self.assertEqual(RA.arm_config("2", "synth0"), ({"composition", "fable", "synth_b"}, 225, False))
        self.assertEqual(RA.arm_config("7", ""), ({"composition", "fable", "synth_b", "synth0"}, 0, False)); self.assertEqual(RA.arm_config("3", "")[1:], (0, True))
        self.assertEqual(RA.arm_config("1a", ""), ({"composition", "fable", "synth_b", "synth0"}, 225, False))
        self.assertEqual(RA.arm_config("5", ""), ({"menu_only"}, 0, False))
        with self.assertRaises(SystemExit):
            RA.arm_config("2", "forest")

    def test_silent_arm_asks_nothing_after_seeds(self):
        eng, ck, info = ER.run_build("t1", 0, "tcp", OWN, OTHER, [("tcp", m) for m in OWN + OTHER], Oracle, set(), 0, 5000, 1000, {}, silent=True)
        self.assertEqual(info["questions"], info["seed_questions"]); self.assertLessEqual(info["questions"], 20); ck.close()

    def test_silent_arm_runs_the_composition_learner_which_asks_for_roles(self):
        # arm 3 failed at ceecf3b4 with AttributeError: SilentChecker has no as_role, reached through the byte-rule learner's repair role
        eng, ck, info = ER.run_build("t1", 0, "tcp", OWN, OTHER, [("tcp", m) for m in OWN + OTHER], Oracle, {"composition"}, 0, 5000, 1000, {}, silent=True)
        self.assertEqual(info["questions"], info["seed_questions"]); self.assertEqual(ck.used, 0); ck.close()
        self.assertEqual(ER.Reserve(ck, 0).as_role("repair").__enter__(), None)

    def test_counts_only_run_reserves_k_asks_no_confirmation_and_never_opens_stdin(self):
        import contextlib, io, json, os, tempfile
        from unified.scored import run_arm as RA
        items = {"t1": [("tcp", m) for m in OWN], "t2": [("tcp", m) for m in OTHER[:6]]}
        class Boom(object):
            def __iter__(self): raise AssertionError("stdin was opened in a counts-only run")
        old = RA.arm_config; RA.arm_config = lambda arm, off: (set(), 225, False)
        try:
            with contextlib.redirect_stdout(io.StringIO()) as out, tempfile.TemporaryDirectory() as d:
                state, res = RA.run("1", "", ["t1"], items, lambda t: Oracle, None, {}, d, Boom(), budget=1000, counts_only=True)
                files = sorted(os.listdir(d)); rec = json.load(open(os.path.join(d, "counts_1.json")))
        finally:
            RA.arm_config = old
        self.assertEqual(files, ["counts_1.json"]); self.assertEqual(res, {}); self.assertIn("COUNTS DONE", out.getvalue())
        self.assertTrue(all("confirm" not in v["by_role"] and v["learner_budget"] == 775 and v["counts_only"] for v in rec["family_builds"].values()))

    def test_counts_only_has_closed_list_hash_and_is_not_capped(self):
        a = ER.run_build("t1", 0, "tcp", OWN, OTHER, [("tcp", m) for m in OWN + OTHER], Oracle, set(), 225, 5000, 1000, {}, counts_only=True)[2]
        b = ER.run_build("t1", 0, "tcp", OWN, OTHER, [("tcp", m) for m in OWN + OTHER], Oracle, set(), 225, 5000, 1000, {})[2]
        self.assertEqual(len(a["list_hash"]), 64); self.assertEqual(a["closed_candidates"], 0); self.assertEqual(a["list_hash"], b["list_hash"])     # the scored run's list equals the counts-only one
        self.assertIsNone(a.get("n_max_exceeded"))

    def test_counts_only_n_max_is_not_passed_to_the_engine(self):
        from core import engine as E
        seen = {}
        orig = E.Config.__init__
        def spy(self, *a, **k): seen["N_max"] = k.get("N_max", "unset"); orig(self, *a, **k)
        E.Config.__init__ = spy
        try:
            ER.run_build("t1", 0, "tcp", OWN, OTHER, [("tcp", m) for m in OWN + OTHER], Oracle, set(), 225, 5000, 1000, {}, counts_only=True)
        finally:
            E.Config.__init__ = orig
        self.assertIsNone(seen["N_max"])

    def test_bound_summary_refuses_a_capped_build(self):
        from unified.scored import run_arm as RA
        st = {"family_builds": {"a/0": {"emitted_by_learner": {"x": 5000}, "n_max_exceeded": "5001 distinct rule texts emitted, N_max is 5000"}}}
        with self.assertRaises(SystemExit) as c:
            RA.bound_summary(st, ["a"])
        self.assertIn("FAILED", str(c.exception))

    def test_bound_summary_arithmetic(self):
        from unified.scored import run_arm as RA
        st = {"family_builds": {"a/0": {"emitted_by_learner": {"x": 10, "y": 5}}, "a/1": {"emitted_by_learner": {"x": 12, "y": 4}}, "b/0": {"emitted_by_learner": {"x": 7000}}}}
        b = RA.bound_summary(st, ["a", "b"])
        self.assertEqual(b["family_sums"], {"a": 17, "b": 7000}); self.assertEqual(b["N_max"], 7000); self.assertEqual(b["K"], 232)
        self.assertEqual(RA.bound_summary({"family_builds": {"a/0": {"emitted_by_learner": {"x": 3}}}}, ["a"])["N_max"], 5000)


if __name__ == "__main__":
    unittest.main()


class VersionPins(unittest.TestCase):
    def test_check_versions_prints_and_refuses_on_a_mismatch(self):
        from unified.scored import run_arm as RA
        said = []
        RA.check_versions(RA.PY_PIN, RA.NP_PIN, None, said.append)
        self.assertEqual(len(said), 1)
        self.assertIn("python %s numpy %s" % (RA.PY_PIN, RA.NP_PIN), said[0])
        for py, npv in (("3.13.17", RA.NP_PIN), (RA.PY_PIN, "2.5.3"), ("3.9.0", "1.0")):
            said2 = []
            with self.assertRaises(SystemExit) as cm:
                RA.check_versions(py, npv, "1.2.3", said2.append)
            self.assertIn("refused", str(cm.exception))
            self.assertIn("sklearn 1.2.3", said2[0])     # printed before it refuses

    def test_main_checks_versions_before_anything_else(self):
        from unified.scored import run_arm as RA
        seen = []
        orig = RA.versions
        RA.versions = lambda: (seen.append(1), (_ for _ in ()).throw(SystemExit("refused")))[1]
        try:
            with self.assertRaises(SystemExit):
                RA.main(["--arm", "1"])     # arguments are incomplete on purpose: the check comes first
        finally:
            RA.versions = orig
        self.assertEqual(seen, [1])
