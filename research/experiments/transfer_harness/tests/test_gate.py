import os
import random
import sys
import unittest

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), ".."))
from transferx import gate  # noqa: E402


def selftest_rows():
    """SELFTEST FIXTURES: synthetic, generated here, not the Falsifier's set and never a result."""
    rng = random.Random(5)
    rows = []
    classes = {"len2be": 2, "len4be": 4, "len3": 3, "varint": 1, "lele": 2, "magic": 0, "tlv": 1}
    for si, (c, w) in enumerate(classes.items()):
        for s in range(2):
            for i in range(250):
                body = bytes(rng.randrange(256) for _ in range(rng.randrange(8, 40)))
                if c == "len2be":
                    m = len(body).to_bytes(2, "big") + body
                elif c == "len4be":
                    m = len(body).to_bytes(4, "big") + body
                elif c == "len3":
                    m = len(body).to_bytes(3, "big") + body
                elif c == "varint":
                    m = bytes([len(body)]) + body
                elif c == "lele":
                    m = len(body).to_bytes(2, "little") + body
                elif c == "magic":
                    m = b"\x7fMGC" + body
                else:
                    m = bytes([1, len(body)]) + body
                rows.append({"msg": m, "source": "selftest-%s-%d" % (c, s), "class": c, "kind": "lookalike"})
    return rows


class T(unittest.TestCase):
    def test_cp_bound(self):
        self.assertAlmostEqual(gate.cp_upper(0, 3000), 1 - 0.05 ** (1 / 3000.0), places=9)
        self.assertLess(abs(gate.cp_upper(0, 3000) - 0.001), 2e-4)      # about 0.001, as registered
        self.assertAlmostEqual(gate.cp_upper(5, 100), 0.1024, places=3)  # known value of the exact bound

    def test_audit_rejects_small_set(self):
        self.assertTrue(gate.audit_set(selftest_rows()[:100]))

    def test_generic_length_prefix_fails_gate(self):
        rows = selftest_rows()
        self.assertEqual(gate.audit_set(rows), [])
        # generic 4-byte big-endian length-prefix detector accepts its own class entirely
        def acc(m):
            return len(m) >= 4 and int.from_bytes(m[:4], "big") == len(m) - 4
        r = gate.h_x_06(acc, rows)
        self.assertTrue(r["evaluable"])
        self.assertFalse(r["pass"])
        self.assertGreater(r["bound"]["upper"], gate.LIMIT)

    def test_specific_module_passes(self):
        rows = selftest_rows()
        r = gate.h_x_06(lambda m: m[:6] == b"\xde\xad\xbe\xef\x00\x01", rows)
        self.assertTrue(r["pass"], r)

    def test_unevaluable_without_full_set(self):
        r = gate.h_x_06(lambda m: False, selftest_rows()[:10])
        self.assertFalse(r["evaluable"])
        self.assertIsNone(r["pass"])

    def test_nonregression(self):
        ok, d = gate.h_x_12({"a": 0.8}, {"a": 0.79}, {"a": 0.0}, {"a": 0.005})
        self.assertTrue(ok)
        ok, d = gate.h_x_12({"a": 0.8}, {"a": 0.7}, {"a": 0.0}, {"a": 0.0})
        self.assertFalse(ok)


if __name__ == "__main__":
    unittest.main()
