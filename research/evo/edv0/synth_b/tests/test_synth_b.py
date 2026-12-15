"""SYNTH-B: learner invariants and the Python <-> Go rendering of every predicate kind (no Go build here; devcheck.py
builds on the pinned Go)."""
import json
import os
import random
import sys
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import emit_go  # noqa: E402
import learn  # noqa: E402


class JsonGrammar(unittest.TestCase):
    def test_agrees_with_stdlib_on_random_documents(self):
        rnd = random.Random(5)
        atoms = ['1', '-0.5', '2e3', '"a"', '"\\u0041"', 'true', 'null', '[]', '{}', '01', '1.', '"\\x"', ',', ':', '[', '{', '"']
        for _ in range(3000):
            text = "".join(rnd.choice(atoms) for _ in range(rnd.randrange(1, 6)))
            try:
                json.loads(text)
                want = True
            except ValueError:
                want = False
            self.assertEqual(learn.is_json(text.encode()), want, text)

    def test_nan_literals_and_depth(self):
        self.assertTrue(learn.is_json(b'{"a":NaN,"b":-Infinity}'))
        self.assertTrue(learn.is_json(b"[" * 64 + b"]" * 64))
        self.assertFalse(learn.is_json(b"[" * 65 + b"]" * 65))


class Learner(unittest.TestCase):
    def setUp(self):
        self.rows = learn._synthetic()

    def test_policies_are_consistent_on_training_rows(self):
        for pol in ("full", "core", "minimal"):
            prof = learn.profile(self.rows, "fam", pol)
            self.assertEqual(prof["train"]["uncovered"], 0)
            for r in self.rows:
                self.assertEqual(learn.predict(prof, r), r["label"] == "fam", pol)

    def test_renamed_labels_do_not_change_the_rules(self):
        renamed = [dict(r, label={"fam": "zz-1", "other": "qq-2"}[r["label"]]) for r in self.rows]
        self.assertEqual(learn.profile(renamed, "zz-1")["rules"], learn.profile(self.rows, "fam")["rules"])

    def test_another_family_is_never_tolerated(self):
        rows = list(self.rows)
        twin = next(r for r in rows if r["label"] == "fam")
        rows.append(dict(twin, label="other-family"))
        prof = learn.profile(rows, "fam")
        self.assertFalse(any(learn.predict(prof, r) for r in rows if r["label"] == "other-family"))


class GoRendering(unittest.TestCase):
    def test_every_kind_renders(self):
        cases = [({"k": "minlen", "n": 5}, "len(d) >= 5"),
                 ({"k": "byte", "o": 7, "v": [1, 2]}, "len(d) > 7 && (d[7] == 0x01 || d[7] == 0x02)"),
                 ({"k": "bits", "o": 0, "m": 0xfe, "v": 0xc0}, "len(d) > 0 && d[0]&0xfe == 0xc0"),
                 ({"k": "lenfield", "o": 8, "w": 4, "e": "be", "c": 12},
                  "len(d) >= 12 && int(binary.BigEndian.Uint32(d[8:12])) == len(d)-12"),
                 ({"k": "lenfield", "o": 0, "w": 1, "e": "be", "c": 0}, "len(d) >= 1 && int(d[0]) == len(d)-0"),
                 ({"k": "text", "t": ["xor", 9]}, 'synthbText(synthbDecode(d, "xor", 9))'),
                 ({"k": "json", "t": ["id", 0]}, 'synthbJSON(synthbDecode(d, "id", 0))')]
        for p, want in cases:
            self.assertEqual(emit_go.go_pred(p), want)
        self.assertEqual(emit_go.go_pred({"k": "byte", "o": 3, "v": [9]}, minlen=4), "d[3] == 0x09")

    def test_tcp_rules_get_a_lookahead_prefix(self):
        prof = {"version": "v", "label": "s-fam", "train": {"positives": 2}, "rules": [
            {"transport": "tcp", "preds": [{"k": "minlen", "n": 40}, {"k": "byte", "o": 0, "v": [7]},
                                           {"k": "byte", "o": 30, "v": [1]},
                                           {"k": "lenfield", "o": 2, "w": 2, "e": "be", "c": 4}]}]}
        text, streams = emit_go.render_framed([prof])
        prefix = text.split("func synthbSFamPrefix0")[1].split("}")[0]
        self.assertIn("len(d) >= 24", prefix)
        self.assertIn("d[0] == 0x07", prefix)
        self.assertNotIn("d[30]", prefix)
        self.assertNotIn("binary", prefix)
        self.assertIn("int(binary.BigEndian.Uint16(h[2:4])) + 4", text)
        self.assertEqual(streams, [("s-fam", "SFam")])


class SharedMenu(unittest.TestCase):
    def test_menu_finds_a_compressed_json_body_and_emits_tv(self):
        import zlib
        rnd = random.Random(3)
        rows = []
        for i in range(12):
            body = zlib.compress(json.dumps({"id": i, "v": "x" * rnd.randrange(1, 9)}).encode())
            rows.append({"data": bytes([0x42, len(body)]) + body, "transport": "udp", "label": "fam"})
        for i in range(30):
            rows.append({"data": bytes([0x42, 10]) + bytes(rnd.randrange(256) for _ in range(10)), "transport": "udp",
                         "label": "other"})
        try:
            learn.configure(tolerance="0")
            prof = learn.profile(rows, "fam")
            tvs = [p for r in prof["rules"] for p in r["preds"] if p["k"] == "tv"]
            self.assertTrue(any(p["t"] == "zlib" and p["s"] == 2 for p in tvs), tvs)  # start = the length field's end
            self.assertTrue(all(learn.predict(prof, r) == (r["label"] == "fam") for r in rows))
            self.assertTrue(any("designer-knowledge menu" in x for x in prof["supplied"]))
            p1 = learn.to_profile1(prof)
            self.assertTrue(any(a["a"] == "tv" for c in p1["clauses"] for a in c["atoms"]))
            learn.configure(tolerance="0", library="own")
            own = learn.profile(rows, "fam")
            self.assertFalse(any(p["k"] == "tv" for r in own["rules"] for p in r["preds"]))
        finally:
            learn.configure()


class MenuSplit(unittest.TestCase):
    def test_one_unparseable_positive_does_not_drop_the_validator(self):
        """Entrant v2: with split byte+menu, the positives the strict-JSON validator accepts (9 of 10) form one rule that keeps
        the tv json atom; the NaN positive stays uncovered; no malformed negative is admitted."""
        def x(b):
            return bytes(c ^ 0x5A for c in b)
        keys = ["alpha", "bravo", "charlie", "delta", "echo", "fox", "golf", "hotel", "india"]
        rows = [{"data": x(json.dumps({k: {"get": i}}).encode()), "transport": "udp", "label": "fam"} for i, k in enumerate(keys)]
        rows.append({"data": x(b'{"juliet": {"get": NaN}}'), "transport": "udp", "label": "fam"})
        for k in keys:
            rows.append({"data": x(('{"%s": {"get": 1,}}' % k).encode()), "transport": "udp", "label": "!malformed"})
            rows.append({"data": x(('{"%s": {"get" 1}}  ' % k).encode()), "transport": "udp", "label": "!malformed"})
        try:
            learn.configure(tolerance="0", split="byte")
            v1 = learn.profile(rows, "fam")
            learn.configure(tolerance="0", split="byte+menu")
            v2 = learn.profile(rows, "fam")
            self.assertEqual(v2["train"]["uncovered"], 1)
            self.assertLess(v2["train"]["uncovered"], v1["train"]["uncovered"])
            self.assertTrue(any(p["k"] == "tv" and p["v"] == "json" for r in v2["rules"] for p in r["preds"]))
            for prof in (v1, v2):
                self.assertFalse(any(learn.predict(prof, r) for r in rows if r["label"] != "fam"))
            self.assertEqual(v2["settings"]["split"], "byte+menu")
        finally:
            learn.configure()

    def test_minority_validator_never_splits(self):
        rows = [{"data": b"ab", "transport": "udp", "label": "f"}] * 2 + [{"data": bytes([1, 2, 3]), "transport": "udp",
                                                                            "label": "f"}] * 3
        try:
            learn.configure(split="byte+menu")
            self.assertTrue(all(2 * len(s) > len(rows) for s in learn.menu_split_subsets(learn._dedupe(rows))))
        finally:
            learn.configure()


class JSAtom(unittest.TestCase):
    """--js on (menu rev 3): one js atom fitted by compile.fit_js, used only while tv json still admits a negative."""

    @staticmethod
    def rows():
        rows = [{"data": json.dumps({"op": i, "id": "a" * (i % 4 + 1)}).encode(), "transport": "udp", "label": "fam"}
                for i in range(12)]
        # well-formed JSON negatives with the positives' exact prefix: an unknown top-level key, or a nested value
        rows += [{"data": json.dumps({"op": i, "id": "a" * (i % 4 + 1), "zz": 1}).encode(), "transport": "udp",
                  "label": "!malformed"} for i in range(6)]
        rows += [{"data": json.dumps({"op": i, "id": ["a"]}).encode(), "transport": "udp", "label": "!malformed"} for i in range(6)]
        return rows

    def test_js_separates_well_formed_json_negatives_at_tol_0(self):
        rows = self.rows()
        try:
            learn.configure(tolerance="0")
            off = learn.profile(rows, "fam")
            learn.configure(tolerance="0", js="on")
            on = learn.profile(rows, "fam")
            self.assertEqual(on["train"]["uncovered"], 0)
            self.assertGreater(off["train"]["uncovered"], 0)
            self.assertTrue(all(learn.predict(on, r) == (r["label"] == "fam") for r in rows))  # '!' rows moved: 0
            js = [p for r in on["rules"] for p in r["preds"] if p["k"] == "js"]
            self.assertEqual(len(js), 1)
            self.assertEqual(js[0]["keys_hex"], ["6964", "6f70"])
            self.assertTrue(any("menu rev 3" in x for x in on["supplied"]))
            atoms = [a for c in learn.to_profile1(on)["clauses"] for a in c["atoms"] if a["a"] == "js"]
            P = learn._p1()
            prof1 = P.canonical(dict(learn.to_profile1(on), lookup=[]))
            self.assertEqual(len(atoms), 1)
            self.assertTrue(all(P.matches(prof1, "udp", r["data"]) == (r["label"] == "fam") for r in rows))
        finally:
            learn.configure()

    def test_lenient_js_when_one_positive_has_nan(self):
        rows = self.rows()
        rows[0] = {"data": b'{"op": NaN, "id": "a"}', "transport": "udp", "label": "fam"}
        try:
            learn.configure(tolerance="0", js="on")
            prof = learn.profile(rows, "fam")
            js = [p for r in prof["rules"] for p in r["preds"] if p["k"] == "js"]
            self.assertEqual(prof["train"]["uncovered"], 0)
            self.assertTrue(js and all(p.get("mode") == "lenient" for p in js), js)
            self.assertTrue(all(learn.predict(prof, r) == (r["label"] == "fam") for r in rows))
            atoms = [a for c in learn.to_profile1(prof)["clauses"] for a in c["atoms"] if a["a"] == "js"]
            self.assertEqual(atoms[0]["mode"], "lenient")
        finally:
            learn.configure()

    def test_js_carries_every_offered_limit(self):
        # the learner passes on EVERY limit compile.offer_js / fit_js sets (incl. the size bound), not a fixed subset
        rows = self.rows()
        try:
            learn.configure(tolerance="0", js="on")
            prof = learn.profile(rows, "fam")
            want = learn._p1().offer_js([r["data"] for r in rows if r["label"] == "fam"], (0,), learn.menu_transforms())
            atoms = [a for c in learn.to_profile1(prof)["clauses"] for a in c["atoms"] if a["a"] == "js"]
            self.assertEqual(len(atoms), 1)
            self.assertEqual(learn._p1()._atom(atoms[0]), want)
            self.assertIn("max_len", atoms[0])
            self.assertIn("max_numbers", atoms[0])
        finally:
            learn.configure()

    def test_js_not_used_when_tv_json_already_separates(self):
        rows = self.rows()[:12] + [{"data": bytes([0xff, i]), "transport": "udp", "label": "other"} for i in range(20)]
        try:
            learn.configure(tolerance="0", js="on")
            prof = learn.profile(rows, "fam")
            self.assertFalse(any(p["k"] == "js" for r in prof["rules"] for p in r["preds"]))
        finally:
            learn.configure()
        self.assertNotIn("js", learn.profile(rows, "fam")["settings"])  # --js off: settings (and output) as in v2


class TrafficAllowlist(unittest.TestCase):
    def test_only_the_pinned_dev_set_1_file_is_read(self):
        import hashlib
        import os
        import tempfile
        self.assertEqual(list(learn.ALLOWED_TRAFFIC), ["/mnt/project-files/edv0/dev_traffic/traffic_dev.jsonl"])
        with tempfile.TemporaryDirectory() as tmp:
            path = os.path.join(tmp, "traffic_dev.jsonl")  # same file name, other directory: refused
            with open(path, "w") as f:
                f.write('{"hex": "00", "transport": "udp", "label": "x"}\n')
            with self.assertRaises(learn.TrafficRefused):
                learn.load(path)
            link = os.path.join(tmp, "link.jsonl")
            os.symlink(path, link)
            with open(path, "rb") as f:
                pin = hashlib.sha256(f.read()).hexdigest()
            saved = dict(learn.ALLOWED_TRAFFIC)
            try:
                learn.ALLOWED_TRAFFIC.clear()
                learn.ALLOWED_TRAFFIC[path] = pin
                self.assertEqual(len(learn.load(link)), 1)  # a symlink resolves to the allow-listed file
                with open(path, "a") as f:
                    f.write('{"hex": "01", "transport": "udp", "label": "y"}\n')
                with self.assertRaises(learn.TrafficRefused):  # the path is right, the bytes are not
                    learn.load(path)
            finally:
                learn.ALLOWED_TRAFFIC.clear()
                learn.ALLOWED_TRAFFIC.update(saved)


if __name__ == "__main__":
    unittest.main()
