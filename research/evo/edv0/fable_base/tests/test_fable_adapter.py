"""fable_adapter: Fable atoms -> profile/1. Invented atoms and payloads only (no traffic)."""
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
BASE = os.path.dirname(HERE)
EDV0 = os.path.dirname(BASE)
sys.path.insert(0, BASE)
sys.path.insert(0, os.path.join(EDV0, "profile1"))
sys.path.insert(0, os.path.join(EDV0, "fable_dev"))
import compile as C  # noqa: E402
import core  # noqa: E402  (fable_dev, frozen)
import fable_adapter as FA  # noqa: E402

EXACT = [("b", 2, frozenset({7})), ("b", 0, frozenset({1, 9, 200})), ("b", 3, frozenset(range(40, 80))),
         ("e", 0, frozenset({10, 13})), ("bm", 1, 0xF0, 0x30), ("lmin", 6), ("lmax", 30),
         ("lf", 0, 2, "big", 2, "eq"), ("lf", 4, 1, "little", -1, "eq"), ("lset", frozenset({8, 9, 10}))]


class AtomMap(unittest.TestCase):
    def test_statuses(self):
        self.assertEqual(FA.atom(("b", 0, frozenset({5})))[1], "exact")
        self.assertEqual(FA.atom(("b", 0, frozenset(range(0, 60, 3))))[1], "hull")
        self.assertEqual(FA.atom(("b", 70, frozenset({5})))[1], "dropped")
        self.assertEqual(FA.atom(("lset", frozenset({4, 9})))[1], "hull")
        for a in (("lf", 0, 2, "big", 0, "le"), ("lf", 0, 3, "big", 0, "eq"), ("lf", 0, 2, "hex", 0, "eq"),
                  ("kif", ("kb", 3, 20), ("z", 33, 34)), ("tlv", ()), ("t.bc", ("id", 0), 0, (1,)), ("lmod", 4, 0)):
            self.assertEqual(FA.atom(a)[1], "dropped", a)

    def test_exact_atoms_agree_with_fable_on_long_messages(self):
        # every exact atom decides as core.holds whenever the message is long enough to read it (vacuity aside)
        rnd = random.Random(5)
        for a in EXACT:
            out, st, _ = FA.atom(a)
            self.assertEqual(st, "exact", a)
            doc = C.canonical({"schema": "profile/1", "label": "t", "lookup": [],
                               "clauses": [{"transport": "udp", "atoms": out}]})
            for _ in range(400):
                n = rnd.randrange(8, 40)
                m = bytes(rnd.randrange(256) for _ in range(n))
                if a[0] == "lf":   # make some frames consistent so both outcomes occur
                    m = bytearray(m)
                    if a[2] == 2:
                        m[a[1]:a[1] + 2] = (n - a[4]).to_bytes(2, "big")
                    m = bytes(m)
                self.assertEqual(C.matches(doc, "udp", m), core.holds(a, m), (a, m.hex()))

    def test_short_message_is_the_one_difference(self):
        a = ("b", 5, frozenset({1}))
        doc = C.canonical({"schema": "profile/1", "label": "t", "lookup": [],
                           "clauses": [{"transport": "udp", "atoms": FA.atom(a)[0]}]})
        self.assertTrue(core.holds(a, b"\x00\x00"))             # Fable: vacuous on a short message
        self.assertFalse(C.matches(doc, "udp", b"\x00\x00"))     # profile/1: false

    def test_rule_to_profile(self):
        rule = [(("tr", "tcp"), ("b", 0, frozenset({1})), ("lmax", 20), ("kif", ("kb", 1, 2), ("z", 3, 4)))]
        doc, log = FA.to_profile("t", rule)
        self.assertEqual([c["transport"] for c in doc["clauses"]], ["tcp"])
        self.assertEqual([x["a"] for x in doc["clauses"][0]["atoms"]], ["eq"])   # len_le framed out, kif dropped
        st = sorted(x["status"] for x in log)
        self.assertEqual(st, ["dropped", "exact", "exact", "exact", "framed"])
        self.assertFalse(FA.exact(log))
        C.canonical(doc)
        doc, log = FA.to_profile("t", [(("b", 0, frozenset({1})), ("lf", 1, 2, "big", 0, "eq"))])
        self.assertEqual(sorted(c["transport"] for c in doc["clauses"]), ["tcp", "udp"])
        self.assertFalse(FA.exact(log))                            # tcp lenfield is a frame: payload may be longer
        prof = C.canonical(doc)
        m = bytes([1, 0, 3, 9])
        self.assertTrue(C.matches(prof, "tcp", m + b"\x07"))      # frame of 3 fits; the extra byte is the next message
        self.assertFalse(core.holds(("lf", 1, 2, "big", 0, "eq"), m + b"\x07"))
        doc, log = FA.to_profile("t", [(("tr", "udp"), ("b", 0, frozenset({1})), ("lf", 1, 2, "big", 0, "eq"))])
        self.assertTrue(FA.exact(log))
        doc, log = FA.to_profile("t", [(("kif", ("kb", 1, 2), ("z", 3, 4)),)])
        self.assertEqual(doc["clauses"], [])                       # nothing expressible: no clause, never match-all

    def test_split_short_equals_fable_on_udp_at_every_length(self):
        import random
        rnd = random.Random(7)
        rules = [[(("tr", "udp"), ("b", 0, frozenset({1, 2})), ("b", 5, frozenset({9})), ("bm", 3, 0xF0, 0x40),
                   ("e", 1, frozenset({7})))],
                 [(("tr", "udp"), ("lmin", 3), ("b", 1, frozenset({4})), ("b", 6, frozenset({5})), ("lmax", 9))]]
        for rule in rules:
            doc, log = FA.to_profile("t", rule, split_short=True)
            self.assertIn("split", [x["kind"] for x in log])
            prof = C.canonical(doc)
            for _ in range(3000):
                n = rnd.randrange(0, 12)
                m = bytes(rnd.choice([1, 2, 4, 5, 7, 9, 0x40, 0x4F, rnd.randrange(256)]) for _ in range(n))
                want = all(core.holds(a, m, "udp") for a in rule[0])
                self.assertEqual(C.matches(prof, "udp", m), want, (rule, m))

    def test_split_short_leaves_tcp_and_logs_tighter(self):
        rule = [(("tr", "tcp"), ("b", 4, frozenset({1})))]
        doc, log = FA.to_profile("t", rule, split_short=True)
        self.assertEqual(len(doc["clauses"]), 1)
        self.assertIn("tighter", [x["status"] for x in log])
        self.assertFalse(FA.exact(log))
        self.assertEqual(FA.to_profile("t", rule)[0], doc)


if __name__ == "__main__":
    unittest.main()
