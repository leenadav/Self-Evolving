"""STRUCT-0 (structure/struct0.py): structure acquisition from labelled flows, on made-up protocols only (no real traffic)."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from structure import struct0 as S   # noqa: E402
from run import operators as OP   # noqa: E402
import subprocess   # noqa: E402


def mkdtemp():
    """A temp dir whose random name holds no refused path token (CI 14 Dec: /tmp/tmpdk5nn_49 matched "dk5")."""
    while True:
        d = tempfile.mkdtemp()
        if not any(r in os.path.abspath(d) for r in S.REFUSED):
            return d


class Struct0(unittest.TestCase):
    def setUp(self):
        self.rows = S.synthetic_rows()
        self._orig_allowed = S.allowed_traffic
        S.allowed_traffic = lambda p: None if os.path.realpath(p).startswith(os.path.realpath(tempfile.gettempdir())) \
            else self._orig_allowed(p)
        self.tdir = mkdtemp()
        self.targets = os.path.join(self.tdir, "burned.json")
        with open(self.targets, "w") as f:
            json.dump(["PA", "PB", "PC", "PD"], f)
        import hashlib
        with open(self.targets, "rb") as f:
            self.tsha = hashlib.sha256(f.read()).hexdigest()

    def test_self_test(self):
        S.allowed_traffic = self._orig_allowed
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
        d = mkdtemp()
        for name in ("traffic_holdout.jsonl", "task_source_sealed_7c3e_x.jsonl"):
            p = os.path.join(d, name)
            with open(p, "w") as f:
                f.write(json.dumps(self.rows[0]) + "\n")
            self.assertEqual(S.main(["--traffic", p, "--targets", self.targets, "--targets-sha", self.tsha, "--target", "PA"]), 2)

    def test_cli_all_labels_writes_opaque_ids(self):
        d = mkdtemp()
        p = os.path.join(d, "dev.jsonl")
        with open(p, "w") as f:
            for r in self.rows:
                f.write(json.dumps(r) + "\n")
        out = os.path.join(d, "out")
        self.assertEqual(S.main(["--traffic", p, "--targets", self.targets, "--targets-sha", self.tsha, "--all-labels", "--out-dir", out, "--no-cv", "--only", "all"]), 0)
        with open(os.path.join(out, "summary.json")) as f:
            summ = json.load(f)["labels"]
        self.assertEqual([x["id"] for x in summ], ["L01", "L02", "L03"])
        self.assertNotIn("PA", json.dumps(summ))

    def test_cli_refuses_custody_sets_before_opening(self):
        # The files do not exist: exit 2 (not FileNotFoundError) shows the check runs before any open.
        for p in ("/nope/dev_knockouts_3/traffic.jsonl", "/nope/dk4/t.jsonl", "/nope/DK5/t.jsonl", "/nope/dev_traffic_full/t.jsonl",
                  "/nope/fixtures/cases.json", "/nope/keyholder/x.jsonl"):
            self.assertEqual(S.main(["--traffic", p, "--targets", self.targets, "--targets-sha", self.tsha, "--target", "PA"]), 2, p)

    def test_byte_equal_across_hash_seeds(self):
        d = mkdtemp()
        p = os.path.join(d, "dev.jsonl")
        with open(p, "w") as f:
            for r in self.rows:
                f.write(json.dumps(r) + "\n")
        outs = []
        for seed in ("0", "1", "4242"):
            o = os.path.join(d, "o%s.json" % seed)
            env = dict(os.environ, PYTHONHASHSEED=seed)
            code = ("import sys; sys.path.insert(0, %r); from structure import struct0 as S; S._TEST_ALLOW.add(%r); "
                    "sys.exit(S.main(%r))" % (os.path.dirname(HERE), p,
                                              ["--traffic", p, "--targets", self.targets, "--targets-sha", self.tsha, "--target", "PA",
                                               "--out", o]))
            subprocess.run([sys.executable, "-B", "-c", code], check=True, env=env)
            with open(o, "rb") as f:
                outs.append(f.read())
        self.assertEqual(len(set(outs)), 1)

    def test_scrambled_keys_renamed_ids_and_shuffle_through_loader(self):
        import random
        a = S.structure(self.rows, "PA")
        rows = [dict(r, input_id="q%d" % (31 * i % 101), source="fam-%d" % i, family_case=bool(i % 2), split="x", provenance="p")
                for i, r in enumerate(self.rows)]
        random.Random(3).shuffle(rows)
        p = os.path.join(self.tdir, "scr.jsonl")
        with open(p, "w") as f:
            for r in rows:
                f.write(json.dumps(r) + "\n")
        self.assertEqual(json.dumps(S.structure(S.load_rows(p), "PA"), sort_keys=True), json.dumps(a, sort_keys=True))

    def test_targets_required_and_enforced(self):
        p = os.path.join(self.tdir, "dev.jsonl")
        with open(p, "w") as f:
            for r in self.rows:
                f.write(json.dumps(r) + "\n")
        only_pa = os.path.join(self.tdir, "pa.json")
        with open(only_pa, "w") as f:
            json.dump({"targets": ["PA"]}, f)
        import hashlib
        with open(only_pa, "rb") as f:
            psha = hashlib.sha256(f.read()).hexdigest()
        # an unpinned targets file is refused
        self.assertEqual(S.main(["--traffic", p, "--targets", only_pa, "--target", "PA"]), 2)
        self.assertEqual(S.main(["--traffic", p, "--targets", only_pa, "--targets-sha", psha, "--target", "PB"]), 2)
        with self.assertRaises(SystemExit):
            S.main(["--traffic", p, "--all-labels", "--out-dir", os.path.join(self.tdir, "o")])
        out = os.path.join(self.tdir, "o2")
        self.assertEqual(S.main(["--traffic", p, "--targets", only_pa, "--targets-sha", psha, "--all-labels", "--out-dir", out,
                                 "--no-cv", "--only", "all"]), 0)
        with open(os.path.join(out, "summary.json")) as f:
            self.assertEqual([x["id"] for x in json.load(f)["labels"]], ["L01"])
        with open(os.path.join(out, "MANIFEST.json")) as f:
            m = json.load(f)
        self.assertEqual(m["targets"], ["PA"])
        self.assertIn("PB", m["negative_labels_read"])
        self.assertEqual(m["datasets"][0]["rows"], len(self.rows))

    def test_single_target_writes_manifest(self):
        p = os.path.join(self.tdir, "dev.jsonl")
        with open(p, "w") as f:
            for r in self.rows:
                f.write(json.dumps(r) + "\n")
        o = os.path.join(self.tdir, "pa.json")
        self.assertEqual(S.main(["--traffic", p, "--targets", self.targets, "--targets-sha", self.tsha, "--target", "PA",
                                 "--out", o, "--no-cv"]), 0)
        with open(o + ".manifest.json") as f:
            self.assertEqual(json.load(f)["outputs"], [o])

    def test_dev_half_keeps_one_side_and_writes_the_manifest_keys(self):
        """KH R-S1 on #492: structure built from dev-A rows only; manifest keys exactly dev_half and dev_split_seed (M1)."""
        from run import synth_select as SS
        p = os.path.join(self.tdir, "dev.jsonl")
        with open(p, "w") as f:
            for r in self.rows:
                f.write(json.dumps(r) + "\n")
        kept = S.dev_half_rows(self.rows, "A")
        self.assertTrue(kept and len(kept) < len(self.rows))
        self.assertTrue(all(SS.side(r["hex"]) == "A" for r in kept))
        self.assertEqual(len(kept) + len(S.dev_half_rows(self.rows, "B")), len(self.rows))
        o = os.path.join(self.tdir, "pa_a.json")
        self.assertEqual(S.main(["--traffic", p, "--targets", self.targets, "--targets-sha", self.tsha, "--target", "PA",
                                 "--out", o, "--no-cv", "--dev-half", "A"]), 0)
        with open(o + ".manifest.json") as f:
            m = json.load(f)
        self.assertEqual((m["dev_half"], m["dev_split_seed"]), ("A", SS.DEV_SPLIT_SEED))
        self.assertEqual(m["datasets"][0]["rows"], len(kept))
        self.assertEqual(m["datasets"][0]["rows_read_messages_sha256"], S.messages_sha(SS.dev_split(self.rows)[0]))
        self.assertNotEqual(m["datasets"][0]["rows_read_messages_sha256"], S.messages_sha(self.rows))
        with open(o) as f:
            self.assertEqual(json.load(f)["messages_sha256"], S.structure(kept, "PA")["messages_sha256"])
        o2 = os.path.join(self.tdir, "pa_all.json")
        S.main(["--traffic", p, "--targets", self.targets, "--targets-sha", self.tsha, "--target", "PA", "--out", o2, "--no-cv"])
        with open(o2 + ".manifest.json") as f:
            self.assertFalse({"dev_half", "dev_split_seed"} & set(json.load(f)))

    def test_part_needs_two_near_groups(self):
        rows = [S._row(i, "Q", b"\x01abcdefgh" + bytes([i])) for i in range(6)]
        self.assertFalse(S.part_ok(rows))
        rows2 = rows + [S._row(50 + i, "Q", b"\x01" + bytes([200 + i]) * 12) for i in range(3)]
        self.assertTrue(S.part_ok(rows2))

    def test_value_list_builders_ignore_structure_record(self):
        rec = S.knowledge_record(S.structure(self.rows, "PA"))
        self.assertEqual(OP.knowledge_values([rec]), [])
        self.assertEqual(OP.byte_values([rec]), {})
        self.assertNotIn("values", rec["payload"])

    def test_conjunction_counts_runs_and_prefix(self):
        s = S.structure(self.rows, "PA")
        left = s["n_neg"]
        for p in s["conjunction"]:
            self.assertEqual(left - p["removes"], p["neg_left"])
            left = p["neg_left"]
        self.assertEqual(left, s["neg_fp"])
        self.assertIn({"offset": 0, "hex": "abcd", "len": 2}, s["const_runs"])
        self.assertGreaterEqual(s["min_prefix"], 2)
        self.assertTrue(s["needs_full_message"])
        c = S.structure(self.rows, "PC")
        self.assertTrue(all(isinstance(v, int) for p in c["positions"] for v in p["values"]))

    def test_cv_reports_heldout_negatives_and_memorise(self):
        cv = S.structure(self.rows, "PA")["cv"]
        self.assertEqual(cv["grouping"], "near2")
        self.assertEqual(cv["recall"][1], 24)
        self.assertEqual(cv["neg_fp"][1], len([r for r in self.rows if r["label"] != "PA"]))
        self.assertEqual(cv["memorise_recall"][0], 0)

    def test_near_grouping(self):
        self.assertTrue(S.within(b"abcdef", b"abXdef"))
        self.assertTrue(S.within(b"abcdef", b"abcdefgh"))
        self.assertFalse(S.within(b"abcdef", b"abcdefghi"))
        self.assertFalse(S.within(b"abcdef", b"XYZdef"))
        self.assertTrue(S.within(b"", b"ab"))
        g = S.near_groups([b"\x01\x02\x03\x04", b"\x01\x02\x03\x05", b"\x01\x09\x09\x05", b"\xff" * 9])
        # chain: 01020304 ~ 01020305 ~ 01090905 (each within 2) -> one group; ff*9 alone
        self.assertEqual(len({g[b"\x01\x02\x03\x04"], g[b"\x01\x02\x03\x05"], g[b"\x01\x09\x09\x05"]}), 1)
        self.assertNotEqual(g[b"\xff" * 9], g[b"\x01\x02\x03\x04"])

    def _two_type_rows(self):
        import random
        rnd = random.Random(11)
        rows, i = [], 0
        for n in range(16):
            body = bytes(rnd.randrange(256) for _ in range(rnd.randrange(3, 30)))
            rows.append(S._row(i, "PE", b"\x01" + bytes([len(body) + 2]) + body)); i += 1
        for n in range(16):
            body = bytes(rnd.randrange(256) for _ in range(rnd.randrange(3, 30)))
            rows.append(S._row(i, "PE", b"\x02WXYZ" + body)); i += 1
        for n in range(60):
            rows.append(S._row(i, "!unknown", bytes([1 + n % 2]) + bytes(rnd.randrange(256) for _ in range(rnd.randrange(6, 30))))); i += 1
        return rows

    def test_clusters_split_two_message_types(self):
        rows = self._two_type_rows()
        recs = S.structure_clusters(rows, "PE")
        top = recs[0]
        self.assertIsNone(top["cluster"])
        self.assertGreater(top["neg_fp"], 0)
        parts = [r for r in recs[1:] if r["cluster"]["depth"] == 1]
        self.assertEqual([(p["cluster"]["by"], p["cluster"]["offset"], p["cluster"]["value"]) for p in parts],
                         [("offset", 0, 1), ("offset", 0, 2)])
        self.assertTrue(all(p["separated"] for p in parts))
        self.assertTrue(any(lf["offset"] == 1 for lf in parts[0]["length_fields"]))
        self.assertIn({"offset": 0, "hex": "025758595a", "len": 5}, parts[1]["const_runs"])
        self.assertEqual(top["disjunction"], {"clauses": 2, "pos_covered": 32, "neg_fp": 0})
        self.assertEqual(top["cv_disjunction"]["recall"][1], 32)
        self.assertEqual(S.structure_clusters(list(reversed(rows)), "PE"), recs)

    def test_clusters_unsplit_when_separated(self):
        recs = S.structure_clusters(self.rows, "PA")
        self.assertEqual(len(recs), 1)
        self.assertEqual(recs[0]["disjunction"]["clauses"], 1)

    def test_partition_pools_small_and_caps(self):
        rows = [S._row(i, "Q", bytes([i % 6]) + bytes([(37 * i) % 251]) * (3 + i // 6)) for i in range(6 * 5)] + [S._row(99, "Q", b"\x09zz")]
        parts = S.partition(rows, ("offset", 0))
        self.assertEqual(len(parts), 4)
        self.assertEqual(parts[-1][0], "other")

    def test_exact_single_clause(self):
        pa = [r for r in self.rows if r["label"] == "PA"]
        neg = [r for r in self.rows if r["label"] != "PA"]
        x = S.exact_fit(pa, neg)
        self.assertEqual(x["status"], "fit")
        self.assertEqual(len(x["clauses"]), 1)
        self.assertLessEqual(len(x["clauses"][0]), S.X_K)

    def test_exact_needs_two_clauses_astra_example(self):
        # Astra's obstruction: positives 110, 101, 011 (three bits at offsets 0..2), negative 000. No single clause fits;
        # A OR (B AND C) does. Each pattern gets 4 distinct payloads (varied tails) so every branch has private NEAR units.
        import random
        rnd = random.Random(5)
        rows, i = [], 0
        for bits in ((1, 1, 0), (1, 0, 1), (0, 1, 1)):
            for n in range(5):
                tail = bytes(rnd.randrange(256) for _ in range(8))
                rows.append(S._row(i, "PX", bytes(bits) + tail)); i += 1
        for n in range(8):
            rows.append(S._row(i, "!unknown", b"\x00\x00\x00" + bytes(rnd.randrange(256) for _ in range(8)))); i += 1
        pos = [r for r in rows if r["label"] == "PX"]
        neg = [r for r in rows if r["label"] != "PX"]
        x = S.exact_fit(pos, neg)
        self.assertEqual(x["status"], "fit", x)
        self.assertEqual(len(x["clauses"]), 2)
        for r in pos:
            self.assertTrue(any(all(S.x_holds(a, r["transport"], S.message(r)) for a in c) for c in x["clauses"]))

    def test_exact_no_fit_on_identical_opposite_label(self):
        pa = [r for r in self.rows if r["label"] == "PA"]
        neg = [r for r in self.rows if r["label"] != "PA"] + [dict(pa[0], label="!malformed")]
        x = S.exact_fit(pa, neg)
        self.assertEqual(x["status"], "NO_FIT_IN_MENU")
        self.assertGreaterEqual(x["obstructions"]["count"], 1)

    def test_exact_end_anchor_and_length_votes(self):
        import random
        rnd = random.Random(9)
        rows = []
        for i in range(8):
            body = bytes(rnd.randrange(256) for _ in range(rnd.randrange(2, 20)))
            m = body + b"\xfe\xed" + (len(body) + 4).to_bytes(2, "big")[::-1][::-1]
            rows.append(S._row(i, "PT", m))
        menu = S.x_atoms([(r["transport"], S.message(r)) for r in rows])
        self.assertIn({"pred": "byte", "anchor": "end", "offset": 3, "value": 0xfe}, menu)
        self.assertIn({"pred": "length_field", "anchor": "end", "offset": 0, "width": 2, "order": "big", "adjust": 0}, menu)

    def test_exact_cv_and_group_permutation(self):
        pa = [r for r in self.rows if r["label"] == "PA"]
        neg = [r for r in self.rows if r["label"] != "PA"]
        cv = S.cv_exact(pa, neg)
        self.assertEqual(cv["recall"][1], 24)
        self.assertEqual(len(cv["neg_fp_per_clause"]), S.X_B)
        pr = S.permuted_by_group(self.rows, S.PERMUTE_SEEDS[0])
        self.assertEqual(sorted(r["label"] for r in pr) != [], True)
        self.assertEqual(S.permuted_by_group(self.rows, S.PERMUTE_SEEDS[0]), pr)
        g = S.near_groups([S.message(r) for r in self.rows])
        lab = {}
        for r in pr:
            self.assertEqual(lab.setdefault(g[S.message(r)], r["label"]), r["label"])

    def test_value_builders_ignore_exact_key(self):
        rec = S.structure(self.rows, "PA")
        rec["exact"] = S.exact_fit([r for r in self.rows if r["label"] == "PA"], [r for r in self.rows if r["label"] != "PA"])
        k = S.knowledge_record(rec)
        self.assertEqual(OP.knowledge_values([k]), [])
        self.assertEqual(OP.byte_values([k]), {})

    def _cipher_rows(self):
        import random
        rnd = random.Random(21)
        rows, i = [], 0
        def enc(b, k=0x5a):
            out, key = bytearray(), k
            for x in b:
                c = x ^ key
                out.append(c)
                key = c
            return bytes(out)
        for n in range(12):
            body = json.dumps({"cmd": rnd.choice(["get", "set"]), "id": rnd.randrange(1000), "v": "x" * rnd.randrange(1, 9)}).encode()
            rows.append(S._row(i, "PK", enc(body), "udp")); i += 1
            bad = bytearray(body)
            bad[-1] = ord("]")   # breaks the JSON; only the last byte differs
            rows.append(S._row(i, "!malformed", enc(bytes(bad)), "udp")); i += 1
        for n in range(20):
            rows.append(S._row(i, "!unknown", bytes(rnd.randrange(256) for _ in range(rnd.randrange(5, 40))), "udp")); i += 1
        return rows

    def test_transform_atom_found_and_removes_malformed(self):
        rows = self._cipher_rows()
        S.OPTIONS["transforms"] = False
        plain = S.structure(rows, "PK", cv=False)
        S.OPTIONS["transforms"] = True
        try:
            t = S.structure(rows, "PK", cv=False)
        finally:
            S.OPTIONS["transforms"] = False
        ta = [a for a in t["transform_atoms"] if a["validator"] == "json"]
        self.assertTrue(any(a["transform"] == "autokey" for a in ta), ta)
        self.assertLess(t["neg_fp"], plain["neg_fp"])
        self.assertTrue(any(c["pred"] == "transform_valid" for c in t["conjunction"]))
        self.assertTrue(t["needs_full_message"])
        self.assertEqual(t["transform_note"], S.TRANSFORM_NOTE)
        self.assertEqual(ta[0]["settings_searched"], (1 + 1 + 1 + 1) * 3 + 2 * 256 * 2)   # menu rev 2

    def test_transform_bounds(self):
        import zlib
        bomb = zlib.compress(b"\x00" * (S.ZLIB_CAP * 4))
        self.assertIsNone(S._t_zlib(bomb, None))
        self.assertEqual(S._t_zlib(zlib.compress(b"hello"), None), b"hello")
        self.assertIsNone(S._t_base64(b"\xff\x00", None))
        self.assertEqual(S._t_base64(b"aGVsbG8=", None), b"hello")
        self.assertEqual(S._t_base64(b"aGVsbG8", None), b"hello")                  # unpadded, length % 4 == 3
        self.assertEqual(S._t_base64(b"", None), b"")
        for bad in (b"aGVsbG8=\n", b" aGVsbG8=", b"aGVsbA===", b"aG=VsbG8", b"aGVsb", b"aGVsbG=", b"QQ="):   # menu rev 2
            self.assertIsNone(S._t_base64(bad, None), bad)
        z, raw = zlib.compress(b"hello"), zlib.compressobj(wbits=-15)
        raw = raw.compress(b"hello") + raw.flush()
        self.assertIsNone(S._t_zlib(z + b"x", None))                 # trailing bytes: no decode
        self.assertIsNone(S._t_zlib(raw, None))                      # zlib and raw deflate are separate transforms
        self.assertEqual(S._t_deflate(raw, None), b"hello")
        self.assertIsNone(S._t_deflate(z, None))
        self.assertIsNone(S._t_deflate(raw + b"\x00", None))

    def test_strict_json(self):
        for ok in (b'{"a": [1, 2.5, "x"]}', b"[]", b" 0 ", b'"s"', b"[" * 64 + b"]" * 64):
            self.assertTrue(S._v_json(ok), ok)
        for bad in (b"NaN", b"[Infinity]", b"-Infinity", b"[" * 65 + b"]" * 65, b"[" * 5000 + b"]" * 5000, b"\xff", b"{"):
            self.assertFalse(S._v_json(bad), bad[:20])
        self.assertTrue(S._v_json(b'["[[[[' + b"[" * 70 + b'"]'))   # brackets inside a string do not nest

    def test_no_const_run_atom_for_xor_or_autokey(self):
        msgs = [bytes([0x41, 0x42, i, 9 * i % 256, 0x30 + i % 7]) for i in range(12)]
        ta = S.transform_atoms(msgs, [])
        self.assertTrue(any(a["validator"] == "const_run" and a["transform"] == "identity" for a in ta))
        self.assertFalse(any(a["validator"] == "const_run" and a["transform"] in S.NO_CONST_RUN for a in ta))
        self.assertFalse(S.transform_holds({"transform": "identity", "param": None, "start": 99, "validator": "json"}, b"{}"))

    def test_transform_menu_file_matches_pin(self):
        import hashlib
        p = os.path.join(os.path.dirname(S.__file__), "transform_menu.json")
        with open(p, "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), S.TRANSFORM_MENU_SHA256)

    def test_permuted_control_finds_less(self):
        real = S.structure(self.rows, "PA")
        null = S.structure(S.permuted(self.rows), "PA")
        self.assertTrue(real["separated"])
        self.assertTrue(null.get("abstain") or not null["separated"] or null["cv"]["recall"][0] < real["cv"]["recall"][0])

    def test_label_class_is_fixed(self):
        self.assertEqual({S.label_class(x) for x in ("PA", "PB", "PC", "PD")} <= {"construction", "decision"}, True)
        self.assertEqual(S.label_class("PA"), S.label_class("PA"))

    def tearDown(self):
        S.allowed_traffic = self._orig_allowed

    def test_allowlist_refuses_other_traffic(self):
        S.allowed_traffic = self._orig_allowed
        for p in (os.path.join(self.tdir, "dev.jsonl"), "/mnt/project-files/edv0/dev_traffic_2/traffic_dev.jsonl",
                  "/mnt/project-files/edv0/triage_plan/step8/harness/inputs/set1.jsonl"):
            with self.assertRaises(S.Refused):
                S.load_rows(p)
        S.allowed_traffic(S.ALLOWED_TRAFFIC[0])   # the one allowed path passes the check (no read)


if __name__ == "__main__":
    unittest.main()
