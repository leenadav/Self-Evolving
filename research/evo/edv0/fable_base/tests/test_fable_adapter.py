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


class PayloadAndTlv(unittest.TestCase):
    """FRAME-1 payload=True and menu rev 6 tlv=True (both opt-in; off = unchanged)."""

    def test_payload_tcp_clause_keeps_end_and_length_atoms_and_equals_fable_at_every_length(self):
        rule = [(("tr", "tcp"), ("b", 0, frozenset({1})), ("b", 5, frozenset({9})), ("e", 0, frozenset({10})), ("lmax", 30))]
        doc, log = FA.to_profile("t", rule, payload=True)
        self.assertEqual(len(doc["clauses"]), 1)
        c = doc["clauses"][0]
        self.assertEqual((c["transport"], c["frame"]), ("tcp", "payload"))
        self.assertEqual(sorted(x["a"] for x in c["atoms"]), ["eq", "eq", "eq", "len_le"])   # nothing framed out
        self.assertTrue(FA.exact(log))
        prof = C.canonical(doc)
        rnd = random.Random(11)
        for _ in range(3000):
            n = rnd.randrange(6, 40)
            m = bytes(rnd.choice([1, 9, 10, rnd.randrange(256)]) for _ in range(n))
            self.assertEqual(C.matches(prof, "tcp", m), all(core.holds(a, m, "tcp") for a in rule[0]), m.hex())

    def test_payload_lenfield_is_exact_not_hull(self):
        rule = [(("tr", "tcp"), ("b", 0, frozenset({1})), ("b", 3, frozenset({4})), ("lf", 1, 2, "big", 0, "eq"))]
        doc, log = FA.to_profile("t", rule, payload=True)
        self.assertTrue(FA.exact(log))
        prof = C.canonical(doc)
        m = bytes([1, 0, 4, 4])
        self.assertTrue(C.matches(prof, "tcp", m))
        self.assertFalse(C.matches(prof, "tcp", m + b"\x07"))   # whole direction: field == len, as Fable's lf eq

    def test_payload_clause_refused_by_the_hold_rule_is_dropped_and_logged(self):
        rule = [(("tr", "tcp"), ("b", 0, frozenset({1})), ("e", 0, frozenset({10}))),            # 1 fixed byte: refused
                (("tr", "tcp"), ("b", 0, frozenset({1, 2})), ("b", 4, frozenset({3})), ("b", 7, frozenset({5})))]  # in + 2 eq
        doc, log = FA.to_profile("t", rule, payload=True)
        self.assertEqual(len(doc["clauses"]), 1)
        refused = [x for x in log if x["status"] == "refused"]
        self.assertEqual(len(refused), 1)
        self.assertIn("at least 2 bytes fixed", refused[0]["note"])
        self.assertFalse(FA.exact(log))
        C.canonical(doc)
        doc, log = FA.to_profile("t", rule[:1], payload=True)
        self.assertEqual(doc["clauses"], [])                       # never a match-all payload clause
        orig = FA.atom
        FA.atom = lambda a: ([{"a": "no-such-atom"}], "exact", None)   # another ProfileError: kept for the caller's canonical
        try:
            doc, log = FA.to_profile("t", [(("tr", "tcp"), ("b", 0, frozenset({1})))], payload=True)
            self.assertEqual(len(doc["clauses"]), 1)
            self.assertNotIn("refused", [x["status"] for x in log])
            with self.assertRaises(C.ProfileError):
                C.canonical(doc)                                    # refused by the caller, as with payload off
        finally:
            FA.atom = orig

    def test_payload_clause_over_the_atom_cap_is_left_to_the_caller(self):
        conj = (("tr", "tcp"),) + tuple(("b", k, frozenset({k})) for k in range(64)) + (("e", 0, frozenset({1})),)
        doc, log = FA.to_profile("t", [conj], payload=True)
        self.assertEqual(len(doc["clauses"]), 1)                   # 65 atoms: not dropped, no crash
        with self.assertRaisesRegex(C.ProfileError, "1..64 atoms"):
            C.canonical(doc)

    def test_payload_split_short_splits_tcp_like_udp_and_refuses_short_intervals(self):
        rule = [(("tr", "tcp"), ("b", 0, frozenset({1})), ("b", 2, frozenset({3})), ("b", 9, frozenset({7})))]
        doc, log = FA.to_profile("t", rule, split_short=True, payload=True)
        self.assertTrue(all(c["frame"] == "payload" and c["transport"] == "tcp" for c in doc["clauses"]))
        self.assertIn("tcp: 4 length intervals", [x["note"] for x in log])
        # refused: [0, 0] (a payload has >= 1 byte: unsatisfiable bounds) and [1, 2] (only byte 0 readable: 1 fixed byte), so
        # a 1- or 2-byte TCP payload never matches where Fable's vacuous reading would: tighter, logged
        self.assertEqual(len([x for x in log if x["status"] == "refused"]), 2)
        self.assertEqual(len(doc["clauses"]), 2)
        prof = C.canonical(doc)
        rnd = random.Random(3)
        for _ in range(3000):
            n = rnd.randrange(3, 14)
            m = bytes(rnd.choice([1, 3, 7, rnd.randrange(256)]) for _ in range(n))
            self.assertEqual(C.matches(prof, "tcp", m), all(core.holds(a, m, "tcp") for a in rule[0]), m.hex())

    def test_off_is_unchanged(self):
        rules = [[(("tr", "tcp"), ("b", 0, frozenset({1})), ("lmax", 20), ("e", 0, frozenset({4})))],
                 [(("b", 0, frozenset({1})), ("lf", 1, 2, "big", 0, "eq"), ("tlv", ()))],
                 [(("tr", "udp"), ("b", 0, frozenset({1, 2})), ("b", 5, frozenset({9})))]]
        for rule in rules:
            for sp in (False, True):
                self.assertEqual(FA.to_profile("t", rule, split_short=sp), FA.to_profile("t", rule, split_short=sp, tlv=False,
                                                                                         payload=False))
        doc, log = FA.to_profile("t", rules[1])
        self.assertIn(("tlv", "dropped"), [(x["kind"], x["status"]) for x in log])

    def test_tlv_option_maps_through_the_converter(self):
        import types
        stub = types.ModuleType("tlv_convert")

        def to_tlv(a):
            if a[1] == "bad":
                raise ValueError("not expressible")
            return {"a": "tlv", "stub": True}
        stub.to_tlv = to_tlv
        saved = sys.modules.get("tlv_convert")
        sys.modules["tlv_convert"] = stub
        try:
            doc, log = FA.to_profile("t", [(("tr", "udp"), ("b", 0, frozenset({1})), ("tlv", "ok"))], tlv=True)
            self.assertIn({"a": "tlv", "stub": True}, doc["clauses"][0]["atoms"])
            doc, log = FA.to_profile("t", [(("tr", "udp"), ("b", 0, frozenset({1})), ("tlv", "bad"))], tlv=True)
            self.assertIn(("tlv", "dropped", "tlv: not expressible"), [(x["kind"], x["status"], x["note"]) for x in log])
            doc, log = FA.to_profile("t", [(("tr", "tcp"), ("b", 0, frozenset({1})), ("tlv", "ok"))], tlv=True)
            self.assertNotIn("tlv", [x["a"] for x in doc["clauses"][0]["atoms"]])   # tcp without lenfield: framed out
            self.assertIn(("tlv", "framed"), [(x["kind"], x["status"]) for x in log])
        finally:
            if saved is None:
                sys.modules.pop("tlv_convert", None)
            else:
                sys.modules["tlv_convert"] = saved


if __name__ == "__main__":
    unittest.main()
