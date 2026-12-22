"""typem: TYPEM-1 parity with the frozen 5fd201e7 script, fixed-seed byte identity, labels, counts. Invented rows only."""
import hashlib
import importlib.util
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.dirname(HERE))
import typem as T  # noqa: E402

FROZEN = os.path.join(HERE, "frozen", "typem_5fd201e7.py")


def frozen():
    spec = importlib.util.spec_from_file_location("typem_5fd201e7", FROZEN)
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def seed_rows():
    """Invented rows: lengths 1..40, constant payloads, one 700-byte payload (the r.sample branch of byte_swap)."""
    rows = []
    for i in range(40):
        p = bytes((i * 7 + j * 13) % 256 for j in range(i + 1)) if i % 5 else bytes([i]) * (i + 1)
        rows.append({"input_id": "s%02d" % i, "hex": p.hex(), "transport": ("tcp", "udp")[i % 2], "split": "DEV2",
                     "origin": "C", "lineage_group": "g%d" % (i % 6), "label": "L%d" % (i % 4)})
    rows.append({"input_id": "big", "hex": bytes(j % 251 for j in range(700)).hex(), "transport": "tcp", "split": "DEV2",
                 "origin": "C", "lineage_group": "g9", "label": "L0"})
    return rows


def strip_script(rows):
    return [{k: v for k, v in r.items() if k != "script_sha256"} for r in rows]


def sha_text(s):
    return hashlib.sha256(s.encode()).hexdigest()


GOLDEN_MUTANTS = "6eee17a7df950e4f6e68db067c4107dd5a4fb6f0c9be426b09eeb3e9dcf43341"
GOLDEN_COUNTS_MD = "5657b80242b3832b63a94f27010ef3e44157176f6f1a24ede2dc3eba983110ad"
FMAP = {"a0": ["L0"], "a1": ["L1"], "a2": ["L2"], "a3": ["L3"], "a01": ["L0", "L1"], "zz": []}


def answers(ms):
    outs = ("identified", "malformed", "no-dispatch", "budget", "profile-unsupported", "incomplete")
    fams = ("a0", "a1", "a2", "a3", "a01", None, "unknown-string")
    out = []
    for i, m in enumerate(ms):
        o, f = outs[i % len(outs)], fams[(i // 2) % len(fams)]
        out.append({"mutant_id": m["mutant_id"], "outcome": o, "family": f if (f or o != "identified") else "a0"})
    return out


class Parity(unittest.TestCase):
    def test_recipe_unchanged(self):
        self.assertEqual(T.RECIPE_SHA256, T.FROZEN_RECIPE_SHA256)
        self.assertEqual(frozen().RECIPE_SHA256, T.FROZEN_RECIPE_SHA256)

    def test_frozen_copy_is_5fd201e7(self):
        with open(FROZEN, "rb") as f:
            self.assertEqual(hashlib.sha256(f.read()).hexdigest(), T.FROZEN_SCRIPT_SHA256)

    def test_mutants_identical_to_frozen_script(self):
        rows = seed_rows()
        new, old = T.mutate_rows(rows, "DEV2"), frozen().mutate_rows(rows, "DEV2")
        self.assertEqual(strip_script(new), strip_script(old))
        self.assertTrue(all(r["script_sha256"] == T.FROZEN_SCRIPT_SHA256 for r in old))
        self.assertTrue(all(r["script_sha256"] == T.self_sha() for r in new))

    def test_operators_identical_to_frozen(self):
        F = frozen()
        import random
        for op in T.RECIPE["operators"]:
            for n in (1, 2, 5, 64, 600):
                for t in range(10):
                    p = bytes(random.Random(n * 100 + t).randrange(256) for _ in range(n))
                    self.assertEqual(T.apply_op(op, p, random.Random(t)), F.apply_op(op, p, random.Random(t)), (op, n, t))


class FixedSeed(unittest.TestCase):
    def test_mutate_byte_identical(self):
        a = T.dumps_jsonl(strip_script(T.mutate_rows(seed_rows(), "DEV2")))
        b = T.dumps_jsonl(strip_script(T.mutate_rows(seed_rows(), "DEV2")))
        self.assertEqual(a, b)
        self.assertEqual(sha_text(a), GOLDEN_MUTANTS)

    def test_no_drop_rows_not_groups(self):
        rows = seed_rows()
        ms = T.mutate_rows(rows, "DEV2")
        self.assertEqual(len(ms), len(rows) * 4)
        grp = {r["input_id"]: r["lineage_group"] for r in rows}
        self.assertTrue(all(m["counts_as_group"] is False and m["lineage_group"] == grp[m["parent_id"]] for m in ms))
        self.assertTrue(all(m["label"] is None and m["origin"] == "M" for m in ms))

    def test_mutate_refusals(self):
        r = seed_rows()[3]
        for bad in ([dict(r, split="VAL2")], [dict(r, origin="M")], [{k: v for k, v in r.items() if k != "origin"}],
                    [dict(r, hex="")], [r, r]):
            with self.assertRaises(SystemExit):
                T.mutate_rows(bad, "DEV2")
        with self.assertRaises(SystemExit):
            T.mutate_rows([r], "TRAIN")


class Classes(unittest.TestCase):
    fmap = T.load_family_map(FMAP)

    def test_table(self):
        c = lambda o, f, s="L0": T.classify(o, f, s, self.fmap)  # noqa: E731
        self.assertEqual(c("identified", "a0"), ("kept-valid", "L0", False))
        self.assertEqual(c("malformed", "a0"), ("kept-!", "L0", False))
        self.assertEqual(c("budget", "a1"), ("unused-other", "L1", False))
        self.assertEqual(c("identified", "a1"), ("unused-other", "L1", False))
        self.assertEqual(c("no-dispatch", None), ("unused-unattributed", None, False))
        self.assertEqual(c("malformed", "a01"), ("unused-unattributed", None, True))     # K8: seed L0 is in the set, still ambiguous
        self.assertEqual(c("identified", "a01"), ("unused-unattributed", None, True))
        self.assertEqual(c("malformed", "unknown-string"), ("unused-other", None, False))
        self.assertEqual(c("malformed", "zz"), ("unused-other", None, False))
        with self.assertRaises(SystemExit):     # RT N3: the reference names what it identifies
            c("identified", None)

    def test_label_keeps_every_row(self):
        ms = T.mutate_rows(seed_rows(), "DEV2")
        lab = T.label_rows(ms, answers(ms), "ab" * 32, self.fmap)
        self.assertEqual([m["mutant_id"] for m in lab], [m["mutant_id"] for m in ms])
        self.assertEqual({m["class"] for m in lab}, set(T.CLASSES))
        self.assertTrue(all(m["label_source"] == "labelled by the reference detector, not by construction" for m in lab))
        self.assertTrue(all(m["label"] == "identified" or m["label"].startswith("!") for m in lab))
        um = [m for m in lab if m["unmapped"]]
        self.assertTrue(um and all(m["class"] == "unused-other" and m["ref_family_string"] == "unknown-string" for m in um))

    def test_label_refusals(self):
        ms = T.mutate_rows(seed_rows()[:5], "DEV2")
        ans = answers(ms)
        for bad in (ans[1:], ans + [{"mutant_id": "m-x", "outcome": "malformed", "family": None}], ans + ans[:1],
                    [dict(ans[0], outcome="")] + ans[1:], [dict(ans[0], family="")] + ans[1:]):
            with self.assertRaises(SystemExit):
                T.label_rows(ms, bad, "ab" * 32, self.fmap)
        for sha in ("", "ab" * 8, "AB" * 32):
            with self.assertRaises(SystemExit):
                T.label_rows(ms, ans, sha, self.fmap)
        with self.assertRaises(SystemExit):
            T.label_rows([dict(ms[0], recipe_sha256="0" * 64)] + ms[1:], ans, "ab" * 32, self.fmap)
        for bad in ([], {"a": "L0"}, {"a": [""]}, {"": ["L0"]}):
            with self.assertRaises(SystemExit):
                T.load_family_map(bad)


class Counts(unittest.TestCase):
    def labelled(self):
        ms = T.mutate_rows(seed_rows(), "DEV2")
        return T.label_rows(ms, answers(ms), "ab" * 32, T.load_family_map(FMAP))

    def test_totals_and_index(self):
        lab = self.labelled()
        c = T.count_rows(lab, {"L%d" % i: "D%02d" % (i + 1) for i in range(4)}, {lab[0]["hex"]})
        self.assertEqual(list(c["by_family"]), ["D01", "D02", "D03", "D04"])
        self.assertEqual(c["all"]["mutants"], 164)
        self.assertEqual(c["all"]["seeds"], 41)
        self.assertEqual(sum(c["all"][k] for k in T.CLASSES), 164)
        self.assertEqual(sum(n for _, _, n in c["by_reference_code"]), 164)
        self.assertGreaterEqual(c["all"]["byte-identical to a dev row"], 1)
        with self.assertRaises(SystemExit):
            T.count_rows(lab, {"L0": "D01"})
        with self.assertRaises(SystemExit):
            T.count_rows([dict(lab[0], **{"class": None})], {"L0": "D01"})

    def test_index_required(self):     # RT N1: a hash of a label is not opaque, so no fallback name exists
        for bad in (None, {}):
            with self.assertRaises(SystemExit):
                T.count_rows(self.labelled(), bad)
        c = T.count_rows(self.labelled(), {"L%d" % i: "D%02d" % (i + 1) for i in range(4)})
        self.assertFalse(c["dev_rows_checked"])
        self.assertEqual(c["all"]["unmapped family string"], sum(m["unmapped"] for m in self.labelled()))
        self.assertGreater(c["all"]["unmapped family string"], 0)

    def test_cli_three_steps_byte_identical(self):
        with tempfile.TemporaryDirectory() as t:
            p = lambda n: os.path.join(t, n)  # noqa: E731
            T.write_text(p("rows.jsonl"), T.dumps_jsonl(seed_rows()))
            T.main(["mutate", "--rows", p("rows.jsonl"), "--split", "DEV2", "--out", p("m.jsonl")])
            ms = T.load_jsonl(p("m.jsonl"))
            T.write_text(p("ref.jsonl"), T.dumps_jsonl(answers(ms)))
            T.write_text(p("map.json"), json.dumps(FMAP))
            T.write_text(p("d.json"), json.dumps({"L%d" % i: "D%02d" % (i + 1) for i in range(4)}))
            T.main(["label", "--mutants", p("m.jsonl"), "--labels", p("ref.jsonl"), "--reference-sha", "ab" * 32,
                    "--family-map", p("map.json"), "--out", p("lab.jsonl")])
            T.main(["counts", "--labelled", p("lab.jsonl"), "--out-md", p("c.md"), "--out-json", p("c.json"),
                    "--d-index", p("d.json"), "--dev-rows", p("rows.jsonl")])
            with open(p("c.md"), encoding="utf-8") as f:
                md = f.read()
        self.assertIn("## Mutants by class and family (164 = 41 seeds x 4; no row dropped)", md)
        self.assertIn("| D | seeds | mutants | kept-! | kept-valid | unused-other | unused-unattributed | identical to parent |", md)
        self.assertIn("## Labels by reference code (before any use)", md)
        self.assertIn("Unused-other because the reference's family string is not in the family map: D0", md)
        self.assertEqual(sha_text(md), GOLDEN_COUNTS_MD)


if __name__ == "__main__":
    unittest.main()
