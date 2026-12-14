"""profile/1 compiler: validation, canonical form, reference semantics and Go rendering (no Go build; verify.py does that)."""
import json
import os
import random
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import compile as C  # noqa: E402

UDP = {"schema": "profile/1", "label": "t-udp", "clauses": [
    {"transport": "udp", "atoms": [{"a": "len_ge", "n": 4}, {"a": "in", "at": "end", "o": 0, "w": 2, "e": "le", "vs": [7, 9]},
                                   {"a": "range", "at": "start", "o": 0, "w": 1, "lo": 1, "hi": 3}]}]}


class Canonical(unittest.TestCase):
    def test_order_and_duplicates_do_not_matter(self):
        p = json.loads(json.dumps(UDP))
        p["clauses"][0]["atoms"] = list(reversed(p["clauses"][0]["atoms"])) + [p["clauses"][0]["atoms"][0]]
        self.assertEqual(C.canonical(p), C.canonical(UDP))
        self.assertEqual(C.sha256_profile(p), C.sha256_profile(UDP))

    def test_refusals(self):
        for bad in ({"schema": "profile/2", "label": "x", "clauses": []},
                    {"schema": "profile/1", "label": "x", "clauses": [{"transport": "udp", "atoms": [{"a": "eq", "o": 64, "v": 1}]}]},
                    {"schema": "profile/1", "label": "x", "clauses": [{"transport": "udp", "atoms": [{"a": "eq", "o": 0, "w": 1, "v": 256}]}]},
                    {"schema": "profile/1", "label": "x", "clauses": [{"transport": "udp", "atoms": [{"a": "bytes", "o": 0, "hex": "ABCD"}]}]},
                    {"schema": "profile/1", "label": "x", "clauses": [{"transport": "tcp", "atoms": [{"a": "eq", "at": "end", "o": 0, "v": 1}]}]},
                    {"schema": "profile/1", "label": "x", "lookup": [{"transport": "tcp", "hex": "00", "near": 1}]}):
            with self.assertRaises(C.ProfileError):
                C.canonical(bad)


class Semantics(unittest.TestCase):
    def test_end_anchored_and_range(self):
        p = C.canonical(UDP)
        self.assertTrue(C.matches(p, "udp", bytes([2, 0, 0, 7, 0])))
        self.assertFalse(C.matches(p, "udp", bytes([4, 0, 0, 7, 0])))
        self.assertFalse(C.matches(p, "udp", bytes([2, 0, 0, 8, 0])))
        self.assertFalse(C.matches(p, "tcp", bytes([2, 0, 0, 7, 0])))

    def test_tcp_sees_the_frame(self):
        p = C.canonical({"schema": "profile/1", "label": "t-tcp", "clauses": [{"transport": "tcp", "atoms": [
            {"a": "lenfield", "o": 0, "w": 1, "c": 0}, {"a": "eq", "at": "end", "o": 0, "w": 1, "v": 0xee}]}]})
        self.assertTrue(C.matches(p, "tcp", bytes([3, 1, 0xee, 9, 9])))  # frame is 3 bytes, the rest is the next message
        self.assertFalse(C.matches(p, "tcp", bytes([6, 1, 0xee])))  # shorter than its frame

    def test_tcp_units_frame_independently(self):
        p = C.canonical({"schema": "profile/1", "label": "t-tcp", "clauses": [
            {"transport": "tcp", "atoms": [{"a": "bytes", "at": "start", "o": 0, "hex": "aa"}]},
            {"transport": "tcp", "atoms": [{"a": "bytes", "at": "start", "o": 0, "hex": "bb"}, {"a": "eq", "at": "start", "o": 9, "v": 1}]}],
            "lookup": [{"transport": "tcp", "hex": "0102030405", "near": 2}]})
        self.assertTrue(C.matches(p, "tcp", b"\xaa"))  # a short clause needs only its own byte
        self.assertFalse(C.matches(p, "tcp", b"\xbb" + bytes(5)))  # the longer clause's frame has not arrived
        self.assertTrue(C.matches(p, "tcp", b"\xbb" + bytes(8) + b"\x01"))
        self.assertTrue(C.matches(p, "tcp", bytes([1, 2, 9, 4, 5, 77])))  # lookup frame = its length; NEAR on it
        self.assertFalse(C.matches(p, "tcp", bytes([1, 2, 3, 4])))  # shorter than the entry

    def test_tcp_lookup_is_cut_to_the_lookahead_udp_is_not(self):
        long = bytes(range(40))
        p = C.canonical({"schema": "profile/1", "label": "t-lk", "lookup": [
            {"transport": "tcp", "hex": long.hex(), "near": 0}, {"transport": "udp", "hex": long.hex(), "near": 0}]})
        self.assertTrue(C.matches(p, "tcp", long[:24]))  # decided on the 24-byte lookahead; never waits for byte 25
        self.assertTrue(C.matches(p, "tcp", long[:24] + b"zz"))
        self.assertFalse(C.matches(p, "tcp", long[:23]))
        self.assertFalse(C.matches(p, "udp", long[:24]))  # a UDP entry is the whole datagram
        self.assertTrue(C.matches(p, "udp", long))
        go = C.render([p], {})[0]  # framed text
        self.assertIn("\\x17\"", go.split("TLookup")[1].split("}")[0])  # TCP entry ends at byte 23
        self.assertNotIn("\\x18", go.split("TLookup")[1].split("}")[0])

    def test_tv_atom_menu_semantics(self):
        import base64
        import zlib

        def tv(t, v, d, k=0, s=0, **kw):
            return C.atom_holds(C._atom(dict({"a": "tv", "t": t, "k": k, "s": s, "v": v}, **kw)), d)
        doc = b'{"a": [1, "x"]}'
        self.assertTrue(tv("id", "json", doc))
        self.assertFalse(tv("id", "json", b'{"a": NaN}'))  # strict JSON for tv (the plain json atom allows NaN)
        self.assertFalse(tv("id", "json", b'"\xff"'))  # not UTF-8
        self.assertTrue(tv("xor", "json", bytes(b ^ 7 for b in doc), k=7))
        self.assertTrue(tv("base64", "json", base64.b64encode(doc)))
        self.assertTrue(tv("base64", "json", base64.b64encode(doc).rstrip(b"=")))  # padding optional
        self.assertFalse(tv("base64", "json", base64.b64encode(doc) + b"\n"))  # no whitespace
        self.assertTrue(tv("zlib", "printable_balanced", zlib.compress(b"(a [b] {c})")))
        self.assertFalse(tv("zlib", "printable_balanced", zlib.compress(b"(a [b] {c})") + b"\x00"))  # trailing byte
        self.assertFalse(tv("zlib", "printable_balanced", zlib.compress(b"(" * 40000 + b")" * 40000)))  # over the 64 KiB cap
        self.assertFalse(tv("id", "printable_balanced", b"(a[b)]"))
        self.assertTrue(tv("id", "const_run", b"\x00\x01HELLO", s=2, hex=b"HEL".hex()))
        self.assertFalse(tv("id", "const_run", b"\x00", s=2, hex=b"H".hex()))  # start past the end
        with self.assertRaises(C.ProfileError):  # a TCP clause needs a lenfield frame to decode the message
            C.canonical({"schema": "profile/1", "label": "x", "clauses": [
                {"transport": "tcp", "atoms": [{"a": "tv", "t": "id", "v": "json"}]}]})
        p = C.canonical({"schema": "profile/1", "label": "x", "clauses": [
            {"transport": "udp", "atoms": [{"a": "tv", "t": "zlib", "v": "json"}]}]})
        self.assertIn('p1TV(d, 0, "zlib", 0, "json", 0, "")', C.render([p], {})[0])
        self.assertEqual(C.cost_bound(p)["byte_visits_per_evaluation"], 65536 + 2 * 65536)

    def test_levenshtein_band_matches_full_dp(self):
        def full(a, b):
            prev = list(range(len(b) + 1))
            for i in range(1, len(a) + 1):
                cur = [i] + [0] * len(b)
                for j in range(1, len(b) + 1):
                    cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
                prev = cur
            return prev[-1]
        rnd = random.Random(11)
        for _ in range(2000):
            a = bytes(rnd.randrange(3) for _ in range(rnd.randrange(0, 7)))
            b = bytes(rnd.randrange(3) for _ in range(rnd.randrange(0, 7)))
            self.assertEqual(C.levenshtein_le2(a, b), full(a, b) <= 2, (a, b))

    def test_json_agrees_with_stdlib(self):
        rnd = random.Random(5)
        atoms = ['1', '-0.5', '2e3', '"a"', '"\\u0041"', 'true', 'null', '[]', '{}', '01', '1.', '"\\x"', ',', ':', '[', '{', '"']
        for _ in range(3000):
            text = "".join(rnd.choice(atoms) for _ in range(rnd.randrange(1, 6)))
            try:
                json.loads(text)
                want = True
            except ValueError:
                want = False
            self.assertEqual(C.is_json(text.encode()), want, text)


class Rendering(unittest.TestCase):
    def test_atoms_render(self):
        self.assertEqual(C.go_atom({"a": "eq", "at": "end", "o": 2, "w": 2, "e": "le", "v": 5}), "p1Eq(p1Get(d, false, 2, 2, false), 5)")
        self.assertEqual(C.go_atom({"a": "bytes", "at": "start", "o": 1, "hex": "0aff"}), 'p1Bytes(d, true, 1, "\\x0a\\xff")')
        self.assertEqual(C.go_atom({"a": "lenfield", "o": 8, "w": 4, "e": "be", "c": 12}), "p1LenField(d, 8, 4, true, 12)")

    def test_dispatch_table_and_first_bytes(self):
        text = ('var firstByte = func() [256]string {\n\tfor _, b := range []byte("AB") {\n\t}\n'
                '\tfor b, family := range map[byte]string{0xc0: "x", 5: "y"} {\n\t}\n\tfor _, b := range []byte{0, 0x81} {\n\t}\n}()\n')
        t = C.dispatch_table(text)
        self.assertEqual(t, {65: "text", 66: "text", 0xc0: "x", 5: "y", 0: "ambiguous", 0x81: "ambiguous"})
        c = {"transport": "tcp", "atoms": [{"a": "mask", "at": "start", "o": 0, "w": 1, "e": "be", "m": 0xfe, "v": 0xc0}]}
        self.assertEqual(C.first_bytes(c), [0xc0, 0xc1])

    def test_deterministic_and_label_only(self):
        tmp = tempfile.mkdtemp()
        try:
            outs = []
            for k in ("a", "b"):
                t = os.path.join(tmp, k)
                C._toy_tree(t)
                C.apply(t, [UDP])
                outs.append(open(os.path.join(t, C.FRAMED)).read())
            self.assertEqual(outs[0], outs[1])
            self.assertEqual(outs[0].count("t-udp"), outs[0].count('"t-udp"'))
        finally:
            shutil.rmtree(tmp)

    def test_code_only_writes_no_pack_or_catalog(self):
        tmp = tempfile.mkdtemp()
        try:
            t = os.path.join(tmp, "a")
            C._toy_tree(t)
            before = {rel: open(os.path.join(t, rel)).read() for rel in (C.PACK, C.CATALOG)}
            rep = C.apply(t, [UDP], catalog=False)
            self.assertEqual({rel: open(os.path.join(t, rel)).read() for rel in (C.PACK, C.CATALOG)}, before)
            self.assertEqual(rep["labels"][0]["catalog"], "code-only: not written")
            self.assertNotIn(C.PACK, rep["touched"])
            self.assertNotIn(C.CATALOG, rep["touched"])
            u = os.path.join(tmp, "b")   # the default still adds the minimal entry
            C._toy_tree(u)
            self.assertTrue(C.apply(u, [UDP])["labels"][0]["catalog"].startswith("minimal entry added"))
            self.assertEqual(open(os.path.join(t, C.FRAMED)).read(), open(os.path.join(u, C.FRAMED)).read())
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
