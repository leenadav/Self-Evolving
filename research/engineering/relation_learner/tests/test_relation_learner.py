import os, sys, unittest, random
sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
import relation_learner as R
import synth


def recovered(kind, seed, **kw):
    v, i, tr = synth.plant(kind, seed, **kw)
    rel = R.mine(v, i)
    return rel, any(synth.matches(r, tr) for r in rel)


class Families(unittest.TestCase):
    def test_known_values(self):
        d = b"123456789"
        self.assertEqual(R.FAMILIES["crc32"][1](d), 0xCBF43926)
        self.assertEqual(R.FAMILIES["adler32"][1](d), 0x091E01DE)
        self.assertEqual(R.FAMILIES["crc16-ccitt"][1](d), 0x29B1)
        self.assertEqual(R.FAMILIES["crc16-arc"][1](d), 0xBB3D)
        self.assertEqual(R.FAMILIES["fletcher16"][1](b"abcde"), 0xC8F0)
        # the internet checksum of a buffer that carries its own checksum folds to zero
        ip = bytes.fromhex("450000730000400040110000c0a80001c0a800c7")
        c = R._inet(ip)
        self.assertEqual(R._inet(ip[:10] + c.to_bytes(2, "big") + ip[12:]), 0)


class Planted(unittest.TestCase):
    def test_each_type_is_recovered(self):
        for kind in synth.KINDS:
            rel, ok = recovered(kind, 1)
            self.assertTrue(ok, kind)
            for r in rel:
                self.assertEqual(r["provenance"]["acquired_from"], "observation")
                self.assertFalse(r["provenance"]["host_extracted"])
                self.assertEqual(r["status"], "admitted")

    def test_origin_tags(self):
        rel, _ = recovered("echo", 1)
        self.assertEqual(rel[0]["provenance"]["relation_type_origin"], "echo-baseline")
        rel, _ = recovered("length", 1)
        self.assertEqual(rel[0]["provenance"]["relation_type_origin"], "acquired-new-type")

    def test_random_bytes_admit_nothing(self):
        for kind in ("affine", "length", "checksum", "table"):
            v, i, _ = synth.plant(kind, 7, null=True)
            self.assertEqual(R.mine(v, i), [], kind)

    def test_single_lineage_is_not_admitted(self):
        v, i, tr = synth.plant("length", 3, lineages=1, per=120)
        self.assertEqual(R.mine(v, i), [])

    def test_relation_that_holds_only_in_the_big_lineage_is_rejected(self):
        for kind, seed in (("affine", 1), ("xor", 2), ("table", 3)):
            v, i, tr = synth.plant(kind, seed, lineages=2, sizes=[100, 8], broken_last=True)
            self.assertEqual(R.mine(v, i), [], kind)

    def test_cross_pair_control_rejects_a_shared_constant(self):
        # every session echoes the same constant: support is full inside the lineage but the mismatched views agree too
        rng = random.Random(5)
        views = []
        for li in range(4):
            for i in range(40):
                x = bytes(rng.randrange(256) for _ in range(30)); y = bytearray(rng.randrange(256) for _ in range(30))
                x = x[:8] + b"\x01\x02\x03\x04" + x[12:]
                y[4:8] = b"\x01\x02\x03\x04"
                views.append((li, x, bytes(y), len(views)))
        self.assertEqual([r for r in R.mine(views, False) if r["spec"]["type"] in ("affine", "xor")], [])

    def test_uninformative_held_out_half_is_weak_not_admitted(self):
        rng = random.Random(9)
        views = []
        for li, lens in (("A", range(20, 60)), ("B", [30] * 40)):
            for L in lens:
                m = bytes([L - 1]) + bytes(rng.randrange(256) for _ in range(L - 1))
                views.append((li, m, m, len(views)))
        rel = R.mine(views, True, return_rejected=True)
        got = [r for r in rel if r["spec"]["type"] == "length" and r["spec"]["target"]["offset"] == 0 and r["spec"]["target"]["width"] == 1]
        self.assertTrue(got)
        self.assertTrue(all(r["status"] == "weak" for r in got))
        self.assertIn("held-out-uninformative", got[0]["reasons"])

    def test_many_to_one_table_passes_the_prediction_based_control(self):
        rng = random.Random(4)
        views = []
        for li in range(4):
            for i in range(40):
                sel = rng.choice([1, 2, 3, 4])
                x = bytes(rng.randrange(256) for _ in range(10)); x = x[:5] + bytes([sel]) + x[6:]
                y = bytearray(rng.randrange(256) for _ in range(10)); y[3] = {1: 7, 2: 7, 3: 9, 4: 9}[sel]
                views.append((li, x, bytes(y), len(views)))
        rel = [r for r in R.mine(views, False) if r["spec"]["type"] == "table" and r["spec"]["selector_offset"] == 5 and r["spec"]["target"]["offset"] == 3]
        self.assertTrue(rel)

    def test_noise(self):
        _, ok = recovered("affine", 2, noise=0.05)
        self.assertTrue(ok)
        rel, ok = recovered("affine", 2, noise=0.25)
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
