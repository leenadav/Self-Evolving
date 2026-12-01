"""Unit tests of the protocol adapter's pure parts (no Go, no detector checkout): the input format, frame synthesis and checksums,
pcap reading, the diff guard, family normalisation, projection and classification, path refusal, text edits and tree ids.
The end-to-end check on a real build is adapter/protocol/e2e_dev_knockout.py (run by hand; it needs the pinned Go)."""
import hashlib
import json
import os
import struct
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from adapter.protocol import adapter as A  # noqa: E402
from adapter.protocol import build as B  # noqa: E402
from adapter.protocol import clone as CL  # noqa: E402
from adapter.protocol import corpus as CO  # noqa: E402
from adapter.protocol import families as F  # noqa: E402
from adapter.protocol import frames as FR  # noqa: E402
from adapter.protocol import observe as OB  # noqa: E402


def csum_ok(b):
    if len(b) % 2:
        b += b"\0"
    s = sum(struct.unpack("!%dH" % (len(b) // 2), b))
    while s >> 16:
        s = (s & 0xFFFF) + (s >> 16)
    return s == 0xFFFF


class Frames(unittest.TestCase):
    def test_roundtrip_and_split(self):
        big = bytes(range(256)) * 300  # 76800 bytes: split over two records
        data = FR.encode("tcp", [("C", b"hello"), ("S", big)], 6379)
        t, port, recs = FR.decode(data)
        self.assertEqual((t, port), ("tcp", 6379))
        self.assertEqual(recs[0], ("C", b"hello"))
        self.assertEqual(b"".join(p for d, p in recs[1:]), big)
        self.assertIsNone(FR.decode(b"X\0\0"))
        self.assertIsNone(FR.decode(data[:-1]))

    def test_session_case_checksums(self):
        case = FR.to_session_case("x", FR.encode("tcp", [("C", b"GET / HTTP/1.1\r\n\r\n"), ("S", b"HTTP/1.1 200 OK\r\n\r\n")]))
        frames = [bytes.fromhex(p["frame"]) for p in case["packets"]]
        self.assertEqual(len(frames), 3 + 2 + 1)  # handshake, two data segments, FIN
        for fr in frames:
            ip = fr[14:]
            self.assertTrue(csum_ok(ip[:20]))
            tcp = ip[20:]
            pseudo = ip[12:20] + b"\0\x06" + struct.pack("!H", len(tcp))
            self.assertTrue(csum_ok(pseudo + tcp))
        udp = FR.to_session_case("u", FR.encode("udp", [("C", b"\x01\x02"), ("S", b"\x03")]))
        self.assertEqual(len(udp["packets"]), 2)
        self.assertIsNone(FR.to_session_case("bad", b"Z"))

    def test_pcap_to_input(self):
        case = FR.to_session_case("x", FR.encode("tcp", [("C", b"abc"), ("S", b"defg"), ("C", b"h")], 7000))
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "s.pcap")
            with open(p, "wb") as f:
                f.write(struct.pack("<IHHiIII", 0xA1B2C3D4, 2, 4, 0, 0, 65535, 1))
                for i, pk in enumerate(case["packets"]):
                    fr = bytes.fromhex(pk["frame"])
                    f.write(struct.pack("<IIII", 1, i, len(fr), len(fr)) + fr)
                    if i == 3:  # a retransmission of the first data segment is dropped
                        f.write(struct.pack("<IIII", 1, i, len(fr), len(fr)) + fr)
            t, port, recs = FR.decode(FR.pcap_to_input(p))
            self.assertEqual((t, port), ("tcp", 7000))
            self.assertEqual(recs, [("C", b"abc"), ("S", b"defg"), ("C", b"h")])


class Guard(unittest.TestCase):
    def test_frozen_paths_refused(self):
        for p in ("go/go.mod", "go/vendor/x/y.go", "go/internal/engine/x_test.go", "migration/fixtures/cases.json", ".github/workflows/ci.yml",
                  "go/internal/x/testdata/a.bin", "../escape.go", "Makefile"):
            with self.assertRaises(B.DiffRefused, msg=p):
                B.check_diff("--- a/%s\n+++ b/%s\n@@ -1 +1 @@\n-a\n+b\n" % (p, p))
        self.assertEqual(B.check_diff("--- a/go/internal/engine/x.go\n+++ b/go/internal/engine/x.go\n@@ -1 +1 @@\n-a\n+b\n"), ["go/internal/engine/x.go"])
        self.assertEqual(B.check_diff(""), [])

    def test_sealed_paths_refused(self):
        for p in ("/mnt/project-files/task_source_sealed_7c3e/x", "/x/traffic_lab/sealed/y.pcap", "/x/heldout/z", "/x/baseline_prompts/a"):
            with self.assertRaises(CO.Refused):
                CO.check_path(p)


class Projection(unittest.TestCase):
    def test_norm_and_labels(self):
        self.assertEqual(F.norm("mqtt/5.0"), "mqtt")
        self.assertEqual(F.norm("http/1.1"), "http")
        self.assertEqual(F.norm("http/2"), "http2")
        self.assertEqual(F.expected_projection("Redis_(RESP)"), "identified resp")
        self.assertEqual(F.expected_projection("label:lifx-lan"), "identified lifx-lan")
        self.assertEqual(F.expected_projection("label:!malformed"), "!malformed")
        self.assertIsNone(F.expected_projection("label:!identified"))
        self.assertEqual(F.expected("iSCSI"), (True, None))
        self.assertEqual(F.expected("nope"), (False, None))

    def test_project_and_classify(self):
        rec = lambda st, c, s: {"records": [{"engine_status": st, "client_protocol": c, "server_protocol": s}]}  # noqa: E731
        self.assertEqual(OB.project(rec("identified", "amqp/0-9-1", "amqp/0-9-1")), "identified amqp")
        self.assertEqual(OB.project(rec("identified", "resp", "dns")), "identified resp+dns")
        self.assertEqual(OB.project(rec("unknown", None, None)), "!unknown")
        self.assertEqual(OB.project(rec("malformed", None, None)), "!malformed")
        self.assertEqual(OB.project(rec("identified", None, None)), "!identified")
        self.assertEqual(OB.project({"unsupported": "not ported in the Go backend: datagram candidate tplink-smarthome"}),
                         "!unsupported datagram candidate tplink-smarthome")
        self.assertEqual(OB.project({"error": "replay exit 2"}), "!error")
        self.assertEqual(OB.project({"records": []}), "!no_record")
        self.assertEqual(OB.classify("identified resp", "resp", True), "correct")
        self.assertEqual(OB.classify("identified resp", "dns", True), "collision")
        self.assertEqual(OB.classify("identified resp", None, True), "collision")
        self.assertEqual(OB.classify("identified resp", None, False), "identified")
        self.assertEqual(OB.classify("identified resp+dns", "resp", True), "conflicting")
        self.assertEqual(OB.classify("!malformed", None, True), "rejected")
        self.assertEqual(OB.classify("!unknown", None, True), "unknown")
        self.assertEqual(OB.classify("!incomplete", None, True), "abstained")
        self.assertEqual(OB.classify("!identified", None, True), "abstained")


class Staging(unittest.TestCase):
    def test_stage_jsonl_and_ids(self):
        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "dev.jsonl")
            with open(src, "w") as f:
                f.write(json.dumps({"input_id": "a", "transport": "udp", "hex": "0102", "label": "lifx-lan"}) + "\n")
                f.write(json.dumps({"input_id": "b", "transport": "udp", "hex": "0102", "label": "lifx-lan"}) + "\n")  # duplicate flow
                f.write(json.dumps({"input_id": "c", "transport": "tcp", "hex": "ff", "label": "!malformed"}) + "\n")
                f.write(json.dumps({"input_id": "e", "transport": "tcp", "hex": "ee", "label": "tplink-smarthome"}) + "\n")
                f.write(json.dumps({"input_id": "e2", "transport": "tcp", "hex": "ee", "label": "!unknown"}) + "\n")  # sources disagree
            rows = CO.stage(CO.items_for(src), os.path.join(d, "st"))
            self.assertEqual(len(rows), 3)
            for r in rows:
                self.assertRegex(r["input_id"], "^[0-9a-f]{32}$")
            with open(os.path.join(d, "st", "refs", "labels.jsonl")) as f:
                labels = [json.loads(x) for x in f]
            self.assertEqual(sorted(x["label"] for x in labels), ["!malformed", "identified lifx-lan"])
            disagree = [r for r in rows if len(r["families"]) == 2][0]
            self.assertFalse(disagree["labelled"])


class TreeAndEdits(unittest.TestCase):
    def test_tree_id_and_text_edit(self):
        with tempfile.TemporaryDirectory() as d:
            root = os.path.join(d, "t")
            os.makedirs(os.path.join(root, "go", "internal"))
            p = os.path.join(root, "go", "internal", "a.go")
            with open(p, "w") as f:
                f.write("package a\n\nconst N = 36\n")
            tid = CL.tree_id(root)
            ad = A.ProtocolAdapter.__new__(A.ProtocolAdapter)
            ad.clone_dir = root
            diff = ad.apply_text_edit("go/internal/a.go", "N = 36", "N = 37")
            self.assertIn("-const N = 36", diff)
            with self.assertRaises(ValueError):
                ad.apply_text_edit("go/internal/a.go", "missing", "x")
            with self.assertRaises(ValueError):
                ad.file_text("../outside")
            open(os.path.join(root, CL.ADMITTED), "w").close()
            self.assertEqual(CL.tree_id(root), tid)  # the admitted log is not part of the tree id
            B.apply_diff(root, diff)
            self.assertNotEqual(CL.tree_id(root), tid)

    def test_rerun_abstention_is_invalid(self):
        ad = A.ProtocolAdapter.__new__(A.ProtocolAdapter)
        w = {"input_hex": FR.encode("tcp", [("C", b"x")]).hex(), "expected": "identified tacacs-plus"}
        orig = OB.project_bytes
        try:
            for got, want in (("!malformed", "INVALID"), ("identified tacacs-plus", "VALID"), ("identified dns", "INVALID"), ("!error", "UNKNOWN")):
                OB.project_bytes = lambda art, items, timeout=60, raw=None, g=got: {"w": g}
                self.assertEqual(ad.rerun(w, "/nonexistent"), want, got)
        finally:
            OB.project_bytes = orig

    def test_outcome(self):
        self.assertEqual(A._outcome("identified lifx-lan"), {"outcome": "identified", "family": "lifx-lan"})
        self.assertEqual(A._outcome("!malformed"), {"outcome": "malformed"})
        self.assertEqual(A._outcome("!unsupported datagram candidate x"), {"outcome": "unsupported", "detail": "datagram candidate x"})
        self.assertEqual(A._outcome("identified resp+dns"), {"outcome": "identified", "family": "resp", "server_family": "dns"})

    def test_encryption_indicator_and_stage_failure(self):
        rec = lambda e: {"records": [{"engine_status": "identified", "encryption": e}]}  # noqa: E731
        self.assertEqual(A._encryption_name(rec("tls")), "tls")
        self.assertEqual(A._encryption_name(rec({"protocol": "quic", "version": None})), "quic")
        self.assertIsNone(A._encryption_name(rec(None)))
        self.assertIsNone(A._encryption_name({"error": "replay exit 2"}))
        enc = {"a": "tls", "b": "tls", "c": None, "d": "quic"}
        self.assertIn("tls on 2 of 3", A._encryption_indicator(["a", "b", "c"], enc))
        self.assertIsNone(A._encryption_indicator(["a", "c"], enc))  # half is not a majority
        self.assertIsNone(A._encryption_indicator([], enc))
        self.assertEqual(A._stage_failure("x", {}), "no replay result for this input")
        self.assertIn("crashed", A._stage_failure("x", {"x": "!error"}))
        self.assertIsNone(A._stage_failure("x", {"x": "!input"}))
        self.assertIsNone(A._stage_failure("x", {"x": "!unknown"}))

    def test_base_pin_parameter(self):
        self.assertEqual(CL.resolve_base("e5c0f90")[1], "f2530fb49bca7b55376ceb859fdd01ce7b96b599")
        self.assertEqual(CL.resolve_base(None)[0], CL.pins()["base_commit"])
        for bad in ("deadbeef", "e5c", ""):
            with self.assertRaises(ValueError):
                CL.resolve_base(bad or "x")
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(CL.base_of(d), CL.LEGACY_BASE)  # a clone from before the parameter (always 352b00c)
            with open(os.path.join(d, CL.BASE_FILE), "w") as f:
                json.dump({"base_commit": "e5c0f908c9e5d11252cc2683b68e2b2c4fe3031a"}, f)
            tid = CL.tree_id(d)
            self.assertEqual(CL.base_of(d)[:7], "e5c0f90")
            os.remove(os.path.join(d, CL.BASE_FILE))
            self.assertEqual(CL.tree_id(d), tid)  # the base record is not part of the tree id
            with self.assertRaises(FileNotFoundError):
                B.content_source(d)
            os.makedirs(os.path.join(d, "go", "internal", "content"))
            open(os.path.join(d, "go", "internal", "content", "pack.json"), "w").close()
            self.assertTrue(B.content_source(d).endswith("pack.json"))

    def test_go_subset_events_and_hash(self):
        out = "\n".join(json.dumps(e) for e in [
            {"Action": "run", "Package": "p", "Test": "TestA"}, {"Action": "pass", "Package": "p", "Test": "TestA/sub"},
            {"Action": "pass", "Package": "p", "Test": "TestA"}, {"Action": "fail", "Package": "q", "Test": "TestB"},
            {"Action": "skip", "Package": "q", "Test": "TestC"}, {"Action": "pass", "Package": "q"}]) + "\nnot json\n"
        self.assertEqual(B.test_events(out), {"p TestA": "pass", "q TestB": "fail", "q TestC": "skip"})
        tests = ["p TestA", "q TestD"]
        doc = {"tests": tests, "sha256": hashlib.sha256("\n".join(tests).encode()).hexdigest()}
        with tempfile.TemporaryDirectory() as d:
            p = os.path.join(d, "s.json")
            with open(p, "w") as f:
                json.dump(doc, f)
            self.assertEqual(B.load_subset(p)["tests"], tests)
            bad = dict(doc, tests=tests[1:])
            with open(p, "w") as f:
                json.dump(bad, f)
            with self.assertRaises(ValueError):
                B.load_subset(p)

    def test_custody_tarball(self):
        import io
        import tarfile

        def tarball(d, members):
            p = os.path.join(d, "t%d.tar" % len(os.listdir(d)))
            with tarfile.open(p, "w") as tf:
                for name, kind in members:
                    ti = tarfile.TarInfo(name)
                    if kind == "file":
                        ti.size = 3
                        tf.addfile(ti, io.BytesIO(b"abc"))
                    else:
                        ti.type, ti.linkname = (tarfile.SYMTYPE if kind == "sym" else tarfile.LNKTYPE), "/etc/passwd"
                        tf.addfile(ti)
            with open(p, "rb") as f:
                return p, hashlib.sha256(f.read()).hexdigest()

        with tempfile.TemporaryDirectory() as d:
            src = os.path.join(d, "src")
            os.makedirs(src)
            for bad in ([("go/x.go", "file"), ("go/l", "sym")], [("go/h", "hard")], [("../x.go", "file")], [("/abs.go", "file")],
                        [("go/../../x", "file")]):
                p, sha = tarball(src, bad)
                with self.assertRaises(RuntimeError, msg=bad):
                    CL.materialize_tarball(p, os.path.join(d, "c%d" % len(os.listdir(d))), sha)
            p, sha = tarball(src, [("go/internal/a.go", "file")])
            with self.assertRaises(RuntimeError):
                CL.materialize_tarball(p, os.path.join(d, "wrongsha"), "0" * 64)
            tid = CL.materialize_tarball(p, os.path.join(d, "ok"), sha)
            self.assertEqual(tid, CL.tree_id(os.path.join(d, "ok")))
            self.assertIsNone(CL.base_of(os.path.join(d, "ok")))
            self.assertEqual(CL.clone_source(os.path.join(d, "ok")), {"source": "tarball", "tarball_sha256": sha})

    def test_length_record_and_knowledge_hash(self):
        self.assertIsNone(A.length_record([b"", b""]))
        r = A.length_record([b"a" * 36, b"b" * 36, b"c" * 40])
        self.assertEqual(r["payload"]["values"], [36, 40])
        self.assertEqual(r["provenance"], "acquired")
        self.assertEqual(A.length_record([b"x" * n for n in (1, 2, 3, 4, 5, 9)])["payload"]["values"], [1, 9])
        recs = [r, {"kind": "label", "payload": {"family": "x", "n": 3}}]
        self.assertEqual(A.knowledge_sha256(recs), A.knowledge_sha256(json.loads(json.dumps(recs))))
        self.assertNotEqual(A.knowledge_sha256(recs), A.knowledge_sha256(recs[::-1]))

    def test_length_knowledge_error_is_recorded(self):
        ad = A.ProtocolAdapter.__new__(A.ProtocolAdapter)
        ad.gap_payloads = lambda gap: (_ for _ in ()).throw(OSError("input missing"))
        r = ad.length_knowledge({"gap_id": "g"})
        self.assertEqual(r["kind"], "knowledge_error")
        self.assertIn("OSError: input missing", r["payload"]["error"])
        self.assertEqual([r["kind"] for r in ad.traffic_knowledge({"gap_id": "g"})], ["knowledge_error"])
        ad.gap_payloads = lambda gap: [b"abc"]
        self.assertEqual(ad.length_knowledge({"gap_id": "g"})["payload"]["values"], [3])
        self.assertEqual([r["kind"] for r in ad.traffic_knowledge({"gap_id": "g"})], ["traffic_field", "byte_values"])

    def test_byte_values_record(self):
        self.assertIsNone(A.byte_values_record([b"", b""]))
        r = A.byte_values_record([b"\xc0\x01", b"\xc1\x01\x05", bytes(range(20))])
        by = r["payload"]["by_offset"]
        self.assertEqual(by["0"], [0, 192, 193])
        self.assertEqual(by["2"], [2, 5])
        self.assertNotIn("16", by)
        self.assertNotIn("values", r["payload"])
        many = A.byte_values_record([bytes([i]) for i in range(10)])["payload"]["by_offset"]["0"]
        self.assertEqual(many, [0, 9])

    def test_knowledge_hash_is_the_store_canonical(self):
        from core import store as ST
        recs = [{"kind": "label", "payload": {"family": "x", "n": 3}, "provenance": "supplied"}]
        self.assertEqual(A.knowledge_sha256(recs), hashlib.sha256(ST.canonical(recs).encode("utf-8")).hexdigest())

    def test_e2e1_kwargs(self):
        self.assertEqual(A.e2e1_kwargs("/x/PROTOCOLS.md"), {"go_only": True, "local_go_test": "off", "protocols_md": "/x/PROTOCOLS.md"})
        with self.assertRaises(ValueError):
            A.e2e1_kwargs(None)

    def test_raw_gap_needs_same_inputs(self):
        ad = A.ProtocolAdapter.__new__(A.ProtocolAdapter)
        own = {"gap_id": "g01", "input_cluster": {"input_ids": ["a", "b"]}, "sites": [{"file": "x.go"}]}
        ad.m1_raw = {"gaps": [own]}
        self.assertIs(ad._raw_gap({"gap_id": "g01", "input_cluster": {"input_ids": ["b", "a"]}}), own)
        other = {"gap_id": "g01", "input_cluster": {"input_ids": ["c"]}, "sites": [{"file": "y.go", "path": "go/internal/y.go"}]}
        got = ad._raw_gap(other)
        self.assertEqual(got["sites"], [{"file": "y.go"}])
        self.assertEqual(other["sites"][0]["path"], "go/internal/y.go")  # the caller's gap is not changed

    def _labelled_adapter(self, arm, tmp):
        ad = A.ProtocolAdapter.__new__(A.ProtocolAdapter)
        ad.m1_arm, ad.clone_dir, ad.protocols_md, ad.label_drops = arm, tmp, None, {}
        data = FR.encode("udp", [("C", b"\x24\x00\x00\x34" + bytes(32))])
        ad.by_id = {"a": {"input_id": "a", "labelled": True, "expected": "lifx-lan", "families": ["lifx-lan", "label:lifx-lan"]},
                    "b": {"input_id": "b", "labelled": True, "expected": "lifx-lan", "families": ["lifx-lan"]}}
        ad._input_bytes = lambda i: data
        ad.encryption_layers = lambda art: {}
        ad.current_build = lambda: None
        return ad

    def test_r_none_sees_no_label_in_evidence_or_acquire(self):
        gap = {"gap_id": "g01", "input_cluster": {"input_ids": ["a", "b"]}}
        with tempfile.TemporaryDirectory() as d:
            lab = self._labelled_adapter("R-label", d)
            ev = lab.evidence(gap)
            self.assertEqual(ev["family_hint"], "lifx-lan")
            self.assertEqual([r["kind"] for r in lab._supplied_records(gap, ev)], ["label"])
            none = self._labelled_adapter("R-none", d)
            ev = none.evidence(gap)
            self.assertIsNone(ev["family_hint"])
            self.assertFalse(ev["spec_supports"] or ev["documented_exclusion"] or ev["conflicting"])
            self.assertNotIn("lifx", json.dumps(ev))
            self.assertEqual(none._supplied_records(gap, ev), [])
            self.assertEqual(none.label_drops, {"g01": 2})

    # Golden output of origin/main (5343c90..8809daa, before the R-none rule) on this fixture, computed with that tree's adapter.py:
    # the R-label path must stay byte-identical (CF condition, 1 Dec).
    GOLDEN_R_LABEL_EVIDENCE = ('{"conflicting": true, "documented_exclusion": false, "encryption_indicator": null, "family_hint": "lifx-lan", '
                               '"has_structure": true, "high_entropy_share": 0.0, "n_samples": 2, "spec_supports": true}')
    GOLDEN_R_LABEL_SUPPLIED = ('[{"kind": "label", "payload": {"family": "lifx-lan", "n": 2}, "provenance": "supplied", '
                               '"source": "traffic labels (families.py)"}]')

    def test_r_label_output_is_byte_identical_to_main(self):
        gap = {"gap_id": "g01", "input_cluster": {"input_ids": ["a", "b"]}}
        with tempfile.TemporaryDirectory() as d:
            lab = self._labelled_adapter("R-label", d)
            ev = lab.evidence(gap)
            self.assertEqual(json.dumps(ev, sort_keys=True), self.GOLDEN_R_LABEL_EVIDENCE)
            self.assertEqual(json.dumps(lab._supplied_records(gap, ev), sort_keys=True), self.GOLDEN_R_LABEL_SUPPLIED)
            self.assertEqual(lab.label_drops, {})

    def test_raw_gap_same_id_different_inputs(self):
        # two M1 runs (two arms) both name a gap "g01" over different input sets: only id AND input set select the own gap
        ad = A.ProtocolAdapter.__new__(A.ProtocolAdapter)
        ad.m1_raw = {"gaps": [{"gap_id": "g01", "input_cluster": {"input_ids": ["x", "y"]}, "sites": [{"file": "own.go"}]}]}
        theirs = {"gap_id": "g01", "input_cluster": {"input_ids": ["a", "b"]}, "sites": [{"file": "datagram_wire.go", "path": "go/internal/p"}]}
        self.assertEqual(ad._raw_gap(theirs)["sites"], [{"file": "datagram_wire.go"}])
        self.assertEqual(ad._raw_gap(theirs)["input_cluster"]["input_ids"], ["a", "b"])

    def _fake_ns(self, d, same_ns, ifaces):
        os.symlink("net:[4026531840]", os.path.join(d, "init"))
        os.symlink("net:[4026531840]" if same_ns else "net:[4026532999]", os.path.join(d, "self"))
        dev = os.path.join(d, "net_dev")
        with open(dev, "w") as f:
            f.write("Inter-|   Receive\n face |bytes\n" + "".join("  %s: 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0 0\n" % n for n in ifaces))
        return {"self_ns": os.path.join(d, "self"), "init_ns": os.path.join(d, "init"), "net_dev": dev}

    def test_netns_verification(self):
        from unittest import mock
        cases = ((False, ["lo"], True), (True, ["lo"], False), (False, ["eth0", "lo"], False), (False, [], False))
        for same, ifaces, want in cases:
            with tempfile.TemporaryDirectory() as d:
                paths = self._fake_ns(d, same, ifaces)
                self.assertEqual(B.lo_only_netns(**paths), want, (same, ifaces))
                with mock.patch.dict(os.environ, {"EVO_NO_UNSHARE": "1"}):
                    self.assertEqual(B.net_isolation(**paths), B.VERIFIED_NETNS if want else B.UNVERIFIED_NETNS)
        self.assertFalse(B.lo_only_netns(self_ns="/nonexistent/a", init_ns="/nonexistent/b", net_dev="/nonexistent"))

    def test_no_unshare_refuses_without_verified_netns(self):
        from unittest import mock
        with mock.patch.dict(os.environ, {"EVO_NO_UNSHARE": "1"}), mock.patch.object(B, "lo_only_netns", return_value=False):
            with self.assertRaises(B.NetIsolationRefused):
                B._jail(["go", "test"])
        with mock.patch.dict(os.environ, {"EVO_NO_UNSHARE": "1"}), mock.patch.object(B, "lo_only_netns", return_value=True):
            self.assertEqual(B._jail(["go", "test"]), ["go", "test"])
        env = dict(os.environ)
        env.pop("EVO_NO_UNSHARE", None)
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(B.shutil, "which", return_value="/usr/bin/unshare"):
            self.assertEqual(B.net_isolation(), "adapter-unshare")
            self.assertEqual(B._jail(["go"])[:2], ["unshare", "-rn"])  # default unchanged

    def test_run_meta_reports_net_isolation(self):
        from unittest import mock
        ad = A.ProtocolAdapter.__new__(A.ProtocolAdapter)
        ad.clone_dir, ad.go_only, ad.local_go_test, ad.go_subset, ad.protocols_md = tempfile.mkdtemp(), True, "off", None, None
        ad.m1_arm, ad.m1_vocab, ad.m2_max_candidates, ad.knowledge_hashes, ad.label_drops = "R-label", "exact", 200, {}, {}
        ad.tree_id = lambda: "t"
        for verified, want in ((True, B.VERIFIED_NETNS), (False, B.UNVERIFIED_NETNS)):
            with mock.patch.dict(os.environ, {"EVO_NO_UNSHARE": "1"}), mock.patch.object(B, "lo_only_netns", return_value=verified):
                m = ad.run_meta()
                self.assertEqual((m["no_unshare"], m["net_isolation"]), (True, want))
        env = dict(os.environ)
        env.pop("EVO_NO_UNSHARE", None)
        with mock.patch.dict(os.environ, env, clear=True), mock.patch.object(B.shutil, "which", return_value="/usr/bin/unshare"):
            m = ad.run_meta()
            self.assertEqual((m["no_unshare"], m["net_isolation"]), (False, "adapter-unshare"))

    def test_reroot(self):
        d = "--- a/protocols/x.go\n+++ b/protocols/x.go\n@@ -1 +1 @@\n-a\n+b\n"
        self.assertEqual(B.check_diff(A._reroot(d)), ["go/internal/protocols/x.go"])
        self.assertIn("-a\n+b", A._reroot(d))


if __name__ == "__main__":
    unittest.main()
