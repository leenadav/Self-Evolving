import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from transferx import kb as K, learner, run, stats  # noqa: E402


def synth(rng, n):
    out = set()
    while len(out) < n:
        body = bytes(rng.randrange(256) for _ in range(rng.randrange(4, 14)))
        rest = bytes([rng.choice([1, 2, 3])]) + body
        out.add(b"\xca\xfe\x01" + bytes([len(rest)]) + rest)
    return sorted(out)


class T(unittest.TestCase):
    def test_stats(self):
        stats.self_test()

    def test_learner_finds_len_and_certifies(self):
        msgs = synth(random.Random(1), 12)
        mod, st = learner.learn(msgs[:6], K.KB())
        self.assertIsNotNone(mod)
        self.assertTrue(any(s[0] == "L" for s in mod["segs"]))
        self.assertGreaterEqual(st["bits"], learner.CERT_BITS)
        self.assertTrue(all(learner.accepts(mod, m) for m in msgs[:6]))

    def test_abstains_on_uniform_noise(self):
        rng = random.Random(2)
        msgs = [bytes(rng.randrange(256) for _ in range(30)) for _ in range(6)]
        mod, st = learner.learn(msgs, K.KB())
        self.assertIsNone(mod)
        self.assertEqual(st["abstain"], "uncertified")

    def test_uniform_null_bits_exact(self):
        mod = {"ell": 6, "segs": [("C", b"AB"), ("S", (1, 2)), ("L", 2, "big", 0), ("V", 1)], "len": (3, 2, "big", 0)}
        self.assertAlmostEqual(learner.uniform_bits(mod), 16 + 7 + 16)

    def test_kb_is_mixture_with_b(self):
        # an empty-source KB behaves as scratch: identical model
        msgs = synth(random.Random(3), 8)[:4]
        a, _ = learner.learn(msgs, K.KB())
        b, _ = learner.learn(msgs, K.build_kb([]))
        self.assertEqual(a, b)

    def test_deterministic_split(self):
        m = list(range(30))
        self.assertEqual(run.split(m, "x", 3, 5), run.split(m, "x", 3, 5))

    def test_library_needs_two_clusters(self):
        mod = {"ell": 6, "segs": [("C", b"AB"), ("V", 4)], "len": None}
        kb1 = K.build_kb([("a", "c1", mod), ("b", "c1", mod)])
        self.assertEqual(kb1.lib, [])
        kb2 = K.build_kb([("a", "c1", mod), ("b", "c2", mod), ("c", "c3", mod)])
        self.assertTrue(len(kb2.lib) >= 1)


if __name__ == "__main__":
    unittest.main()
