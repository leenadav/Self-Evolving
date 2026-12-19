"""FRAME-1: the TCP "payload" frame. Validation, reference semantics (a payload clause is judged like a UDP clause on the whole
turn, up to PAYLOAD_MAX), and the default-path guarantee (no payload clause: canonical form, Go, hooks and report unchanged).
No Go build here; frame_check.py (engine + replay flows) and difftest.py --payload are the envchecks run by hand."""
import json
import os
import random
import shutil
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import compile as C  # noqa: E402


def read(t, rel):
    with open(os.path.join(t, rel)) as f:
        return f.read()


def prof(clauses, label="t"):
    return {"schema": "profile/1", "label": label, "clauses": clauses}


def payload(atoms):
    return {"transport": "tcp", "frame": "payload", "atoms": atoms}


START = {"a": "bytes", "at": "start", "o": 0, "hex": "7e7e"}
END = {"a": "bytes", "at": "end", "o": 0, "hex": "0a"}


def toy(t):
    """The compiler's toy tree plus the end-hook anchor and the two end-reason literals FRAME-1 needs."""
    C._toy_tree(t)
    for key in ("end", "pfail", "pbudget"):
        rel, old, _ = C.HOOKS[key]
        with open(os.path.join(t, rel), "a") as f:
            f.write("\nfunc z%s() {\n" % key + old + "\t}\n}\n")
    for rel, lit, anchor in C.END_REASONS:
        os.makedirs(os.path.dirname(os.path.join(t, rel)), exist_ok=True)
        with open(os.path.join(t, rel), "w") as f:
            f.write("package x\n\nconst r = %s\n" % json.dumps(lit) if anchor is None else "package x\n\nfunc f() {\n\t%s\n}\n" % anchor)


class Validation(unittest.TestCase):
    def test_refusals(self):
        for c in ({"transport": "udp", "frame": "payload", "atoms": [START]},
                  {"transport": "tcp", "frame": "lenfield", "atoms": [START]},
                  {"transport": "tcp", "frame": True, "atoms": [START]}):
            with self.assertRaises(C.ProfileError):
                C.canonical(prof([c]))

    def test_every_atom_is_allowed_on_a_payload_clause(self):
        atoms = [START, END, {"a": "len_le", "n": 40}, {"a": "text", "t": "id", "k": 0},
                 {"a": "ft", "k": "pmin", "n": 16}, {"a": "in", "at": "end", "o": 0, "w": 1, "vs": [10]}]
        with self.assertRaises(C.ProfileError):  # the same atoms on a fixed frame are refused, as before
            C.canonical(prof([{"transport": "tcp", "atoms": atoms}]))
        p = C.canonical(prof([payload(atoms)]))
        self.assertEqual(p["clauses"][0]["frame"], "payload")
        self.assertEqual(C._clause_frame(p["clauses"][0]), ("payload",))

    def test_frame_is_part_of_the_clause_identity(self):
        p = C.canonical(prof([payload([START]), {"transport": "tcp", "atoms": [START]}]))
        self.assertEqual(len(p["clauses"]), 2)


class Unsatisfiable(unittest.TestCase):
    def test_payload_clause_without_any_payload_length_is_refused(self):
        for atoms in ([{"a": "len_le", "n": 0}, START], [{"a": "len_ge", "n": 9}, {"a": "len_le", "n": 8}, START]):
            with self.assertRaises(C.ProfileError):
                C.canonical(prof([payload(atoms)]))

    def test_same_bounds_without_payload_frame_unchanged(self):
        # the refusal is FRAME-1 only: a UDP clause with the same bounds canonicalises as before (and never holds)
        p = C.canonical(prof([{"transport": "udp", "atoms": [{"a": "len_le", "n": 0}, START]}]))
        self.assertFalse(C.matches(p, "udp", b"\x7e\x7e"))

    def test_satisfiable_bounds_kept(self):
        C.canonical(prof([payload([{"a": "len_ge", "n": 3}, {"a": "len_le", "n": 3}, START])]))


class Hold(unittest.TestCase):
    """FRAME_DESIGN rev 1 (ENDPATH E): K = 2 fixed bytes inside LOOKAHEAD, fixed by start-anchored bytes/eq atoms only."""

    def test_constants(self):
        self.assertEqual((C.HOLD_K, C.LOOKAHEAD), (2, 24))

    def test_refusal_counts_fixed_bytes_only(self):
        for atoms in ([{"a": "bytes", "at": "start", "o": 0, "hex": "7e"}],
                      [{"a": "in", "at": "start", "o": 0, "w": 1, "vs": [1]}, {"a": "in", "at": "start", "o": 1, "w": 1, "vs": [2]}],
                      [{"a": "bytes", "at": "start", "o": 23, "hex": "7e7e"}],  # ends past LOOKAHEAD
                      [{"a": "bytes", "at": "end", "o": 0, "hex": "7e7e"}],
                      [{"a": "bytes", "at": "start", "o": 0, "hex": "7e7e"}, {"a": "eq", "at": "start", "o": 1, "w": 1, "v": 1}]):
            with self.assertRaises(C.ProfileError, msg=atoms):
                C.canonical(prof([payload(atoms)]))
        for atoms in ([START], [{"a": "eq", "at": "start", "o": 8, "w": 2, "v": 0}],
                      [{"a": "eq", "at": "start", "o": 3, "w": 1, "v": 7}, {"a": "bytes", "at": "start", "o": 22, "hex": "00"}]):
            C.canonical(prof([payload(atoms)]))

    def test_fixed_bytes_and_hold(self):
        c = C.canonical(prof([payload([{"a": "eq", "at": "start", "o": 8, "w": 2, "e": "le", "v": 0x0201}, START])]))["clauses"][0]
        self.assertEqual(C.fixed_bytes(c), {0: 0x7e, 1: 0x7e, 8: 1, 9: 2})
        self.assertEqual(C.hold(c, b"\x7e"), 0)
        self.assertEqual(C.hold(c, b"\x7f"), -1)
        self.assertEqual(C.hold(c, b"\x7e\x7e"), 1)
        self.assertEqual(C.hold(c, b"\x7e\x7e" + b"x" * 6 + b"\x01\x03"), -1)
        self.assertEqual(C.hold(c, b"\x7e\x7e" + b"x" * 6 + b"\x01\x02"), 1)

    def test_non_payload_clauses_unaffected(self):
        C.canonical(prof([{"transport": "tcp", "atoms": [{"a": "bytes", "at": "start", "o": 0, "hex": "7e"}]}]))
        C.canonical(prof([{"transport": "udp", "atoms": [{"a": "len_ge", "n": 1}]}]))


class Semantics(unittest.TestCase):
    def test_payload_clause_is_the_udp_rule_on_the_turn(self):
        rnd = random.Random(20261219)
        kinds = [START, END, {"a": "len_le", "n": 12}, {"a": "len_ge", "n": 3},
                 {"a": "lenfield", "o": 2, "w": 1, "c": 3}, {"a": "range", "at": "end", "o": 1, "w": 1, "lo": 0x30, "hi": 0x39},
                 {"a": "text", "t": "id", "k": 0}]
        for _ in range(300):
            atoms = [START] + rnd.sample(kinds[1:], rnd.randrange(0, 4))  # a payload clause needs 2 fixed start bytes
            pt = C.canonical(prof([payload(atoms)]))
            pu = C.canonical(prof([{"transport": "udp", "atoms": atoms}]))
            for _ in range(20):
                d = bytes(rnd.choice(b"\x7e\x0a09azZ \x00\x05") for _ in range(rnd.randrange(0, 16)))
                want = len(d) >= 1 and C.matches(pu, "udp", d)
                self.assertEqual(C.matches(pt, "tcp", d), want, (atoms, d))
                self.assertFalse(C.matches(pt, "udp", d))

    def test_lenfield_is_an_exact_atom_not_a_frame(self):
        lf, ab = {"a": "lenfield", "o": 0, "w": 1, "c": 1}, {"a": "bytes", "at": "start", "o": 1, "hex": "6162"}
        framed = C.canonical(prof([{"transport": "tcp", "atoms": [lf, ab]}]))
        whole = C.canonical(prof([payload([lf, ab])]))
        d = b"\x02ab" + b"next message"
        self.assertTrue(C.matches(framed, "tcp", d))   # frame: bytes after it are the next message
        self.assertFalse(C.matches(whole, "tcp", d))   # payload: the field must describe the whole turn
        self.assertTrue(C.matches(whole, "tcp", b"\x02ab"))

    def test_payload_max_and_empty(self):
        p = C.canonical(prof([payload([START])]))
        self.assertTrue(C.matches(p, "tcp", b"\x7e\x7e" + b"x" * (C.PAYLOAD_MAX - 2)))
        self.assertFalse(C.matches(p, "tcp", b"\x7e\x7e" + b"x" * (C.PAYLOAD_MAX - 1)))
        q = C.canonical(prof([payload([START, {"a": "len_le", "n": 5}])]))
        self.assertFalse(C.matches(q, "tcp", b""))
        self.assertEqual(C.PAYLOAD_MAX, 16384)


class DefaultPath(unittest.TestCase):
    PLAIN = prof([{"transport": "tcp", "atoms": [START, {"a": "len_ge", "n": 4}]}])

    def test_canonical_bytes_without_frame(self):
        self.assertEqual(json.dumps(C.canonical(self.PLAIN), sort_keys=True),
                         '{"clauses": [{"atoms": [{"a": "bytes", "at": "start", "hex": "7e7e", "o": 0}, {"a": "len_ge", "n": 4}], '
                         '"transport": "tcp"}], "entrant": "", "label": "t", "lookup": [], "schema": "profile/1"}')

    def test_helper_and_end_code_only_when_used(self):
        go, hook = C.render([C.canonical(self.PLAIN)], {})
        for s in ("p1PayloadMax", "EndInput", "P1PayloadLabel"):
            self.assertNotIn(s, go)
        self.assertNotIn("profile1End", hook)
        go, hook = C.render([C.canonical(prof([payload([START, END])]))], {})
        self.assertIn("const p1PayloadMax = 16384", go)
        self.assertIn("p1Payload[\"t\"] = append(p1Payload[\"t\"], p1", go)
        self.assertIn("func profile1End(in *Inspector, reason string) []contracts.Event {", hook)
        for _, lit, _ in C.END_REASONS:
            self.assertIn(json.dumps(lit), hook)

    def test_apply_inserts_the_end_hook_only_with_a_payload_clause(self):
        tmp = tempfile.mkdtemp()
        try:
            a, b = os.path.join(tmp, "a"), os.path.join(tmp, "b")
            toy(a)
            toy(b)
            rel = C.HOOKS["end"][0]
            before = read(a, rel)
            rep = C.apply(a, [self.PLAIN])
            self.assertNotIn("profile1End", read(a, rel).replace(before, ""))
            self.assertNotIn("profile1End", read(a, C.HOOK))
            self.assertNotIn("frame payload", json.dumps(rep))
            rep = C.apply(b, [prof([payload([START, END])])])
            text = read(b, rel)
            self.assertEqual(text.count("profile1End(in, reason)"), 1)
            self.assertIn("frame payload: decided at the end of the client direction", rep["labels"][0]["dispatch"]["0"])
            self.assertEqual(rep["touched"].count(rel), 1)
            C.apply(b, [prof([payload([START, END])])])  # inserted once
            self.assertEqual(read(b, rel).count("profile1End(in, reason)"), 1)
            C.apply(b, [self.PLAIN])  # the hook stays; the hook file then carries a stub so the tree still builds
            self.assertIn("func profile1End(_ *Inspector, _ string) []contracts.Event { return nil }",
                          read(b, C.HOOK))
        finally:
            shutil.rmtree(tmp)

    def test_missing_anchor_or_reason_is_a_hard_error(self):
        tmp = tempfile.mkdtemp()
        try:
            a = os.path.join(tmp, "a")
            C._toy_tree(a)  # no end anchor, no reason files
            with self.assertRaises((SystemExit, FileNotFoundError)):
                C.apply(a, [prof([payload([START])])])
            b = os.path.join(tmp, "b")
            toy(b)
            for rel, _, _ in C.END_REASONS:
                bb = b + rel.replace("/", "_")
                toy(bb)
                with open(os.path.join(bb, rel), "w") as f:
                    f.write("package x\n")
                with self.assertRaises(SystemExit):
                    C.apply(bb, [prof([payload([START])])])
            c = os.path.join(tmp, "c")
            toy(c)
            rel = C.HOOKS["end"][0]
            with open(os.path.join(c, rel), "a") as f:  # the anchor twice
                f.write("\nfunc w() {\n" + C.HOOKS["end"][1] + "\t}\n}\n")
            with self.assertRaises(SystemExit):
                C.apply(c, [prof([payload([START])])])
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    unittest.main()
