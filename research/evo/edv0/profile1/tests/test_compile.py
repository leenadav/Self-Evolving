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


class JSAtom(unittest.TestCase):
    """Menu rev 3 js atom: validation, reference semantics, the shared fitting rule and the default-path guarantee."""

    @staticmethod
    def js(**kw):
        return C._atom(dict({"a": "js", "t": "id", "s": 0}, **kw))

    def test_validation(self):
        for bad in ({}, {"depth": 65}, {"num": 0}, {"top": []}, {"top": ["int"]}, {"keys_hex": []}, {"keys_hex": ["AB"]},
                    {"keys_hex": ["00" * 65]}, {"keys_hex": ["%02x" % i for i in range(65)]}, {"t": "rot13", "depth": 1}):
            with self.assertRaises(C.ProfileError, msg=bad):
                C._atom(dict({"a": "js", "t": "id", "s": 0}, **bad))
        a = self.js(top=["string", "array", "string"], keys_hex=["62", "61"], depth=2)
        self.assertEqual((a["top"], a["keys_hex"], a["k"]), (["array", "string"], ["61", "62"], 0))

    def test_semantics(self):
        d = b'{"a": 1, "b\\n": [true, {"c": null}], "d": "x"}'
        self.assertTrue(C.js_holds(self.js(depth=3), d))
        self.assertFalse(C.js_holds(self.js(depth=2), d))
        self.assertTrue(C.js_holds(self.js(num=1), d))
        self.assertFalse(C.js_holds(self.js(num=1), b'{"a": 10}'))
        self.assertTrue(C.js_holds(self.js(top=["array", "number", "string"]), d))
        self.assertFalse(C.js_holds(self.js(top=["number", "string"]), d))  # top-level array value; nested values do not count
        raw = ["61", b"b\\n".hex(), "64"]  # the key token's raw bytes, escape NOT decoded
        self.assertTrue(C.js_holds(self.js(keys_hex=raw), d))
        self.assertFalse(C.js_holds(self.js(keys_hex=["61", b"b\n".hex(), "64"]), d))
        self.assertFalse(C.js_holds(self.js(keys_hex=raw), b'{"a": 1, "e": 2}'))
        self.assertTrue(C.js_holds(self.js(keys_hex=["61"]), b'{"a": {"z": 1}}'))  # nested keys do not count
        self.assertFalse(C.js_holds(self.js(top=["number"]), b"[1]"))  # top / keys need an object
        self.assertFalse(C.js_holds(self.js(depth=9), b'{"x": NaN}'))  # strict json first, exactly tv json
        self.assertFalse(C.js_holds(self.js(depth=9), b'{"a":1} x'))
        self.assertTrue(C.js_holds(self.js(depth=0), b"12"))
        self.assertTrue(C.js_holds(C._atom({"a": "js", "t": "xor", "k": 0x5A, "s": 2, "depth": 1}),
                                   b"\x00\x00" + bytes(b ^ 0x5A for b in b'{"a":1}')))

    def test_lenient_mode(self):
        nan = b'{"a": NaN, "b": -Infinity}'
        self.assertFalse(C.js_holds(self.js(depth=1), nan))  # strict (default) = tv json: NaN refused
        self.assertTrue(C.js_holds(self.js(depth=1, mode="lenient"), nan))
        self.assertTrue(C.js_holds(self.js(top=["number"], mode="lenient"), nan))  # the literals are number tokens
        self.assertFalse(C.js_holds(self.js(num=8, mode="lenient"), nan))  # -Infinity is 9 bytes
        self.assertTrue(C.js_holds(self.js(num=9, mode="lenient"), nan))
        self.assertFalse(C.js_holds(self.js(depth=1, mode="lenient"), b'{"a": nan}'))
        self.assertFalse(C.js_holds(self.js(depth=1, mode="lenient"), b'{"a": "\xff"}'))  # valid UTF-8 still required
        self.assertNotIn("mode", self.js(depth=1, mode="strict"))  # strict is the default and never written
        self.assertEqual(self.js(depth=1, mode="lenient")["mode"], "lenient")
        with self.assertRaises(C.ProfileError):
            self.js(depth=1, mode="loose")
        f = C.fit_js([nan, b'{"a": 1}'])
        self.assertTrue(all(C.js_holds(self.js(mode="lenient", **f), x) for x in (nan, b'{"a": 1}')))

    def test_offer_rule(self):
        pos = [b'{"op": 1, "id": "a"}', b'{"op": 22}']
        a = C.offer_js(pos)
        self.assertEqual((a["t"], a["s"], a.get("mode")), ("id", 0, None))  # strict first, first menu setting
        self.assertEqual(a["keys_hex"], ["6964", "6f70"])
        nan = pos + [b'{"op": NaN}']
        a = C.offer_js(nan)
        self.assertEqual((a["t"], a["mode"]), ("id", "lenient"))  # strict fails on one positive under every setting
        self.assertTrue(all(C.js_holds(a, d) for d in nan))
        x = [bytes(b ^ 7 for b in d) for d in pos]
        a = C.offer_js(x)
        self.assertEqual((a["t"], a["k"]), ("xor", 7))  # menu order: id fails, then xor 0..255
        a = C.offer_js([b"\x00\x00" + d for d in pos], starts=(2, 0))
        self.assertEqual(a["s"], 2)
        # a strict-valid setting LATER in the menu beats an EARLIER setting that is only lenient-valid: b' [NaN] ' is lenient JSON
        # under id (the first setting) but strict JSON (the string "YLcL_") only under xor 2
        crafted = [b" [NaN] "]
        self.assertIsNotNone(C.offer_js(crafted, settings=[("id", 0)]))  # id alone: lenient-valid
        self.assertEqual(C.offer_js(crafted, settings=[("id", 0)])["mode"], "lenient")
        a = C.offer_js(crafted)
        self.assertEqual((a["t"], a["k"], a.get("mode")), ("xor", 2, None))
        self.assertTrue(C.js_holds(a, crafted[0]))
        self.assertIsNone(C.offer_js([b"\xff\xfe", b"zz"]))
        self.assertIsNone(C.offer_js(pos, settings=[("base64", 0)]))
        self.assertEqual(len(C.menu_settings()), 1 + 256 + 256 + 3)

    def test_js_implies_tv_json(self):
        rnd = random.Random(5)
        docs = [b'{"a":[1,2]}', b"[]", b'{"k":"\xc3\xa9"}', b'{"x": NaN}', b"\xff{}", b'"s"', b'{"a":{"b":{"c":1}}}']
        for d in docs + [bytes(rnd.randrange(256) for _ in range(rnd.randrange(12))) for _ in range(200)]:
            if C.js_holds(self.js(depth=64), d):
                self.assertTrue(C.atom_holds(C._atom({"a": "tv", "t": "id", "s": 0, "v": "json"}), d), d)

    def test_fit_js(self):
        xs = [b'{"op": 1, "id": "a"}', b'{"op": 123, "x": [1, {"y": 2}]}']
        f = C.fit_js(xs)
        self.assertEqual(f, {"depth": 3, "num": 3, "max_len": 31, "max_numbers": 3, "top": ["array", "number", "string"],
                             "keys_hex": ["6964", "6f70", "78"]})
        a = self.js(**f)
        self.assertTrue(all(C.js_holds(a, x) for x in xs))  # fitted limits hold on every positive
        self.assertNotIn("top", C.fit_js([b"{}", b"[1]"]))  # not every positive is an object
        self.assertNotIn("num", C.fit_js([b'{"a": true}']))
        big = [b'{"a": %s}' % (b"1" * 4097), b'{"a": 1}']
        self.assertNotIn("num", C.fit_js(big))  # over the cap: omitted, not clamped, so the fitted atom holds on every positive
        self.assertTrue(all(C.js_holds(self.js(**C.fit_js(big)), x) for x in big))
        self.assertEqual(C.fit_js([b'{"a": %s}' % (b"1" * 4096)])["num"], 4096)
        self.assertNotIn("keys_hex", C.fit_js([b'{"%s": 1}' % (b"k" * 65)]))  # a key over the cap: omitted, not truncated
        self.assertNotIn("keys_hex", C.fit_js([("{%s}" % ",".join('"k%d":1' % i for i in range(65))).encode()]))
        self.assertIsNone(C.fit_js([]))

    def test_size_bound(self):
        # max_len / max_numbers: fitted as the positives' maxima, never clamped; a strict document inside every other limit but
        # larger than every positive is refused (the case that motivated the bound; selected after a dev stub-holdout read)
        xs = [b'{"a": [1, 2], "b": "x"}', b'{"a": [3], "b": "yy"}']
        f = C.fit_js(xs)
        self.assertEqual((f["max_len"], f["max_numbers"]), (23, 2))
        a = self.js(**f)
        self.assertTrue(all(C.js_holds(a, x) for x in xs))
        self.assertFalse(C.js_holds(a, b'{"a": [1, 2, 3], "b": "x"}'))  # one more number (also longer)
        self.assertFalse(C.js_holds(a, b'{"a": [1, 2], "b": "xxxx"}'))  # same numbers, longer
        self.assertTrue(C.js_holds(self.js(depth=2, max_numbers=2), b'{"a": [1, 2], "b": "xxxx"}'))
        self.assertFalse(C.js_holds(self.js(depth=2, max_numbers=1), b'{"a": [1, 2]}'))
        self.assertTrue(C.js_holds(self.js(depth=2, max_len=13), b'{"a": [1, 2]}'))
        self.assertFalse(C.js_holds(self.js(depth=2, max_len=12), b'{"a": [1, 2]}'))
        lx = [b'{"a": NaN, "b": [Infinity, -Infinity]}']  # lenient literals count as number tokens
        self.assertEqual(C.fit_js(lx)["max_numbers"], 3)
        self.assertNotIn("max_numbers", C.fit_js([b'{"a": true}']))
        big = [b"[" + b" " * (C.JS_MAX_LEN - 1) + b"]"]
        self.assertNotIn("max_len", C.fit_js(big))  # over the cap: omitted, not clamped
        self.assertEqual(C.fit_js([big[0][1:]])["max_len"], C.JS_MAX_LEN)
        for bad in ({"max_len": 0}, {"max_len": C.JS_MAX_LEN + 1}, {"max_numbers": 0}, {"max_numbers": C.JS_MAX_NUMBERS + 1}):
            with self.assertRaises(C.ProfileError):
                C._atom(dict({"a": "js", "t": "id", "s": 0}, **bad))
        self.assertEqual(C._atom({"a": "js", "t": "id", "s": 0, "max_len": 5})["max_len"], 5)  # a size bound alone is a limit

    def test_keys_hex_order_is_byte_order(self):
        rnd = random.Random(9)  # the Go helper binary-searches keys in canonical (hex-sorted) order
        for _ in range(200):
            ks = [bytes(rnd.randrange(256) for _ in range(rnd.randrange(0, 5))) for _ in range(rnd.randrange(1, 9))]
            self.assertEqual([bytes.fromhex(h) for h in sorted({k.hex() for k in ks})], sorted(set(ks)))

    def test_cost_and_caps(self):
        p = C.canonical({"schema": "profile/1", "label": "t-js", "clauses": [
            {"transport": "udp", "atoms": [self.js(depth=1), self.js(keys_hex=["61"])]}]})
        c = C.cost_bound(p)
        self.assertEqual((c["decode_atoms"], c["js_atoms"]), (2, 2))
        self.assertNotIn("js_atoms", C.cost_bound(C.canonical(UDP)))  # default report bytes unchanged
        self.assertEqual(c["byte_visits_per_evaluation"], 2 * 2 * 65536 + (1 + 8) * 65536)
        with self.assertRaises(C.ProfileError):  # js counts toward the 16 decode atoms
            C.canonical({"schema": "profile/1", "label": "t-js", "clauses": [
                {"transport": "udp", "atoms": [self.js(depth=i % 64 + 1, num=i + 1) for i in range(17)]}]})
        with self.assertRaises(C.ProfileError):  # a TCP clause needs a frame, as for every decode atom
            C.canonical({"schema": "profile/1", "label": "t-js", "clauses": [{"transport": "tcp", "atoms": [self.js(depth=1)]}]})

    def test_helper_only_when_used(self):
        tmp = tempfile.mkdtemp()
        try:
            t = os.path.join(tmp, "a")
            C._toy_tree(t)
            C.apply(t, [UDP])
            with open(os.path.join(t, C.FRAMED)) as f:
                self.assertNotIn("func p1JS(", f.read())
            t = os.path.join(tmp, "b")
            C._toy_tree(t)
            js = C.canonical({"schema": "profile/1", "label": "t-js", "clauses": [
                {"transport": "udp", "atoms": [self.js(depth=2, keys_hex=["61", "62"], top=["number"])]}]})
            C.apply(t, [js])
            with open(os.path.join(t, C.FRAMED)) as f:
                go = f.read()
            self.assertIn('p1JS(d, 0, "id", 0, 2, -1, -1, -1, 8, []string{"\\x61", "\\x62"})', go)
            self.assertIn("func p1JS(", go)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
