import random, unittest
import echo_learner as L


def mkpair(cl, i, rng, kind):
    ts = bytes(rng.randrange(1, 255) for _ in range(8))
    src = bytearray(48); src[0] = 0x23
    dst = bytearray(48); dst[0] = 0x24
    for j in range(4, 24):
        dst[j] = rng.randrange(256)
    src[40:48] = ts
    if kind == "echo":
        dst[24:32] = ts
    elif kind == "random":
        dst[24:32] = bytes(rng.randrange(1, 255) for _ in range(8))
    elif kind == "const":
        src[40:48] = b"MAGICCOD"; dst[24:32] = b"MAGICCOD"
    elif kind == "reflect":
        dst = bytearray(src)
    if kind != "reflect":
        for j in range(32, 40):
            dst[j] = rng.randrange(256)
    return L.Pair(cl, cl[0], cl[1], "s%d" % i, bytes(src), bytes(dst))


def family(kind, lineages=True, n=90):
    rng = random.Random(7)
    cls = [("srvA", "cliA"), ("srvB", "cliB"), ("srvA", "cliC")] if lineages else [("srvA", "cliA"), ("srvA", "cliA2"), ("srvA", "cliA3")]
    return [mkpair(cls[i % 3], i, rng, kind) for i in range(n)]


class T(unittest.TestCase):
    def mine(self, kind, **kw):
        prs = family(kind, **kw)
        rels, info = L.mine_family(prs, [], {})
        return prs, rels, info

    def test_recovers_the_echo_without_being_told(self):
        prs, rels, _ = self.mine("echo")
        self.assertIn((40, 24, 8), rels)
        sup, n, ctl, cn = L.confirm(prs, (40, 24, 8))
        self.assertEqual(sup, 1.0)
        self.assertEqual(ctl, 0.0)

    def test_no_relation_in_random_fields(self):
        _, rels, _ = self.mine("random")
        self.assertEqual(rels, [])

    def test_constant_field_fails_the_cross_pair_control(self):
        prs, rels, _ = self.mine("const")
        self.assertTrue(rels)
        for r in rels:
            sup, n, ctl, cn = L.confirm(prs, r)
            self.assertGreater(ctl, L.CTRL_MAX)

    def test_reflector_is_dropped_by_the_non_reflection_screen(self):
        _, rels, _ = self.mine("reflect")
        self.assertEqual(rels, [])

    def test_shifted_placement_in_half_B_only_is_not_confirmed(self):
        prs = family("echo")
        B = prs[:]
        for p in B[::2]:    # half of the confirmation pairs carry the echo elsewhere
            s = bytearray(p.dst); s[24:32] = bytes(8); s[16:24] = p.src[40:48]; p.dst = bytes(s)
        sup, n, ctl, cn = L.confirm(B, (40, 24, 8))
        self.assertLess(sup, L.SUPPORT)

    def test_degenerate_windows_are_not_relations(self):
        self.assertTrue(L.degenerate(bytes(8)))
        self.assertTrue(L.degenerate(b"\xff" * 8))
        self.assertTrue(L.degenerate(bytes(6) + b"\x01\x02"))
        self.assertFalse(L.degenerate(bytes(range(1, 9))))

    def test_claim_is_capped_and_labelled_assumed_when_thin(self):
        negs = [bytes([i]) * 4 + bytes(range(i, i + 8)) for i in range(10)]
        bits, label, deny, n = L.claim((0, 0, 8), [bytes(range(i, i + 8)) for i in range(10)], 1)
        self.assertEqual(label, "assumed")
        self.assertLessEqual(bits, 32.0)

    def test_multiplicity_reduces_the_claim(self):
        negs = [bytes([i % 251, (i * 7) % 251, (i * 13) % 251, (i * 17) % 251]) for i in range(500)]
        b1, *_ = L.claim((0, 0, 4), negs, 1)
        b2, *_ = L.claim((0, 0, 4), negs, 16)
        self.assertAlmostEqual(b1 - b2, 4.0, delta=0.01)

    def test_echoed_field_is_never_a_constant(self):
        msgs = [bytes(48)[:40] + b"\xee\xb5\xba\x19\x7a\x6f\xc0\x00" for _ in range(60)]
        a = L.constants(msgs, [bytes(range(48)) for _ in range(60)], [(40, 48)])
        self.assertFalse([x for x in a if 40 <= x[0] < 48])

    def test_custody_refusal(self):
        for p in ("/x/sealed/a.pcap", "/mnt/handoff_echo_1", "/tmp/agent_baseline.json"):
            with self.assertRaises(SystemExit):
                L.check_path(p)

    def test_turn_logic(self):
        pk = [("a:1", b"x"), ("a:1", b"y"), ("b:2", b"z"), ("a:1", b"w")]
        t = L.turns(pk)
        self.assertEqual([d for d, _ in t], ["c2s", "s2c", "c2s"])
        self.assertEqual(t[0][1], b"x")


if __name__ == "__main__":
    unittest.main()
