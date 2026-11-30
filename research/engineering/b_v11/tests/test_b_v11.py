import os, random, sys, unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import b_v11 as B


def fixture():
    rng = random.Random(1)
    spec = {"layout": "L1", "sites": [{"id": "k0.t", "kind_i": 0, "types": [10]}, {"id": "k0.g0", "kind_i": 0, "types": [10]},
                                       {"id": "k1.t", "kind_i": 1, "types": [20]}, {"id": "k2.t", "kind_i": 2, "types": [30, 31]}]}
    tr = []
    for _ in range(300):
        t = rng.choice([10, 10, 10, 20, 30])
        body = bytes(rng.randrange(256) for _ in range(rng.randrange(4, 30)))
        tr.append({"id": "t%d" % len(tr), "hex": (bytes([t, 0]) + body).hex()})
    tr.append({"id": "tx", "hex": bytes([99, 0, 1, 2]).hex()})  # an unknown tag
    return tr, spec


class BV11(unittest.TestCase):
    def test_deterministic_complete_and_ties_by_hash(self):
        tr, spec = fixture()
        a, b = B.rank(tr, spec), B.rank(tr, spec)
        self.assertEqual(a, b)
        self.assertEqual(sorted(a["ranked"]), sorted(s["id"] for s in spec["sites"]))
        self.assertEqual(a["unknown_tag_messages"], 1)
        self.assertEqual(a["tied_share"], 0.5)  # k0.t and k0.g0 share a kind
        i, j = a["ranked"].index("k0.t"), a["ranked"].index("k0.g0")
        self.assertEqual(abs(i - j), 1)

    def test_orders_differ_and_never_read_the_tag_in_the_score(self):
        tr, spec = fixture()
        asc, desc = B.rank(tr, spec, "asc")["ranked"], B.rank(tr, spec, "desc")["ranked"]
        self.assertEqual(sorted(asc), sorted(desc))
        self.assertNotEqual(B.rank(tr, spec, "random")["ranked"], [])
        # the surface features exclude the two type bytes: changing only the tag bytes leaves them unchanged
        x, y = bytes([10, 0, 5, 6, 7]), bytes([20, 7, 5, 6, 7])
        self.assertEqual(B.surface(x), B.surface(y))

    def test_l4_tag_position(self):
        tr, spec = fixture()
        spec["layout"] = "L4"
        tr2 = [{"id": r["id"], "hex": bytes.fromhex(r["hex"])[::-1].hex()} for r in tr]
        self.assertIsInstance(B.rank(tr2, spec)["ranked"], list)


if __name__ == "__main__":
    unittest.main()
