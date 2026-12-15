"""C4 (CF 15 Dec, option A): check_setup re-stages the pinned dev split file on the checker side with the pinned edv0 staging
code and compares the recompute with the freeze record and every structure_read record of SYSTEM's ledger. Expected values here
are written by hand from the staging rules (dedupe identical bytes; conflicting labels leave the input unlabelled; a traffic
label "F/variant" projects to "f"; a status label stays a status), never produced by corpus.stage."""
import hashlib
import json
import os
import shutil
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import check_setup as C   # noqa: E402

ROWS = [   # (a) same bytes, same label x2; (b) same bytes, conflicting labels; (c) a variant label; (d) a status label
    {"input_id": "r1", "transport": "tcp", "hex": "0a0b", "label": "zz"},
    {"input_id": "r2", "transport": "tcp", "hex": "0a0b", "label": "zz"},
    {"input_id": "r3", "transport": "udp", "hex": "0c0d", "label": "zz"},
    {"input_id": "r4", "transport": "udp", "hex": "0c0d", "label": "yy"},
    {"input_id": "r5", "transport": "tcp", "hex": "0e", "label": "Qq/3"},
    {"input_id": "r6", "transport": "tcp", "hex": "0f", "label": "!malformed"},
]
READ_LINES = ["tcp:0a0b:zz", "tcp:0e:qq", "tcp:0f:!malformed"]   # by hand; the udp input is left out (conflict)


def h(lines):
    return hashlib.sha256("\n".join(sorted(lines)).encode()).hexdigest()


WANT = {"n_inputs": 4, "n_labelled": 3, "n_rows_read": 3, "n_left_out": 1, "labelled_sha256": h(READ_LINES),
        "messages_sha256": h(x.rsplit(":", 1)[0] for x in READ_LINES)}


class Staged(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp()
        self.traffic = os.path.join(self.d, "dev_split.jsonl")
        with open(self.traffic, "w") as f:
            f.write("".join(json.dumps(r) + "\n" for r in ROWS))
        self.rec = {"dev_split_traffic_sha256": C.file_sha256(self.traffic), "dev_split_messages_sha256": WANT["messages_sha256"],
                    "dev_split_labelled_sha256": WANT["labelled_sha256"], "dev_split_n_rows_read": 3, "dev_split_n_left_out": 1,
                    "staging_code_sha256": {rel: C.file_sha256(os.path.join(C.EDV0, rel)) for rel in C.STAGING_FILES},
                    "traffic_checker_side_only": True, "read_audit_scope": C.READ_AUDIT_SCOPE}

    def tearDown(self):
        shutil.rmtree(self.d)

    def read(self, **over):
        p = {"stage": "structure_read", "gap": "G1", "source": "staged", "n_rows_read": 3, "n_rows_left_out": 1,
             "rows_read_messages_sha256": WANT["messages_sha256"], "rows_read_labelled_sha256": WANT["labelled_sha256"],
             "reads_outside_stage": 0, "reads_in_stage": 3}
        p.update(over)
        return {"payload": p}

    def test_known_answers(self):
        self.assertEqual(C.staged_set(self.traffic), WANT)

    def test_accepts_a_matching_run(self):
        e, info = C.staged_errors(self.rec, self.traffic, [self.read(), self.read(gap="G2")])
        self.assertEqual(e, [])
        self.assertTrue(any("2 ledger records" in x for x in info))

    def test_partial_read_fails(self):
        sub = h(READ_LINES[:2])
        e, _ = C.staged_errors(self.rec, self.traffic, [self.read(n_rows_read=2, n_rows_left_out=2, rows_read_labelled_sha256=sub)])
        self.assertEqual(len(e), 3, e)

    def test_wrong_label_fails(self):
        wrong = h(["tcp:0a0b:yy", "tcp:0e:qq", "tcp:0f:!malformed"])   # same messages, one label changed
        e, _ = C.staged_errors(self.rec, self.traffic, [self.read(rows_read_labelled_sha256=wrong)])
        self.assertEqual(len(e), 1, e)
        self.assertIn("rows_read_labelled_sha256", e[0])

    def test_file_sha_mismatch_fails(self):
        with open(self.traffic, "a") as f:
            f.write(json.dumps({"input_id": "r7", "transport": "tcp", "hex": "10", "label": "zz"}) + "\n")
        e, _ = C.staged_errors(self.rec, self.traffic, [self.read()])
        self.assertTrue(e and "freeze record pins" in e[0], e)

    def test_read_audit_fails(self):
        self.assertTrue(C.staged_errors(self.rec, self.traffic, [self.read(reads_outside_stage=1)])[0])
        self.assertTrue(C.staged_errors(self.rec, self.traffic, [self.read(reads_in_stage=2)])[0])
        p = self.read()
        del p["payload"]["reads_outside_stage"]
        self.assertTrue(C.staged_errors(self.rec, self.traffic, [p])[0])
        self.assertTrue(C.staged_errors(self.rec, self.traffic, [])[0])   # no structure_read record at all

    def test_record_value_mismatch_fails(self):
        rec = dict(self.rec, dev_split_n_left_out=0)
        self.assertTrue(C.staged_errors(rec, self.traffic, [self.read()])[0])

    def test_staging_code_pin_mismatch_fails(self):
        rec = dict(self.rec, staging_code_sha256=dict(self.rec["staging_code_sha256"], **{C.STAGING_FILES[0]: "0" * 64}))
        e, _ = C.staged_errors(rec, self.traffic, [self.read()])
        self.assertTrue(e and "new freeze" in e[0], e)

    def test_fail_closed_inputs(self):
        self.assertTrue(C.staged_errors(None, self.traffic, [])[0])
        self.assertTrue(C.staged_errors(dict(self.rec, traffic_checker_side_only=False), self.traffic, [])[0])
        self.assertTrue(C.staged_errors(dict(self.rec, read_audit_scope="sees everything"), self.traffic, [self.read()])[0])
        self.assertTrue(C.staged_errors(self.rec, None, [])[0])
        self.assertTrue(C.staged_errors(self.rec, os.path.join(self.d, "missing.jsonl"), [])[0])


if __name__ == "__main__":
    unittest.main()
