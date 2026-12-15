"""F1/F2 (FREEZE-ALLOW-1 review, KH, 15 Dec): in a counted run check_setup requires SYSTEM's STRUCT-0 traffic pin to equal the freeze
record's structure_traffic_pin and the checker-side --staged-traffic file, and refuses any trace of run/synth_select.py."""
import hashlib
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import check_setup as C   # noqa: E402


def rs(adapter_meta=None, **extra):
    p = {"stage": "run_start"}
    if adapter_meta is not None:
        p["adapter_meta"] = adapter_meta
    p.update(extra)
    return {"seq": 0, "payload": p}


class Pin(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.f = os.path.join(self.d, "f_dev.jsonl")
        with open(self.f, "wb") as fh:
            fh.write(b'{"hex": "0a", "label": "x", "transport": "udp"}\n')
        with open(self.f, "rb") as fh:
            self.sha = hashlib.sha256(fh.read()).hexdigest()
        self.pin = {"path": "/srv/f/f_dev.jsonl", "sha256": self.sha}
        self.rec = {C.PIN_KEY: dict(self.pin), "dev_split_traffic_sha256": self.sha}

    def tearDown(self):
        shutil.rmtree(self.d)

    def run_start(self, pin):
        inf = {"source": "staged"}
        if pin is not None:
            inf["pinned_traffic"] = pin
        return rs(adapter_meta={"infer_structure": inf})

    def test_matching_pin_passes(self):
        self.assertEqual(C.pin_errors(self.rec, self.run_start(dict(self.pin)), self.f), [])

    def test_missing_pin_in_run_fails(self):
        self.assertIn("pinned_traffic missing", C.pin_errors(self.rec, self.run_start(None), self.f)[0])
        self.assertTrue(C.pin_errors(self.rec, rs(), self.f))

    def test_missing_pin_in_record_fails(self):
        for rec in (None, {}, {C.PIN_KEY: {"path": "/x"}}, {C.PIN_KEY: "x"}):
            self.assertTrue(C.pin_errors(rec, self.run_start(dict(self.pin)), self.f), rec)

    def test_run_pin_differs_from_record(self):
        for k, v in (("path", "/srv/f/other.jsonl"), ("sha256", "0" * 64)):
            errs = C.pin_errors(self.rec, self.run_start(dict(self.pin, **{k: v})), self.f)
            self.assertTrue(any("!= freeze record" in e for e in errs), k)

    def test_staged_traffic_file_must_match(self):
        other = os.path.join(self.d, "other.jsonl")
        with open(other, "wb") as fh:
            fh.write(b"{}\n")
        self.assertTrue(any("--staged-traffic sha256" in e for e in C.pin_errors(self.rec, self.run_start(dict(self.pin)), other)))
        self.assertTrue(C.pin_errors(self.rec, self.run_start(dict(self.pin)), None))
        self.assertTrue(C.pin_errors(self.rec, self.run_start(dict(self.pin)), os.path.join(self.d, "missing")))

    def test_record_pin_must_be_the_dev_split(self):
        rec = dict(self.rec, dev_split_traffic_sha256="1" * 64)
        self.assertTrue(any("dev_split_traffic_sha256" in e for e in C.pin_errors(rec, self.run_start(dict(self.pin)), self.f)))


class SynthSelect(unittest.TestCase):
    def test_clean_run_passes(self):
        self.assertEqual(C.synth_select_errors([("arm.json", {"adapter_meta": {"x": 1}})], rs(adapter_meta={"a": [1, "b"]})), [])

    def test_any_trace_fails(self):
        for meta in ({"dev_half": "A"}, {"infer_structure": {"dev_split_seed": None}}, {"tools": ["run/synth_select.py"]},
                     {"synth_select_manifest": {}}, {"x": [{"y": {"dev_half": False}}]}):
            self.assertTrue(C.synth_select_errors([], rs(adapter_meta=meta)), meta)
        self.assertTrue(C.synth_select_errors([], rs(manifest={"tool": "run/synth_select.py"})))
        self.assertTrue(C.synth_select_errors([("arm.json", {"adapter_meta": {"dev_half": "B"}})], rs()))


if __name__ == "__main__":
    unittest.main()
