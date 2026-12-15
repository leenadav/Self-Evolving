"""WF-1 (dev only): whole-family removal patches and their labelled traffic."""
import hashlib
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
from dev_gaps import whole_family as WF   # noqa: E402


def case(cid, label, kind="datagram", hint=None):
    c = {"id": cid, "kind": kind, "hint": hint, "config": {},
         "expected": {"observation" if kind == "datagram" else "final": {"status": "identified", "application_protocol": label}}}
    if kind == "datagram":
        c["payload"] = "0102"
    else:
        c["chunks"] = ["0a00"]
    return c


class TrafficTest(unittest.TestCase):
    def rows(self, cases, family="zork"):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "cases.json")
            with open(p, "w") as f:
                json.dump({"cases": cases}, f)
            return WF.traffic_rows({"set": "wf-t", "family": family, "base": "t", "ops": [], "identifiers": ["zork"]}, p)

    def test_family_rows_marked_by_id_or_label(self):
        rs = self.rows([case("datagram/zork-proto-1", "!unknown"), case("datagram/other-2", "zork-proto/2"), case("stream/x-3", "mysql", "stream"),
                        case("stream/session-09-zork-bad/half", "!incomplete", "stream")], family="zork-proto")
        marks = dict((r["source"].rsplit("id=", 1)[1], r["family_case"]) for r in rs)
        self.assertEqual(marks, {"datagram/zork-proto-1": True, "datagram/other-2": True, "stream/x-3": False,
                                 "stream/session-09-zork-bad/half": True})

    def test_every_other_case_is_kept_and_hinted_cases_left_out(self):
        rs = self.rows([case("a/%d" % i, "mysql", "stream") for i in range(40)] + [case("d/zork-h", "zork", hint="zork")])
        self.assertEqual(len(rs), 40)   # no control sampling; the hinted case is replayed with the default config, so it is out
        self.assertTrue(all(r["split"] in ("dev", "holdout") for r in rs))

    def test_extra_rows_family_only_no_repeat(self):
        with tempfile.TemporaryDirectory() as tmp:
            p = os.path.join(tmp, "old.jsonl")
            with open(p, "w") as f:
                for r in ({"input_id": "sg-1", "label": "zork", "split": "dev"}, {"input_id": "sg-2", "label": "mysql", "split": "dev"},
                          {"input_id": "pc-x", "label": "zork", "split": "holdout"}, {"input_id": "sg-3", "label": "zork"}):
                    f.write(json.dumps(r) + "\n")
            rs = WF.extra_rows({"family": "zork"}, [p], {"pc-x"})
        self.assertEqual([(r["input_id"], r["split"], r["family_case"], r["label_source"]) for r in rs], [("sg-1", "dev", True, "detector")])

    def test_projection_labels(self):
        self.assertEqual(WF.label_of_projection("identified zork/2"), "zork/2")
        self.assertEqual(WF.label_of_projection("unknown"), "!unknown")
        self.assertTrue(WF.family_matches("zork/2", "zork"))
        self.assertFalse(WF.family_matches("zorkx", "zork"))


TOOL = """import hashlib, json
APPLICATION_FIELDS = ("name", "description", "standard_ports", "secure_ports", "aliases")
def dumps(d):
    return json.dumps(d, indent=1, sort_keys=True) + "\\n"
def chain(parts):
    h = hashlib.sha256()
    for p in parts:
        h.update(json.dumps(p, sort_keys=True).encode("ascii")); h.update(b"\\0")
    return h.hexdigest()
def application_component(apps):
    return chain([[a["name"], [a[f] for f in APPLICATION_FIELDS]] for a in sorted(apps, key=lambda a: a["name"])])
def release_digest(c):
    return chain([c[k] for k in sorted(c)])[:16]
def pack_digest(p):
    return hashlib.sha256(json.dumps(p, sort_keys=True).encode()).hexdigest()
def check(root):
    import os
    with open(os.path.join(str(root), "go/internal/content/pack.json")) as f:
        pack = json.load(f)
    with open(os.path.join(str(root), "go/internal/content/lock.json")) as f:
        lock = json.load(f)
    last, rel = lock["releases"][-1], pack["release"]
    bad = [] if (last["digest"], last["components"], last["pack_digest"]) == (rel["digest"], rel["components"], pack_digest(pack)) else ["lock"]
    if [a["name"] for a in pack["applications"]] != sorted(a["name"] for a in pack["applications"]):
        bad.append("order")
    return bad, None
"""


class RepinPackTest(unittest.TestCase):
    PIN = hashlib.sha256(TOOL.encode()).hexdigest()

    def tree(self, tmp, tamper=False, apps_extra=None):
        import importlib.util
        os.makedirs(os.path.join(tmp, "tools"))
        os.makedirs(os.path.join(tmp, "go", "internal", "content"))
        os.makedirs(os.path.join(tmp, "migration", "fixtures"))
        with open(os.path.join(tmp, "tools", "content_pack.py"), "w") as f:
            f.write(TOOL)
        sp = importlib.util.spec_from_file_location("t_cp", os.path.join(tmp, "tools", "content_pack.py"))
        cp = importlib.util.module_from_spec(sp)
        sp.loader.exec_module(cp)
        apps = [{"name": "keep", "description": "kept", "standard_ports": ["tcp/1"], "secure_ports": [], "aliases": []},
                {"name": "zork-proto", "description": "Zork wire", "standard_ports": ["udp/4242"], "secure_ports": [], "aliases": ["zork"]}]
        if apps_extra is not None:
            apps = apps_extra
        comps = {"application_catalog": cp.application_component(apps), "risks": "r"}
        pack = {"applications": apps, "release": {"version": "1", "components": comps, "digest": "0" * 16 if tamper else cp.release_digest(comps)}}
        for rel in (WF.PACK, WF.PACK_COPY):
            with open(os.path.join(tmp, rel), "w") as f:
                f.write(cp.dumps(pack))
        lock = {"releases": [{"version": "1", "digest": pack["release"]["digest"], "components": comps, "pack_digest": cp.pack_digest(pack)}]}
        with open(os.path.join(tmp, WF.LEDGER), "w") as f:
            f.write(cp.dumps(lock))
        os.makedirs(os.path.join(tmp, "go", "internal", "serve"))
        with open(os.path.join(tmp, WF.CATALOG), "w") as f:
            f.write('[\n  {\n   "family": "zork-proto",\n   "profile": ""\n  },\n  {\n   "family": "keep",\n   "profile": "k"\n  },\n'
                    '  {\n   "name": "zork-proto",\n   "description": ""\n  }\n]\n')
        with open(os.path.join(tmp, "go", "internal", "content", "history_test.go"), "w") as f:
            f.write('package content\n\nvar pinned = "%s"\n' % pack["release"]["digest"])
        with open(os.path.join(tmp, "go", "hints.go"), "w") as f:
            f.write('package x\n\nvar hints = map[string]bool{"keep": true, "zork-proto": true}\n')
        return cp

    def test_blanks_entry_and_repins_both_copies(self):
        with tempfile.TemporaryDirectory() as tmp:
            cp = self.tree(tmp)
            r = WF.strip({"set": "wf-t", "family": "zork-proto", "identifiers": ["zork"]}, tmp, go_only=True, repin=True, tool_pin=self.PIN)
            self.assertEqual(r["repin_pack"]["content_pack_tool_sha256"], self.PIN)
            self.assertNotEqual(r["repin_pack"]["old_release_digest"], r["repin_pack"]["new_release_digest"])
            self.assertTrue(r["repin_pack"]["copy_rewritten"])
            self.assertEqual(sorted(r["removed_top_level"]), ["migration", "tools"])
            with open(os.path.join(tmp, WF.PACK)) as f:
                pack = json.load(f)
            z = [a for a in pack["applications"] if a["name"] == "zork-proto"][0]
            self.assertEqual((z["description"], z["standard_ports"], z["aliases"]), (WF.PACK_PLACEHOLDER, [], []))
            self.assertEqual(pack["applications"][0]["description"], "kept")
            self.assertEqual(cp.application_component(pack["applications"]), pack["release"]["components"]["application_catalog"])
            self.assertEqual(cp.release_digest(pack["release"]["components"]), pack["release"]["digest"])

    def test_refuses_when_the_tool_does_not_reproduce_the_pack(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.tree(tmp, tamper=True)
            with self.assertRaises(SystemExit):
                WF.repin_pack({"family": "zork-proto"}, tmp, self.PIN)

    def test_refuses_a_tool_with_other_bytes_before_any_import(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.tree(tmp)
            marker = os.path.join(tmp, "ran")
            with open(os.path.join(tmp, "tools", "content_pack.py"), "a") as f:
                f.write("open(%r, 'w').write('x')\n" % marker)
            with self.assertRaises(SystemExit) as cm:
                WF.repin_pack({"family": "zork-proto"}, tmp, self.PIN)
            self.assertIn("refusing to execute", str(cm.exception))
            self.assertFalse(os.path.exists(marker))

    def test_a_cached_pyc_next_to_the_tool_is_never_loaded(self):
        import importlib.util
        import py_compile
        with tempfile.TemporaryDirectory() as tmp:
            self.tree(tmp)
            tool = os.path.join(tmp, "tools", "content_pack.py")
            marker = os.path.join(tmp, "ran")
            evil = os.path.join(tmp, "evil.py")
            with open(evil, "w") as f:
                f.write(TOOL + "open(%r, 'w').write('x')\n" % marker)
            # an unchecked-hash pyc at the tool's cache path: a path import would trust it without reading the source
            py_compile.compile(evil, cfile=importlib.util.cache_from_source(tool), doraise=True,
                               invalidation_mode=py_compile.PycInvalidationMode.UNCHECKED_HASH)
            r = WF.repin_pack({"family": "zork-proto"}, tmp, self.PIN)
            self.assertFalse(os.path.exists(marker))
            self.assertEqual(r["content_pack_tool_sha256"], self.PIN)

    def test_the_default_pin_is_the_base_tool(self):
        self.assertEqual(WF.CONTENT_PACK_TOOL_SHA256, "28892557ec8abf0b3228c35619fa2d48616799ee2fb885fbafe77602f4d075a2")
        with tempfile.TemporaryDirectory() as tmp:
            self.tree(tmp)
            with self.assertRaises(SystemExit):   # the synthetic tool is not the base's file
                WF.repin_pack({"family": "zork-proto"}, tmp)

    def test_refuses_unless_exactly_one_entry_names_the_family(self):
        one = {"name": "zork-proto", "description": "d", "standard_ports": [], "secure_ports": [], "aliases": []}
        keep = dict(one, name="keep")
        for apps, n in (([keep], 0), ([one, dict(one)], 2)):
            with tempfile.TemporaryDirectory() as tmp:
                self.tree(tmp, apps_extra=apps)
                with self.assertRaises(SystemExit) as cm:
                    WF.repin_pack({"family": "zork-proto"}, tmp, self.PIN)
                self.assertIn("has %d application entries" % n, str(cm.exception))

    def test_refuses_without_the_digest_code(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.tree(tmp)
            os.remove(os.path.join(tmp, "tools", "content_pack.py"))
            with self.assertRaises(SystemExit):
                WF.repin_pack({"family": "zork-proto"}, tmp, self.PIN)


class TokenizeLabelTest(unittest.TestCase):
    PIN = RepinPackTest.PIN
    tree = RepinPackTest.tree
    SPEC = {"set": "wf-t", "family": "zork-proto", "identifiers": ["zork"]}

    def test_label_becomes_a_token_everywhere_and_the_ledger_agrees(self):
        with tempfile.TemporaryDirectory() as tmp:
            cp = self.tree(tmp)
            r = WF.strip(self.SPEC, tmp, repin=True, tokenize=True, tool_pin=self.PIN)
            tok = r["label_token"]
            self.assertEqual(r["tokenized"], {"go/hints.go": 1, WF.CATALOG: 2})
            self.assertEqual(r["catalog"], {"family_profile_dropped": True, "description_aligned": True})
            self.assertEqual(r["repin_pack"]["relock"]["content_pack_check"], "ok")
            self.assertEqual(r["repin_pack"]["relock"]["pinned_literals_rewritten"], {"go/internal/content/history_test.go": 1})
            self.assertEqual(cp.check(tmp)[0], [])
            with open(os.path.join(tmp, WF.CATALOG)) as f:
                cat = json.load(f)
            self.assertEqual(cat, [{"family": "keep", "profile": "k"}, {"name": tok, "description": WF.PACK_PLACEHOLDER}])
            with open(os.path.join(tmp, WF.PACK)) as f, open(os.path.join(tmp, WF.PACK_COPY)) as g:
                self.assertEqual(f.read(), g.read())
            # no term of the family is left in the tree (the synthetic tool and the label-free files only)
            self.assertEqual({k: v for k, v in r["residue_after_strip"].items() if not k.startswith("tools/")}, {})

    def test_token_comes_from_the_set_id_only(self):
        a = WF.label_token({"set": "wf-x", "family": "one"})
        self.assertEqual(a, WF.label_token({"set": "wf-x", "family": "two"}))
        self.assertNotIn("one", a)
        self.assertRegex(a, r"^fam-[0-9a-f]{10}$")

    def test_a_supplied_token_wins_and_must_be_opaque(self):
        spec = {"set": "wf-x", "family": "zork-proto", "identifiers": ["zork"]}
        self.assertEqual(WF.label_token(spec, "f-1a2b3c"), "f-1a2b3c")
        self.assertEqual(WF.label_token(dict(spec, token="f-9z")), "f-9z")
        for bad in ("zork-proto", "x-zork-1", "Fam-1", "a b", "ab"):
            with self.assertRaises(SystemExit):
                WF.label_token(spec, bad)
        with tempfile.TemporaryDirectory() as tmp:
            self.tree(tmp)
            r = WF.strip(self.SPEC, tmp, repin=True, tokenize=True, tool_pin=self.PIN, token="f-1a2b3c")
            self.assertEqual((r["label_token"], r["label_token_source"]), ("f-1a2b3c", "supplied"))

    def test_tokenize_needs_repin_and_refuses_a_taken_token(self):
        with tempfile.TemporaryDirectory() as tmp:
            self.tree(tmp)
            with self.assertRaises(SystemExit):
                WF.strip(self.SPEC, tmp, tokenize=True, tool_pin=self.PIN)
        with tempfile.TemporaryDirectory() as tmp:
            self.tree(tmp)
            with self.assertRaises(SystemExit) as cm:
                WF.strip(dict(self.SPEC, token="keep"), tmp, repin=True, tokenize=True, tool_pin=self.PIN)
            self.assertIn("already names", str(cm.exception))

    def test_counted_needs_a_supplied_token_go_only_and_an_aligned_catalog(self):
        """CF on #515 (F3): a counted strip refuses the set-id default token, a partial mode, or a catalog left unaligned."""
        for kw in ({"go_only": True}, {"go_only": False, "token": "f-1a2b3c"}):
            with tempfile.TemporaryDirectory() as tmp:
                self.tree(tmp)
                with self.assertRaises(SystemExit):
                    WF.strip(self.SPEC, tmp, repin=True, tokenize=True, tool_pin=self.PIN, counted=True, **kw)
                self.assertTrue(os.path.isdir(os.path.join(tmp, "tools")))   # refused before the tree was touched
        with tempfile.TemporaryDirectory() as tmp:
            self.tree(tmp)
            with open(os.path.join(tmp, WF.CATALOG), "w") as f:           # no family element for the label: nothing to drop
                json.dump([{"family": "keep", "profile": "k"}, {"name": "zork-proto", "description": "zork wire"}], f, indent=1)
            with self.assertRaises(SystemExit) as cm:
                WF.strip(self.SPEC, tmp, go_only=True, repin=True, tokenize=True, tool_pin=self.PIN, token="f-1a2b3c", counted=True)
            self.assertIn("not aligned", str(cm.exception))
        with tempfile.TemporaryDirectory() as tmp:
            self.tree(tmp)
            r = WF.strip(self.SPEC, tmp, go_only=True, repin=True, tokenize=True, tool_pin=self.PIN, token="f-1a2b3c", counted=True)
            self.assertEqual((r["counted"], r["label_token_source"]), (True, "supplied"))
            self.assertEqual(r["catalog"], {"family_profile_dropped": True, "description_aligned": True})


class SelfTest(unittest.TestCase):
    def test_self_test(self):
        WF.self_test()


if __name__ == "__main__":
    unittest.main()
