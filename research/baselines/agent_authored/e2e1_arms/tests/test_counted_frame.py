"""FRAME-1 (KH conditions, 19 Dec): a counted synth 'auto' run uses the pinned compiler only, and its SYSTEM ledger shows no TCP
payload frame (dev-only)."""
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import check_setup as C   # noqa: E402


class Frame(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.root = os.path.join(self.d, "edv0")
        os.makedirs(os.path.join(self.root, "profile1"))
        with open(os.path.join(self.root, "profile1", "compile.py"), "w") as f:
            f.write("# compiler\n")
        self.sha = C.file_sha256(os.path.join(self.root, "profile1", "compile.py"))
        self.ledger = os.path.join(self.d, "run.jsonl")
        self.write([{"seq": 0, "payload": {"stage": "run_start"}},
                    {"seq": 1, "payload": {"stage": "candidate", "meta": {"dispatch": {"0": "unknown-path"}}}}])

    def tearDown(self):
        shutil.rmtree(self.d)

    def write(self, recs):
        with open(self.ledger, "w") as f:
            f.write("".join(json.dumps(r) + "\n" for r in recs))

    def test_clean(self):
        self.assertEqual(C.profile1_errors({C.PROFILE1_PIN_KEY: self.sha}, self.ledger, self.root), [])

    def test_compiler_pin(self):
        self.assertTrue(any("lacks" in e for e in C.profile1_errors({}, self.ledger, self.root)))
        self.assertTrue(any("needs a new freeze" in e for e in C.profile1_errors({C.PROFILE1_PIN_KEY: "0" * 64}, self.ledger,
                                                                                 self.root)))
        self.assertTrue(C.profile1_errors(None, self.ledger, self.root))

    def test_payload_frame_refused(self):
        for mark in ("unknown-path; frame payload: decided at the end of the client direction",
                     {"frame": "payload"}, "+\\tif events := profile1End(in, reason); events != nil {"):
            self.write([{"seq": 1, "payload": {"stage": "candidate", "meta": {"dispatch": {"0": mark}}}}])
            e = C.profile1_errors({C.PROFILE1_PIN_KEY: self.sha}, self.ledger, self.root)
            self.assertTrue(any("payload frame" in x for x in e), mark)

    def test_ledger_missing_fails_closed(self):
        self.assertTrue(C.profile1_errors({C.PROFILE1_PIN_KEY: self.sha}, os.path.join(self.d, "none.jsonl"), self.root))
        self.assertTrue(C.profile1_errors({C.PROFILE1_PIN_KEY: self.sha}, None, self.root))

    def test_real_compiler_path(self):
        self.assertTrue(os.path.isfile(os.path.join(C.EDV0, "profile1", "compile.py")))


if __name__ == "__main__":
    unittest.main()
