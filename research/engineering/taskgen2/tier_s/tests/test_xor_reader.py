import os, sys, random, unittest
HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
sys.path.insert(0, os.path.dirname(os.path.dirname(HERE)))
import gen, xor_reader as X


def hexes(task_part, n=120):
    return [p["hex"] if isinstance(p, dict) and "hex" in p else p for p in task_part][:n]


def synth(fields, parity_share, n=120, L=24, seed=1):
    """Random probes; bit0 XOR over `fields` equals 1 on a `parity_share` fraction of the probes beyond chance (planted)."""
    rng = random.Random(seed)
    out = []
    for _ in range(n):
        m = bytearray(rng.randrange(256) for _ in range(L))
        if rng.random() < parity_share:
            x = 0
            for o in fields[1:]:
                x ^= m[o] & 1
            m[fields[0]] = (m[fields[0]] & 0xFE) | (1 ^ x)
        out.append(bytes(m).hex())
    return out


class T(unittest.TestCase):
    def test_planted_found_and_free_not(self):
        f = (9, 12, 15)
        self.assertEqual(X.rank(synth(f, 0.5))[0], f)
        hits = sum(X.rank(synth(f, 0.0, seed=s))[0] == f for s in range(10))
        self.assertLessEqual(hits, 1)

    def test_gate_rule(self):
        rows = [(synth((9, 12), 0.0, seed=s), (9, 12)) for s in range(20)]
        g = X.gate(rows)
        self.assertFalse(g["FAIL"])
        rows = [(synth((9 + s % 10, 20 - s % 5), 0.6, seed=s), (9 + s % 10, 20 - s % 5)) for s in range(30)]
        self.assertTrue(X.gate(rows)["FAIL"])
        same = [(synth((9, 12), 0.6, seed=s), (9, 12)) for s in range(20)]   # a constant true set: best constant guess = 1, cannot FAIL
        self.assertFalse(X.gate(same)["FAIL"])


class G(unittest.TestCase):
    def test_generator(self):
        ts = gen.build("dev-test", 12)
        self.assertEqual(len({t["id"] for t in ts}), 12)
        for t in ts:
            self.assertIn(t["k"], (2, 3))
            self.assertEqual(len(t["fields"]), t["k"])
        pl = gen.build("dev-test", 4, kind="placebo")
        self.assertTrue(all(t["k"] == 1 for t in pl))


if __name__ == "__main__":
    unittest.main()
