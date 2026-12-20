"""menu rev 5 (KIF-1): the kif atom equals fable_dev's own evaluation of its keyed implications (core.holds over m_rel._kif,
the AND of a key's atoms), and adds nothing when unused. Random atoms over random messages; no dev traffic is read (the 799-row
parity is kif_parity.py, an envcheck)."""
import json
import os
import random
import sys
import unittest

HERE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, HERE)
sys.path.insert(0, os.path.join(os.path.dirname(HERE), "fable_dev"))
import compile as C  # noqa: E402
import core  # noqa: E402
import kif_convert as K  # noqa: E402
from kif_parity import rnd_kif, rnd_msg  # noqa: E402

UDP = {"schema": "profile/1", "label": "t"}


def prof(atoms, transport="udp"):
    return C.canonical(dict(UDP, clauses=[{"transport": transport, "atoms": atoms}]))


class Parity(unittest.TestCase):
    def test_kif_equals_fable_on_random_groups(self):
        rnd = random.Random(20261219)
        msgs = [rnd_msg(rnd) for _ in range(60)]
        seen, n = set(), 0
        for _ in range(1500):
            g = rnd_kif(rnd, msgs)
            a = C._atom(K.group(g))
            seen.update(x[2][0] for x in g)
            for m in msgs:
                self.assertEqual(C.kif_holds(a, m), all(core.holds(x, m, "udp") for x in g), (g, m))
                n += 1
        self.assertEqual(seen, {"lset", "b", "lf", "z", "sum"})
        self.assertGreater(n, 50000)

    def test_edges(self):
        a = C._atom({"a": "kif", "o": 2, "v": 7, "then": [{"c": "z", "lo": 3, "hi": 9}]})
        self.assertTrue(C.kif_holds(a, b"\x00\x00"))  # key byte absent: vacuous
        self.assertTrue(C.kif_holds(a, b"\x00\x00\x07\x00"))  # zero run past the end is ignored
        self.assertFalse(C.kif_holds(a, b"\x00\x00\x07\x00\x01"))
        s = C._atom({"a": "kif", "o": 0, "v": 1, "then": [{"c": "sum", "o": 1, "r": 2, "adj": 0}]})
        self.assertFalse(C.kif_holds(s, b"\x01\x02"))  # sum bytes unreadable: false
        self.assertTrue(C.kif_holds(s, b"\x01\x02\x01"))  # 2 + 1 == len 3
        f = C._atom({"a": "kif", "o": 0, "v": 1, "then": [{"c": "lf", "o": 1, "w": 2, "e": "le", "adj": -2}]})
        self.assertTrue(C.kif_holds(f, b"\x01\x05\x00"))  # 5 == 3 - (-2)
        self.assertFalse(C.kif_holds(f, b"\x01\x00\x05"))
        b = C._atom({"a": "kif", "o": 0, "v": 1, "then": [{"c": "b", "o": 5, "vs": [9]}]})
        self.assertTrue(C.kif_holds(b, b"\x01"))  # dependent byte absent: vacuous


class Schema(unittest.TestCase):
    def test_canonical_and_refusals(self):
        a = C._atom({"a": "kif", "o": 1, "v": 2, "then": [{"c": "b", "o": 4, "vs": [9, 3, 9]}, {"c": "len", "ns": [5]},
                                                          {"c": "len", "ns": [5]}]})
        self.assertEqual(a, {"a": "kif", "o": 1, "v": 2, "then": [{"c": "b", "o": 4, "vs": [3, 9]}, {"c": "len", "ns": [5]}]})
        self.assertEqual(C._atom({"a": "kif", "o": 0, "v": 0, "then": [{"c": "lf", "o": 0, "w": 1, "e": "le", "adj": 0}]})
                         ["then"][0]["e"], "be")
        for bad in ({"a": "kif", "o": 0, "v": 0, "then": []},
                    {"a": "kif", "o": 64, "v": 0, "then": [{"c": "len", "ns": [1]}]},
                    {"a": "kif", "o": 0, "v": 256, "then": [{"c": "len", "ns": [1]}]},
                    {"a": "kif", "o": 0, "v": 0, "k": 1, "then": [{"c": "len", "ns": [1]}]},
                    {"a": "kif", "o": 0, "v": 0, "then": [{"c": "nope"}]},
                    {"a": "kif", "o": 0, "v": 0, "then": [{"c": "b", "o": 0, "vs": list(range(C.KIF_MAX_SET + 1))}]},
                    {"a": "kif", "o": 0, "v": 0, "then": [{"c": "lf", "o": 0, "w": 3, "adj": 0}]},
                    {"a": "kif", "o": 0, "v": 0, "then": [{"c": "lf", "o": 0, "w": 2, "adj": 65}]},
                    {"a": "kif", "o": 0, "v": 0, "then": [{"c": "sum", "o": 0, "r": 5, "adj": 0}]},
                    {"a": "kif", "o": 0, "v": 0, "then": [{"c": "z", "lo": 4, "hi": 4}]},
                    {"a": "kif", "o": 0, "v": 0, "then": [{"c": "z", "lo": 0, "hi": 4, "x": 1}]},
                    {"a": "kif", "o": 0, "v": 0, "then": [{"c": "len", "ns": [1]}] * (C.KIF_MAX_THEN + 1)}):
            with self.assertRaises(C.ProfileError, msg=bad):
                C._atom(bad)

    def test_convert_refuses_other_keys(self):
        with self.assertRaises(ValueError):
            K.to_kif(("kif", ("ktr", "udp"), ("lset", frozenset({4}))))
        with self.assertRaises(ValueError):
            K.group([("kif", ("kb", 0, 1), ("lset", frozenset({4}))), ("kif", ("kb", 0, 2), ("lset", frozenset({4})))])

    def test_tcp_needs_a_lenfield(self):
        atoms = [{"a": "len_ge", "n": 4}, {"a": "kif", "o": 0, "v": 1, "then": [{"c": "len", "ns": [4]}]}]
        with self.assertRaises(C.ProfileError):
            prof(atoms, "tcp")
        prof(atoms + [{"a": "lenfield", "o": 0, "w": 1, "c": 0}], "tcp")

    def test_profile_matches_with_kif(self):
        p = prof([{"a": "kif", "o": 0, "v": 1, "then": [{"c": "len", "ns": [3]}, {"c": "b", "o": 2, "vs": [0]}]}])
        self.assertTrue(C.matches(p, "udp", b"\x02\x09"))  # key absent
        self.assertTrue(C.matches(p, "udp", b"\x01\x09\x00"))
        self.assertFalse(C.matches(p, "udp", b"\x01\x09\x01"))
        self.assertFalse(C.matches(p, "udp", b"\x01\x09\x00\x00"))


class Unused(unittest.TestCase):
    def test_profiles_without_kif_keep_their_bytes(self):
        p = dict(UDP, clauses=[{"transport": "udp", "atoms": [{"a": "len_ge", "n": 4}]}])
        self.assertEqual(json.dumps(C.canonical(p), sort_keys=True),
                         '{"clauses": [{"atoms": [{"a": "len_ge", "n": 4}], "transport": "udp"}], "entrant": "", '
                         '"label": "t", "lookup": [], "schema": "profile/1"}')
        self.assertNotIn("kif_atoms", C.cost_bound(C.canonical(p)))
        p["clauses"][0]["atoms"].append({"a": "kif", "o": 0, "v": 1, "then": [{"c": "z", "lo": 0, "hi": 64}]})
        cb = C.cost_bound(C.canonical(p))
        self.assertEqual((cb["kif_atoms"], cb["fixed_atoms"]), (1, 1))

    def test_helper_only_when_used(self):
        base = dict(UDP, clauses=[{"transport": "udp", "atoms": [{"a": "len_ge", "n": 4}]}])
        self.assertNotIn("p1Kif", C.render([C.canonical(base)], {})[0])
        base["clauses"][0]["atoms"].append({"a": "kif", "o": 3, "v": 9, "then": [{"c": "b", "o": 5, "vs": [1, 2]}]})
        go = C.render([C.canonical(base)], {})[0]
        self.assertIn("(!p1KifKey(d, 3, 9) || p1KifByte(d, 5, 1, 2))", go)
        self.assertIn("func p1KifSum(", go)


if __name__ == "__main__":
    unittest.main()
