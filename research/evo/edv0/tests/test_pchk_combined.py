"""Smoke tests of the combined dry-run pieces on SYNTHETIC items and the stand-in matcher (no real family, no real traffic). python3 -B tests/test_pchk_combined.py"""
import os
import random
import sys
import tempfile
import types
import unittest

HERE = os.path.dirname(os.path.abspath(__file__)); ROOT = os.path.dirname(HERE)
sys.path[:0] = [ROOT, os.path.join(ROOT, "unified", "dryrun")]
from adapter.pchk import oracle as O, view as V
import combined_counts as CC

FAKE = [sys.executable, "-B", os.path.join(HERE, "fake_xmatch.py")]


def items():
    r = random.Random(3)
    return {"f1": [("tcp", b"\x01" + bytes(r.randrange(40, 120) for _ in range(8 + i))) for i in range(6)] + [("udp", b"\x01zz")],
            "t2": [("tcp", b"\x02" + bytes(r.randrange(40, 120) for _ in range(8 + i))) for i in range(6)],
            "t3": [("tcp", b"\x03" + bytes(r.randrange(40, 120) for _ in range(8 + i))) for i in range(6)]}


class T(unittest.TestCase):
    def test_primary_transport_and_view(self):
        its = items()["f1"]
        self.assertEqual(V.primary_transport(its), "tcp"); self.assertEqual(len(V.on_transport(its, "tcp")), 6); self.assertIsNone(V.primary_transport([]))
        o = O.ProtocolOracle("f1", ("f1",), argv=FAKE)
        try:
            self.assertEqual(V.FixedTransport(o, "tcp").answer([b"\x01a", b"\x02a"]), [True, False])
        finally:
            o.close()

    def test_byte_rule_counts_run_and_charge_the_oracle(self):
        """The driver's plumbing (seeds, budget, roles, would-be-fenced count, record) with a STAND-IN learner behind the real unified engine: the real byte-rule learner needs numpy,
        which the CI fast job does not have; it is exercised by the FORMAT-2 replay and by the dry run itself."""
        from core.engine import LearnerSpec
        from core.learners import Learner

        class Stub(Learner):
            name = "composition"

            def __init__(self, ck, seeds):
                self.ck, self.seeds, self.texts = ck, seeds, set()

            def reset(self): pass

            def guess(self):
                with self.ck.as_role("repair"):
                    self.ck.many([s + bytes([i]) for s in self.seeds for i in range(6)])
                self.texts = {"rule a", "rule b"}

            def candidates(self): return []

            def emitted(self): return set(self.texts)

        wire = types.ModuleType("unified.wire"); wire.composition_spec = lambda ad: LearnerSpec("composition", lambda ck, seeds, rng, say: Stub(ck, seeds))
        saved = sys.modules.get("unified.wire"); sys.modules["unified.wire"] = wire
        try:
            fence = CC.CountingFence(lambda d: d[:1] == b"\x01" and len(d) % 2 == 0)
            out = CC.byte_rule_counts("f1", items(), lambda: O.ProtocolOracle("f1", ("f1",), fence=fence, argv=FAKE), 400, builds=1)
        finally:
            if saved is not None:
                sys.modules["unified.wire"] = saved
            else:
                del sys.modules["unified.wire"]
        b = out["builds"][0]
        self.assertEqual(out["transport"], "tcp"); self.assertNotIn("error", b); self.assertLessEqual(b["questions"], 400); self.assertGreater(b["questions"], 0)
        self.assertEqual(b["emitted"], 2); self.assertGreaterEqual(b["seeds"], 3)
        self.assertGreater(b["would_be_fenced"], 0); self.assertEqual(b["would_be_fenced"], fence.n)       # counted, never applied: answers are the matcher's own
        self.assertEqual(sum(b["by_role"].values()), b["questions"]); self.assertGreater(b["by_role"].get("repair", 0), 0)

    def test_seed_draw_is_the_rules_draw(self):
        from core.questions import Checker
        o = O.ProtocolOracle("f1", ("f1",), argv=FAKE); ck = Checker(V.FixedTransport(o, "tcp"), 100)
        try:
            pool = V.on_transport(items()["f1"], "tcp")
            s1, d1 = CC.draw_seeds("f1", pool, 0, ck); s2, d2 = CC.draw_seeds("f1", pool, 0, Checker(V.FixedTransport(o, "tcp"), 100))
            self.assertEqual((s1, d1), (s2, d2)); self.assertEqual(len(s1), 5); self.assertEqual(d1, 5)
        finally:
            ck.close()

    def test_fable_bound_counts_texts_and_leaves_fable_dev_unchanged(self):
        with tempfile.TemporaryDirectory() as d:
            res, n = CC.fable_counts(items(), ["f1", "t2"], d)
            self.assertEqual(n, 19); self.assertEqual(sorted(res), ["f1", "t2"])
            self.assertGreater(res["f1"]["distinct_texts_with_final"], 0); self.assertEqual(res["f1"]["configurations"], 153)
            self.assertEqual(os.listdir(d), ["fable_bound.json"])    # the rows are not left behind
            self.assertEqual(res["f1"]["texts_by_returns"], res["f1"]["distinct_texts_with_final"])   # the independent count equals the builds' count
            self.assertEqual(res["f1"]["learner_calls"], res["f1"]["builds"])

    def test_kh_script_interface_hex_lines_one_or_zero(self):
        import stat
        with tempfile.TemporaryDirectory() as d:
            sc = os.path.join(d, "fence_query.py")
            with open(sc, "w") as f:
                f.write("import sys\nfor l in sys.stdin:\n    h = l.strip()\n    try:\n        b = bytes.fromhex(h)\n    except ValueError:\n        print('0', flush=True); continue\n    print('1' if b[:1] == b'\\x09' else '0', flush=True)\n")
            fn = CC.held_by("", sc, lambda x: "")
            self.assertEqual([fn(b"\x09a"), fn(b"\x01a"), fn(b"")], [True, False, False])
            fn.close()
            self.assertEqual(fn.p.returncode, 0)
            with self.assertRaises(SystemExit):
                CC.held_by("", "", lambda x: "")          # neither: refused

    def test_confirm_label_differs_per_build_and_family(self):
        from adapter.pchk.config import confirm_label
        ls = {confirm_label(t, b) for t in ("a1", "b2") for b in range(3)}
        self.assertEqual(len(ls), 6); self.assertEqual(confirm_label("a1", 0), "protocol-checker confirm a1 0")

    def test_k_formula(self):
        self.assertEqual(CC.k_for(5000), 225); self.assertEqual(CC.k_for(50000), 270)


if __name__ == "__main__":
    unittest.main()
