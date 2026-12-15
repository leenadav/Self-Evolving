"""SYNTH-1 dev-A selection: allowlist, payload-grouped pinned split, declared-order selection. Synthetic rows only."""
import hashlib
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from run import synth_devb as SD
from run import synth_select as SS

def row(hex_, label, transport="udp", **extra):
    return dict({"hex": hex_, "label": label, "transport": transport}, **extra)


def first_byte_is(v):
    """A stand-in for compile.matches: the profile is {"v": byte}."""
    return lambda prof, transport, d: bool(d) and d[0] == prof["v"]


def write_traffic(d, rows):
    p = os.path.join(d, "edv0", "dev_traffic")
    os.makedirs(p)
    p = os.path.join(p, "traffic_dev.jsonl")
    with open(p, "w") as f:
        for r in rows:
            f.write(json.dumps(r) + "\n")
    return p


class Allowlist(unittest.TestCase):
    def test_other_path_refused(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "traffic_holdout.jsonl")
            with open(p, "w") as f:
                f.write(json.dumps(row("aa", "x")) + "\n")
            with self.assertRaises(SS.Refused):
                SS.load_dev_traffic(p)

    def test_right_name_wrong_content_refused(self):
        with tempfile.TemporaryDirectory() as d:
            with self.assertRaises(SS.Refused):
                SS.load_dev_traffic(write_traffic(d, [row("aa", "x")]))

    def test_symlink_to_another_file_refused(self):
        with tempfile.TemporaryDirectory() as d:
            other = os.path.join(d, "other.jsonl")
            with open(other, "w") as f:
                f.write("{}\n")
            os.makedirs(os.path.join(d, "edv0", "dev_traffic"))
            link = os.path.join(d, "edv0", "dev_traffic", "traffic_dev.jsonl")
            os.symlink(other, link)
            with self.assertRaises(SS.Refused):
                SS.load_dev_traffic(link)

    def test_only_hex_transport_label_kept(self):
        rows = [row("aa", "x", source="s", input_id="i", family_case=True, split="dev", provenance="supplied")]
        with tempfile.TemporaryDirectory() as d:
            p = write_traffic(d, rows)
            old = SS.ALLOWED_SHA256
            SS.ALLOWED_SHA256 = hashlib.sha256(open(p, "rb").read()).hexdigest()
            try:
                self.assertEqual(SS.load_dev_traffic(p), [row("aa", "x")])
            finally:
                SS.ALLOWED_SHA256 = old


class Split(unittest.TestCase):
    rows = [row("%02x%02x" % (i % 7, i), "t" if i % 3 == 0 else "o") for i in range(200)] + [row("0000", "t")] * 5

    def test_payload_grouped(self):
        a, b = SS.dev_split(self.rows)
        self.assertEqual(len(a) + len(b), len(self.rows))
        self.assertFalse({r["hex"] for r in a} & {r["hex"] for r in b})
        self.assertTrue(30 < len(a) < 175)

    def test_dev_b_absent_or_changed_does_not_move_dev_a(self):
        a, b = SS.dev_split(self.rows)
        a2, _ = SS.dev_split(a)
        self.assertEqual(a2, a)
        relabelled = a + [dict(r, label="t") for r in b]
        self.assertEqual(SS.dev_split(relabelled)[0], a)

    def test_split_ignores_labels_and_extra_fields(self):
        a, _ = SS.dev_split(self.rows)
        a3, _ = SS.dev_split([dict(r, label="z", input_id="q") for r in self.rows])
        self.assertEqual([r["hex"] for r in a3], [r["hex"] for r in a])


class Select(unittest.TestCase):
    rows = [row("01aa", "t"), row("01bb", "t"), row("02aa", "o"), row("03aa", "o")]

    def test_counts(self):
        self.assertEqual(SS.score({"v": 1}, self.rows, "t", first_byte_is(1)), {"tp": 2, "fp": 0, "fn": 0, "tn": 2})

    def test_first_in_declared_order_with_fp0_tp1(self):
        m = first_byte_is(None)
        chosen, counts = SS.select([{"v": 2}, {"v": 9}, {"v": 1}, {"v": 1}], self.rows, "t", m)
        self.assertEqual(chosen, 2)
        self.assertEqual(counts[0]["fp"], 1)
        self.assertEqual(counts[1]["tp"], 0)

    def test_none_when_nothing_passes(self):
        chosen, _ = SS.select([{"v": 2}], self.rows, "t", first_byte_is(None))
        self.assertIsNone(chosen)


class DevB(unittest.TestCase):
    def test_memorise_exact_and_prefix(self):
        a = [row("01aa", "t"), row("02", "o")]
        exact, prefix, nn = SD.memorise(a, "t")
        self.assertTrue(nn(None, "udp", bytes.fromhex("01ab")))
        self.assertTrue(nn(None, "udp", bytes.fromhex("0000")))
        self.assertFalse(nn(None, "udp", bytes.fromhex("01aa00")))
        self.assertFalse(nn(None, "tcp", bytes.fromhex("01aa")))
        self.assertTrue(exact(None, "udp", bytes.fromhex("01aa")))
        self.assertFalse(exact(None, "tcp", bytes.fromhex("01aa")))
        self.assertFalse(exact(None, "udp", bytes.fromhex("01aabb")))
        self.assertTrue(prefix(None, "udp", bytes.fromhex("01aabb")))
        self.assertTrue(prefix(None, "udp", bytes.fromhex("01")))
        self.assertFalse(prefix(None, "udp", bytes.fromhex("02")))

    def test_report_scores_dev_b_only(self):
        rows = [row("%02x%02x" % (1 + i % 2, i), "t" if i % 2 == 0 else "o") for i in range(120)]
        a, b = SS.dev_split(rows)
        rep = SD.report({"v": 1}, rows, "t", first_byte_is(None))
        self.assertEqual(rep["dev_b"]["rows"], len(b))
        self.assertEqual(rep["synth"]["tp"] + rep["synth"]["fn"], sum(r["label"] == "t" for r in b))
        self.assertEqual(rep["synth"]["fp"], 0)
        self.assertEqual(rep["memorise_exact"]["tp"], 0)   # payload-grouped: no dev-B payload is a dev-A payload

    def test_dev_b_held_out_only_when_structure_saw_dev_a_only(self):
        good = {"dev_half": "A", "dev_split_seed": SS.DEV_SPLIT_SEED}
        self.assertTrue(SD.structure_status([good, good]).startswith("held out"))
        for bad in ([], [good, {}], [{"dev_half": "B", "dev_split_seed": SS.DEV_SPLIT_SEED}], [{"dev_half": "A", "dev_split_seed": "x"}]):
            self.assertEqual(SD.structure_status(bad), "dev-B in-sample for the structure step")


if __name__ == "__main__":
    unittest.main()
