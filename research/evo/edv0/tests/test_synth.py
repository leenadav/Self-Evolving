"""SYNTH-1 unit tests (dev-only, opt-in). Synthetic protocols only: no real traffic, no family names.
Every emitted profile must pass the shared profile/1 compiler's canonical() check (research/evo/edv0/profile1, PR #489), and its
reference semantics must agree with the structure predicates on synthetic messages."""
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
EDV0 = os.path.dirname(HERE)
sys.path.insert(0, EDV0)
from run import synth as SY  # noqa: E402

sys.path.insert(0, os.path.join(EDV0, "profile1"))
import compile as P1  # noqa: E402  (the ONE shared profile/1 compiler)

# A synthetic binary protocol: magic 0xa5 0x5a, a version byte in {1, 2}, a big-endian u16 total length at offset 3.
def rec(target="synthetic-proto", conj=None, transport=("tcp",), n_pos=8, **kw):
    r = {"schema": "structure/1", "target": target, "n_pos": n_pos, "n_neg": 50, "transport": list(transport),
         "length": {"min": 7, "max": 40, "values": None},
         "positions": [{"offset": 0, "kind": "const", "values": [0xa5], "counts": [n_pos]},
                       {"offset": 1, "kind": "const", "values": [0x5a], "counts": [n_pos]},
                       {"offset": 2, "kind": "enum", "values": [1, 2], "counts": [4, 4]}],
         "length_fields": [{"offset": 3, "width": 2, "order": "big", "adjust": 0}], "ascii": None,
         "const_runs": [{"offset": 0, "hex": "a55a", "len": 2}],
         "conjunction": conj if conj is not None else [
             {"pred": "transport", "values": list(transport), "removes": 10, "neg_left": 40},
             {"pred": "const", "offset": 0, "values": [0xa5], "removes": 38, "neg_left": 2},
             {"pred": "length_field", "offset": 3, "width": 2, "order": "big", "adjust": 0, "removes": 2, "neg_left": 0},
             {"pred": "len_max", "value": 40, "removes": 0, "neg_left": 0}],
         "neg_fp": 0, "separated": True, "min_prefix": 5, "needs_full_message": True, "abstain": None, "cluster": None,
         "provenance": "acquired", "source": "struct0: labelled dev flows of the target label"}
    r.update(kw)
    return r


def msg(version=1, body=b"xy"):
    n = 5 + len(body)
    return bytes([0xa5, 0x5a, version]) + n.to_bytes(2, "big") + body


def write(d, name, obj):
    p = os.path.join(d, name)
    with open(p, "w") as f:
        json.dump(obj, f)
    return p


def holds(p, transport, m):
    """The structure/1 meaning of a predicate (struct0.holds), restated for the agreement test."""
    k = p["pred"]
    if k == "transport":
        return transport in p["values"]
    if k == "len_min":
        return len(m) >= p["value"]
    if k == "len_max":
        return len(m) <= p["value"]
    if k in ("const", "enum"):
        return len(m) > p["offset"] and m[p["offset"]] in p["values"]
    if k == "prefix":
        return m.startswith(bytes.fromhex(p["hex"]))
    if k == "length_field":
        o, w = p["offset"], p["width"]
        return len(m) >= o + w and int.from_bytes(m[o:o + w], p["order"]) == len(m) - p["adjust"]
    raise ValueError(k)


class Candidates(unittest.TestCase):
    def test_ranks_shortest_separating_prefix_first(self):
        cs = SY.candidates([rec()])
        self.assertEqual([c["rank"] for c in cs], ["prefix3", "full", "strict"])
        self.assertEqual([p["pred"] for p in cs[0]["clauses"][0]], ["transport", "const", "length_field"])
        self.assertLessEqual(len(cs), SY.CAP)

    def test_too_few_unique_payloads_abstains(self):
        with self.assertRaises(SY.Abstain):
            SY.candidates([rec(n_pos=3)])

    def test_abstained_and_other_target_records_are_dropped(self):
        with tempfile.TemporaryDirectory() as d:
            a = write(d, "a.json", rec(abstain="too_few"))
            b = write(d, "b.json", rec(target="other"))
            with self.assertRaises(SY.Abstain):
                SY.load_records([a, b], "synthetic-proto")

    def test_rev2_list_disjunction_first_then_unsplit(self):
        part2 = rec(conj=[{"pred": "transport", "values": ["tcp"], "removes": 0, "neg_left": 9},
                          {"pred": "prefix", "hex": "4845", "removes": 9, "neg_left": 0}], cluster={"by": "offset", "value": 2})
        part1 = rec(cluster={"by": "offset", "value": 1})
        with tempfile.TemporaryDirectory() as d:
            p = write(d, "t.json", [rec(), part1, part2])
            out = SY.synthesize("synthetic-proto", [p])
        sources = [c["source"] for c, _, _ in out]
        self.assertEqual(sources[0], "disjunction")
        self.assertIn("unsplit", sources)
        self.assertLessEqual(len(out), SY.CAP)
        first = out[0][1]
        self.assertEqual(len(first["clauses"]), 2)

    def test_capacity_record(self):
        c = SY.candidates([rec(n_pos=4)])[-1]
        self.assertEqual(c["unique_payloads"], 4)
        self.assertIn("capacity_high", c)

    def test_summary_carries_no_bytes_or_target(self):
        s = json.dumps(SY.summary(SY.candidates([rec()])))
        self.assertNotIn("synthetic-proto", s)
        self.assertNotIn("165", s)   # 0xa5


class Profile(unittest.TestCase):
    def test_mapping(self):
        doc, dropped = SY.to_profile("synthetic-proto", SY.candidates([rec()])[2])   # strict
        self.assertEqual(doc["schema"], "profile/1")
        self.assertEqual(doc["entrant"], "synth-1")
        self.assertEqual(dropped, [])
        (cl,) = doc["clauses"]
        self.assertEqual(cl["transport"], "tcp")
        kinds = sorted(a["a"] for a in cl["atoms"])
        self.assertEqual(kinds, ["bytes", "in", "len_le", "lenfield"])   # the two consts merged into one bytes run
        self.assertIn({"a": "bytes", "at": "start", "o": 0, "hex": "a55a"}, cl["atoms"])

    def test_inexpressible_predicates_dropped_and_counted(self):
        conj = [{"pred": "transport", "values": ["udp"], "removes": 0, "neg_left": 5},
                {"pred": "length_field", "offset": 1, "width": 1, "order": "ber", "adjust": 2, "removes": 3, "neg_left": 2},
                {"pred": "length_field", "offset": 3, "width": 2, "order": "big", "adjust": -5, "removes": 1, "neg_left": 1},
                {"pred": "const", "offset": 0, "values": [0x30], "removes": 1, "neg_left": 0}]
        doc, dropped = SY.to_profile("synthetic-proto", SY.candidates([rec(conj=conj, transport=("udp",))])[0])
        self.assertEqual(sorted(d["why"][:3] for d in dropped), ["ber", "len"])
        self.assertEqual(doc["clauses"][0]["atoms"], [{"a": "eq", "at": "start", "o": 0, "w": 1, "e": "be", "v": 0x30}])

    def test_transform_valid_maps_to_tv_and_is_marked_supplied(self):
        cases = (({"transform": "autokey", "validator": "json", "param": 171, "start": 0},
                  {"a": "tv", "t": "autokey", "k": 171, "s": 0, "v": "json"}),
                 ({"transform": "xor1", "validator": "printable_balanced", "param": 7, "start": 2},
                  {"a": "tv", "t": "xor", "k": 7, "s": 2, "v": "printable_balanced"}),
                 ({"transform": "base64", "validator": "const_run", "param": None, "start": 0, "run_hex": "7b22"},
                  {"a": "tv", "t": "base64", "k": 0, "s": 0, "v": "const_run", "hex": "7b22", "o": 0}),
                 ({"transform": "identity", "validator": "json", "param": None, "start": 0},
                  {"a": "tv", "t": "id", "k": 0, "s": 0, "v": "json"}))
        for tv, want in cases:
            conj = [{"pred": "transport", "values": ["udp"], "removes": 0, "neg_left": 9},
                    dict(tv, pred="transform_valid", removes=8, neg_left=1),
                    {"pred": "len_min", "value": 6, "removes": 1, "neg_left": 0}]
            with tempfile.TemporaryDirectory() as d:
                res = SY.synthesize("synthetic-proto", [write(d, "r.json", rec(conj=conj, transport=("udp",), positions=[]))])
            cand, doc, dropped = res[0]
            self.assertEqual(dropped, [])
            self.assertIn(want, doc["clauses"][0]["atoms"])
            self.assertEqual(SY.summary([cand])[0]["supplied"], ["transform_menu"])

    def test_transform_valid_outside_the_menu_dropped_and_counted(self):
        base = {"pred": "transform_valid", "transform": "autokey", "validator": "json", "param": 7, "start": 0,
                "removes": 4, "neg_left": 0}
        for change, why in (({"transform": "base32"}, "transform base32"), ({"start": 64}, "transform start"),
                            ({"validator": "const_run", "run_hex": "00" * 33}, "const_run longer"),
                            ({"validator": "other"}, "validator other"),
                            ({"param": None}, "transform autokey without a param")):
            conj = [{"pred": "transport", "values": ["udp"], "removes": 0, "neg_left": 5},
                    dict(base, **change), {"pred": "const", "offset": 0, "values": [0x30], "removes": 1, "neg_left": 0}]
            doc, dropped = SY.to_profile("synthetic-proto", SY.candidates([rec(conj=conj, transport=("udp",))])[0])
            self.assertEqual(len(dropped), 1, change)
            self.assertTrue(dropped[0]["why"].startswith(why), dropped)
            self.assertNotIn("tv", [a["a"] for a in doc["clauses"][0]["atoms"]])
            with tempfile.TemporaryDirectory() as d:
                (c0, _, _), *_ = SY.synthesize("synthetic-proto", [write(d, "r.json", rec(conj=conj, transport=("udp",)))])
            self.assertEqual(SY.summary([c0])[0]["supplied"], [])   # dropped: nothing supplied reaches the profile

    def test_tcp_decode_atom_needs_a_lenfield(self):
        tv = {"pred": "transform_valid", "transform": "xor1", "validator": "json", "param": 3, "start": 0, "removes": 4,
              "neg_left": 2}
        lf = {"pred": "length_field", "offset": 0, "width": 2, "order": "big", "adjust": 2, "removes": 1, "neg_left": 0}
        tcp = {"pred": "transport", "values": ["tcp"], "removes": 0, "neg_left": 5}
        c30 = {"pred": "const", "offset": 2, "values": [0x30], "removes": 1, "neg_left": 0}
        doc, dropped = SY.to_profile("synthetic-proto", SY.candidates([rec(conj=[tcp, tv, c30])])[0])
        self.assertEqual([d["why"] for d in dropped], ["tcp decode atom without a lenfield frame"])
        self.assertNotIn("tv", [a["a"] for a in doc["clauses"][0]["atoms"]])
        doc, dropped = SY.to_profile("synthetic-proto", SY.candidates([rec(conj=[tcp, tv, lf, c30])])[0])
        self.assertEqual(dropped, [])
        self.assertIn("tv", [a["a"] for a in doc["clauses"][0]["atoms"]])

    def test_tcp_len_le_needs_a_lenfield(self):
        # a fixed-frame TCP clause (no lenfield) has no end, so compile.canonical refuses len_le there; to_profile must never emit it
        lmax = {"pred": "len_max", "value": 40, "removes": 2, "neg_left": 1}
        lf = {"pred": "length_field", "offset": 0, "width": 2, "order": "big", "adjust": 2, "removes": 1, "neg_left": 0}
        tcp = {"pred": "transport", "values": ["tcp"], "removes": 0, "neg_left": 5}
        c30 = {"pred": "const", "offset": 2, "values": [0x30], "removes": 1, "neg_left": 0}
        doc, dropped = SY.to_profile("synthetic-proto", SY.candidates([rec(conj=[tcp, lmax, c30])])[0])
        self.assertEqual([d["why"] for d in dropped], ["tcp len_le without a lenfield frame"])
        self.assertNotIn("len_le", [a["a"] for a in doc["clauses"][0]["atoms"]])
        P1.canonical(doc)   # refused before the fix (ProfileError)
        doc, dropped = SY.to_profile("synthetic-proto", SY.candidates([rec(conj=[tcp, lmax, lf, c30])])[0])
        self.assertEqual(dropped, [])
        self.assertIn("len_le", [a["a"] for a in doc["clauses"][0]["atoms"]])
        P1.canonical(doc)
        conj = [{"pred": "transport", "values": ["udp"], "removes": 0, "neg_left": 5}, lmax, c30]
        doc, dropped = SY.to_profile("synthetic-proto", SY.candidates([rec(conj=conj, transport=("udp",))])[0])
        self.assertEqual(dropped, [])   # UDP keeps len_le
        self.assertIn("len_le", [a["a"] for a in doc["clauses"][0]["atoms"]])

    def test_small_negative_adjust_kept(self):
        conj = [{"pred": "transport", "values": ["udp"], "removes": 0, "neg_left": 5},
                {"pred": "length_field", "offset": 3, "width": 2, "order": "big", "adjust": -4, "removes": 5, "neg_left": 0}]
        doc, dropped = SY.to_profile("synthetic-proto", SY.candidates([rec(conj=conj, transport=("udp",))])[0])
        self.assertEqual(dropped, [])
        self.assertIn({"a": "lenfield", "o": 3, "w": 2, "e": "be", "c": -4}, doc["clauses"][0]["atoms"])

    def test_all_dropped_means_no_candidate(self):
        conj = [{"pred": "transport", "values": ["tcp"], "removes": 0, "neg_left": 5},
                {"pred": "length_field", "offset": 1, "width": 1, "order": "ber", "adjust": 2, "removes": 5, "neg_left": 0}]
        with tempfile.TemporaryDirectory() as d:
            p = write(d, "r.json", rec(conj=conj, positions=[]))
            with self.assertRaises(SY.Abstain):
                SY.synthesize("synthetic-proto", [p])

    def test_one_empty_clause_drops_the_whole_disjunction(self):
        good = [{"pred": "transport", "values": ["udp"], "removes": 0, "neg_left": 5},
                {"pred": "const", "offset": 0, "values": [0x30], "removes": 5, "neg_left": 0}]
        bad = [{"pred": "transport", "values": ["udp"], "removes": 0, "neg_left": 5},
               {"pred": "transform_valid", "transform": "base32", "validator": "json", "param": None,
                "start": 0, "removes": 5, "neg_left": 0}]
        with tempfile.TemporaryDirectory() as d:
            un = rec(conj=good, transport=("udp",))
            p1 = dict(rec(conj=good, transport=("udp",)), cluster={"by": "offset", "offset": 0, "value": 1})
            p2 = dict(rec(conj=bad, transport=("udp",), positions=[]), cluster={"by": "offset", "offset": 0, "value": 2})
            p = write(d, "r.json", [un, p1, p2])
            res = SY.synthesize("synthetic-proto", [p])
        self.assertTrue(res)
        for c, doc, _ in res:
            self.assertEqual(c["source"], "unsplit")
            self.assertTrue(all(cl["atoms"] for cl in doc["clauses"]))

    def test_one_clause_per_transport(self):
        doc, _ = SY.to_profile("synthetic-proto", SY.candidates([rec(transport=("tcp", "udp"))])[0])
        self.assertEqual(sorted(c["transport"] for c in doc["clauses"]), ["tcp", "udp"])

    def test_unknown_predicate_refused(self):
        with self.assertRaises(ValueError):
            SY.atoms({"pred": "regex", "value": "x"})

    def test_reads_only_its_record_files(self):
        """Red-team S6 / CF (c): SYNTH reads nothing but the record files it is given, so noise in any other file (catalog, docs,
        comments, dev rows) cannot change its output. Checked by running it with only the record file present."""
        with tempfile.TemporaryDirectory() as d:
            p = write(d, "r.json", rec())
            a = json.dumps([x[1] for x in SY.synthesize("synthetic-proto", [p])], sort_keys=True)
            for name in ("catalog.json", "pack.json", "PROTOCOLS.md", "traffic_dev.jsonl"):
                with open(os.path.join(d, name), "w") as f:
                    f.write("noise " * 40)
            b = json.dumps([x[1] for x in SY.synthesize("synthetic-proto", [p])], sort_keys=True)
            self.assertEqual(a, b)


class Cli(unittest.TestCase):
    def test_writes_profiles_summary_and_manifest(self):
        with tempfile.TemporaryDirectory() as d:
            p = write(d, "r.json", rec())
            out = os.path.join(d, "out")
            self.assertEqual(SY.main(["--target", "synthetic-proto", "--structure", p, "--out", out]), 0)
            names = sorted(os.listdir(out))
            self.assertIn("summary.json", names)
            self.assertIn("manifest.json", names)
            with open(os.path.join(out, "manifest.json")) as f:
                man = json.load(f)
            self.assertEqual([r["path"] for r in man["read"]], [os.path.abspath(p)])
            with open(os.path.join(out, "summary.json")) as f:
                summ = json.load(f)
            self.assertEqual(summ["n_candidates"], len([n for n in names if n.endswith(".profile.json")]))
            self.assertNotIn("synthetic-proto", json.dumps(summ))

    def test_abstain_is_written(self):
        with tempfile.TemporaryDirectory() as d:
            p = write(d, "r.json", rec(n_pos=2))
            out = os.path.join(d, "out")
            SY.main(["--target", "synthetic-proto", "--structure", p, "--out", out])
            with open(os.path.join(out, "summary.json")) as f:
                self.assertEqual(json.load(f)["status"], "abstain")


class AgainstTheSharedCompiler(unittest.TestCase):
    def test_profiles_are_canonical_and_agree_with_the_structure(self):
        msgs = [msg(1), msg(2, b"abcdef"), msg(3), msg(1)[:-1], b"\x00" + msg(1)[1:], msg(1) + b"z", b"", b"\xa5"]
        for cand in SY.candidates([rec(transport=("tcp", "udp"))]):
            doc, dropped = SY.to_profile("synthetic-proto", cand)
            self.assertEqual(dropped, [])
            can = P1.canonical(doc)
            for t in ("udp",):     # UDP: whole datagram (TCP frames per clause, checked by the compiler's own tests)
                for m in msgs:
                    want = any(all(holds(p, t, m) for p in cl) for cl in cand["clauses"])
                    self.assertEqual(bool(P1.matches(can, t, m)), want, (cand["rank"], m.hex()))

    def test_tv_atoms_are_canonical(self):
        conj = [{"pred": "transport", "values": ["udp"], "removes": 0, "neg_left": 9},
                {"pred": "transform_valid", "transform": "base64", "validator": "const_run", "param": None, "start": 1,
                 "run_hex": "7b22", "removes": 8, "neg_left": 1},
                {"pred": "len_min", "value": 6, "removes": 1, "neg_left": 0}]
        doc, dropped = SY.to_profile("synthetic-proto", SY.candidates([rec(conj=conj, transport=("udp",))])[0])
        self.assertEqual(dropped, [])
        can = P1.canonical(doc)
        import base64
        self.assertTrue(P1.matches(can, "udp", b"x" + base64.b64encode(b'{"a": 1}')))
        self.assertFalse(P1.matches(can, "udp", b"x" + base64.b64encode(b"[1, 2, 3]")))


if __name__ == "__main__":
    unittest.main()
