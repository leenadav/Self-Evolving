import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from transferx import ecert, kb3, learner3  # noqa: E402


def tlv_msg(rng):
    out = bytearray()
    for _ in range(rng.randrange(1, 5)):
        v = bytes(rng.randrange(256) for _ in range(rng.randrange(0, 9)))
        out += bytes([rng.randrange(256), len(v)]) + v
    return bytes(out)


class T(unittest.TestCase):
    def test_e1_prob_and_accept(self):
        m = {"segs": [("C", b"AB"), ("E1", 2, "big", 1, "end", 0)]}
        self.assertTrue(ecert.accepts(m, b"AB\x00\x03xyz"))
        self.assertFalse(ecert.accepts(m, b"AB\x00\x04xyz"))
        self.assertAlmostEqual(ecert.prob_for_length(m, 7), 256 ** -4)

    def test_tlv_tiles_exactly(self):
        m = {"segs": [("E2", 1, 1, "big", False)]}
        self.assertTrue(ecert.accepts(m, b"\x07\x02ab\x09\x00"))
        self.assertFalse(ecert.accepts(m, b"\x07\x02ab\x09\x01"))
        self.assertGreater(ecert.prob_for_length(m, 257), 0.01 - 1e-3)   # permissive: abstains at 19.93 bits

    def test_varint_canonical(self):
        m = {"segs": [("E3", 0)]}
        self.assertTrue(ecert.accepts(m, b"\x03abc"))
        self.assertFalse(ecert.accepts(m, b"\x83\x00abc"))      # non-canonical
        self.assertEqual(ecert.varint_bytes(128), 2)

    def test_learner_finds_length_field(self):
        rng = random.Random(4)
        msgs = []
        for _ in range(8):
            body = bytes(rng.randrange(256) for _ in range(rng.randrange(3, 30)))
            msgs.append(b"\xca\xfe\x01" + len(body).to_bytes(2, "big") + body)
        mod, st = learner3.learn3(msgs[:4], kb3.KB3(), "freq")
        self.assertIsNotNone(mod)
        self.assertTrue(any(s[0] in ("E1", "E3") for s in mod["segs"]))   # E3 (varint) can explain the same byte
        self.assertTrue(all(ecert.accepts(mod, m) for m in msgs))

    def test_noise_abstains(self):
        rng = random.Random(9)
        msgs = [bytes(rng.randrange(256) for _ in range(rng.randrange(20, 40))) for _ in range(6)]
        mod, st = learner3.learn3(msgs, kb3.KB3(), "uniform")
        self.assertIsNone(mod)

    def test_kb_is_mixture(self):
        kb = kb3.build_kb3([])
        self.assertTrue(kb.empty)
        c = kb3.KB3().factor_cost("E1.w", 2)
        self.assertAlmostEqual(c, 1.5849625007211563)


if __name__ == "__main__":
    unittest.main()
