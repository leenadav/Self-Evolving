"""STRUCT-0 (structure/struct0.py): structure acquisition from labelled flows, on made-up protocols only (no real traffic)."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from structure import struct0 as S   # noqa: E402


class Struct0(unittest.TestCase):
    def setUp(self):
        self.rows = S.synthetic_rows()

    def test_self_test(self):
        self.assertEqual(S.self_test(), 0)

    def test_length_field_kills_truncations(self):
        s = S.structure(self.rows, "PA")
        self.assertTrue(any(p["pred"] == "length_field" for p in s["conjunction"]))
        trunc = [r for r in self.rows if r["label"] == "!incomplete"]
        self.assertTrue(trunc)
        self.assertFalse(any(S.match_conj(s["conjunction"], r) for r in trunc))

    def test_conjunction_keeps_every_positive(self):
        for t in ("PA", "PB", "PC"):
            s = S.structure(self.rows, t)
            for r in self.rows:
                if r["label"] == t:
                    self.assertTrue(S.match_conj(s["conjunction"], r), t)

    def test_no_length_field_with_one_length(self):
        rows = [S._row(i, "Q", b"\x07\x00\x05abc") for i in range(6)] + [S._row(9, "!unknown", b"zz")]
        self.assertEqual(S.structure(rows, "Q")["length_fields"], [])

    def test_records_first_client_payload(self):
        r = {"input_id": "x", "transport": "tcp", "label": "Q", "hex": "ff",
             "records": [["S", "0102"], ["C", ""], ["C", "abcd"]]}
        self.assertEqual(S.message(r), b"\xab\xcd")

    def test_cli_refuses_holdout_and_sealed(self):
        d = tempfile.mkdtemp()
        for name in ("traffic_holdout.jsonl", "task_source_sealed_7c3e_x.jsonl"):
            p = os.path.join(d, name)
            with open(p, "w") as f:
                f.write(json.dumps(self.rows[0]) + "\n")
            self.assertEqual(S.main(["--traffic", p, "--target", "PA"]), 2)

    def test_cli_all_labels_writes_opaque_ids(self):
        d = tempfile.mkdtemp()
        p = os.path.join(d, "dev.jsonl")
        with open(p, "w") as f:
            for r in self.rows:
                f.write(json.dumps(r) + "\n")
        out = os.path.join(d, "out")
        self.assertEqual(S.main(["--traffic", p, "--all-labels", "--out-dir", out, "--no-cv"]), 0)
        with open(os.path.join(out, "summary.json")) as f:
            summ = json.load(f)
        self.assertEqual([x["id"] for x in summ], ["L01", "L02", "L03"])
        self.assertNotIn("PA", json.dumps(summ))


if __name__ == "__main__":
    unittest.main()
