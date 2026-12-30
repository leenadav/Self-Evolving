import random
import unittest

from adapter.pchk.maker import ConfirmMaker


class T(unittest.TestCase):
    def test_shares_and_determinism(self):
        own = [bytes([1, i, 2, 3, 4, 5]) for i in range(5)]; other = [bytes([9, i, 8, 7, 6, 5]) for i in range(20)]
        m = ConfirmMaker(own, other)
        def draws(label):
            r = random.Random(label); return [m(None, own[:2], r) for _ in range(3000)]
        a = draws("protocol-checker confirm x 0")
        self.assertEqual(a, draws("protocol-checker confirm x 0")); self.assertNotEqual(a, draws("protocol-checker confirm x 1"))
        asis_other = sum(1 for x in a if x in set(other)); asis_own = sum(1 for x in a if x in set(own))
        self.assertTrue(abs(asis_other / 3000 - 1 / 6) < 0.03, asis_other); self.assertTrue(0.30 < asis_own / 3000 < 0.42, asis_own)   # a changed copy can equal an original (a no-op change on a short message)

    def test_no_other_and_empty_own(self):
        m = ConfirmMaker([b"abcdef"], [])
        r = random.Random("l"); self.assertTrue(all(isinstance(m(None, [], r), bytes) for _ in range(50)))
        with self.assertRaises(ValueError):
            ConfirmMaker([], [b"x"])

    def test_engine_ignores_seed_argument(self):
        m = ConfirmMaker([b"AAAAAA"], [b"BBBBBB"]); r1, r2 = random.Random("z"), random.Random("z")
        self.assertEqual([m(b"S1", [b"S1"], r1) for _ in range(30)], [m(b"S2", [b"S2"], r2) for _ in range(30)])


if __name__ == "__main__":
    unittest.main()
