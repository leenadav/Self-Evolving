"""menu rev 6 (TLV-1): the tlv atom equals fable_dev's own nested tag-length-value evaluation (m_tlv._h_*, conservative menu),
and adds nothing when unused. Random grammars, random record trees built under them, mutations and random bytes; no dev traffic
is read (the 799-row parity is an envcheck)."""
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
import m_tlv  # noqa: E402,F401  (registers the tlv kinds in core.EXTRA)

from tlv_convert import to_tlv  # noqa: E402

KINDS = ("tlv", "tlvg", "tlvX", "tlvL", "tlvB", "tlvT", "tlvK", "tlvN", "tlvM")


def rand_codec(rnd):
    return (rnd.choice((0, 1, 2)), rnd.choice(C.TLV_LES), rnd.choice((0, 1)), rnd.choice((1, 1, 2, 4)))


def encode(rnd, codec, recs, base):
    """recs: list of (tag, value bytes); the sequence starts at offset base of the message (padding is counted from it)."""
    tw, le, incl, pad = codec
    out = b""
    for tag, val in recs:
        w = 1 if le == "1" else int(le[0])
        extra = tw + w if incl else 0
        if len(val) + extra >= 1 << (8 * w):  # too long for the length field: cut the value (it no longer tiles below)
            val = val[:(1 << (8 * w)) - 1 - extra]
        n = len(val) + extra
        out += tag + n.to_bytes(w, "big" if le in ("1", "2b", "4b") else "little") + val
        r = len(out) % pad
        if r:
            out += bytes(pad - r)
    return out


def rand_seq(rnd, codec, tags, depth, maxd=4):
    """maxd: nesting levels below this one; deep trees (maxd > 4) nest more often and get past the 8-level parse limit."""
    recs = []
    for _ in range(rnd.randrange(1, 4 if maxd <= 4 else 3)):
        tag = rnd.choice(tags)
        if depth < maxd and rnd.random() < (0.45 if maxd <= 4 else 0.7):
            val = encode(rnd, codec, rand_seq(rnd, codec, tags, depth + 1, maxd), 0)
        else:
            val = bytes(rnd.randrange(256) for _ in range(rnd.randrange(0, 5)))
        recs.append((tag, val))
    return recs


def rand_message(rnd, codec, start, tags, maxd=4):
    return bytes(rnd.randrange(256) for _ in range(start)) + encode(rnd, codec, rand_seq(rnd, codec, tags, 0, maxd), 0)


def mutate(rnd, m):
    if not m:
        return bytes([rnd.randrange(256)])
    b = bytearray(m)
    r = rnd.random()
    if r < 0.4:
        b[rnd.randrange(len(b))] = rnd.randrange(256)
    elif r < 0.6:
        del b[rnd.randrange(len(b))]
    elif r < 0.8:
        b.append(rnd.randrange(256))
    else:
        b = b[:rnd.randrange(len(b) + 1)]
    return bytes(b)


def addresses(rnd, top, depth=0, P=()):
    """Tag-step prefixes and full addresses that occur in a fable_dev tree (plus a few that do not)."""
    out = [P]
    if top and depth < 9:
        for n in top:
            if n[3]:
                out += addresses(rnd, n[3], depth + 1, P + (n[0],))
    return out


def rand_atom(rnd, gs, msgs):
    g0 = gs[0]
    tw = g0[1]
    tags = [bytes([i] * tw) for i in range(3)] or [b""]
    top = None
    for m in msgs:
        top = m_tlv.tree(g0, m)
        if top:
            break
    Ps = addresses(rnd, top) if top else [()]
    Ps += [(rnd.choice(tags),)]
    P = rnd.choice(Ps)
    k = rnd.choice(KINDS)
    if k == "tlv":
        return (k, gs)
    if k == "tlvg":
        keys = {(None, rnd.choice(tags))}
        for pp in Ps:
            if pp:
                keys.add((pp[-2] if len(pp) > 1 else None, pp[-1]))
        return (k, gs, frozenset(rnd.sample(sorted(keys, key=repr), rnd.randrange(1, len(keys) + 1))))
    if k in ("tlvK", "tlvN", "tlvM"):
        if k == "tlvK":
            return (k, gs, P, frozenset(rnd.sample(tags, rnd.randrange(1, len(tags) + 1))))
        if k == "tlvN":
            return (k, gs, P, frozenset(rnd.sample(range(0, 5), rnd.randrange(1, 4))))
        return (k, gs, P, rnd.randrange(0, 4))
    last = rnd.choice([0, 1, 2, 3, -1, -2]) if k == "tlvT" or rnd.random() < 0.5 else rnd.choice(tags)
    A = P + (last,)
    if k == "tlvX":
        return (k, gs, A)
    if k == "tlvL":
        return (k, gs, A, frozenset(rnd.sample(range(0, 12), rnd.randrange(1, 8))))
    if k == "tlvB":
        return (k, gs, A, rnd.choice((0, 1, 2)), frozenset(rnd.sample(range(256), rnd.randrange(1, 200))))
    return (k, gs, A, frozenset(rnd.sample(tags, rnd.randrange(1, len(tags) + 1))))


class Parity(unittest.TestCase):
    def test_tlv_equals_fable_on_random_atoms(self):
        rnd = random.Random(20261219)
        seen, agree, held = set(), 0, 0
        for _ in range(3000):
            codec = rand_codec(rnd)
            starts = tuple(sorted(rnd.sample(range(0, 6), rnd.randrange(1, 4))))
            tags = [bytes(rnd.randrange(3) for _ in range(codec[0])) for _ in range(3)]
            msgs = [rand_message(rnd, codec, rnd.choice(starts), tags) for _ in range(3)]
            gs = ((starts,) + codec,)
            if rnd.random() < 0.3:  # an alias grammar: same starts and tag width, another length code
                gs += ((starts, codec[0], rnd.choice(C.TLV_LES), rnd.choice((0, 1)), rnd.choice((1, 2, 4))),)
            a = rand_atom(rnd, gs, msgs)
            x = C._atom(to_tlv(a))
            seen.add(a[0])
            for m in msgs + [mutate(rnd, msgs[0]), mutate(rnd, msgs[1]), b"", bytes(rnd.randrange(256) for _ in range(9))]:
                want = core.holds(a, m, "udp")
                self.assertEqual(C.tlv_holds(x, m), want, (a, m))
                agree += 1
                held += want
        self.assertEqual(seen, set(KINDS))
        self.assertGreater(agree, 15000)
        self.assertTrue(0.2 * agree < held < 0.95 * agree, held)

    def test_depth_limit_and_padding(self):
        g = ((0,), 0, "1", 0, 1)
        m = b"\x00"
        for _ in range(10):  # 10 levels of one tagless record each: the 8th level's value is not parsed
            m = bytes([len(m)]) + m
        for d in range(1, 8):  # a path holds at most 8 steps (7 tag steps reach the deepest parsed level)
            a = ("tlvX", (g,), (b"",) * d + (0,))
            self.assertEqual(C.tlv_holds(C._atom(to_tlv(a)), m), core.holds(a, m, "udp"), d)
        g4 = ((1,), 1, "2l", 1, 4)
        for m in (b"\x09" + b"\x07\x03\x00" + b"\x00" + b"\x07\x04\x00\xff", b"\x09" + b"\x07\x04\x00\xff\x07\x03\x00", b"\x09\x07\x02\x00"):
            for a in (("tlv", (g4,)), ("tlvN", (g4,), (), frozenset({2})), ("tlvL", (g4,), (b"\x07",), frozenset({0}))):
                self.assertEqual(C.tlv_holds(C._atom(to_tlv(a)), m), core.holds(a, m, "udp"), (a, m))

    def test_canonical_and_refusals(self):
        g = {"s": [0], "tw": 1, "le": "2b", "incl": 0, "pad": 1}
        a = C._atom({"a": "tlv", "k": "N", "gs": [g, g], "path": ["01"], "ns": [3, 1, 1]})
        self.assertEqual(a, {"a": "tlv", "k": "N", "gs": [g], "path": ["01"], "ns": [1, 3]})
        bad_g = [dict(g, le="v"), dict(g, s=[4, 2]), dict(g, s=[0, 1, 2, 3]), dict(g, tw=3), dict(g, pad=3), dict(g, s=[64])]
        for bg in bad_g:
            with self.assertRaises(C.ProfileError):
                C._atom({"a": "tlv", "k": "tlv", "gs": [bg]})
        for bad in ({"a": "tlv", "k": "nope", "gs": [g]}, {"a": "tlv", "k": "tlv", "gs": [g] * 0},
                    {"a": "tlv", "k": "T", "gs": [g], "path": ["01"], "tags": ["01"]},
                    {"a": "tlv", "k": "N", "gs": [g], "path": [0], "ns": [1]},
                    {"a": "tlv", "k": "L", "gs": [g], "path": [0, "01"], "ns": [1]},
                    {"a": "tlv", "k": "B", "gs": [g], "path": ["01"], "j": 0, "vs": []},
                    {"a": "tlv", "k": "g", "gs": [g], "c": [["0102ff", "01"]]},
                    {"a": "tlv", "k": "X", "gs": [g], "path": ["01"] * 9}):
            with self.assertRaises(C.ProfileError):
                C._atom(bad)
        with self.assertRaises(ValueError):
            to_tlv(("tlv", ((((None, 0),), 1, "1", 0, 1),)))
        with self.assertRaises(ValueError):
            to_tlv(("tlv", (((0,), 1, "v", 0, 1),)))

    def test_tcp_needs_a_lenfield(self):
        t = {"a": "tlv", "k": "tlv", "gs": [{"s": [0], "tw": 1, "le": "1", "incl": 0, "pad": 1}]}
        p = {"schema": "profile/1", "label": "t", "clauses": [{"transport": "tcp", "atoms": [t]}]}
        with self.assertRaises(C.ProfileError):
            C.canonical(p)
        p["clauses"][0]["atoms"].append({"a": "lenfield", "o": 0, "w": 1, "c": 0})
        C.canonical(p)

    def test_cap_per_profile(self):
        atoms = [{"a": "tlv", "k": "M", "gs": [{"s": [0], "tw": 1, "le": "1", "incl": 0, "pad": 1}], "path": [], "n": i}
                 for i in range(C.TLV_MAX_ATOMS + 1)]
        p = {"schema": "profile/1", "label": "t", "clauses": [{"transport": "udp", "atoms": atoms[:64]},
                                                               {"transport": "udp", "atoms": atoms[64:]}]}
        with self.assertRaises(C.ProfileError):
            C.canonical(p)

    def test_grammar_cap_per_profile(self):
        def g(i):
            return {"s": [i], "tw": 1, "le": "1", "incl": 0, "pad": 1}
        atoms = [{"a": "tlv", "k": "tlv", "gs": [g(i)]} for i in range(C.TLV_MAX_GRAMMARS)]
        p = {"schema": "profile/1", "label": "t", "clauses": [{"transport": "udp", "atoms": atoms}]}
        C.canonical(p)
        p["clauses"].append({"transport": "udp", "atoms": [{"a": "tlv", "k": "tlv", "gs": [g(C.TLV_MAX_GRAMMARS)]}]})
        with self.assertRaises(C.ProfileError):
            C.canonical(p)

    def test_profile_matches_with_tlv(self):
        g = {"s": [0], "tw": 1, "le": "1", "incl": 0, "pad": 1}
        p = C.canonical({"schema": "profile/1", "label": "t", "clauses": [{"transport": "udp", "atoms": [
            {"a": "tlv", "k": "tlv", "gs": [g]}, {"a": "tlv", "k": "K", "gs": [g], "path": [], "tags": ["01", "02"]}]}]})
        self.assertTrue(C.matches(p, "udp", b"\x01\x02ab\x02\x00"))
        self.assertFalse(C.matches(p, "udp", b"\x01\x02ab\x03\x00"))
        self.assertFalse(C.matches(p, "udp", b"\x01\x02ab\x02"))

    def test_profiles_without_tlv_keep_their_bytes(self):
        p = {"schema": "profile/1", "label": "t", "clauses": [{"transport": "udp", "atoms": [{"a": "len_ge", "n": 4}]}]}
        self.assertNotIn("tlv_atoms", C.cost_bound(C.canonical(p)))
        p["clauses"][0]["atoms"].append({"a": "tlv", "k": "tlv", "gs": [{"s": [0, 2], "tw": 1, "le": "1", "incl": 0, "pad": 1}]})
        cb = C.cost_bound(C.canonical(p))
        self.assertEqual((cb["tlv_atoms"], cb["fixed_atoms"]), (1, 1))
        self.assertGreaterEqual(cb["byte_visits_per_evaluation"], 5 * 65536)

    def test_helper_only_when_used(self):
        base = {"schema": "profile/1", "label": "t", "clauses": [{"transport": "udp", "atoms": [{"a": "len_ge", "n": 4}]}]}
        self.assertNotIn("p1TLV", C.render([C.canonical(base)], {})[0])
        base["clauses"][0]["atoms"].append({"a": "tlv", "k": "B", "gs": [{"s": [0], "tw": 2, "le": "1", "incl": 1, "pad": 4}],
                                            "path": ["0001", -1], "j": 1, "vs": [3, 1]})
        go = C.render([C.canonical(base)], {})[0]
        self.assertIn('p1TLV(d, &tc, "B", []p1TLVG{{[]int{0}, 2, "1", true, 4}}, []p1TLVStep{{"\\x00\\x01", 0, false}, {"", -1, true}}, '
                      'nil, []int{1, 3}, 0, 1, nil)', go)
        self.assertIn("func p1TLVBuild(", go)
        self.assertIn("\tvar tc p1TLVCache", go)


if __name__ == "__main__":
    unittest.main()
