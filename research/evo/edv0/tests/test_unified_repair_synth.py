"""Unit tests of the rule repair and rule synthesis plug-ins (UNI-REPAIR, dev only; no scored run, no real traffic, no oracle).
Toy fields only: a three-line Go-like validator for repair, the hosted modules' own synthetic rows for synthesis.
python3 -B tests/test_unified_repair_synth.py"""
import difflib
import json
import os
import random
import re
import sys
import tempfile
import unittest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from core.engine import Config, LearnerSpec, NMaxExceeded, UnifiedEngine   # noqa: E402
from core.questions import Checker   # noqa: E402
from learners import hosting as H   # noqa: E402
from learners.repair import plugin as RP   # noqa: E402
from learners.synth import plugin as SP   # noqa: E402

GO = "go/internal/toy/v.go"
SRC = ("package toy\n\nfunc validToy(data []byte) bool {\n\tif len(data) < 4 {\n\t\treturn false\n\t}\n"
       "\tif data[0] == 0x17 {\n\t\treturn true\n\t}\n\treturn false\n}\n")


def go_accepts(text, data):
    """A toy evaluator of the validator: each `if COND {` followed by `return X`, in order, then the final return."""
    lines = text.splitlines()
    for i, ln in enumerate(lines):
        m = re.match(r"\s*if (.*) \{$", ln)
        if m:
            cond = m.group(1).replace("&&", " and ").replace("||", " or ")
            if eval(cond, {"len": len}, {"data": data}):
                return lines[i + 1].strip() == "return true"
    return False


class ToyTree(object):
    def __init__(self):
        self.files, self.edited, self.evals = {GO: SRC}, {}, 0

    def file_text(self, rel):
        return self.files[rel]

    def library_files(self):
        return dict(self.files)

    def apply_text_edit(self, rel, old, new):
        lines = self.files[rel].splitlines(True)
        idx = [i for i, ln in enumerate(lines) if ln.rstrip("\n") == old]
        if len(idx) != 1:
            raise ValueError("edit does not apply once")
        after = lines[:]; after[idx[0]] = new + "\n"
        diff = "".join(difflib.unified_diff(lines, after, "a/" + rel, "b/" + rel))
        self.edited[diff] = "".join(after)
        return diff

    def evaluate(self, diff, items):
        self.evals += 1
        return [go_accepts(self.edited[diff], x) for x in items]


class ToyRaw(object):       # the field's checker: the "true" validator accepts type bytes 0x16 and 0x17 with at least 4 bytes
    def answer(self, xs):
        return [len(x) >= 4 and x[0] in (0x16, 0x17) for x in xs]

    def close(self):
        pass


ITEMS = [b"\x17aaa", b"\x16aaa", b"\x15aaa", b"\x16a"]
M1 = {"gap_id": "g1", "sites": [{"path": GO, "file": "toy/v.go", "start_line": 3, "end_line": 11}]}
KNOW = [{"kind": "candidate_value", "payload": {"values": [0x16]}, "provenance": "acquired"}]


def repair_spec(tree, items=ITEMS):
    return LearnerSpec("repair", lambda checker, seeds, rng, say: RP.RepairLearner(checker, RP.RepairTask(tree, M1, KNOW, items), say))


def synth_rows():
    from structure import struct0 as S0
    return [dict(r, label=r["label"].lower()) for r in S0.synthetic_rows()]   # profile/1 labels are lower-case tokens


def as_message(item):
    return item[0], item[1]


def synth_items(rows):
    return [(r["transport"], bytes.fromhex(r["hex"])) for r in rows]


class LabelRaw(object):
    """A toy protocol checker on the synthetic rows: is this message accepted as `target`? (from the rows' own labels; no real oracle)"""
    def __init__(self, rows, target):
        self.ok = {(r["transport"], bytes.fromhex(r["hex"])) for r in rows if r["label"] == target}

    def answer(self, xs):
        return [x in self.ok for x in xs]

    def close(self):
        pass


def sb(rows, target, **kw):
    return SP.SynthBLearner(None, rows, target, as_message, labels="supplied", **kw)


def s0(rows, target, **kw):
    return SP.Synth0Learner(None, rows, target, as_message, labels="supplied", **kw)


class Hosting(unittest.TestCase):
    def test_hosted_files_byte_identical_to_main(self):
        sys.path.insert(0, os.path.join(H.EDV0, "unified", "tools"))
        import hostdiff
        for p in (RP.PINS, SP.PINS):
            self.assertEqual(H.mismatches(p), [])          # every hosted file has the full sha256 of its bytes at main cb935d2c
            # the byte comparison with `git show` needs the base commit; a shallow CI clone does not have it, and then the pin above is the evidence
            if hostdiff.at_commit("research/evo/edv0/run/__init__.py", H.read_pins(p)["base_commit"]) is not None:
                self.assertEqual(hostdiff.check(p), 0)

    def test_pin_mismatch_refuses(self):
        pins = H.read_pins(RP.PINS); rel = sorted(pins["files"])[0]; pins["files"][rel] = "0" * 64
        with tempfile.NamedTemporaryFile("w", suffix=".json", delete=False) as f:
            json.dump(pins, f)
        try:
            self.assertEqual(len(H.mismatches(f.name)), 1)
            with self.assertRaises(H.PinMismatch):
                H.verify(f.name)
        finally:
            os.unlink(f.name)

    def test_tap_returns_unchanged_and_restores(self):
        import math
        got, orig = [], math.sqrt
        with H.Tap(math, "sqrt", lambda a, kw, r: got.append(r)):
            self.assertEqual(math.sqrt(9), 3.0)
        self.assertIs(math.sqrt, orig); self.assertEqual(got, [3.0])


class Repair(unittest.TestCase):
    def test_construction_is_the_drivers_operator_list(self):
        from run import operators as OP
        tree = ToyTree()
        ops, _ = RP.construct(RP.RepairTask(tree, M1, KNOW, ITEMS))
        lines = SRC.splitlines(); span = range(3, 12); vals = OP.knowledge_values(KNOW); lib = OP.library(tree.library_files())
        want = [e["new"] for e in OP.one_atom_replace(GO, lines, span, vals, lib) + OP.host_mask_refit(GO, lines, span, [])
                + OP.value_set_extend(GO, lines, span, vals, OP.byte_values(KNOW))]
        self.assertEqual([tree.edited[c["diff"]].splitlines()[c["meta"]["line"] - 1] for c in ops], want)
        self.assertIn("value_set_extend", {c["template"] for c in ops})

    def test_check_keeps_only_edits_that_agree_and_counts_all(self):
        tree = ToyTree(); ck = Checker(ToyRaw(), budget=100)
        eng = UnifiedEngine([repair_spec(tree)], Config({"repair": True}), ck).run([b"\x17aaa"], random.Random(1))
        ln = eng.learners[0]
        self.assertEqual(len(eng.closed), 1); self.assertEqual(eng.closed[0].kind, "repair:value_set_extend")
        self.assertEqual(eng.closed[0].proposers, ["repair"])
        self.assertGreater(len(eng.emitted), 1); self.assertEqual(len(eng.emitted), ln.stats["emitted"])
        self.assertEqual(ck.ledger.by_role(), {"repair": {"questions": 4, "accepted": 2}})
        self.assertEqual(ln.stats["view_builds"], 0)
        self.assertTrue(eng.verdict(b"\x15aaa").decided); self.assertFalse(eng.verdict(b"\x16aaa").decided)
        self.assertEqual(ln.stats["view_builds"], 2); self.assertEqual(ln.stats["builds"], ln.stats["check_builds"] + 2)

    def test_n_max_counts_pruned_diffs(self):
        tree = ToyTree()
        with self.assertRaises(NMaxExceeded):
            UnifiedEngine([repair_spec(tree)], Config({"repair": True}, N_max=1), Checker(ToyRaw())).run([b"\x17aaa"], random.Random(1))

    def test_confirmation_stage_charges_confirm_questions(self):
        tree = ToyTree(); ck = Checker(ToyRaw(), budget=100)

        def changed(seed, seeds, rng):
            return bytes([rng.choice((0x15, 0x16, 0x17, 0x18))]) + bytes(rng.randrange(97, 100) for _ in range(rng.choice((2, 3, 5))))
        eng = UnifiedEngine([repair_spec(tree)], Config({"repair": True}, K=12, min_fire=1, confirm_label="toy repair confirm"), ck, make_changed=changed).run([b"\x17aaa"], random.Random(3))
        roles = ck.ledger.by_role()
        self.assertEqual(roles["repair"]["questions"], 4); self.assertGreater(roles["confirm"]["questions"], 0)
        self.assertEqual(len(eng.admitted), 1)

    def test_flag_off_builds_nothing(self):
        called = []
        sp = LearnerSpec("repair", lambda *a: called.append(1))
        eng = UnifiedEngine([sp], Config({"repair": False}), Checker(ToyRaw())).run([b"x"], random.Random(1))
        self.assertEqual((called, eng.closed, eng.emitted), ([], [], set()))


class Synth(unittest.TestCase):
    def test_synth_b_tap_is_transparent_and_settings_restored(self):
        L = SP.synth_b_module(); rows = synth_rows()
        before = dict(L.SETTINGS)
        sbl = sb(rows, "pa").fit()
        self.assertEqual(L.SETTINGS, before)
        L.configure(tolerance="0", transforms="all", min_branch=3, library="menu")
        try:
            plain = L.profile([{"data": bytes.fromhex(r["hex"]), "transport": r["transport"], "label": r["label"]} for r in rows], "pa", policy="core")
        finally:
            L.SETTINGS.clear(); L.SETTINGS.update(before); L.TRANSFORMS = L.TRANSFORM_SETS[before["transforms"]]
        self.assertEqual([r.text for r in sbl.rules], [SP.ProfileRule(L.to_profile1(plain)).text])   # on STRUCT-0's synthetic rows only
        self.assertEqual(sbl.info["settings"]["tolerance"], "0"); self.assertEqual(sbl.info["labels"], "SUPPLIED")

    def test_synth_b_counts_select_texts_and_matches_compiler(self):
        rows = synth_rows(); b = sb(rows, "pa").fit()
        self.assertEqual(len(b.candidates()), 1)
        self.assertGreaterEqual(b.info["search_bound"], b.info["select_calls"])
        self.assertGreaterEqual(len(b.emitted()), b.info["search_bound"] + 1)
        p1 = SP.compiler()
        for r in rows:
            t, d = r["transport"], bytes.fromhex(r["hex"])
            self.assertEqual(b.view((t, d))[b.rules[0].text], bool(p1.matches(b.rules[0].doc, t, d)))

    def test_compiler_refusal_counted_not_admitted(self):
        b = sb(synth_rows(), "pc").fit()     # a TCP text family: tv atom without a lenfield frame
        self.assertEqual(b.candidates(), []); self.assertIn("frame has no end", b.info["refused"])
        self.assertGreaterEqual(len(b.emitted()), 1)

    def test_synth0_candidates_capped_and_built_counted(self):
        from run import synth as SY
        path0 = list(sys.path)
        z = s0(synth_rows(), "pa").fit()
        self.assertEqual(sys.path, path0)
        self.assertTrue(1 <= len(z.candidates()) <= SY.CAP)
        self.assertGreaterEqual(z.info["built"], len(z.candidates())); self.assertGreater(z.info["search_bound"], 0)
        self.assertGreaterEqual(len(z.emitted()), z.info["search_bound"] + len(z.candidates()))

    def test_side_by_side_closed_list_and_no_questions(self):
        rows = synth_rows(); ck = Checker(ToyRaw(), budget=10)
        specs = [LearnerSpec("synth_b", lambda c, s, rng, say: sb(rows, "pa")),
                 LearnerSpec("synth0", lambda c, s, rng, say: s0(rows, "pa")),
                 LearnerSpec("synth_b_twin", lambda c, s, rng, say: sb(rows, "pa"))]
        eng = UnifiedEngine(specs, Config({"synth_b": True, "synth0": True, "synth_b_twin": True}), ck).run([], random.Random(1))
        texts = [c.text for c in eng.closed]
        self.assertEqual(len(texts), len(set(texts)))
        twin = [c for c in eng.closed if "synth_b_twin" in c.proposers]
        self.assertEqual(len(twin), 1); self.assertEqual(twin[0].proposers, ["synth_b", "synth_b_twin"])
        self.assertEqual(ck.used, 0); self.assertEqual(len(ck.ledger), 0)
        self.assertEqual([c.text for c in eng.admitted], texts)     # K = 0: the confirmation stage is off, every candidate is admitted

    def test_acquired_labels_come_only_from_charged_checker_answers(self):
        rows = synth_rows(); items = synth_items(rows); ck = Checker(LabelRaw(rows, "pa"), budget=10000)
        with self.assertRaises(ValueError):
            SP.SynthBLearner(ck, rows, "pa", as_message)          # labelled rows refused in the default (acquired) mode
        a = SP.SynthBLearner(ck, items, "pa", as_message).fit()
        n = len(set(items))
        self.assertEqual(a.info["labels"], "acquired"); self.assertEqual(a.info["label_questions_charged"], n)
        self.assertEqual(ck.ledger.by_role()["propose"]["questions"], n); self.assertEqual(a.info["rows"], len(items))
        relabel = [dict(r, label="pa" if r["label"] == "pa" else "other") for r in rows]
        self.assertEqual([r.text for r in a.rules], [r.text for r in sb(relabel, "pa").fit().rules])
        z = SP.Synth0Learner(ck, items, "pa", as_message).fit()          # the same items again: answered from the cache, nothing new charged
        self.assertEqual(z.info["label_questions_charged"], 0); self.assertEqual(ck.used, n)

    def test_three_compile_modules_are_the_pinned_file(self):
        s0(synth_rows(), "pa").fit(); sb(synth_rows(), "pa").fit()
        L = SP.synth_b_module()
        mods = [m for m in (SP.compiler(), L._P1, sys.modules.get("compile")) if m is not None]   # struct0 imports `compile` only when it needs it
        self.assertGreaterEqual(len(mods), 2)
        for m in mods:
            H.verify_module(m, SP.P1_REL)

    def test_verify_module_refuses_another_path(self):
        import types
        m = types.ModuleType("fake"); m.__file__ = "/tmp/compile.py"
        with self.assertRaises(H.PinMismatch):
            H.verify_module(m, SP.P1_REL)


if __name__ == "__main__":
    unittest.main(verbosity=1)
