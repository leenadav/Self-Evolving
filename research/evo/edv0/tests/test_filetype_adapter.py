"""UNI-FT adapter tests: reading equals the old load(); answers are counted, keyed and charged; nothing else. python3 -B tests/test_filetype_adapter.py"""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
sys.path.insert(0, ROOT)
from adapter.filetype_uni.adapter import HEAD, FiletypeAdapter, read_sample  # noqa: E402


def old_load(d):
    """The old load(), verbatim in behaviour (PR #545 adapter/filetype/run.py, HEAD = 4096)."""
    R = json.load(open(os.path.join(d, "rows.json")))
    X = []
    for r in R:
        with open(os.path.join(d, "files", "%s.bin" % r["id"]), "rb") as f:
            X.append(f.read(4096))
    return R, X


class AdapterTests(unittest.TestCase):
    def test_reading_equals_the_old_load(self):
        with tempfile.TemporaryDirectory() as d:
            os.makedirs(d + "/files")
            rows = [dict(id="a%d" % i, y="k%d" % (i % 2), group="g", when=1, role="known") for i in range(5)]
            json.dump(rows, open(d + "/rows.json", "w"))
            for i, r in enumerate(rows):
                open(d + "/files/%s.bin" % r["id"], "wb").write(bytes(range(256)) * (i * 9) + b"\xff\x00tail")
            self.assertEqual(read_sample(d), old_load(d))
            self.assertEqual(HEAD, 4096)
            self.assertTrue(any(len(x) == 4096 for x in read_sample(d)[1]))

    def test_answers_counted_and_keyed(self):
        ada = FiletypeAdapter({"a": "pdf", "b": "txt"})
        ask = ada.checker(2)
        self.assertEqual(ask.many(["a", "b", "a"]), ["pdf", "txt", "pdf"])
        self.assertEqual(ask.used, 2)
        with self.assertRaises(RuntimeError):
            ask("c")
        self.assertEqual(len(ask.ledger), 2)

    def test_no_copy_maker_or_menu(self):
        ada = FiletypeAdapter({})
        self.assertIsNone(ada.mutate); self.assertIsNone(ada.menu)
        self.assertEqual(ada.ablated().label, ada.label)


if __name__ == "__main__":
    unittest.main()
