"""NEWPROTO-ARMS tests (plan cb0dbed1, CF rulings 16:58Z). The shared compiler is SYNTH-B's research/evo/edv0/profile1/compile.py
(or NEWPROTO_COMPILER=DIR); its compile.matches is the reference semantics every arm's dev check uses."""
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ARMS_DIR = os.path.dirname(HERE)
sys.path.insert(0, ARMS_DIR)
import arms as A   # noqa: E402

COMPILER = os.environ.get("NEWPROTO_COMPILER") or os.path.normpath(
    os.path.join(ARMS_DIR, "..", "..", "..", "evo", "edv0", "profile1"))
C = A.load_compiler(COMPILER)
T = "toy-proto"


def row(i, transport, hexs, label):
    return {"i": i, "transport": transport, "d": bytes.fromhex(hexs), "label": label}


def fixture():
    """Target rows: UDP, prefix 'cafe', byte 0x7a at offset 4 in every row. Negatives share neither."""
    rows, i = [], 0
    for k in range(10):
        rows.append(row(i, "udp", "cafe%02x%02x7a%02x" % (k, k + 1, k * 3), T))
        i += 1
    for k in range(30):
        rows.append(row(i, "udp", "%02x%02x0102030405" % (k + 1, k + 2), "other"))
        i += 1
    for k in range(5):
        rows.append(row(i, "tcp", "cafe00000000", "other"))   # TCP rows with the prefix: other transport, must not matter
        i += 1
    return rows


def lev(a, b):
    """Plain reference Levenshtein (full DP)."""
    prev = list(range(len(b) + 1))
    for i in range(1, len(a) + 1):
        cur = [i] + [0] * len(b)
        for j in range(1, len(b) + 1):
            cur[j] = min(prev[j] + 1, cur[j - 1] + 1, prev[j - 1] + (a[i - 1] != b[j - 1]))
        prev = cur
    return prev[len(b)]


class Arms(unittest.TestCase):
    def test_memorise_is_a_lookup_of_every_distinct_positive_with_near_2(self):
        r = A.run(C, fixture(), T, "MEMORISE")
        self.assertIsNone(r["abstain"])
        self.assertEqual(r["checks_used"], 1)
        self.assertEqual(len(r["profile"]["lookup"]), 10)
        self.assertTrue(all(e["near"] == 2 and e["transport"] == "udp" for e in r["profile"]["lookup"]))
        self.assertEqual(r["profile"]["clauses"], [])

    def test_memorise_on_tcp_emits_lookup_entries_charged_once(self):
        rows = [row(i, "tcp", "beef%04x" % i, T) for i in range(5)] + [row(9, "tcp", "0001", "other")]
        r = A.run(C, rows, T, "MEMORISE")
        self.assertIsNone(r["abstain"])
        self.assertEqual(r["checks_used"], 1)
        self.assertTrue(all(e["transport"] == "tcp" and e["near"] == 2 for e in r["profile"]["lookup"]))
        self.assertEqual((r["final"]["dev_tp"], r["final"]["dev_fp"]), (5, 0))

    def test_a_profile_the_compiler_refuses_is_an_uncharged_abstention(self):
        rows = [row(i, "udp", "%08x" % i, T) for i in range(C.MAX_LOOKUP + 1)]    # one entry more than the schema allows
        r = A.run(C, rows, T, "MEMORISE")
        self.assertIsNone(r["profile"])
        self.assertIn("profile/1 refused by the compiler", r["abstain"])
        self.assertEqual(r["checks_used"], 0)

    def test_fixed_prefix_finds_the_longest_negative_free_prefix(self):
        r = A.run(C, fixture(), T, "FIXED-PREFIX")
        self.assertIsNone(r["abstain"])
        atoms = r["profile"]["clauses"][0]["atoms"]
        self.assertIn({"a": "bytes", "at": "start", "o": 0, "hex": "cafe"}, atoms)
        self.assertEqual((r["final"]["dev_tp"], r["final"]["dev_fp"]), (10, 0))
        self.assertEqual(r["checks_used"], 1)

    def test_sig_offset_uses_full_support_tokens_free_of_negatives(self):
        r = A.run(C, fixture(), T, "SIG-OFFSET")
        self.assertIsNone(r["abstain"])
        self.assertEqual((r["final"]["dev_tp"], r["final"]["dev_fp"]), (10, 0))
        self.assertLessEqual(r["checks_used"], A.B)

    def test_budget_is_never_exceeded(self):
        chk = A.Checker(C, [], [])
        prof = A.doc(T, "X", clauses=[{"transport": "udp", "atoms": [{"a": "len_ge", "n": 1}]}])
        for _ in range(A.B):
            chk.check(prof)
        with self.assertRaises(A.Refused):
            chk.check(prof)

    def test_abstains_with_a_reason_when_nothing_qualifies(self):
        rows = [row(0, "udp", "0102", T), row(1, "udp", "0102", "other")]
        for arm in ("FIXED-PREFIX", "SIG-OFFSET"):
            r = A.run(C, rows, T, arm)
            self.assertIsNone(r["profile"])
            self.assertTrue(r["abstain"])


class Struct0(unittest.TestCase):
    ST = {"conjunction": [{"pred": "transport", "values": ["udp"]}, {"pred": "const", "offset": 0, "values": [0xca]},
                          {"pred": "len_min", "value": 6}]}

    def test_maps_one_to_one(self):
        r = A.run(C, fixture(), T, "STRUCT0-ALONE", structure=self.ST)
        self.assertIsNone(r["abstain"])
        self.assertEqual(r["checks_used"], 1)
        atoms = r["profile"]["clauses"][0]["atoms"]
        self.assertEqual(len(atoms), 2)

    def test_a_planted_unmapped_predicate_abstains_with_the_reason(self):
        st = {"conjunction": self.ST["conjunction"] + [{"pred": "entropy_max", "value": 3}]}
        r = A.run(C, fixture(), T, "STRUCT0-ALONE", structure=st)
        self.assertIsNone(r["profile"])
        self.assertIn("unmapped structure/1 predicate 'entropy_max'", r["abstain"])

    def test_struct0_abstain_is_passed_on(self):
        r = A.run(C, fixture(), T, "STRUCT0-ALONE", structure={"abstain": "too few positives"})
        self.assertIsNone(r["profile"])
        self.assertIn("STRUCT-0 abstained", r["abstain"])


class Near(unittest.TestCase):
    def test_lookup_near_2_equals_reference_levenshtein_on_fixed_pairs(self):
        base = bytes.fromhex("00112233445566778899")
        pairs = [base, base[:-1], base[:-2], base[:-3], base + b"\x00", base + b"\x00\x01", base + b"\x00\x01\x02",
                 b"\xff" + base[1:], b"\xff\xfe" + base[2:], b"\xff\xfe\xfd" + base[3:], base[1:], base[2:] + b"\x00",
                 base[:4] + base[5:], base[:4] + b"\x77" + base[5:-1], b""]
        prof = C.canonical(A.doc(T, "MEMORISE", lookup=[{"transport": "udp", "hex": base.hex(), "near": 2}]))
        for d in pairs:
            self.assertEqual(C.matches(prof, "udp", d), lev(base, d) <= 2, (d.hex(), lev(base, d)))
        self.assertTrue(any(lev(base, d) == 2 for d in pairs) and any(lev(base, d) == 3 for d in pairs))


class Loader(unittest.TestCase):
    def test_refuses_any_file_not_on_the_allowlist(self):
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "t.jsonl")
            with open(p, "w") as f:
                f.write(json.dumps({"hex": "00", "transport": "udp", "label": "x"}) + "\n")
            with self.assertRaises(A.Refused):
                A.load_rows(p)

    def test_reads_only_the_three_keys(self):
        with open(A.__file__) as f:
            src = f.read()
        body = src[src.index("def load_rows"):src.index("def split")]
        used = set(k for k in ("hex", "transport", "label", "family_case", "split", "provenance", "source", "input_id")
                   if '"%s"' % k in body or "'%s'" % k in body)
        self.assertEqual(used, {"hex", "transport", "label"})


class Controls(unittest.TestCase):
    def test_permuted_labels_change_the_split_deterministically(self):
        rows = fixture()
        a = A.run(C, rows, T, "MEMORISE", permute_seed=7)
        b = A.run(C, rows, T, "MEMORISE", permute_seed=7)
        self.assertEqual(a["pos_ids_sha256"], b["pos_ids_sha256"])
        self.assertNotEqual(a["pos_ids_sha256"], A.run(C, rows, T, "MEMORISE")["pos_ids_sha256"])

    def test_byte_equal_second_run_with_a_different_hash_seed(self):
        code = ("import sys,json;sys.path.insert(0,%r);import arms as A,tests.test_arms as T;"
                "C=A.load_compiler(%r);print(json.dumps([A.run(C,T.fixture(),T.T,a) for a in ('FIXED-PREFIX','SIG-OFFSET','MEMORISE')],"
                "sort_keys=True,default=str))") % (ARMS_DIR, COMPILER)
        outs = []
        for seed in ("0", "12345"):
            env = dict(os.environ, PYTHONHASHSEED=seed)
            r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, env=env, cwd=ARMS_DIR)
            self.assertEqual(r.returncode, 0, r.stderr)
            outs.append(hashlib.sha256(r.stdout.encode()).hexdigest())
        self.assertEqual(outs[0], outs[1])


if __name__ == "__main__":
    unittest.main()
