"""NEWPROTO-ARMS tests (plan cb0dbed1, CF rulings 16:58Z). The shared compiler is SYNTH-B's research/evo/edv0/profile1/compile.py
(or NEWPROTO_COMPILER=DIR); its compile.matches is the reference semantics every arm's dev check uses."""
import base64
import hashlib
import json
import os
import subprocess
import sys
import tempfile
import unittest
import zlib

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


S = A.edv0_module("synth")     # the engine entrant's structure/1 -> profile/1 mapping (addendum 1 (B))

# one structure/1 predicate of every kind the entrant's mapping knows, mapped and unmapped (CF: test every kind)
PRED_KINDS = [
    {"pred": "len_min", "value": 6}, {"pred": "len_max", "value": 60},
    {"pred": "const", "offset": 0, "values": [0xca]}, {"pred": "enum", "offset": 1, "values": [0xfe, 0x01]},
    {"pred": "const", "offset": 70, "values": [1]},                                        # unmapped: offset > 63
    {"pred": "prefix", "hex": "cafe"},
    {"pred": "length_field", "offset": 0, "width": 1, "order": "big", "adjust": 0},
    {"pred": "length_field", "offset": 0, "width": 1, "order": "ber", "adjust": 0},        # unmapped: ber
    {"pred": "length_field", "offset": 0, "width": 2, "order": "little", "adjust": -1},    # unmapped: negative adjust
    {"pred": "transform_valid", "transform": "xor1", "param": 90, "validator": "json", "start": 0},
    {"pred": "transform_valid", "transform": "base64", "param": None, "validator": "json", "start": 0},   # unmapped transform
    {"pred": "transform_valid", "transform": "xor1", "param": 90, "validator": "printable_balanced", "start": 0},
    {"pred": "transform_valid", "transform": "xor1", "param": 90, "validator": "json", "start": 2},       # unmapped start
    {"pred": "entropy_max", "value": 3},                                                    # unmapped: not in the language
]


class Struct0(unittest.TestCase):
    TR = {"pred": "transport", "values": ["udp"]}
    ST = {"conjunction": [TR, {"pred": "const", "offset": 0, "values": [0xca]}, {"pred": "len_min", "value": 6}]}

    def test_one_record_maps_like_the_entrant(self):
        r = A.run(C, fixture(), T, "STRUCT0-ALONE", structure=self.ST)
        self.assertIsNone(r["abstain"])
        self.assertEqual(r["checks_used"], 1)
        want = S.merge_const_runs(S.atoms(self.ST["conjunction"][1])[0] + S.atoms(self.ST["conjunction"][2])[0])
        self.assertEqual(r["profile"]["clauses"], C.canonical(A.doc(T, "STRUCT0-ALONE", clauses=[
            {"transport": "udp", "atoms": want}]))["clauses"])
        self.assertEqual(r["struct0"]["row_label"], "STRUCT0-ALONE")

    def test_every_predicate_kind_is_mapped_or_left_out_exactly_as_the_entrant_does(self):
        for p in PRED_KINDS:
            try:
                want, why = S.atoms(p)
            except ValueError as e:
                want, why = [], str(e)
            prof, rep = None, None
            try:
                prof, rep = A.struct0_to_profile(T, [{"conjunction": [self.TR, p]}, self.ST], [])
            except A.Refused:
                self.fail(p)
            if why:
                self.assertEqual(rep["left_out"], [{"record": 0, "pred": p["pred"], "why": why}], p)
                self.assertEqual(rep["row_label"], "STRUCT0-ALONE (partial: 1 of 2 records)")
                self.assertEqual(len(prof["clauses"]), 1)
            else:
                self.assertEqual(rep["left_out"], [], p)
                self.assertEqual(prof["clauses"][0]["atoms"], S.merge_const_runs(want), p)

    def test_a_list_of_records_is_one_clause_each(self):
        st = [self.ST, {"conjunction": [self.TR, {"pred": "len_max", "value": 9}]}]
        r = A.run(C, fixture(), T, "STRUCT0-ALONE", structure=st)
        self.assertEqual(len(r["profile"]["clauses"]), 2)
        self.assertEqual((r["struct0"]["records"], r["struct0"]["used"]), (2, 2))

    def test_a_planted_unmapped_predicate_leaves_the_record_out_and_abstains_when_none_is_left(self):
        st = {"conjunction": self.ST["conjunction"] + [{"pred": "entropy_max", "value": 3}]}
        r = A.run(C, fixture(), T, "STRUCT0-ALONE", structure=st)
        self.assertIsNone(r["profile"])
        self.assertIn("no STRUCT-0 record left", r["abstain"])
        self.assertIn("entropy_max", r["abstain"])
        self.assertEqual(r["checks_used"], 0)

    def test_a_record_without_a_transport_predicate_is_left_out(self):
        st = [self.ST, {"conjunction": [{"pred": "len_min", "value": 4}]}]
        prof, rep = A.struct0_to_profile(T, st)
        self.assertEqual(len(prof["clauses"]), 1)
        self.assertEqual(rep["left_out"][0]["record"], 1)
        self.assertIn("no transport predicate", rep["left_out"][0]["why"])

    def test_a_whole_profile_compiler_refusal_is_labelled_as_such(self):
        st = {"conjunction": [{"pred": "transport", "values": ["tcp"]},
                              {"pred": "transform_valid", "transform": "xor1", "param": 90, "validator": "json", "start": 0}]}
        rows = [row(i, "tcp", "cafe%02x" % i, T) for i in range(3)] + [row(9, "tcp", "0001", "other")]
        r = A.run(C, rows, T, "STRUCT0-ALONE", structure=st)
        self.assertIsNone(r["profile"])
        self.assertTrue(r["abstain"].startswith("compiler refused whole profile (1 records)"), r["abstain"])
        self.assertEqual(r["struct0"]["row_label"], "STRUCT0-ALONE (compiler refused whole profile, 1 records)")

    def test_struct0_abstain_is_passed_on(self):
        r = A.run(C, fixture(), T, "STRUCT0-ALONE", structure={"abstain": "too few positives"})
        self.assertIsNone(r["profile"])
        self.assertIn("STRUCT-0 abstained", r["abstain"])


class DevHalf(unittest.TestCase):
    """Addendum 1 (A): --dev-half learns on one half of the pinned split; the other half is scored once, report-only."""

    def rows(self):
        return fixture() + [row(200 + k, "udp", "cafe%02x997a00" % k, T) for k in range(10)]

    def test_without_the_flag_nothing_changes(self):
        for arm in ("FIXED-PREFIX", "SIG-OFFSET", "MEMORISE"):
            r = A.run(C, self.rows(), T, arm)
            self.assertNotIn("dev_half", r)
            self.assertNotIn("heldout_dev", r)

    def test_struct0_other_half_is_held_out_only_when_the_structure_manifest_shows_the_same_half(self):
        rows = self.rows()
        st = Struct0.ST
        on, _ = A.dev_half_rows(rows, "A")
        good = {"dev_half": "A", "datasets": [{"rows_read_messages_sha256": A.messages_sha(on)}]}
        for sm, held in ((good, True), (dict(good, dev_half="B"), False), (None, False)):
            r = A.run(C, rows, T, "STRUCT0-ALONE", structure=st, dev_half="A", structure_manifest=sm)
            self.assertEqual(r["heldout_dev"]["label"].startswith("held-out dev"), held, sm)
            self.assertIn("report-only", r["heldout_dev"]["label"])

    def test_the_split_is_synth_selects_and_the_other_half_is_scored_once(self):
        SS = A.edv0_module("synth_select")
        rows = self.rows()
        r = A.run(C, rows, T, "MEMORISE", dev_half="A")
        on = [x for x in rows if SS.side(x["d"].hex(), SS.DEV_SPLIT_SEED) == "A"]
        off = [x for x in rows if SS.side(x["d"].hex(), SS.DEV_SPLIT_SEED) == "B"]
        self.assertTrue(on and off)
        self.assertEqual(r["dev_half"]["rows_read"], len(on))
        self.assertEqual(r["dev_half"]["rows_read_messages_sha256"], hashlib.sha256(
            "\n".join(sorted("%s:%s" % (x["transport"], x["d"].hex()) for x in on)).encode()).hexdigest())
        self.assertEqual(r["final"]["n_pos"] + r["final"]["n_neg"], len(on))
        h = r["heldout_dev"]
        self.assertEqual(h["n_pos"] + h["n_neg"], len(off))
        self.assertIn("report-only", h["label"])
        self.assertEqual(len(r["check_log"]), r["checks_used"])          # the held-out read charges nothing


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
                "C=A.load_compiler(%r);rs=[A.run(C,T.fixture(),T.T,a) for a in ('FIXED-PREFIX','SIG-OFFSET','MEMORISE','FIXED-PREFIX+M','SIG-OFFSET+M')];"
                "[r.pop('_menu_search_wall_s',None) for r in rs];print(json.dumps(rs,"
                "sort_keys=True,default=str))") % (ARMS_DIR, COMPILER)
        outs = []
        for seed in ("0", "12345"):
            env = dict(os.environ, PYTHONHASHSEED=seed)
            r = subprocess.run([sys.executable, "-B", "-c", code], capture_output=True, text=True, env=env, cwd=ARMS_DIR)
            self.assertEqual(r.returncode, 0, r.stderr)
            outs.append(hashlib.sha256(r.stdout.encode()).hexdigest())
        self.assertEqual(outs[0], outs[1])


def _xor(b, k):
    return bytes(x ^ k for x in b)


def _blocked(P, skips=(0,), junk=b"!!!!"):
    """Negatives that copy the positives' first `skip` bytes and then their whole common prefix after it, then junk: they block
    every identity prefix at those starts, so only a menu decoding can separate P from N."""
    out = []
    for sk in skips:
        pre = P[0][:sk] + A._common_prefix([d[sk:] for d in P])
        out += [pre + junk + bytes([i]) for i in range(8)]
    return out


def _rows(P, N, transport="udp"):
    return [row(i, transport, d.hex(), T) for i, d in enumerate(P)] + \
        [row(100 + i, transport, d.hex(), "other") for i, d in enumerate(N)]


class MenuArms(unittest.TestCase):
    """+M arms (plan rev 2, 2c20a8f7): the menu rev 2 settings, the entrant's first-setting rule, identity at position 1."""

    def run_arm(self, rows, arm):
        r = A.run(C, rows, T, arm)
        r.pop("_menu_search_wall_s", None)
        return r

    def test_identity_first_makes_the_plain_run_a_prefix(self):
        for plain in ("FIXED-PREFIX", "SIG-OFFSET"):
            p, m = self.run_arm(fixture(), plain), self.run_arm(fixture(), plain + "+M")
            self.assertEqual(m["profile"]["clauses"], p["profile"]["clauses"])
            self.assertEqual(m["checks_used"], p["checks_used"])
            self.assertEqual([(x["tp"], x["fp"]) for x in m["check_log"]], [(x["tp"], x["fp"]) for x in p["check_log"]])
            self.assertEqual(m["menu"]["selected"]["udp"]["const_run"], ["id", 0, 0])
            self.assertEqual(m["menu"]["passed_by"], {"udp": "identity"})

    def test_json_under_xor_passes_through_the_validator_step(self):
        P = [_xor(json.dumps({"op": i, "name": "n%d" % i}).encode(), 0x5a) for i in range(10)]
        N = _blocked(P) + [d[:-1] + bytes([d[-1] ^ 0xff]) for d in P]   # same tokens as P, but no longer json once decoded
        for arm in ("FIXED-PREFIX+M", "SIG-OFFSET+M"):
            r = self.run_arm(_rows(P, N), arm)
            self.assertIsNone(r["abstain"], arm)
            self.assertEqual(r["menu"]["selected"]["udp"]["json"], ["xor", 0x5a, 0])
            self.assertTrue(r["menu"]["passed_by"]["udp"].startswith("menu json"))
            self.assertEqual((r["final"]["dev_tp"], r["final"]["dev_fp"]), (10, 0))   # compile.matches agrees with the arm

    def test_the_first_setting_that_holds_on_p_is_taken_even_when_n_leaves_no_candidate(self):
        P = [base64.b64encode(b"HELLO-" + bytes([65 + i]) * (i + 1)) for i in range(10)]
        N = _blocked(P) + [base64.b64encode(b"OTHER-" + bytes([i])) for i in range(10)]
        r = self.run_arm(_rows(P, N), "FIXED-PREFIX+M")
        self.assertEqual(r["menu"]["selected"]["udp"]["const_run"], ["id", 0, 0])   # not base64: identity holds first
        self.assertFalse(str(r["menu"]["passed_by"]).startswith("{'udp': 'identity'"))
        self.assertNotIn("menu const_run", str(r["menu"]["passed_by"]))

    def test_deflate_const_run_when_no_earlier_setting_holds(self):
        texts = [b"HELLO-world-" + bytes([97 + i]) * (5 + 3 * i) for i in range(10)]

        def deflate(b, level):
            c = zlib.compressobj(level, zlib.DEFLATED, -15)
            return c.compress(b) + c.flush()
        P = [deflate(t, 0 if i % 2 else 9) for i, t in enumerate(texts)]        # stored and compressed: no raw common prefix
        self.assertEqual(A._common_prefix(P), b"")
        N = [deflate(b"OTHER-" + bytes([i]) * 9, 9) for i in range(10)]
        r = self.run_arm(_rows(P, N), "FIXED-PREFIX+M")
        self.assertIsNone(r["abstain"])
        self.assertEqual(r["menu"]["selected"]["udp"]["const_run"], ["deflate", 0, 0])
        self.assertEqual(r["menu"]["passed_by"], {"udp": "menu const_run ['deflate', 0, 0]"})
        self.assertEqual((r["final"]["dev_tp"], r["final"]["dev_fp"]), (10, 0))

    def test_tcp_tv_profiles_carry_the_length_field(self):
        bodies = [_xor(json.dumps({"op": i, "pad": "x" * (3 * i)}).encode(), 0x5a) for i in range(10)]
        P = [bytes([len(b)]) + b for b in bodies]
        N = _blocked(P, skips=(0, 1)) + [p[:-1] + bytes([p[-1] ^ 0xff]) for p in P]
        r = self.run_arm(_rows(P, N, "tcp"), "FIXED-PREFIX+M")
        self.assertIsNone(r["abstain"])
        self.assertEqual(r["menu"]["selected"]["tcp"]["json"], ["xor", 0x5a, 1])
        self.assertIn({"a": "lenfield", "o": 0, "w": 1, "e": "be", "c": 1}, r["profile"]["clauses"][0]["atoms"])
        self.assertEqual((r["final"]["dev_tp"], r["final"]["dev_fp"]), (10, 0))

    def test_the_wall_bound_voids_the_run(self):
        P = [_xor(json.dumps({"op": i}).encode(), 0x5a) for i in range(6)]
        P_, N_ = A.split(_rows(P, _blocked(P)), T)
        old = A.MENU_WALL_S
        A.MENU_WALL_S = -1.0
        try:
            with self.assertRaises(A.MenuVoid):
                A._menu_arm(C, T, "X", P_, N_, A.Checker(C, P_, N_), A._prefix_step, A._prefix_holds)
        finally:
            A.MENU_WALL_S = old

    def test_js_is_offered_once_only_after_tv_json_admits_a_negative(self):
        """Menu rev 3 (CF 2c): with a compiler that has fit_js, tv json + one js atom fitted on P; with a rev-2 compiler, js is
        not available and the arm says so."""
        P = [_xor(json.dumps({"op": i, "name": "n%d" % i}).encode(), 0x5a) for i in range(10)]
        N = _blocked(P) + [_xor(json.dumps({"zz": i}).encode(), 0x5a) for i in range(5)]   # valid json, other keys
        r = self.run_arm(_rows(P, N), "FIXED-PREFIX+M")
        if hasattr(C, "fit_js"):
            self.assertEqual(r["menu"]["js"], "available")
            self.assertEqual(r["menu"]["passed_by"], {"udp": "menu json+js ['xor', 90, 0]"})
            atoms = r["profile"]["clauses"][0]["atoms"]
            js = [a for a in atoms if a["a"] == "js"][0]
            self.assertEqual(js["keys_hex"], sorted(k.hex() for k in (b"name", b"op")))
            self.assertTrue(any(a["a"] == "tv" and a["v"] == "json" for a in atoms))     # the profile form: tv json + js
            self.assertEqual(r["check_log"][-2]["fp"], 5)                               # tv json alone admitted the negatives
            self.assertEqual((r["final"]["dev_tp"], r["final"]["dev_fp"]), (10, 0))
        else:
            self.assertEqual(r["menu"]["js"], "not available (menu rev 2 compiler)")
            self.assertIsNone(r["profile"])

    def test_fit_js_takes_lenient_documents(self):
        """CF 05:10Z condition 1: the shared compile.fit_js on lenient documents. NaN, Infinity and -Infinity are number tokens
        (num = the longest token, -Infinity = 9 bytes) and type number for top; nothing else about them is special."""
        if not hasattr(C, "fit_js"):                      # menu rev 2 compiler: no fit_js, the js step is inert (README)
            self.assertFalse(hasattr(C, "js_holds"))
            return
        docs = [b'{"a": NaN, "b": 1}', b'{"a": Infinity, "b": [2]}', b'{"a": -Infinity, "b": {"c": 3}}']
        for d in docs:
            self.assertTrue(C.is_json(d, strict=False))
            self.assertFalse(C.is_json(d, strict=True))
        f = C.fit_js(docs)
        self.assertEqual(f["depth"], 2)
        self.assertEqual(f["num"], len(b"-Infinity"))
        self.assertEqual(f["top"], ["array", "number", "object"])
        self.assertEqual(f["keys_hex"], [b"a".hex(), b"b".hex()])
        for d in docs:                                    # the fitted lenient atom holds on every document it was fitted on
            self.assertTrue(C.js_holds(dict({"a": "js", "t": "id", "k": 0, "s": 0, "mode": "lenient"}, **f), d))

    def test_lenient_js_only_when_no_setting_is_strict(self):
        """Plan JS_RULE rev 1 (prereg §B5): one positive carries NaN, so no setting gives strict tv json on every positive; the
        first setting where the lenient grammar holds gives ONE lenient js profile, limits from fit_js."""
        docs = [json.dumps({"op": i, "name": "n%d" % i}).encode() for i in range(9)] + [b'{"op": NaN, "name": "n9"}']
        P = [_xor(d, 0x5a) for d in docs]
        N = _blocked(P) + [_xor(json.dumps({"zz": i}).encode(), 0x5a) for i in range(5)]
        r = self.run_arm(_rows(P, N), "FIXED-PREFIX+M")
        if not hasattr(C, "fit_js"):
            self.assertIsNone(r["menu"]["selected"]["udp"]["json"])
            self.assertNotIn("json_mode", r["menu"])
            return
        self.assertEqual(r["menu"]["selected"]["udp"]["json"], ["xor", 0x5a, 0])
        self.assertEqual(r["menu"]["json_mode"], {"udp": "lenient"})
        self.assertEqual(r["menu"]["passed_by"], {"udp": "menu json lenient js ['xor', 90, 0]"})
        atoms = r["profile"]["clauses"][0]["atoms"]
        self.assertFalse(any(a["a"] == "tv" for a in atoms))                  # no strict tv json atom exists to offer
        js = [a for a in atoms if a["a"] == "js"][0]
        self.assertEqual(js, dict({"a": "js", "t": "xor", "k": 0x5a, "s": 0, "mode": "lenient"}, **C.fit_js(docs)))
        self.assertEqual(r["checks_used"], 1)                                 # ONE lenient profile
        self.assertEqual((r["final"]["dev_tp"], r["final"]["dev_fp"]), (10, 0))

    def test_the_js_atom_is_the_shared_offer_js_output(self):
        """SYNTH-B 05:13Z: the +M arms CALL compile.offer_js (one shared offer rule), strict and lenient alike."""
        strict = [_xor(json.dumps({"op": i, "name": "n%d" % i}).encode(), 0x5a) for i in range(10)]
        lenient = strict[:9] + [_xor(b'{"op": NaN, "name": "n9"}', 0x5a)]
        for P in (strict, lenient):
            N = _blocked(P) + [_xor(json.dumps({"zz": i}).encode(), 0x5a) for i in range(5)]
            r = self.run_arm(_rows(P, N), "FIXED-PREFIX+M")
            if not hasattr(C, "offer_js"):
                self.assertEqual(r["menu"]["js"], "not available (menu rev 2 compiler)")
                continue
            js = next(a for a in r["profile"]["clauses"][0]["atoms"] if a["a"] == "js")
            self.assertEqual(js, dict(C.offer_js(P)))

    def test_a_strict_setting_anywhere_wins_over_an_earlier_lenient_one(self):
        """CF 05:13Z issue 2, a real case: ' NaN ' etc. are lenient-only JSON at identity (the first menu setting), and xor 2
        turns each into a strict JSON string ('"LcL"'), a LATER setting. Two passes over the whole menu: strict xor 2 wins."""
        P = [b" NaN ", b" Infinity ", b" -Infinity "]
        if not hasattr(C, "offer_js"):
            r = self.run_arm(_rows(P, _blocked(P)), "FIXED-PREFIX+M")
            self.assertNotIn("json_mode", r["menu"])
            return
        self.assertEqual(C.offer_js(P, settings=[("id", 0)])["mode"], "lenient")     # an earlier lenient-only setting exists
        self.assertTrue(all(C.is_json(C.tv_decode("xor", 2, d), strict=True) for d in P))
        r = self.run_arm(_rows(P, _blocked(P)), "FIXED-PREFIX+M")
        self.assertEqual(r["menu"]["json_mode"], {"udp": "strict"})
        self.assertEqual(r["menu"]["selected"]["udp"]["json"], ["xor", 2, 0])

    def test_the_strict_pass_refuses_nan(self):
        """CF 05:13Z issue 3: pass 1 is strict tv json (compile.tv_holds: UTF-8 + is_json(strict=True)), which refuses NaN,
        Infinity and -Infinity; only pass 2 (the json atom's grammar) takes them."""
        for d in (b'{"a": NaN}', b"[Infinity]", b"-Infinity"):
            self.assertFalse(C.tv_holds({"a": "tv", "t": "id", "k": 0, "s": 0, "v": "json"}, d))
            if hasattr(C, "offer_js"):
                self.assertEqual(C.offer_js([d])["mode"], "lenient")

    def test_a_lenient_profile_that_admits_a_negative_is_offered_once(self):
        """CF 05:13Z issue 1: lenient mode is ONE profile. If it admits a negative, the json step stops: no step (b), no
        second js profile (later validator steps may still run, as plan rev 2's step order says)."""
        docs = [json.dumps({"op": i, "name": "n%d" % i}).encode() for i in range(9)] + [b'{"op": NaN, "name": "n9"}']
        P = [_xor(d, 0x5a) for d in docs]
        N = _blocked(P) + [_xor(json.dumps({"op": 100 + i, "name": "m"}).encode(), 0x5a) for i in range(5)]  # same shape
        P_, N_ = A.split(_rows(P, N), T)
        offered = []

        class Spy(A.Checker):
            def check(self, prof):
                offered.append(prof)
                return A.Checker.check(self, prof)
        chk = Spy(C, P_, N_)
        prof, _, report, _ = A._menu_arm(C, T, "X", P_, N_, chk, A._prefix_step, A._prefix_holds)
        js_offers = [q for q in offered if any(a["a"] == "js" for c in q["clauses"] for a in c["atoms"])]
        if not hasattr(C, "offer_js"):
            self.assertEqual(js_offers, [])
            return
        self.assertEqual(report["json_mode"], {"udp": "lenient"})
        self.assertEqual(len(js_offers), 1)
        self.assertGreater(chk.log[offered.index(js_offers[0])]["fp"], 0)    # it admitted the same-shape negatives
        self.assertFalse(prof is not None and any(a["a"] == "js" for c in prof["clauses"] for a in c["atoms"]))

    def test_the_output_names_the_menu_revision_in_use(self):
        """CF 07:31Z issue 1: rev 2's transform sha always; with a compiler that offers js, menu rev 3 is named and pinned too."""
        P = [_xor(json.dumps({"op": i}).encode(), 0x5a) for i in range(6)]
        r = self.run_arm(_rows(P, _blocked(P)), "FIXED-PREFIX+M")
        self.assertEqual(r["menu"]["transform_menu_sha256"], A.MENU_SHA256)
        if hasattr(C, "offer_js"):
            self.assertEqual((r["menu"]["menu_rev"], r["menu"]["menu_rev3_sha256"]), (3, A.MENU_REV3_SHA256))
        else:
            self.assertEqual(r["menu"]["menu_rev"], 2)
            self.assertNotIn("menu_rev3_sha256", r["menu"])

    def test_step_b_reads_the_json_steps_own_check(self):
        """CF 07:31Z issue 2: when every json profile was already offered (in `seen`), json charges nothing, and an earlier
        step's FP must not trigger step (b)."""
        if not hasattr(C, "offer_js"):
            return                                       # no js: step (b) cannot exist (covered by the rev 2 tests)
        P = [_xor(json.dumps({"op": i, "name": "n%d" % i}).encode(), 0x5a) for i in range(10)]
        N = _blocked(P) + [_xor(json.dumps({"zz": i}).encode(), 0x5a) for i in range(5)]
        P_, N_ = A.split(_rows(P, N), T)
        tv = {"a": "tv", "t": "xor", "k": 0x5a, "s": 0, "v": "json"}
        dup = A.doc(T, "X", clauses=[{"transport": "udp", "atoms": [tv]}])

        def step1(pdec, ndec, t, k, s, fr):              # const_run step offers EXACTLY the json profile first (FP > 0)
            return [[tv]] if (t, k, s) == ("id", 0, 0) else []
        offered = []

        class Spy(A.Checker):
            def check(self, prof):
                offered.append(prof)
                return A.Checker.check(self, prof)
        chk = Spy(C, P_, N_)
        prof, _, _, _ = A._menu_arm(C, T, "X", P_, N_, chk, step1, lambda pdec: True)
        self.assertEqual(json.dumps(offered[0], sort_keys=True), json.dumps(dup, sort_keys=True))
        self.assertGreater(chk.log[0]["fp"], 0)
        js_offers = [q for q in offered if any(a["a"] == "js" for c in q["clauses"] for a in c["atoms"])]
        self.assertEqual(js_offers, [])                  # json charged nothing, so (b) did not fire on const_run's FP
        self.assertIsNone(prof)

    def test_const_run_is_never_tried_with_xor_or_autokey(self):
        seen = []

        def spy(pdec, ndec, t, k, s, fr):
            seen.append(t)
            return []
        P = [_xor(json.dumps({"op": i}).encode(), 0x5a) for i in range(6)]
        rows = _rows(P, _blocked(P))
        P_, N_ = A.split(rows, T)
        A._menu_arm(C, T, "X", P_, N_, A.Checker(C, P_, N_), spy, lambda pdec: True)
        self.assertTrue(seen)
        self.assertFalse(set(seen) & {"xor", "autokey"})

    def test_a_spent_budget_charges_nothing_more(self):
        P = [_xor(json.dumps({"op": i}).encode(), 0x5a) for i in range(6)]
        rows = _rows(P, _blocked(P))
        P_, N_ = A.split(rows, T)
        chk = A.Checker(C, P_, N_)
        chk.used = A.B
        prof, why, _, _ = A._menu_arm(C, T, "X", P_, N_, chk, A._prefix_step, A._prefix_holds)
        self.assertIsNone(prof)
        self.assertEqual(chk.used, A.B)
        self.assertIn("within B", why)

    def test_abstains_and_reports_when_no_setting_holds(self):
        P = [bytes([i, 200 - i, (7 * i) % 256, 255, i * 3]) for i in range(1, 9)]   # no shared prefix, length field or text
        r = self.run_arm(_rows(P, [P[0]]), "FIXED-PREFIX+M")
        self.assertIsNone(r["profile"])
        self.assertEqual(r["checks_used"], 0)
        self.assertEqual(r["menu"]["selected"]["udp"], {"const_run": None, "json": None, "printable_balanced": None})
        self.assertEqual(r["menu"]["transform_menu_sha256"], A.MENU_SHA256)


if __name__ == "__main__":
    unittest.main()
