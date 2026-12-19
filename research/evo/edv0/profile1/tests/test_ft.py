"""menu rev 4 (TEXT-1): the ft atom equals fable_dev's own text-group evaluation (m_text._ev, identity view), and adds nothing
when unused. Random atoms over random and text-like messages; no dev traffic is read (the 799-row parity is an envcheck)."""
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
import m_text  # noqa: E402,F401  (registers the t.* kinds in core.EXTRA)

from ft_convert import to_ft  # noqa: E402

PUNCT = b" =<>{}[]()\"':,;/\\.-_\n"


def texty(rnd, n):
    alphabet = b"abcXYZ019" + PUNCT + bytes([0, 7, 200])
    return bytes(rnd.choice(alphabet) for _ in range(n))


def nested(rnd, depth=0, deep=False):
    """Bracketed text with quotes and escapes, sometimes left unbalanced; deep: nesting up to 7 levels is common."""
    out = b""
    for _ in range(rnd.randrange(1, 4)):
        r = rnd.random()
        if r < (0.6 if deep else 0.3) and depth < (7 if deep else 4):
            o, c = rnd.choice([(b"{", b"}"), (b"[", b"]"), (b"<", b">"), (b"(", b")")])
            out += o + nested(rnd, depth + 1, deep) + (c if rnd.random() < 0.95 else b"")
        elif r < 0.5:
            out += b'"' + texty(rnd, rnd.randrange(0, 5)).replace(b'"', b"") + (b'\\"' if rnd.random() < 0.2 else b"") + b'"'
        elif r < 0.6:
            out += rnd.choice([b":", b"=", b",", b" "])
        else:
            out += texty(rnd, rnd.randrange(0, 6))
    return out


def rand_cfg(rnd):
    pairs = rnd.choice([b"", b"{}", b"{}[]", b"<>", b" =<>", b"()[]{}"])
    q = rnd.choice([-1, -1, 34, 39])
    e = rnd.choice([-1, -1, 92]) if q >= 0 else -1
    return (pairs, q, e)


def subset(rnd, pool, k):
    pool = list(pool)
    return frozenset(rnd.sample(pool, min(k, len(pool))))


def rand_atom(rnd, sample):
    """A Fable text atom (tuple form) with parameters drawn from a sample message, so that it often holds."""
    v = ("id", 0)
    k = rnd.choice(list(m_text.KINDS))
    cfg = rand_cfg(rnd)
    sb = sample or b"a"
    tok = bytes([rnd.choice(sb)])
    if k == "t.pmin":
        return (k, v, rnd.randrange(0, 17))
    if k == "t.cls":
        return (k, v, frozenset(sb.translate(C._FT_CLS)) | subset(rnd, b"Aa0 pwzch", 2))
    if k == "t.alpha":
        return (k, v, frozenset(sb) | subset(rnd, range(256), 3))
    if k == "t.end":
        return (k, v, sb[len(sb) - rnd.randrange(0, 3):] if rnd.random() < 0.7 else b"zz")
    if k in ("t.tcnt", "t.cset"):
        return (k, v, tok, frozenset({sb.count(tok), rnd.randrange(0, 4)}))
    if k == "t.cmin":
        return (k, v, tok, rnd.randrange(0, 4))
    if k == "t.tok1":
        t = m_text._tok1(sb, tok) or b""
        low = rnd.randrange(2)
        return (k, v, tok, low, frozenset({t.lower() if low else t, b"x"}))
    if k == "t.shp1":
        t = m_text._tok1(sb, tok) or b""
        return (k, v, tok, frozenset({m_text._shape(t), b"a0"}))
    if k in ("t.b", "t.e"):
        return (k, v, rnd.randrange(0, 8), frozenset(sb) if rnd.random() < 0.5 else subset(rnd, range(256), 5))
    if k in ("t.bc", "t.ec"):
        return (k, v, rnd.randrange(0, 8), subset(rnd, b"Aa0 pwzch", rnd.randrange(1, 5)))
    if k == "t.plen":
        return (k, v, rnd.randrange(0, 10))
    if k == "t.bal" or k == "t.top":
        return (k, v, cfg)
    if k == "t.ngrp":
        return (k, v, cfg, frozenset({0, 1, 2, rnd.randrange(0, 6)}))
    if k == "t.out":
        st = m_text.struct(sb, cfg)
        return (k, v, cfg, (st[2] if st else frozenset()) | subset(rnd, list(range(257)), 2))
    if k in ("t.dmax", "t.dmin"):
        return (k, v, cfg, rnd.randrange(0, 8))
    if k == "t.keys":
        cfg = (cfg[0] or b"{}", 34, cfg[2])
        ks = m_text.keysets(sb, cfg, 58)
        return (k, v, cfg, 58, rnd.choice([1, 2]), (ks[0] | ks[1]) if ks else frozenset({"a"}))
    if k == "t.upunct":
        return (k, v, cfg, (m_text._upunct(sb, cfg) or frozenset()) | subset(rnd, PUNCT, 2))
    if k == "t.ushape":
        return (k, v, cfg, (m_text._ushape(sb, cfg) or frozenset()) | frozenset({"a0"}))
    if k == "t.uword":
        return (k, v, cfg, (m_text._uword(sb, cfg) or frozenset()) | frozenset({"abc"}))
    if k == "t.bigram":
        return (k, v, cfg, m_text._bigram(sb, cfg) or frozenset({"aa"}))
    raise AssertionError(k)


class Parity(unittest.TestCase):
    def test_ft_equals_fable_on_random_atoms(self):
        rnd = random.Random(20261219)
        seen, agree = set(), 0
        for _ in range(2500):
            sample = nested(rnd, deep=rnd.random() < .3) if rnd.random() < 0.7 else texty(rnd, rnd.randrange(0, 20))
            a = rand_atom(rnd, sample)
            ft = C._atom(to_ft(a))
            seen.add(a[0])
            msgs = [sample, sample[:-1], sample + b"}", nested(rnd), nested(rnd, deep=True), texty(rnd, rnd.randrange(0, 12)), b"", bytes([200, 0])]
            for m in msgs:
                want = core.holds(a, m, "udp")
                self.assertEqual(C.ft_holds(ft, m), want, (a, m))
                agree += 1
        self.assertEqual(seen, set(m_text.KINDS))
        self.assertGreater(agree, 10000)

    def test_canonical_and_refusals(self):
        a = C._atom({"a": "ft", "k": "cls", "vs": [112, 97, 97]})
        self.assertEqual(a, {"a": "ft", "k": "cls", "vs": [97, 112]})
        for bad in ({"a": "ft", "k": "nope"}, {"a": "ft", "k": "cls", "vs": [ord("Q")]},
                    {"a": "ft", "k": "keys", "pairs": "7b7d", "q": -1, "sep": 58, "lvl": 1, "toks": []},
                    {"a": "ft", "k": "bal", "pairs": "7b"}, {"a": "ft", "k": "pmin", "n": 17}):
            with self.assertRaises(C.ProfileError):
                C._atom(bad)

    def test_tcp_needs_a_lenfield(self):
        p = {"schema": "profile/1", "label": "t", "clauses": [{"transport": "tcp", "atoms": [{"a": "ft", "k": "pmin", "n": 16}]}]}
        with self.assertRaises(C.ProfileError):
            C.canonical(p)
        p["clauses"][0]["atoms"].append({"a": "lenfield", "o": 0, "w": 1, "c": 0})
        C.canonical(p)

    def test_profile_matches_with_ft(self):
        p = C.canonical({"schema": "profile/1", "label": "t", "clauses": [{"transport": "udp", "atoms": [
            {"a": "ft", "k": "bal", "pairs": "7b7d", "q": 34, "e": 92}, {"a": "ft", "k": "pmin", "n": 16}]}]})
        self.assertTrue(C.matches(p, "udp", b'{"a":{"b":"}"}}'))
        self.assertFalse(C.matches(p, "udp", b'{"a":{"b":1}'))
        self.assertFalse(C.matches(p, "udp", b'{"a":1}\x00'))

    def test_profiles_without_ft_keep_their_bytes(self):
        p = {"schema": "profile/1", "label": "t", "clauses": [{"transport": "udp", "atoms": [{"a": "len_ge", "n": 4}]}]}
        self.assertEqual(json.dumps(C.canonical(p), sort_keys=True),
                         '{"clauses": [{"atoms": [{"a": "len_ge", "n": 4}], "transport": "udp"}], "entrant": "", '
                         '"label": "t", "lookup": [], "schema": "profile/1"}')
        self.assertNotIn("ft_atoms", C.cost_bound(C.canonical(p)))
        p["clauses"][0]["atoms"].append({"a": "ft", "k": "bal", "pairs": "7b7d"})
        cb = C.cost_bound(C.canonical(p))
        self.assertEqual(cb["ft_atoms"], 1)
        self.assertEqual(cb["fixed_atoms"], 1)
        self.assertGreaterEqual(cb["byte_visits_per_evaluation"], 4 * 65536)

    def test_helper_only_when_used(self):
        base = {"schema": "profile/1", "label": "t", "clauses": [{"transport": "udp", "atoms": [{"a": "len_ge", "n": 4}]}]}
        self.assertNotIn("p1FT", C.render([C.canonical(base)], {})[0])
        base["clauses"][0]["atoms"].append({"a": "ft", "k": "plen", "n": 3})
        go = C.render([C.canonical(base)], {})[0]
        self.assertIn('p1FT(d, "plen", 0, 3, "", nil, nil, nil, false, "", -1, -1, 0, 0)', go)
        self.assertIn("func p1FTStruct(", go)


if __name__ == "__main__":
    unittest.main()
