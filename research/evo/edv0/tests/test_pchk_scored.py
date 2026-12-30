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

    def test_k0_has_no_confirmation(self):
        _, ck, info = self.run_k(0, 1000)
        self.assertNotIn("confirm", info["by_role"]); self.assertNotIn("list_hash", info)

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


if __name__ == "__main__":
    unittest.main()
